import os

import bpy
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from datafix_blender import ui
from datafix_blender.sample_sessions import meshes


@pytest.fixture
def window():
    meshes.create_test_scene()
    meshes.setup_datafix_session()
    window = ui.show()  # freezes the test if it starts the Qt event loop
    yield window
    window.close()


def test_updates_until_closed(window):
    """Blender calls _update_qt with a timer, that stops when it returns None"""
    assert window.isVisible()
    assert bpy.app.timers.is_registered(ui._update_qt)
    assert ui._update_qt() == ui.UPDATE_INTERVAL
    window.close()
    assert ui._update_qt() is None


def test_undo_only_reverts_the_fix(window):
    """Blender doesn't save an undo step for a fix, then undo also reverts what the artist did before the fix"""
    bpy.ops.ed.undo_push(message="start")
    bpy.data.objects["scaled"].location.x = 100
    bpy.ops.ed.undo_push(message="artist moves the object")
    window.button_check.click()
    window.button_fix.click()
    assert bpy.data.objects["scaled"].scale.z == 1

    bpy.ops.ed.undo()
    assert bpy.data.objects["scaled"].scale.z == 2
    assert bpy.data.objects["scaled"].location.x == 100
