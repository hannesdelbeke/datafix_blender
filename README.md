# datafix_blender

Blender nodes for [datafix](https://github.com/hannesdelbeke/datafix). Checks the meshes in your scene for problems that hurt in a game engine, explains how to solve them, and fixes the ones that are safe to fix.

| check | finds | fix |
|---|---|---|
| `NgonValidator` | faces with more than 4 corners | triangulates only those faces |
| `TransformValidator` | unapplied rotation or scale | applies rotation & scale |
| `UVMapValidator` | no UV map | by hand |
| `MaterialSlotValidator` | no material slots, empty slots, faces that use a slot that doesn't exist | by hand |
| `ObjectNameValidator` | names that don't match a pattern (regex) you can change | by hand |

A fix refuses, and tells you why, when it would damage the asset or another one. For example when applying the scale of a mesh that's shared with other objects, or when the object is linked from another file, animated, or in Edit Mode.

## Install

Install it in the Python that comes with Blender. Run this in a terminal, and replace `<blender>` with your Blender folder:

```
<blender>/5.3/python/bin/python3.13 -m pip install pyside6 "datafix @ https://github.com/hannesdelbeke/datafix/archive/refs/heads/main.zip" "datafix_blender @ https://github.com/hannesdelbeke/datafix_blender/archive/refs/heads/main.zip"
```

On Windows the path is `<blender>\5.3\python\bin\python.exe`. If Blender is in `Program Files`, you need to run the terminal as administrator.

`pyside6` is only needed for the UI. Don't install `datafix` from PyPI, that version is too old.

Until [datafix#1](https://github.com/hannesdelbeke/datafix/pull/1) is merged, use `fix-ui-and-false-results.zip` instead of `main.zip` for datafix.

## Quickstart

Run this in Blender's Python console. It creates a new scene with bad assets, your own scenes don't change.

```python
from datafix_blender.sample_sessions import meshes
from datafix_blender import ui

meshes.create_test_scene()
session = meshes.setup_datafix_session()
ui.show(session)
```

Click `Check All`, and select a red item to read what's wrong. `Fix All` runs all fixes. Right-click an item to select the object in Blender, or to run a single fix.

To check your own scene, skip `create_test_scene()`.

Use `ui.show()` from this package, not from `datafix.ui`. Blender doesn't use Qt, so the datafix one freezes Blender until you close the window.

Without the UI:

```python
session.run()
print(session.report())
session.fix()  # doesn't save an undo step, the UI does
```

## Your own naming rules

```python
from datafix_blender.nodes.validators.object_name import ObjectNameValidator

class StaticMeshName(ObjectNameValidator):
    """Checks that the name starts with SM_"""
    pattern = r"SM_[A-Za-z0-9_]+"
    pattern_help = "Start with SM_, for example 'SM_Crate_01'."

session.append(StaticMeshName)
```

## What is tested

- The checks and fixes run in headless Blender 5.3.1 on every pull request.
- The install, and the UI (check, fix, select, undo, close and reopen), were tested with a script in the Blender 5.3.1 app on Linux (X11), not on every pull request.
- Untested: Windows, macOS, Wayland, and other Blender versions.

Run the tests with Python 3.13, Blender itself isn't needed:

```
pip install -r requirements-test.txt
pip install "datafix @ git+https://github.com/hannesdelbeke/datafix@fix-ui-and-false-results"
pip install -e .
python -m pytest
```
