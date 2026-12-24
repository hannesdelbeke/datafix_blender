import bpy
import pytest
from datafix.core import NodeState

from datafix_blender.nodes.validators.object_name import ObjectNameValidator


def run_select(results, name):
    action = next(action for action in results[name].actions if action.name == "Select")
    action.run()
    return action


def test_select(make_cube, check):
    make_cube("a").select_set(True)
    obj = make_cube("bad name")
    _, results = check(ObjectNameValidator)
    action = run_select(results, "bad name")
    assert action.state == NodeState.SUCCEED
    assert bpy.context.selected_objects == [obj]
    assert bpy.context.view_layer.objects.active == obj


def _hide(obj):
    obj.hide_set(True)


def _exclude_collection(obj):
    collection = bpy.data.collections.new("excluded")
    bpy.context.scene.collection.children.link(collection)
    collection.objects.link(obj)
    bpy.context.scene.collection.objects.unlink(obj)
    bpy.context.view_layer.layer_collection.children["excluded"].exclude = True


def _delete(obj):
    bpy.data.objects.remove(obj)


@pytest.mark.parametrize(
    "setup, message", [(_hide, "hidden"), (_exclude_collection, "excluded"), (_delete, "doesn't exist anymore")]
)
def test_select_refuses(make_cube, check, setup, message):
    """Blender ignores selecting a hidden object, so without a message it looks like the button is broken"""
    other = make_cube("other")
    other.select_set(True)
    obj = make_cube("bad name")
    _, results = check(ObjectNameValidator)
    setup(obj)
    action = run_select(results, "bad name")
    assert action.state == NodeState.FAIL
    assert message in action.message
    assert bpy.context.selected_objects == [other]  # the selection isn't lost
