# AuroraView Houdini

**Breaking change.** This branch uses the public host package API from
[Core #603](https://github.com/try-auroraview/auroraview/pull/603).
The package targets the next Core patch release, 0.5.24. Until a compatible
wheel ships, use the pinned Core source for development and verification.
Core 0.5.23 and earlier lack this API.

A pure-Python Houdini host adapter and dispatcher extracted from the public
AuroraView repository with relevant history retained. Version `0.0.0.dev2` is
an unpublished development candidate. It adds `get_houdini_main_window()`
to the frontend API available at revision `fead3fa`.

## Install from a wheelhouse

Build the adapter wheel from this revision with the package gate below.
Place it in a trusted wheelhouse with AuroraView Core `>=0.5.24,<0.6.0` for Houdini's
Python ABI and QtPy `2.4.3`. For Python 3.8 or later include packaging
`26.2`. For Python 3.7 include packaging `23.2` and typing-extensions
`4.7.1`. Use one wheel per dependency and a matching Python interpreter.

```sh
python -m pip install --no-index --find-links ./wheelhouse --target ./houdini-tools/python auroraview-houdini==0.0.0.dev2 "auroraview>=0.5.24,<0.6.0" QtPy==2.4.3
```

Prepend the resulting directory to the Houdini launcher's `PYTHONPATH`.
Use Houdini's own PySide and Qt libraries. The adapter supplies no startup
script or global UI. For removal, close dependent widgets, quit Houdini and
remove the launcher entry and the dedicated installation directory. Keep
other tools' shared runtimes intact.

## Ownership and activation

Core owns RFC0019 HostAdapter/HostRegistry/RenderBackend/BackendRegistry,
thread-dispatch contracts, Qt integration, native rendering, SDK and shared
capability policy. This package owns Houdini metadata and hdefereval scheduling.
The package declares `auroraview>=0.5.24,<0.6.0` and supports Python 3.7+.
Houdini supplies the SDK. Importing the adapter never loads `hou` or
`hdefereval`, creates widgets or registers candidates.

The frontend factory calls `register()` automatically. For explicit dispatcher
activation, import `register` from `auroraview_houdini` and call it on the
Houdini UI thread. Registration leaves other host SDKs unprobed. If another
plugin owns either Houdini slot, registration raises `RegistrationConflict`
(a `RuntimeError` subclass from Core) before replacing either entry. Resolve
the conflict in the host startup code.

Core owns registration, conflict checks and dispatcher selection.
Call `auroraview.adapter.get_host_package("houdini")` to read the active
host and dispatcher entries without invoking the SDK.

`HoudiniHostAdapter.parent_handle()` retains Core's default of `None`.
For Qt ownership, call `get_houdini_main_window()` from this package. It
resolves `hou.qt.mainWindow()` on the Houdini UI thread each time. It raises
`RuntimeError` in batch mode or before an owner is available. It creates no
view and performs no registration. Leave the main window under Houdini's
ownership. Access the returned Qt object only on the UI thread.

## Render an existing frontend

`create_frontend` returns Core's QtWebView for a Houdini Python Panel or an
existing native Qt layout. Its construction and API binding run through
`hdefereval` on Houdini's owner thread. Houdini controls showing and closing the
widget and owns the event loop.

```python
from auroraview_houdini import create_frontend

class SceneAPI:
    def selection(self):
        import hou
        return [node.path() for node in hou.selectedNodes()]

def onCreateInterface():
    return create_frontend(
        frontend="path/to/frontend/dist",
        api=SceneAPI(),
        bindings={"tools.ping": lambda: {"ok": True}},
    )
```

Pass a built directory containing `index.html` or a single HTML file as
`frontend`. For other sources, use `url="http://localhost:5173"` or
`html="..."` alone. Core's asset protocol supports encoded filenames.
Use relative frontend assets and hash routing. Call
`window.auroraview.call("api.selection")` or
`window.auroraview.call("tools.ping")` after the bridge is ready.

For an existing layout, pass its widget as `parent` and set
`embed_mode="child"`. An explicit `frontend` path to `index.html` maps to
`https://auroraview.localhost/index.html` with the containing directory as
`asset_root` on Core. The factory maps `debug` to `dev_tools` and
constructs `QtWebView` directly. Use Qt constructor options. Omit `mode` and
`window_api`. The factory installs no window management API. API and method
bindings are opt-in.

Invalid sources or bindings fail before SDK access. Failed API binding closes
the partial view. See [the examples](examples/frontend_panel.py) for a Python
Panel and an owned dialog with a local child view. Neither example starts a
Qt application or a second event loop.

## Verification

Use existing interpreters with `vx` and run recipes through `vx just`.
Set `AURORAVIEW_TEST_PYTHON` to an interpreter with Hatchling and Ruff, and
`AURORAVIEW_CORE_SOURCE` to the Core revision pinned in the CI workflow.
`PROVENANCE.json` records the original extraction separately.

```sh
vx just check
vx just package-check
```

CI uses Python 3.7, 3.11 and 3.12 on Linux and Windows. Source tests simulate
hdefereval queues to check argument/return/error behavior and both registries.
They do not run a licensed Houdini process. The package gate binds an installed
host wheel to pinned source Core. To check an installed Windows Core wheel
separately, set `AURORAVIEW_PUBLIC_CORE_WHEEL` to its file and
`AURORAVIEW_PUBLIC_CORE_SHA256` to its trusted SHA-256 digest. Python 3.7 also
needs `AURORAVIEW_TYPING_WHEEL` pointing to the typing-extensions wheel.
Run `vx just published-core-check` after the package gate. This verifies the
installed native module bytes and runs the same mocked tests without source
Core injection.

Before publication, verify licensed Houdini owner-thread dispatch, parent/dock,
multiple views, stop/restart and late callbacks; real Qt/WebView results and
standalone same-API behavior remain Core integration gates. Neither mock tests
nor prior private native wheels establish these guarantees for a public release.

## History

PROVENANCE.json binds the exact public main commit/tree, ten filtered commits,
source paths and source hashes. migration/commit-map.txt maps original commits to
rewritten history; zero entries are pruned commits. The filter includes LICENSE,
the old monolithic dispatcher predecessor, the selected backend, shared host
source and Houdini documentation. The current host module is narrowed to Houdini;
shared historical files contain other hosts and are retained for attribution.
Core tags, issue numbers, credentials and private task evidence are not copied.
The extraction script reproduces the path filter from a complete public clone.

Public history, issues and releases remain at
https://github.com/try-auroraview/auroraview.
