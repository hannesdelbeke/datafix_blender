import bpy
from datafix.core import Collector

from datafix_blender.nodes.actions.select_object import SelectObject


class MeshObjectCollector(Collector):
    """
    Finds all mesh objects in the current scene.
    Includes hidden objects and objects in excluded collections, since those are easy to forget and can still be exported.
    """

    child_actions = [SelectObject]
    data_type = bpy.types.Object

    def collect(self):
        return [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]

    def run(self):
        super().run()
        # show the object name in the UI, instead of <bpy_struct, Object("Cube") at 0x...>
        for node in self.data_nodes:
            node.name = node.data.name
