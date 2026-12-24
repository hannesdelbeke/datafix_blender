import bpy  # import bpy first, bmesh only exists after it when using the bpy pip package
import bmesh
import pytest
from datafix.core import Session

from datafix_blender.nodes.collectors.mesh_objects import MeshObjectCollector


@pytest.fixture(autouse=True)
def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


@pytest.fixture
def make_cube():
    def _make_cube(name="Crate", mesh=None):
        """a good asset, passes all checks"""
        if not mesh:
            mesh = bpy.data.meshes.new(name)
            bm = bmesh.new()
            bm.loops.layers.uv.new("UVMap")
            bmesh.ops.create_cube(bm, size=2, calc_uvs=True)
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(bpy.data.materials.new("M_Crate"))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        return obj

    return _make_cube


@pytest.fixture
def check():
    def _check(validator_class):
        """run 1 validator on the scene, returns the session and the result nodes by object name"""
        session = Session()
        session.append(MeshObjectCollector)
        validator = session.append(validator_class)
        session.run()
        return session, {node.name: node for node in validator.children}

    return _check
