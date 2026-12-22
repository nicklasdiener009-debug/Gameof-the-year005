"""Puts the nodes of one material together, and stops at the first one that doesn't fit."""
import unreal

import common


class Graph:
    def __init__(self, name, folder):
        self.owner = common.material(name, folder)
        self.row = 0

    def node(self, kind, **values):
        self.row += 1
        return common.node(self.owner, kind, -300 * (self.row % 6 + 1), 120 * self.row, **values)

    def link(self, source, to, pin):
        """`source` is a node or a node and the name of its output; `pin` a name or a number."""
        made, out = source if isinstance(source, tuple) else (source, "")
        if isinstance(pin, int):
            pin = str(common.MATERIALS.get_material_expression_input_names(to)[pin])
        common.link(made, out, to, pin)

    def of(self, kind, *sources, **values):
        """A node with everything that goes into it, in the order of its pins."""
        made = self.node(kind, **values)
        for pin, source in enumerate(sources):
            self.link(source, made, pin)
        return made

    def end(self, source, at):
        made, out = source if isinstance(source, tuple) else (source, "")
        common.ends(made, out, at)

    def code(self, text, sources, outs=(), name=""):
        """Our own shader code, giving a float3. `outs` are further outputs of one number each."""
        types = unreal.CustomMaterialOutputType
        ins, more = [], []
        for pin in sources:
            one = unreal.CustomInput()
            one.set_editor_property("input_name", pin)
            ins.append(one)
        for pin in outs:
            one = unreal.CustomOutput()
            one.set_editor_property("output_name", pin)
            one.set_editor_property("output_type", types.CMOT_FLOAT1)
            more.append(one)
        made = self.node("Custom", description=name, code=text, output_type=types.CMOT_FLOAT3, inputs=ins,
                         additional_outputs=more)
        for pin, source in sources.items():
            self.link(source, made, pin)
        return made

    def scalar(self, name, value, **values):
        return self.node("ScalarParameter", parameter_name=name, default_value=value, **values)

    def vector(self, name, value):
        return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*value, 0.0))

    def coordinate(self, number):
        return self.node("TextureCoordinate", coordinate_index=number)

    def mask(self, source, parts):
        return self.of("ComponentMask", source, **{c: c in parts for c in "rgba"})

    def done(self):
        common.MATERIALS.recompile_material(self.owner)
        return self.owner
