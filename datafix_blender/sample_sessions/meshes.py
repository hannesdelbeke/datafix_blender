"""
A test scene with bad assets, and a session that finds them. Run this in Blender's Python console:

    from datafix_blender.sample_sessions import meshes
    meshes.create_test_scene()
    session = meshes.setup_datafix_session()
    session.run()
    print(session.report())
    session.fix()
"""

import bpy  # import bpy first, bmesh only exists after it when using the bpy pip package
import bmesh
from datafix.core import Session

from datafix_blender.nodes.collectors.mesh_objects import MeshObjectCollector
from datafix_blender.nodes.validators.material_slots import MaterialSlotValidator
from datafix_blender.nodes.validators.ngons import NgonValidator
from datafix_blender.nodes.validators.object_name import ObjectNameValidator
from datafix_blender.nodes.validators.transforms import TransformValidator
from datafix_blender.nodes.validators.uv_map import UVMapValidator

SCENE_NAME = "datafix test scene"


def _create_crate(scene, name, material):
    """a cube with UVs and a material, that passes all checks"""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cube(bm, size=2, calc_uvs=True)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def _dissolve_edge(mesh):
    """merge 2 faces of the crate into 1 face with 6 corners"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.edges.ensure_lookup_table()
    bmesh.ops.dissolve_edges(bm, edges=[bm.edges[0]], use_verts=False)
    bm.to_mesh(mesh)
    bm.free()


def _remove_old_test_scene():
    """else the names are taken, and Blender adds .001 to the new objects"""
    scene = bpy.data.scenes.get(SCENE_NAME)
    if not scene or not scene.get("is_datafix_test_scene"):
        return  # never remove a scene we didn't create
    for obj in list(scene.objects):
        mesh = obj.data
        bpy.data.objects.remove(obj)
        if mesh and not mesh.users:
            bpy.data.meshes.remove(mesh)
    bpy.data.scenes.remove(scene)


def create_test_scene():
    """create a new scene with 1 good and several bad assets, your own scenes are not changed"""
    scene = bpy.data.scenes.new(SCENE_NAME)  # create it first, since Blender can't remove the last scene
    _remove_old_test_scene()
    scene.name = SCENE_NAME
    scene["is_datafix_test_scene"] = True
    material = bpy.data.materials.get("M_datafix_test") or bpy.data.materials.new("M_datafix_test")

    objects = {}
    for name in ("good", "ngon", "scaled", "mirrored", "no_uvs", "no_material", "empty_slot", "bad name", "shared_a"):
        objects[name] = _create_crate(scene, name, material)

    _dissolve_edge(objects["ngon"].data)
    objects["scaled"].scale = (1, 1, 2)
    objects["scaled"].rotation_euler = (0, 0, 0.5)
    objects["mirrored"].scale = (-1, 1, 1)
    objects["no_uvs"].data.uv_layers.remove(objects["no_uvs"].data.uv_layers[0])
    objects["no_material"].data.materials.clear()
    objects["empty_slot"].data.materials.append(None)

    # 2 objects that use the same mesh, the fix refuses to apply the scale since that would also change the other object
    objects["shared_a"].scale = (2, 2, 2)
    objects["shared_b"] = bpy.data.objects.new("shared_b", objects["shared_a"].data)
    scene.collection.objects.link(objects["shared_b"])

    for index, obj in enumerate(objects.values()):
        obj.location = (index % 4 * 5, index // 4 * 5, 0)

    bpy.context.window.scene = scene
    return scene


def setup_datafix_session():
    """create a session with all checks, run it with session.run()"""
    session = Session(name="mesh checks")
    session.append(MeshObjectCollector)
    session.append(NgonValidator)
    session.append(TransformValidator)
    session.append(UVMapValidator)
    session.append(MaterialSlotValidator)
    session.append(ObjectNameValidator)
    return session


if __name__ == "__main__":
    create_test_scene()
    sample_session = setup_datafix_session()
    sample_session.run()
    print(sample_session.report())
