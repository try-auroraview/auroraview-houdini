"""Shared contract and opt-in registry checks; Houdini SDK is mocked."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from auroraview.adapter import (
    EmbedMode,
    Feature,
    RegistrationConflict,
    ThreadModel,
    UiFramework,
    get_host_package,
    get_host_registry,
)
from auroraview.adapter.hosts import HoudiniHostAdapter as BundledHost
from auroraview.utils.thread_dispatcher import registry
from auroraview.utils.thread_dispatcher.backends.houdini import (
    HoudiniDispatcherBackend as BundledHoudini,
)
from test_dispatcher import FakeHoudini

from auroraview_houdini import HoudiniDispatcherBackend, HoudiniHostAdapter, register


class HostTests(unittest.TestCase):
    def setUp(self):
        self.sdk = FakeHoudini()
        modules = patch.dict(sys.modules, {"hdefereval": self.sdk.utils})
        modules.start()
        self.addCleanup(modules.stop)
        self.host = HoudiniHostAdapter()

    def test_metadata_matches_existing_core_contract(self):
        self.assertEqual(HoudiniHostAdapter.__name__, BundledHost.__name__)
        self.assertEqual(self.host.id, "houdini")
        self.assertEqual(self.host.display_name, "SideFX Houdini")
        self.assertEqual(self.host.ui_framework, UiFramework.QT)
        self.assertEqual(self.host.thread_model, ThreadModel.HOST_UI_THREAD)
        self.assertEqual(self.host.embed_mode, EmbedMode.NATIVE_CHILD)
        self.assertEqual(self.host.capabilities(), BundledHost().capabilities())
        self.assertTrue(self.host.probe(Feature.MAIN_THREAD_DISPATCH).is_supported)
        self.assertIsNone(self.host.parent_handle())

    def test_detection_and_dispatch_use_owned_backend(self):
        self.assertTrue(self.host.detect())
        self.assertIs(type(self.host._backend()), HoudiniDispatcherBackend)
        self.assertEqual(self.host.dispatcher_backend(), "HoudiniDispatcherBackend")
        events = []
        self.host.run_deferred(events.append, "deferred")
        self.assertEqual(events, [])
        self.sdk.pump()
        self.assertEqual(events, ["deferred"])

    def test_sdk_absence_is_not_a_detected_host(self):
        with patch.dict(sys.modules, {"hdefereval": None}):
            self.assertFalse(HoudiniHostAdapter().detect())
            self.assertIsNone(HoudiniHostAdapter().version())


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.sdk = FakeHoudini()
        modules = patch.dict(sys.modules, {"hdefereval": self.sdk.utils})
        modules.start()
        self.addCleanup(modules.stop)
        environment = patch.dict(os.environ, {"AURORAVIEW_DISPATCHER": "", "AURORAVIEW_HOST": ""})
        environment.start()
        self.addCleanup(environment.stop)
        registry.clear_dispatcher_backends()
        get_host_registry().clear()
        self.addCleanup(registry.clear_dispatcher_backends)
        self.addCleanup(get_host_registry().clear)

    def assert_owned_slot(self):
        pair = get_host_package("houdini")
        self.assertIs(pair.host.spec, HoudiniHostAdapter)
        self.assertIs(pair.dispatcher.spec, HoudiniDispatcherBackend)
        self.assertEqual(pair.host.priority, registry.DispatcherPriority.HOUDINI)
        self.assertEqual(pair.dispatcher.priority, pair.host.priority)
        self.assertEqual(pair.dispatcher.name, "Houdini")
        self.assertIs(type(registry.get_dispatcher_backend()), HoudiniDispatcherBackend)
        self.assertIs(type(get_host_registry().detect("houdini").value), HoudiniHostAdapter)

    def test_registration_uses_public_metadata_without_sdk_discovery(self):
        with patch.object(registry, "list_dispatcher_backends", side_effect=AssertionError):
            with patch.object(HoudiniDispatcherBackend, "is_available") as probe:
                register()
                before = get_host_package("houdini")
                register()
                self.assertEqual(get_host_package("houdini"), before)
                probe.assert_not_called()
        self.assert_owned_slot()

    def test_package_registration_uses_paired_api_without_discovery(self):
        with patch("auroraview.adapter.register_host_package") as activate:
            with patch.object(registry, "list_dispatcher_backends") as probe:
                register()
        activate.assert_called_once_with(HoudiniHostAdapter, HoudiniDispatcherBackend)
        probe.assert_not_called()

    def test_register_never_probes_other_backends(self):
        class OtherBackend(HoudiniDispatcherBackend):
            probes = 0

            def is_available(self):
                type(self).probes += 1
                return False

        registry.register_dispatcher_backend(OtherBackend, priority=500, name="Other")
        register()
        register()
        self.assertEqual(OtherBackend.probes, 0)
        self.assert_owned_slot()

    def test_registration_conflict_does_not_displace_another_owner(self):
        class OtherBackend(HoudiniDispatcherBackend):
            pass

        registry.register_dispatcher_backend(OtherBackend, priority=500, name="Houdini")
        before = registry.get_dispatcher_backend()
        self.assertIs(type(before), OtherBackend)
        with self.assertRaises(RegistrationConflict):
            register()
        self.assertIs(registry.get_dispatcher_backend(), before)
        self.assertIs(type(get_host_registry().detect("houdini").value), BundledHost)

    def test_custom_host_keeps_its_dispatcher(self):
        class CustomHost(BundledHost):
            pass

        hosts = get_host_registry()
        hosts.register(CustomHost, priority=300, name="houdini")
        before = registry.get_dispatcher_backend()
        with self.assertRaises(RegistrationConflict):
            register()
        self.assertIs(type(hosts.detect("houdini").value), CustomHost)
        self.assertIs(registry.get_dispatcher_backend(), before)

    def test_alias_is_not_removed_or_renamed(self):
        registry.register_dispatcher_backend(
            HoudiniDispatcherBackend, priority=500, name="Pipeline"
        )
        with self.assertRaisesRegex(RegistrationConflict, "(?i)pipeline"):
            register()
        self.assertIn((500, "Pipeline", True), registry.list_dispatcher_backends())

    def test_host_alias_is_not_renamed(self):
        hosts = get_host_registry()
        hosts.register(HoudiniHostAdapter, priority=500, name="pipeline")
        with self.assertRaisesRegex(RegistrationConflict, "(?i)pipeline"):
            register()
        self.assertIn("pipeline", hosts.names())

    def test_paired_registration_failure_is_not_retried(self):
        with patch(
            "auroraview.adapter.register_host_package",
            side_effect=RuntimeError("busy"),
        ) as activate:
            with self.assertRaisesRegex(RuntimeError, "busy"):
                register()
        activate.assert_called_once()
        self.assertIs(type(registry.get_dispatcher_backend()), BundledHoudini)

    def test_register_before_discovery_initializes_and_replaces_builtins(self):
        register()
        self.assert_owned_slot()
        self.assertIn("Maya", [entry[1] for entry in registry.list_dispatcher_backends()])
        self.assertIn("maya", get_host_registry().names())

    def test_register_after_cached_legacy_selection_invalidates_cache(self):
        self.assertIs(type(registry.get_dispatcher_backend()), BundledHoudini)
        self.assertIs(type(get_host_registry().detect(env_override="houdini").value), BundledHost)
        register()
        self.assert_owned_slot()

    def test_repeated_registration_has_one_canonical_slot(self):
        register()
        register()
        self.assert_owned_slot()

    def test_string_and_class_legacy_entries_are_both_removed(self):
        registry.list_dispatcher_backends()
        registry.register_dispatcher_backend(
            "auroraview.utils.thread_dispatcher.backends.houdini:HoudiniDispatcherBackend",
            priority=registry.DispatcherPriority.HOUDINI,
            name="Houdini",
        )
        registry.register_dispatcher_backend(
            "auroraview_houdini.dispatcher:HoudiniDispatcherBackend",
            priority=registry.DispatcherPriority.HOUDINI,
            name="Houdini",
        )
        register()
        self.assert_owned_slot()

    def test_custom_priority_contract(self):
        registry.list_dispatcher_backends()
        registry.register_dispatcher_backend(
            "auroraview_houdini.dispatcher:HoudiniDispatcherBackend",
            priority=200,
            name="Houdini",
        )
        before = registry.dispatcher_entries()
        with self.assertRaises(RegistrationConflict):
            register()
        self.assertEqual(registry.dispatcher_entries(), before)

    def test_other_plugin_and_host_slots_are_preserved(self):
        class OtherBackend(HoudiniDispatcherBackend):
            pass

        registry.list_dispatcher_backends()
        registry.register_dispatcher_backend(OtherBackend, priority=10, name="OtherPlugin")
        hosts = get_host_registry()
        hosts.register(BundledHost, priority=10, name="other-plugin")
        register()
        self.assertIn("OtherPlugin", [entry[1] for entry in registry.list_dispatcher_backends()])
        self.assertIn("other-plugin", hosts.names())


class FreshProcessTests(unittest.TestCase):
    def fresh(self, script):
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            env=os.environ.copy(),
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_import_does_not_load_houdini_sdk_or_register(self):
        self.fresh(
            "import sys\n"
            "from auroraview.adapter import get_host_registry\n"
            "from auroraview.utils.thread_dispatcher import registry\n"
            "hosts = get_host_registry().names()\n"
            "before = registry.list_dispatcher_backends()\n"
            "import auroraview_houdini\n"
            "assert 'hou' not in sys.modules\n"
            "assert 'hdefereval' not in sys.modules\n"
            "assert get_host_registry().names() == hosts\n"
            "assert registry.list_dispatcher_backends() == before\n"
        )

    def test_registration_without_sdk_keeps_houdini_unavailable_and_falls_back(self):
        self.fresh(
            "import sys\n"
            "sys.modules.update({'houdini': None, 'hdefereval': None})\n"
            "from auroraview_houdini import register\n"
            "register()\n"
            "from auroraview.utils.thread_dispatcher import registry\n"
            "from auroraview.adapter import get_host_registry\n"
            "entries = registry.list_dispatcher_backends()\n"
            "houdini = [item for item in entries if item[1] == 'Houdini']\n"
            "assert len(houdini) == 1 and houdini[0][2] is False\n"
            "selection = get_host_registry().detect(env_override='houdini')\n"
            "assert selection.value.id == 'standalone' and selection.has_warnings\n"
        )

    def test_canonical_first_preserves_legacy_class_and_contract(self):
        self.fresh(
            "from auroraview_houdini import HoudiniHostAdapter as New\n"
            "from auroraview.adapter.hosts import HoudiniHostAdapter as Old\n"
            "from auroraview.adapter import HostAdapter\n"
            "assert issubclass(New, HostAdapter) and issubclass(Old, HostAdapter)\n"
            "assert New.id == Old.id == 'houdini'\n"
        )

    def test_legacy_first_preserves_legacy_class_and_contract(self):
        self.fresh(
            "from auroraview.adapter.hosts import HoudiniHostAdapter as Old\n"
            "from auroraview_houdini import HoudiniHostAdapter as New\n"
            "from auroraview.adapter import HostAdapter\n"
            "assert issubclass(New, HostAdapter) and issubclass(Old, HostAdapter)\n"
            "assert New.id == Old.id == 'houdini'\n"
        )
