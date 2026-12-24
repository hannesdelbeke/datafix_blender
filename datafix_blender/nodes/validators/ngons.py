import bpy  # import bpy first, bmesh only exists after it when using the bpy pip package
import bmesh
import numpy as np
from datafix.core import Validator

from datafix_blender.nodes.actions.base import BlenderAction
from datafix_blender.nodes.mesh_utils import (
    get_current_mesh,
    get_objects_using,
    refuse_active_mode,
    refuse_linked_library,
)


def find_ngons(mesh):
    """returns the index of every face with more than 4 corners"""
    corner_counts = np.zeros(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", corner_counts)
    return np.flatnonzero(corner_counts > 4).tolist()


class TriangulateNgons(BlenderAction):
    """
    Splits the n-gons into triangles, and leaves all triangles and quads as they are.
    If several objects share the mesh, it's fixed for all of them.
    """

    name = "Triangulate n-gons"
    is_fix = True

    def action(self):
        obj = self.obj
        mesh = obj.data
        refuse_linked_library(obj)
        refuse_active_mode(obj)
        self.refuse_shape_change(obj)

        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            bmesh.ops.triangulate(bm, faces=[face for face in bm.faces if len(face.verts) > 4])
            bm.to_mesh(mesh)
        finally:
            bm.free()
        mesh.update()

    @staticmethod
    def refuse_shape_change(obj):
        """raise an error if triangles would give another result than the n-gons"""
        for user in get_objects_using(obj.data):
            for modifier in user.modifiers:
                if modifier.type in {"SUBSURF", "MULTIRES"}:
                    raise RuntimeError(
                        f"Can't fix '{obj.name}', triangles would change the smooth shape made by the modifier "
                        f"'{modifier.name}' on '{user.name}'. Replace the n-gons with quads by hand, "
                        "or apply the modifier first."
                    )
        if obj.data.has_custom_normals:
            raise RuntimeError(
                f"Can't fix '{obj.name}', triangulating would change its custom normals. "
                "Split the n-gons by hand, or clear the normals first in "
                "Properties > Data > Geometry Data > Clear Custom Split Normals Data."
            )


class NgonValidator(Validator):
    """
    Checks that the mesh has no n-gons: faces with more than 4 corners.
    A game engine splits n-gons into triangles in its own way, which can change the shading and the shape.
    Checks the mesh without its modifiers.
    """

    required_type = bpy.types.Object
    child_actions = [TriangulateNgons]

    def validate(self, data):
        ngons = find_ngons(get_current_mesh(data))
        if ngons:
            raise ValueError(
                f"'{data.name}' has {len(ngons)} n-gon(s), faces with more than 4 corners. "
                "Run the fix 'Triangulate n-gons'. Or do it by hand in Edit Mode: "
                "Select > Select All by Trait > Faces by Sides, Greater Than 4, then Face > Triangulate Faces."
            )
