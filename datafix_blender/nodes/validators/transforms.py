import bpy
from datafix.core import Validator

from datafix_blender.nodes.actions.base import BlenderAction
from datafix_blender.nodes.mesh_utils import get_objects_using, refuse_active_mode, refuse_linked_library

TOLERANCE = 1e-4  # ignore tiny rounding errors
SAFE_MODIFIERS = {"ARMATURE", "SUBSURF"}  # these give the same result after applying the transforms


def get_scale(obj):
    """the scale of the object itself, including its delta scale but not the scale of its parents"""
    return [scale * delta for scale, delta in zip(obj.scale, obj.delta_scale)]


def is_rotated(obj):
    # matrix_basis supports every rotation mode, and includes the delta rotation
    matrix = obj.matrix_basis.to_3x3()
    for column, scale in enumerate(get_scale(obj)):
        for row in range(3):
            # an unrotated matrix only has the scale on the diagonal
            expected = scale if row == column else 0
            if abs(matrix[row][column] - expected) > TOLERANCE * max(abs(scale), TOLERANCE):
                return True
    return False


class ApplyTransforms(BlenderAction):
    """
    Applies the rotation and scale, same as Object > Apply > Rotation & Scale.
    The object looks the same afterwards, and its location isn't changed. Refuses if it can't guarantee that.
    """

    name = "Apply rotation & scale"
    is_fix = True

    def action(self):
        obj = self.obj
        refuse_linked_library(obj)
        refuse_active_mode(obj)
        if bpy.context.mode != "OBJECT":
            raise RuntimeError(f"Can't fix '{obj.name}' while you are editing. Go to Object Mode first.")
        problem = self.find_problem(obj)
        if problem:
            raise RuntimeError(f"Can't apply the transforms of '{obj.name}', {problem}")

        with bpy.context.temp_override(object=obj, active_object=obj, selected_editable_objects=[obj]):
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    @staticmethod
    def find_problem(obj):
        """why applying the transforms would damage this object or another one, None if it's safe"""
        others = [other.name for other in get_objects_using(obj.data) if other != obj]
        if others:
            return (
                f"its mesh is also used by {', '.join(others[:3])}{' and more' if len(others) > 3 else ''}, "
                "which would change too. If it can have its own copy of the mesh, first use "
                "Object > Relations > Make Single User > Object & Data."
            )
        if obj.children:
            return (
                f"since its child objects would move, e.g. {obj.children[0].name}. First unparent the children with "
                "Object > Parent > Clear and Keep Transformation, and parent them again after the fix."
            )
        modifiers = [modifier.name for modifier in obj.modifiers if modifier.type not in SAFE_MODIFIERS]
        if modifiers:
            return f"since that can change the result of its modifiers: {', '.join(modifiers)}. Apply those first."
        if obj.constraints:
            return "since it has a constraint that can change its transforms. Apply or remove the constraint first."
        animation = obj.animation_data
        if animation and (animation.action or animation.drivers or animation.nla_tracks):
            return "since it's animated, and the animation would set the old values again. Fix this one by hand."

        scale = get_scale(obj)
        if any(abs(value) < 1e-6 for value in scale):
            return "it has a scale of 0, so applying it would flatten the mesh forever. Set another scale first."
        is_uniform = scale[0] > 0 and max(scale) - min(scale) < TOLERANCE * max(scale)
        if obj.data.has_custom_normals and not is_uniform:
            return (
                "since a negative or uneven scale would change its custom normals. Clear the normals first in "
                "Properties > Data > Geometry Data > Clear Custom Split Normals Data, or fix this one by hand."
            )
        return None


class TransformValidator(Validator):
    """
    Checks that the rotation and scale are applied: rotation is 0 and scale is 1.
    Else the asset can show up rotated or with the wrong size in the game engine, and bevels & physics can look wrong.
    Any location is fine. The rotation and scale of parent objects aren't checked.
    """

    required_type = bpy.types.Object
    child_actions = [ApplyTransforms]

    def validate(self, data):
        problems = []
        scale = get_scale(data)
        if any(abs(value - 1) > TOLERANCE for value in scale):
            problems.append("scale ({})".format(", ".join(f"{value:.4g}" for value in scale)))
        if is_rotated(data):
            problems.append("rotation")
        if problems:
            raise ValueError(
                f"'{data.name}' has unapplied {' and '.join(problems)}. "
                "Run the fix 'Apply rotation & scale'. "
                "Or do it by hand in Object Mode: Object > Apply > Rotation & Scale."
            )
