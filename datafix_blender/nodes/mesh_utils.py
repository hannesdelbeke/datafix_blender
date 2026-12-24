import bpy


def get_objects_using(mesh):
    return [obj for obj in bpy.data.objects if obj.data == mesh]


def get_current_mesh(obj):
    """
    get the mesh of the object, including changes made in edit mode.
    Blender normally only updates the mesh when you leave edit mode
    """
    if obj.data.is_editmode:
        obj.update_from_editmode()
    return obj.data


def refuse_linked_library(obj):
    """raise an error if the object or its mesh comes from another blend file"""
    for data in (obj, obj.data):
        library = data.library or (data.override_library and data.override_library.reference.library)
        if library:
            raise RuntimeError(
                f"Can't fix '{obj.name}', it's linked from the library {library.filepath}. Open that file and fix it there."
            )


def refuse_active_mode(obj):
    """raise an error if the mesh is being edited, sculpted, painted, ... also if that's through another object"""
    for user in get_objects_using(obj.data):
        if user.mode != "OBJECT":
            raise RuntimeError(f"Can't fix '{obj.name}' while you are editing '{user.name}'. Go to Object Mode first.")
