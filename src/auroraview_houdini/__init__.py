# -*- coding: utf-8 -*-
"""Opt-in Houdini adapter. Importing this package never registers a backend."""

from __future__ import annotations

from .dispatcher import HoudiniDispatcherBackend
from .frontend import create_frontend, get_houdini_main_window
from .host import HoudiniHostAdapter

__all__ = [
    "HoudiniDispatcherBackend",
    "HoudiniHostAdapter",
    "create_frontend",
    "get_houdini_main_window",
    "register",
]


def register() -> None:
    """Activate the Houdini host and dispatcher together on the host thread."""
    from auroraview import adapter

    activate = getattr(adapter, "register_host_package", None)
    if activate is not None:
        activate(HoudiniHostAdapter, HoudiniDispatcherBackend)
        return

    from ._compat import register_legacy

    register_legacy()
