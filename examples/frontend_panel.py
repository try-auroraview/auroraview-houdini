"""Use create_interface as a Houdini Python Panel onCreateInterface callback."""

from auroraview_houdini import create_frontend


class SceneAPI:
    def selection(self):
        import hou

        return [node.path() for node in hou.selectedNodes()]


def create_interface(frontend):
    return create_frontend(frontend=frontend, api=SceneAPI())
