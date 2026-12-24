import bpy

from datafix_blender.nodes.actions.base import BlenderAction


class SelectObject(BlenderAction):
    """Selects only this object, and makes it the active object"""

    name = "Select"

    def action(self):
        obj = self.obj
        view_layer = bpy.context.view_layer
        if bpy.context.mode != "OBJECT":
            raise RuntimeError(f"Can't select '{obj.name}' while you are editing. Go to Object Mode first.")

        # Blender silently ignores selecting a hidden object. Explain it, instead of changing what is visible
        if view_layer.objects.get(obj.name) != obj:
            raise RuntimeError(
                f"Can't select '{obj.name}', it isn't in the current view layer. "
                "Its collection is probably excluded, enable the checkbox of the collection in the Outliner."
            )
        if not obj.visible_get():
            raise RuntimeError(
                f"Can't select '{obj.name}', it's hidden. Unhide it or its collection in the Outliner first."
            )
        if obj.hide_select:
            raise RuntimeError(f"Can't select '{obj.name}', selecting it is disabled in the Outliner.")

        for other in view_layer.objects:
            other.select_set(False)
        obj.select_set(True)
        view_layer.objects.active = obj
