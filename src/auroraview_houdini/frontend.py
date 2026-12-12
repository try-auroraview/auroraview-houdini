"""Create Core WebViews for Houdini-owned Python Panel interfaces."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping, Optional
from urllib.parse import quote

from auroraview.utils.file_protocol import get_auroraview_entry_url

from .dispatcher import HoudiniDispatcherBackend


def get_houdini_main_window() -> Any:
    """Resolve the live Qt owner on Houdini's UI thread without caching it."""

    def resolve():
        import hou

        if not hou.isUIAvailable():
            raise RuntimeError("An interactive Houdini session is required")
        owner = hou.qt.mainWindow()
        if owner is None:
            raise RuntimeError("Houdini's main window is not ready")
        return owner

    return HoudiniDispatcherBackend().run_sync(resolve)


def create_frontend(
    *,
    frontend: Any = None,
    url: Optional[str] = None,
    html: Optional[str] = None,
    parent: Any = None,
    api: Any = None,
    bindings: Optional[Mapping[str, Callable[..., Any]]] = None,
    debug: bool = False,
    **options: Any,
) -> Any:
    """Return a real Core QtWebView for ``onCreateInterface`` or a native layout.

    Exactly one of a built frontend, URL or inline HTML is required. Houdini
    owns the returned widget and event loop; the caller controls showing/close.
    API binding and widget construction run on Houdini's UI thread.
    """
    if sum(value is not None for value in (frontend, url, html)) != 1:
        raise ValueError("Provide exactly one of frontend, url or html.")
    view_options = dict(options, parent=parent, dev_tools=debug)
    if frontend is not None:
        path = Path(frontend).expanduser().resolve()
        if path.is_dir():
            path /= "index.html"
        if not path.is_file() or path.suffix.lower() not in (".html", ".htm"):
            raise ValueError("Frontend must be an HTML file or a directory containing index.html.")
        view_options.update(
            url=get_auroraview_entry_url(quote(path.name)), asset_root=str(path.parent)
        )
    elif url is not None:
        view_options["url"] = url
    else:
        view_options["html"] = html
    calls = dict(bindings or {})
    if any(
        not isinstance(name, str) or not name.strip() or not callable(callback)
        for name, callback in calls.items()
    ):
        raise ValueError("Bindings must map non-empty method names to callables.")

    def create():
        from auroraview import QtWebView

        from . import register

        register()
        view = QtWebView(**view_options)
        try:
            if api is not None:
                view.bind_api(api)
            for name, callback in calls.items():
                view.bind_call(name, callback)
        except Exception:
            view.close()
            raise
        return view

    return HoudiniDispatcherBackend().run_sync(create)
