"""make.py for the machines of the later stages: the same words, and it also knows glass.

    python late.py build OUT still/glass            as make.py
    python late.py look OUT picture.jpg still/...   as make.py; light goes through panes, and what lies behind them shows

Surfaces `glass_clear` (the only one the game draws see-through, near by, on the still), `glass`, `glass_red`, `glass_blue`, `glass_gold`, `glass_green` are panes. Everything else goes to make.py.
Only one picture is drawn at a time on a computer, so that several people can work on it: the others wait their turn.
"""
import fcntl
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make  # noqa: E402

PANES = {"glass": ((.80, .90, .85), .0), "glass_clear": ((.80, .90, .85), .0), "glass_red": ((.95, .06, .04), .35), "glass_blue": ((.06, .20, .95), .35),
         "glass_gold": ((1.0, .58, .10), .35), "glass_green": ((.10, .70, .20), .35)}
_plain = make.surface


def surface(material, name, metres):
    if name not in PANES:
        return _plain(material, name, metres)
    tint, body = PANES[name]
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()

    def node(kind, **sets):
        new = tree.nodes.new("ShaderNode" + kind)
        for key, value in sets.items():
            setattr(new, key, value)
        return new
    # Seen straight on it is a clear sheet with its tint, seen flat it mirrors; coloured ones also hold some light.
    place = node("Mapping")
    place.inputs["Scale"].default_value = (1 / metres, 1 / metres, 1)
    tree.links.new(node("UVMap", uv_map="UVMap").outputs[0], place.inputs[0])
    bump = node("TexImage", image=make.picture(name, "normal"))
    tree.links.new(place.outputs[0], bump.inputs[0])
    turn = node("NormalMap")
    turn.inputs[0].default_value = .6
    tree.links.new(bump.outputs[0], turn.inputs[1])
    clear, milk, mirror, inner, whole, edge = (node(k) for k in ("BsdfTransparent", "BsdfTranslucent", "BsdfGlossy", "MixShader", "MixShader", "Fresnel"))
    clear.inputs[0].default_value = milk.inputs[0].default_value = (*tint, 1)
    mirror.inputs[0].default_value, mirror.inputs["Roughness"].default_value = (1, 1, 1, 1), .06
    edge.inputs[0].default_value = 1.5
    for thing, slot in ((mirror, "Normal"), (edge, "Normal"), (milk, "Normal")):
        tree.links.new(turn.outputs[0], thing.inputs[slot])
    inner.inputs[0].default_value = body
    for a, b in ((clear.outputs[0], inner.inputs[1]), (milk.outputs[0], inner.inputs[2]), (edge.outputs[0], whole.inputs[0]),
                 (inner.outputs[0], whole.inputs[1]), (mirror.outputs[0], whole.inputs[2]), (whole.outputs[0], node("OutputMaterial").inputs[0])):
        tree.links.new(a, b)


make.surface = surface

if __name__ == "__main__":
    if "look" in sys.argv[1:2]:
        with open(Path(tempfile.gettempdir()) / "one_picture_at_a_time", "w") as turn_:
            fcntl.flock(turn_, fcntl.LOCK_EX)
            make.main()
    else:
        make.main()
