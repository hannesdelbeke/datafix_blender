import bpy
from datafix.core import Validator

from datafix_blender.nodes.mesh_utils import get_current_mesh


class UVMapValidator(Validator):
    """
    Checks that the mesh has a UV map. Without one, textures can't be placed on the mesh.
    It doesn't check if the UVs are any good, e.g. overlapping or stretched.
    """

    required_type = bpy.types.Object

    def validate(self, data):
        mesh = get_current_mesh(data)
        if len(mesh.polygons) and not mesh.uv_layers:
            raise ValueError(
                f"'{data.name}' has no UV map. Unwrap it in Edit Mode: select all faces, then UV > Unwrap. "
                "There is no automatic fix, since where to place the seams depends on your asset."
            )
