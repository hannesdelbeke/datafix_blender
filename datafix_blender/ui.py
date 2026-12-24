"""
Opens the datafix window in Blender. Blender has no Qt, so first install PySide6 in Blender's Python, see the README.

    from datafix_blender import ui
    ui.show()
"""

import bpy

UPDATE_INTERVAL = 0.02  # seconds

_window = None


def _update_qt():
    """Blender doesn't run a Qt event loop, so without this the window freezes. Stops when the window is closed"""
    from PySide6 import QtWidgets

    QtWidgets.QApplication.processEvents()
    return UPDATE_INTERVAL if _window and _window.isVisible() else None


def _save_undo_steps(window):
    """save an undo step after each action or fix, else undo also reverts what you did before the fix"""
    run_and_refresh = window.run_and_refresh

    def run_and_save_undo(method):
        result = run_and_refresh(method)
        if method != window.session.run:  # a check doesn't change the scene
            with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
                bpy.ops.ed.undo_push(message="Datafix")
        return result

    window.run_and_refresh = run_and_save_undo


def show(session=None):
    """show the session in the datafix window, defaults to the active session (the last one created)"""
    global _window
    from PySide6 import QtWidgets

    # create the app before datafix does, since datafix then also starts it, which freezes Blender until you close the UI
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    app.setQuitOnLastWindowClosed(False)

    from datafix.ui import validator

    if _window:
        _window.close()
    _window = validator.show(session=session)
    _save_undo_steps(_window)
    if not bpy.app.timers.is_registered(_update_qt):
        # persistent, so the window keeps working after opening another blend file
        bpy.app.timers.register(_update_qt, persistent=True)
    return _window
