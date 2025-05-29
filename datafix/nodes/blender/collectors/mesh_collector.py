from datafix.core.collector import Collector
import bpy


class MeshNodesCollector(Collector):
    def logic(self):
        # get all blender meshes
        return bpy.data.meshes
