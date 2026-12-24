"""test every check with a good and a bad asset"""

import bpy
import pytest
from datafix.core import NodeState

from datafix_blender.nodes.validators.material_slots import MaterialSlotValidator
from datafix_blender.nodes.validators.object_name import ObjectNameValidator
from datafix_blender.nodes.validators.transforms import TransformValidator
from datafix_blender.nodes.validators.uv_map import UVMapValidator


def test_uv_map(make_cube, check):
    make_cube("good")
    bad = make_cube("bad")
    bad.data.uv_layers.remove(bad.data.uv_layers[0])
    _, results = check(UVMapValidator)
    assert results["good"].state == NodeState.SUCCEED
    assert results["bad"].state == NodeState.FAIL
    assert "no UV map" in results["bad"].message
    assert not results["bad"].fixes


def test_material_slots(make_cube, check):
    make_cube("good")
    make_cube("no_slots").data.materials.clear()
    make_cube("empty_slot").data.materials.append(None)
    make_cube("missing_slot").data.polygons[0].material_index = 3
    _, results = check(MaterialSlotValidator)
    assert results["good"].state == NodeState.SUCCEED
    assert "no material slots" in results["no_slots"].message
    assert "number 2 of 2" in results["empty_slot"].message
    assert "1 face(s) that use a material slot that doesn't exist" in results["missing_slot"].message


def test_material_linked_to_object(make_cube, check):
    """a material can be stored on the object instead of the mesh, then the slot of the mesh is empty"""
    obj = make_cube("good")
    obj.data.materials[0] = None
    obj.material_slots[0].link = "OBJECT"
    obj.material_slots[0].material = bpy.data.materials.new("M_Object")
    _, results = check(MaterialSlotValidator)
    assert results["good"].state == NodeState.SUCCEED


def test_mesh_without_faces_needs_no_uvs_or_material(check):
    obj = bpy.data.objects.new("empty", bpy.data.meshes.new("empty"))
    bpy.context.scene.collection.objects.link(obj)
    for validator in (UVMapValidator, MaterialSlotValidator):
        _, results = check(validator)
        assert results["empty"].state == NodeState.SUCCEED


def test_object_name(make_cube, check):
    for name in ("Crate_01", "my crate", "Crate.001"):
        make_cube(name)
    _, results = check(ObjectNameValidator)
    assert results["Crate_01"].state == NodeState.SUCCEED
    assert results["my crate"].state == NodeState.FAIL
    assert results["Crate.001"].state == NodeState.FAIL


def test_object_name_custom_pattern(make_cube, check):
    class PrefixValidator(ObjectNameValidator):
        pattern = r"SM_\w+"
        pattern_help = "Start with SM_."

    make_cube("SM_Crate")
    make_cube("Crate_SM_01")
    _, results = check(PrefixValidator)
    assert results["SM_Crate"].state == NodeState.SUCCEED
    assert "Start with SM_." in results["Crate_SM_01"].message


@pytest.mark.parametrize(
    "attribute, value",
    [
        ("scale", (1, 1, 2)),
        ("scale", (-1, 1, 1)),
        ("rotation_euler", (0, 0, 0.5)),
        ("delta_scale", (2, 2, 2)),
        ("delta_rotation_euler", (0, 0, 0.5)),
    ],
)
def test_transforms(make_cube, check, attribute, value):
    make_cube("good").location = (1, 2, 3)
    setattr(make_cube("bad"), attribute, value)
    _, results = check(TransformValidator)
    assert results["good"].state == NodeState.SUCCEED
    assert results["bad"].state == NodeState.FAIL


def test_transforms_quaternion(make_cube, check):
    """the euler rotation stays 0 when an object uses quaternions"""
    obj = make_cube("bad")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (0.707, 0.707, 0, 0)
    _, results = check(TransformValidator)
    assert "unapplied rotation" in results["bad"].message
