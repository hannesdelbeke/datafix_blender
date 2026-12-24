import bpy
from datafix.core import NodeState

from datafix_blender.sample_sessions import meshes


def failed(session):
    return {
        (type(validator).__name__, result.name)
        for validator in session.children[1:]
        for result in validator.children
        if result.state == NodeState.FAIL
    }


def test_sample_session():
    meshes.create_test_scene()
    meshes.create_test_scene()  # running it again doesn't add .001 to the names
    session = meshes.setup_datafix_session()
    session.run()
    cannot_fix = {
        ("TransformValidator", "shared_a"),
        ("UVMapValidator", "no_uvs"),
        ("MaterialSlotValidator", "no_material"),
        ("MaterialSlotValidator", "empty_slot"),
        ("ObjectNameValidator", "bad name"),
    }
    can_fix = {
        ("NgonValidator", "ngon"),
        ("TransformValidator", "scaled"),
        ("TransformValidator", "mirrored"),
    }
    assert failed(session) == cannot_fix | can_fix

    session.fix()
    assert failed(session) == cannot_fix


def test_sample_scene_keeps_your_scene(make_cube):
    make_cube("mine")
    meshes.create_test_scene()
    assert "mine" in bpy.data.scenes["Scene"].objects
