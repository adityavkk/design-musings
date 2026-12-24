"""Leaning Pear: a pear that stands a little crooked, as pears do. It sits loose on a round foot, so it can lean any way."""
import numpy as np

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, box, filled, flat, union

LEAN = 13.0  # degrees
# Outline of the pear around its own axis: (radius, way along the axis). The table cuts it near 0.
PEAR = [(15.2, -8.7), (23.6, -2.7), (28.8, 2.8), (32.6, 9.3), (34.4, 17), (33.8, 27), (30.4, 37), (24.8, 46), (19, 54.5), (14.8, 63), (12.3, 70), (10.9, 74.6), (8.7, 78)]
NECK = 1.5  # from there it goes straight on, into the groove of the cap
ASIDE = 5.52  # the axis meets the foot this far left of the light: that makes the lowest edge a circle round the light, to 0.1 mm
FOOT = 3.4  # height of the foot
SOLE = 24.0  # and its radius, 3 mm inside the edge of the pear, so that only a line of shadow shows
CAP = 4.6  # height of the cap in the middle
STALK, TENON = 3.0, 3.0  # the stalk is a square bar where it goes this deep into the cap
LEAF = 1.6  # thickness of the leaf; it lies on the bed with the stalk

# The stalk and the middle line of the leaf, seen from the front. They start from the top of the cap.
STEM = [(0, -4), (0, 0), (0.6, 5), (3, 11), (8.2, 18)]
VEIN = [(1, 7.6), (-7.5, 13.4), (-17.5, 16.8), (-30, 18.2)]


class Pear(paper.Bent):
    def trim(self, m):
        """The mouth is square to the axis, but level across the paper, so that its last layers are whole lines."""
        u, v = np.arange(self.columns) * paper.TAU / self.columns, np.full(self.columns, self.top + NECK)
        edge, out = self.xyz(u, v), paper.level(self, u, v)[0]
        return m - filled(np.stack([edge - 6 * out, edge + 2 * out, edge + 2 * out + [0, 0, 30]]))


SKIN = Pear([(s * np.sin(np.radians(LEAN)) - ASIDE, s * np.cos(np.radians(LEAN)), r, -LEAN) for r, s in PEAR], neck=NECK)


def shade():
    """The seams run from the foot to the mouth along the pear, as strips of paper would."""
    sheets = union([box(0, 60, -paper.SEAM_W / 2, paper.SEAM_W / 2, -20, 99).rotate([0, 0, a]) for a in np.arange(8) * 45 + 22.5])
    room = paper.core(SKIN, paper.WALL - 0.05) - paper.core(SKIN, paper.WALL + paper.SEAM)
    fins = above(room ^ sheets.rotate([0, LEAN, 0]).translate([-ASIDE, 0, 0]), 0.2)
    return paper.shell(SKIN, paper.evenly(SKIN, 3.4, 6, 3), locks=False) + fins


def cap():
    """Closes the mouth and holds the stalk."""
    m, half = foot.turned([(9.9, 0), (10.3, 0.5), (9.5, 2.3), (7.2, 3.7), (4, 4.45), (2.8, CAP)], creases=(1,)), STALK / 2 + foot.GLUE
    return m - foot.groove(SKIN) - box(-half, half, -half, half, CAP - TENON - 0.2, 9)


def line(points, n=60):
    at, long = paper.curve(np.array(points, float))
    return at(np.linspace(0, long, n))


def leaf():
    """The leaf and the cut that is its vein, as flat shapes."""
    mid, t = line(VEIN), np.linspace(-0.18, 1, 60)  # below 0 it is the little stem of the leaf
    half = np.maximum(7.3 * np.sin(np.pi * np.maximum(t, 0) ** 0.75) ** 0.95, np.where(t < 0.1, 1.1, 0))
    way = np.gradient(mid, axis=0)
    side = half[:, None] * np.c_[-way[:, 1], way[:, 0]] / np.linalg.norm(way, axis=1, keepdims=True)
    return flat(np.r_[mid - side, (mid + side)[::-1]]), foot.wire(mid[14:46], np.linspace(0.9, 0.5, 32))


def stalk():
    """Stalk and leaf in one flat piece. The leaf is thinner."""
    stem = foot.wire(line(STEM), np.interp(np.arange(60), [0, 30, 59], [STALK, STALK, 4.4]))
    stem ^= flat([(-40, -TENON), (30, -TENON), (30, 0), (-40, 56)])  # its upper end is cut square
    blade, vein = leaf()
    return foot.lying(stem, STALK) + foot.lying(blade - vein, LEAF)


def build():
    x, z = SKIN.mouth()[0][[0, 2]]
    cap_at = move(x=x, z=z + FOOT, tip=LEAN) @ move(z=0.1 - 1.4)  # the groove is 1.4 mm deep
    stalk_at = cap_at @ move(z=CAP, y=STALK / 2, roll=90)
    parts = [
        Part("shade", "Pear", "white", shade(), [move(z=FOOT)], (0, 0, 24), "Prints as it stands. The hole in its floor is round, so it turns freely."),
        Part("foot", "Foot", "black", foot.solid_foot([(SOLE - 0.8, 0), (SOLE, 0.8), (SOLE, FOOT)], tabs=False), note="Prints as it stands. The switch of the light goes over the hole."),
        Part("cap", "Cap", "black", cap(), [cap_at], (6, 0, 40), "Prints as it lies on the pear. The groove takes the rim, the square hole the stalk."),
        Part("stalk", "Stalk and leaf", "black", stalk(), [stalk_at], (12, 0, 56), "One flat piece, printed lying on its back. The leaf is half as thick as the stalk."),
    ]
    on_lamp = lambda p: np.c_[p, np.full(len(p), STALK / 2)] @ stalk_at[:3, :3].T + stalk_at[:3, 3]
    sketch = {"solids": [(p.colour, *p.placed()) for p in parts[:3]],
              "lines": [("black", 0, on_lamp(leaf()[0].to_polygons()[0])), ("black", 1.7, on_lamp(line(STEM)[10:]))]}
    whole = ("shade", "cap", "stalk")
    moves = [Move("Turn it round", whole, turn=180), Move("Lift it off its light", whole, shift=(0, 0, 60))]
    return Lamp("pear", "Leaning Pear", "洋梨", parts, (0, 0, foot.FLOOR + light.FLAME), moves, sketch)
