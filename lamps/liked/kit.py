"""Small drawings of lamps that other people made, for the list on the Lamps page. They are pictures, not models to print.

A drawing is made like my own lamps, as solids that are cut into layers, with thin parts as lines. "white" is what glows
when the lamp is on, "black" is what stays dark, and "pale" is light in colour but never lit. A floor lamp is 135 units high.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "japanese-lanterns"))
from lampkit import export  # noqa: E402
from lampkit.solids import *  # noqa: E402, F403


class Sketch:
    """`solids` are (colour, solid). `lines` are (colour, radius, points), for anything thinner than 5, such as poles and
    wires, which would fall through between two layers; radius 0 means the edge of a thin sheet.

    The lamp stands on z = 0, its front towards negative y. `flame` is the middle of its light. `turn` is the angle, in
    degrees, at which it shows itself best. A lamp that hangs keeps to the top of its place on the shelf.
    """

    def __init__(self, key, solids, lines=(), flame=(0, 0, 60), turn=28, hangs=False):
        self.key, self.flame, self.turn, self.hangs = key, flame, turn, hangs
        self.sketch = {"solids": [(c, m) for c, m in solids if not m.is_empty()], "lines": [(c, r, np.asarray(p, float)) for c, r, p in lines]}

    def bounds(self):
        low = [m.bounding_box()[:3] for _, m in self.sketch["solids"]] + [p.min(0) - r for _, r, p in self.sketch["lines"]]
        high = [m.bounding_box()[3:] for _, m in self.sketch["solids"]] + [p.max(0) + r for _, r, p in self.sketch["lines"]]
        return np.r_[np.min(low, 0), np.max(high, 0)]

    def row(self, name, step=2.4, tolerance=0.25):
        b = self.bounds()
        count = max(8, round((b[5] - b[2]) / step))
        return {
            "key": self.key, "name": name, "size": np.round(b[3:] - b[:3], 1).tolist(), "flame": list(self.flame), "turn": self.turn,
            **({"hangs": True} if self.hangs else {}),
            "rings": [[r["z"], export.CODE[r["colour"]], *p] for r in export.rings(self, count, tolerance) for p in r["paths"]],
            "lines": export.lines(self),
        }


def turned(*profile, seg=72):
    """A solid from the lathe: (radius, height) from its foot to its top. The ends close on the axis."""
    return revolve([(0, profile[0][1]), *profile, (0, profile[-1][1])], seg)  # noqa: F405


def ball(r, x=0.0, y=0.0, z=0.0):
    return Manifold.sphere(r, 48).translate([x, y, z])  # noqa: F405


def loop(r, x=0.0, y=0.0, z=0.0, upright=True, start=0, stop=360, steps=30):
    """Points of a circle, or of a part of it: upright it faces the front, otherwise it lies flat. 0 degrees points right."""
    a = np.radians(np.linspace(start, stop, steps + 1))
    c, s, o = r * np.cos(a), r * np.sin(a), 0 * a
    return np.stack([c, o, s] if upright else [c, s, o], -1) + [x, y, z]


def write(sketches, names, out):
    rows = [s.row(names.get(s.key, s.key)) for s in sketches]
    pathlib.Path(out).write_text(json.dumps(rows, separators=(",", ":"), ensure_ascii=False))
    for r in rows:
        kb = len(json.dumps(r, separators=(",", ":"))) / 1000
        print(f"{r['key']}: {r['size'][0]:.0f} x {r['size'][1]:.0f} x {r['size'][2]:.0f}, {kb:.1f} kB{', too heavy, keep it under 7' if kb > 7 else ''}")
