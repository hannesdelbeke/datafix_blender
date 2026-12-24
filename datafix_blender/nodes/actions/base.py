from datafix.core import Action


class BlenderAction(Action):
    """base class for actions that run on a Blender object"""

    def __init__(self, parent=None, name=None):
        # datafix ignores a name set on the class, and would show the class name in the UI
        super().__init__(parent=parent, name=name or type(self).name)

    @property
    def obj(self):
        """the object this action runs on, raises a readable error if it was deleted after the check"""
        obj = self.parent.data
        try:
            obj.name
        except ReferenceError:
            raise RuntimeError(f"'{self.parent.name}' doesn't exist anymore. Run the check again.") from None
        return obj
