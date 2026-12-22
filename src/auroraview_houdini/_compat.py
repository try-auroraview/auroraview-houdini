"""Registration for Core 0.5 releases with separate host and dispatcher APIs."""

from __future__ import annotations

from auroraview.adapter import AdapterPriority, get_host_registry
from auroraview.adapter.hosts import HoudiniHostAdapter as BundledHost
from auroraview.utils.thread_dispatcher import registry
from auroraview.utils.thread_dispatcher.backends.houdini import (
    HoudiniDispatcherBackend as BundledDispatcher,
)

from .dispatcher import HoudiniDispatcherBackend
from .host import HoudiniHostAdapter

_BUNDLED = (
    BundledDispatcher,
    "auroraview.utils.thread_dispatcher.backends.houdini:HoudiniDispatcherBackend",
)
_HOSTS = (
    BundledHost,
    HoudiniHostAdapter,
    "auroraview.adapter.hosts:HoudiniHostAdapter",
    "auroraview_houdini.host:HoudiniHostAdapter",
)


def _check_owners(hosts) -> None:
    # The oldest supported HostRegistry only exposes a snapshot via Registry.
    lookup = getattr(hosts, "get_entry", None)
    entries = (lookup(name) for name in hosts.names()) if lookup else hosts._registry.entries
    for _, spec, name in entries:
        if name == "houdini" and spec not in _HOSTS:
            raise RuntimeError("Another plugin owns the Houdini host slot")
        if name != "houdini" and spec is HoudiniHostAdapter:
            raise RuntimeError("Houdini host is registered under another name")

    # list_dispatcher_backends() would construct and probe unrelated plugins.
    # Read the same slot names Core uses for replacement, without resolving specs.
    known = _BUNDLED + (HoudiniDispatcherBackend, HoudiniHostAdapter.dispatcher_spec)
    for _, spec, hint in registry._DISPATCHER_BACKENDS:
        name = registry._get_spec_name(spec, hint)
        if name == "Houdini" and spec not in known:
            raise RuntimeError("Another plugin owns the Houdini dispatcher slot")
        if name != "Houdini" and spec in known:
            raise RuntimeError("Houdini dispatcher is registered under another name")


def register_legacy() -> None:
    """Check both owners before replacing either entry on the Houdini thread."""
    hosts = get_host_registry()
    _check_owners(hosts)
    # Older Core would reinstall the bundled class on first discovery. Initialize
    # its builtins directly, then update both registries through their public APIs.
    registry._register_builtin_backends()
    for spec in _BUNDLED + (HoudiniHostAdapter.dispatcher_spec,):
        while registry.unregister_dispatcher_backend(spec):
            pass
    registry.register_dispatcher_backend(
        HoudiniDispatcherBackend, priority=registry.DispatcherPriority.HOUDINI, name="Houdini"
    )
    hosts.register(HoudiniHostAdapter, priority=AdapterPriority.HOUDINI, name="houdini")
