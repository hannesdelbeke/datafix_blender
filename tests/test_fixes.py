"""run the fixes in Blender, and check the mesh afterwards"""

import bpy  # import bpy first, bmesh only exists after it when using the bpy pip package
import bmesh
import pytest
from datafix.core import NodeState
from mathutils import Vector

from datafix_blender.nodes.validators.ngons import NgonValidator
from datafix_blender.nodes.validators.transforms import TransformValidator


def make_ngon(obj):
    """merge 2 faces of the cube into 1 face with 6 corners"""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    bmesh.ops.dissolve_edges(bm, edges=[bm.edges[0]], use_verts=False)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def face_sizes(mesh):
    return sorted(len(face.vertices) for face in mesh.polygons)


def world_points(obj):
    bpy.context.view_layer.update()
    return [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]


def is_same(points_a, points_b):
    return all((a - b).length < 1e-4 for a, b in zip(points_a, points_b, strict=True))


def volume(mesh):
    """negative if the faces are inside out"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    result = bm.calc_volume(signed=True)
    bm.free()
    return result


def assert_refused(session, text):
    """the fix ran and failed with a message, and the asset still fails"""
    actions = session.fix()
    assert actions
    messages = [action.message for action in actions if action.state == NodeState.FAIL]
    assert any(text in message for message in messages), messages
    assert session.state == NodeState.FAIL


# ---------------- n-gons ----------------


def test_fix_ngons(make_cube, check):
    make_cube("good")
    obj = make_ngon(make_cube("bad"))
    obj.shape_key_add(name="Basis")
    obj.shape_key_add(name="Open").data[0].co.z += 5
    moved = obj.data.shape_keys.key_blocks["Open"].data[0].co.copy()
    assert face_sizes(obj.data) == [4, 4, 4, 4, 6]

    session, results = check(NgonValidator)
    assert results["good"].state == NodeState.SUCCEED
    assert "1 n-gon" in results["bad"].message

    session.fix()
    assert session.state == NodeState.SUCCEED
    assert face_sizes(obj.data) == [3, 3, 3, 3, 4, 4, 4, 4]  # the quads are not changed
    assert volume(obj.data) == pytest.approx(8)
    assert len(obj.data.uv_layers) == 1
    assert obj.data.shape_keys.key_blocks["Open"].data[0].co == moved


def test_fix_ngons_of_shared_mesh(make_cube, check):
    obj_a = make_ngon(make_cube("a"))
    make_cube("b", mesh=obj_a.data)
    session, _ = check(NgonValidator)
    actions = session.fix()
    assert [action.state for action in actions] == [NodeState.SUCCEED, NodeState.SUCCEED]
    assert session.state == NodeState.SUCCEED


def test_edit_mode_checks_the_current_mesh(make_cube, check):
    """Blender only updates mesh.polygons when you leave edit mode, so the check could miss your latest changes"""
    obj = make_cube("editing")
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    bmesh.ops.dissolve_edges(bm, edges=[bm.edges[0]], use_verts=False)
    bmesh.update_edit_mesh(obj.data)

    session, results = check(NgonValidator)
    assert results["editing"].state == NodeState.FAIL

    # the fix would be lost when leaving edit mode
    assert_refused(session, "Object Mode")
    bpy.ops.object.mode_set(mode="OBJECT")
    session.run()
    session.fix()
    assert session.state == NodeState.SUCCEED


def test_ngons_refuse_custom_normals(make_cube, check):
    obj = make_ngon(make_cube("bad"))
    obj.data.normals_split_custom_set([(0, 0, 1)] * len(obj.data.loops))
    session, _ = check(NgonValidator)
    assert_refused(session, "custom normals")
    assert face_sizes(obj.data) == [4, 4, 4, 4, 6]


@pytest.mark.parametrize("modifier", ["SUBSURF", "MULTIRES"])
def test_ngons_refuse_subdivision(make_cube, check, modifier):
    """subdivision gives another shape for triangles than for an n-gon, also on another object with the same mesh"""
    obj = make_ngon(make_cube("bad"))
    make_cube("other", mesh=obj.data).modifiers.new("Subdivision", modifier)
    session, _ = check(NgonValidator)
    assert_refused(session, "Subdivision")
    assert face_sizes(obj.data) == [4, 4, 4, 4, 6]


# ---------------- transforms ----------------


@pytest.mark.parametrize("scale", [(2, 2, 2), (1, 2, 3), (-1, 1, 1), (-1, -2, -3)])
def test_fix_transforms(make_cube, check, scale):
    obj = make_cube("bad")
    obj.location = (1, 2, 3)
    obj.rotation_euler = (0.1, 0.2, 0.3)
    obj.scale = scale
    obj.delta_scale = (1, 1, 2)
    before = world_points(obj)

    session, _ = check(TransformValidator)
    session.fix()
    assert session.state == NodeState.SUCCEED
    assert obj.scale[:] == (1, 1, 1)
    assert obj.location[:] == (1, 2, 3)
    assert is_same(before, world_points(obj))
    assert volume(obj.data) > 0  # a negative scale didn't turn the faces inside out


def test_fix_transforms_of_hidden_object(make_cube, check):
    obj = make_cube("hidden")
    obj.scale = (2, 2, 2)
    obj.hide_set(True)
    session, _ = check(TransformValidator)
    session.fix()
    assert session.state == NodeState.SUCCEED
    assert obj.hide_get()


def _share_mesh(obj, make_cube):
    make_cube("other", mesh=obj.data)


def _add_child(obj, make_cube):
    make_cube("child").parent = obj


def _add_bevel(obj, make_cube):
    obj.modifiers.new("Bevel", "BEVEL")


def _add_constraint(obj, make_cube):
    obj.constraints.new("COPY_ROTATION")


def _animate(obj, make_cube):
    obj.keyframe_insert("rotation_euler")


def _flatten(obj, make_cube):
    obj.scale.z = 0


def _set_custom_normals(obj, make_cube):
    obj.data.normals_split_custom_set([(0, 0, 1)] * len(obj.data.loops))


def _enter_edit_mode(obj, make_cube):
    bpy.context.view_layer.objects.active = make_cube("editing")
    bpy.ops.object.mode_set(mode="EDIT")


@pytest.mark.parametrize(
    "setup, message",
    [
        (_share_mesh, "also used by"),
        (_add_child, "child"),
        (_add_bevel, "Bevel"),
        (_add_constraint, "constraint"),
        (_animate, "animated"),
        (_flatten, "scale of 0"),
        (_set_custom_normals, "custom normals"),
        (_enter_edit_mode, "Object Mode"),
    ],
)
def test_transforms_refuse(make_cube, check, setup, message):
    """applying the transforms would change how the asset (or another asset) looks"""
    obj = make_cube("bad")
    obj.scale = (1, 1, 2)
    obj.rotation_euler = (0, 0, 0.5)
    setup(obj, make_cube)
    scale = obj.scale[:]
    points = [vertex.co.copy() for vertex in obj.data.vertices]

    session, _ = check(TransformValidator)
    assert_refused(session, message)
    assert obj.scale[:] == scale
    assert is_same(points, [vertex.co for vertex in obj.data.vertices])


# ---------------- linked data ----------------


@pytest.mark.parametrize("validator", [NgonValidator, TransformValidator])
@pytest.mark.parametrize("override", [False, True])
def test_refuse_linked_library(make_cube, check, tmp_path, validator, override):
    obj = make_ngon(make_cube("bad"))
    obj.scale = (2, 2, 2)
    path = str(tmp_path / "library.blend")
    bpy.data.libraries.write(path, {obj})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(path, link=True) as (_, data_to):
        data_to.objects = ["bad"]
    obj = data_to.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    if override:
        obj = obj.override_create(remap_local_usages=True)

    session, _ = check(validator)
    assert_refused(session, "library.blend")
    assert face_sizes(obj.data) == [4, 4, 4, 4, 6]
    assert obj.scale == Vector((2, 2, 2))
