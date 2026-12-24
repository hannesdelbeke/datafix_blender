import bpy
import numpy as np
from datafix.core import Validator

from datafix_blender.nodes.mesh_utils import get_current_mesh


class MaterialSlotValidator(Validator):
    """
    Checks that the object has a material, and that every material slot is filled.
    A game engine shows empty or missing slots with a default material, or changes the order of the slots.
    """

    required_type = bpy.types.Object

    def validate(self, data):
        mesh = get_current_mesh(data)
        if not len(mesh.polygons):
            return  # nothing to put a material on

        no_fix = "There is no automatic fix, since only you know which material belongs there."
        slots = data.material_slots
        if not slots:
            raise ValueError(f"'{data.name}' has no material slots. Add a material in Properties > Material. {no_fix}")

        empty = [str(index + 1) for index, slot in enumerate(slots) if not slot.material]
        if empty:
            raise ValueError(
                f"'{data.name}' has empty material slot(s): number {', '.join(empty)} of {len(slots)}. "
                f"Pick a material for the slot in Properties > Material, or remove the slot with '-'. {no_fix}"
            )

        slot_indices = np.zeros(len(mesh.polygons), dtype=np.int32)
        mesh.polygons.foreach_get("material_index", slot_indices)
        missing = int(np.count_nonzero(slot_indices >= len(slots)))
        if missing:
            raise ValueError(
                f"'{data.name}' has {missing} face(s) that use a material slot that doesn't exist. "
                f"In Edit Mode select the faces, and click Assign on the right slot in Properties > Material. {no_fix}"
            )
