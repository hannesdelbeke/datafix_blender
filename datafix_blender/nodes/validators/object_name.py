import re

import bpy
from datafix.core import Validator


class ObjectNameValidator(Validator):
    """
    Checks that the object name follows the naming rules of your project.
    By default a name can only use letters, digits and underscores, and starts with a letter.
    So 'Crate_01' is fine, but 'my crate' and 'Crate.001' are not.
    """

    # To use your own rules, subclass this and change both. The pattern is a regex that has to match the full name.
    pattern = r"[A-Za-z][A-Za-z0-9_]*"
    pattern_help = "Only use letters, digits and underscores, and start with a letter. For example 'Crate_01'."

    required_type = bpy.types.Object

    def validate(self, data):
        if not re.fullmatch(self.pattern, data.name):
            raise ValueError(
                f"'{data.name}' doesn't follow the naming rules. {self.pattern_help} "
                "Rename it with F2. There is no automatic fix, since only you know the right name. "
                f"(pattern: {self.pattern})"
            )
