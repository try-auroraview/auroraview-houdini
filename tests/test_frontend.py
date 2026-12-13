"""Frontend creation uses Houdini's dispatcher; native rendering is not simulated."""

from __future__ import annotations

import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from auroraview.utils.file_protocol import get_auroraview_entry_url
from test_dispatcher import FakeHoudini

from auroraview_houdini import create_frontend, get_houdini_main_window


class FrontendTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.html = self.root / "panel 100%.html"
        self.html.write_text("<h1>Existing frontend</h1>", encoding="utf-8")
        self.sdk = FakeHoudini()
        self.created = []
        owner = self

        class View:
            def __init__(self, **options):
                owner.assertEqual(threading.get_ident(), owner.sdk.owner)
                self.options = options
                self.api = None
                self.calls = {}
                self.closed = False
                owner.created.append(self)

            def bind_api(self, api):
                self.api = api

            def bind_call(self, name, callback):
                self.calls[name] = callback

            def close(self):
                self.closed = True

        core = types.ModuleType("auroraview")
        core.QtWebView = View
        self.hou = Mock()
        self.hou.isUIAvailable.return_value = True
        modules = patch.dict(
            sys.modules, {"auroraview": core, "hdefereval": self.sdk.utils, "hou": self.hou}
        )
        modules.start()
        self.addCleanup(modules.stop)
        register = patch("auroraview_houdini.register")
        self.register = register.start()
        self.addCleanup(register.stop)

    def test_existing_file_binds_api_and_custom_calls(self):
        api, parent = object(), object()
        view = create_frontend(
            frontend=self.html, parent=parent, api=api, bindings={"tools.echo": lambda value: value}
        )
        self.assertEqual(view.options["url"], get_auroraview_entry_url("panel%20100%25.html"))
        self.assertTrue(Path(view.options["asset_root"]).samefile(self.root))
        self.assertIs(view.api, api)
        self.assertIs(view.options["parent"], parent)
        self.assertEqual(view.calls["tools.echo"](42), 42)
        self.register.assert_called_once()

    def test_directory_development_url_and_inline_html(self):
        (self.root / "index.html").write_text("<p>Build</p>", encoding="utf-8")
        self.assertEqual(
            create_frontend(frontend=self.root).options["url"], get_auroraview_entry_url()
        )
        self.assertEqual(
            create_frontend(url="http://localhost:5173").options["url"], "http://localhost:5173"
        )
        self.assertEqual(create_frontend(html="").options["html"], "")

    def test_local_child_uses_only_qt_options_and_the_asset_protocol(self):
        entry = self.root / "index.html"
        entry.write_text("<p>Local</p>", encoding="utf-8")
        parent = object()
        view = create_frontend(
            frontend=entry,
            parent=parent,
            embed_mode="child",
            debug=False,
            allow_file_protocol=False,
            context_menu=False,
            allow_new_window=False,
            capture_file_drop=False,
        )
        self.assertEqual(
            view.options,
            {
                "parent": parent,
                "url": "https://auroraview.localhost/index.html",
                "asset_root": str(entry.resolve().parent),
                "embed_mode": "child",
                "dev_tools": False,
                "allow_file_protocol": False,
                "context_menu": False,
                "allow_new_window": False,
                "capture_file_drop": False,
            },
        )
        self.assertIsNone(view.api)
        self.assertEqual(view.calls, {})
        self.register.assert_called_once_with()

    def run_from_worker(self, callback):
        outcome = {}

        def worker():
            try:
                outcome["value"] = callback()
            except BaseException as error:
                outcome["error"] = error

        thread = threading.Thread(target=worker)
        thread.start()
        self.assertTrue(self.sdk.enqueued.wait(1))
        self.sdk.pump()
        thread.join(timeout=2)
        self.assertFalse(thread.is_alive())
        self.assertNotIn("error", outcome)
        return outcome["value"]

    def test_worker_construction_is_marshaled_through_houdini(self):
        view = self.run_from_worker(lambda: create_frontend(frontend=self.html))
        self.assertIs(view, self.created[0])

    def test_main_window_is_resolved_on_owner_thread_and_never_cached(self):
        owners = [object(), object()]

        def resolve():
            self.assertEqual(threading.get_ident(), self.sdk.owner)
            return owners.pop()

        self.hou.qt.mainWindow.side_effect = resolve
        first, second = owners
        self.assertIs(self.run_from_worker(get_houdini_main_window), second)
        self.assertIs(get_houdini_main_window(), first)
        self.register.assert_not_called()
        self.assertEqual(self.created, [])

    def test_main_window_fails_in_batch_and_before_ui_initialization(self):
        self.hou.isUIAvailable.return_value = False
        with self.assertRaisesRegex(RuntimeError, "interactive Houdini"):
            get_houdini_main_window()
        self.hou.qt.mainWindow.assert_not_called()
        self.hou.isUIAvailable.return_value = True
        self.hou.qt.mainWindow.return_value = None
        with self.assertRaisesRegex(RuntimeError, "main window"):
            get_houdini_main_window()
        self.register.assert_not_called()

    def test_invalid_sources_and_bindings_fail_before_host_access(self):
        for options in (
            {},
            {"frontend": self.root},
            {"url": "x", "html": "x"},
            {"html": "x", "bindings": {"bad": 3}},
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                create_frontend(**options)
        self.assertEqual(self.created, [])
        self.assertEqual(self.sdk.calls, [])
        self.register.assert_not_called()

    def test_failed_binding_closes_partial_view(self):
        with patch.object(
            sys.modules["auroraview"].QtWebView, "bind_api", side_effect=ValueError("bind")
        ):
            with self.assertRaisesRegex(ValueError, "bind"):
                create_frontend(frontend=self.html, api=object())
        self.assertTrue(self.created[0].closed)
