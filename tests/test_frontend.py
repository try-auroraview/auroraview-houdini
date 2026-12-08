"""Frontend creation uses Houdini's dispatcher; native rendering is not simulated."""

from __future__ import annotations

import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from auroraview.utils.file_protocol import get_auroraview_entry_url
from test_dispatcher import FakeHoudini

from auroraview_houdini import create_frontend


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
        modules = patch.dict(sys.modules, {"auroraview": core, "hdefereval": self.sdk.utils})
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

    def test_worker_construction_is_marshaled_through_houdini(self):
        outcome = {}

        def worker():
            try:
                outcome["view"] = create_frontend(frontend=self.html)
            except BaseException as error:
                outcome["error"] = error

        thread = threading.Thread(target=worker)
        thread.start()
        self.assertTrue(self.sdk.enqueued.wait(1))
        self.sdk.pump()
        thread.join(timeout=2)
        self.assertFalse(thread.is_alive())
        self.assertNotIn("error", outcome)
        self.assertIs(outcome["view"], self.created[0])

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
