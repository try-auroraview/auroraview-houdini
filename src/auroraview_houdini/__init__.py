# -*- coding: utf-8 -*-
"""Opt-in Houdini adapter. Importing this package never registers a backend."""

from __future__ import annotations

from auroraview import adapter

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
    """Activate Houdini on the owner thread before creating views."""
    adapter.register_host_package(HoudiniHostAdapter, HoudiniDispatcherBackend)
