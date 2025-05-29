from datafix.core import Action
# import blender python api
import bpy


class SelectNodeByName(Action):
    name = "Select Node"

    def action(self):
        data = self.parent.data

        if isinstance(data, bpy.types.Node):
            # select the node in the node editor
            bpy.context.space_data.node_tree.nodes.active = data
            data.select = True
        else:
            raise TypeError("Data is not a Blender Node")