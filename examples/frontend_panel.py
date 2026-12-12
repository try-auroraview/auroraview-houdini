"""Use create_interface as a Houdini Python Panel onCreateInterface callback."""

from auroraview_houdini import create_frontend, get_houdini_main_window


class SceneAPI:
    def selection(self):
        import hou

        return [node.path() for node in hou.selectedNodes()]


def create_interface(frontend):
    return create_frontend(frontend=frontend, api=SceneAPI())


def create_owned_dialog(entry):
    """Return a Houdini-owned dialog for a local build. Call on the UI thread."""
    from qtpy.QtCore import Qt
    from qtpy.QtWidgets import QDialog, QVBoxLayout

    panel = QDialog(get_houdini_main_window())
    try:
        panel.setAttribute(Qt.WA_DeleteOnClose)
        layout = QVBoxLayout(panel)
        view = create_frontend(
            frontend=entry,
            parent=panel,
            embed_mode="child",
            debug=False,
            context_menu=False,
            allow_file_protocol=False,
            allow_new_window=False,
            capture_file_drop=False,
        )
        layout.addWidget(view)
        return panel
    except Exception:
        panel.deleteLater()
        raise
