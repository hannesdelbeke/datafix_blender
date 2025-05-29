from datafix.core import Validator, active_session
import bpy


class ExampleMeshNameValidator(Validator):
    """check if a mesh name is valid"""
    required_type = bpy.types.Mesh

    def logic(self, data):
        accepted_names = ['hello', 'hi', 'hey']
        mesh = data
        mesh_name = mesh.name
        if not mesh_name in accepted_names:
            raise Exception(f'{data} is not a valid name, try {accepted_names}')