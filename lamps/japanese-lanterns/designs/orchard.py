"""Orchard: a persimmon. Its four stiff leaves are a lid: lift them by the stalk, and the lamp lights the ceiling."""
import numpy as np
from manifold3d import JoinType

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, below, cylinder, flat, prism, revolve, union

FOOT = 3.8  # height of the foot
SOLE = 29.0  # and its radius, 3 mm inside the edge of the fruit, so that only a line of shadow shows
# Outline of the fruit: (radius, height above the foot). Its shoulder leans in by 50 degrees, which prints without supports.
FRUIT = [(32, 0), (38, 6), (42, 12.4), (44, 19.6), (44.2, 26.4), (42.4, 33.4), (38, 40), (31.6, 46.2), (25, 52), (17, 59)]
SQUARE = 0.05  # a persimmon is a little square from above; the lowest edge stays round, like the foot

FOLD = 17.6  # the lid is a flat square, and the leaves are folded down along its sides, this far from the middle
# Half of a leaf seen from the front, broad and with a blunt point: (half its width, way down from the lid).
LEAF = [(15.2, 0), (16.2, 1.8), (16.8, 4.1), (15.7, 6.7), (12.8, 9.2), (8.5, 11.4), (4, 13.1), (0, 14.4)]
THICK = 1.7  # of the leaves, measured upwards
NOTCH = 18.6  # the corners of the square are slit this far in; the edge of the mouth lies just inside
PLUG, PLAY = 3.0, 0.4  # depth of the ring that keeps the lid in the mouth, and its gap to the paper

DEEP = 3.6  # the stalk goes this far into the lid; its collar leans out by 45 degrees, because it prints as it stands
STALK = [(4, 0), (4, DEEP - 1.6), (5.6, DEEP), (5.2, DEEP + 0.9), (4, DEEP + 2.9), (3.6, DEEP + 5.4), (3.9, DEEP + 8.4), (4.8, DEEP + 13)]
CUT = 9.6  # height of its slanting end above the lid


def section(u, r, z):
    r = r * (1 - SQUARE * np.clip(z / 20, 0, 1) * np.cos(4 * u))
    return r * np.cos(u), r * np.sin(u)


SKIN = paper.Skin(FRUIT, section)


def leaf(thick):
    """One leaf with its quarter of the middle, upside down. It is steepest at the fold, and so stands off the fruit at
    its tip. Its outline is cut level, from the front, which gives every layer the shape of a plain strip."""
    x = np.linspace(0, 24, 25)
    under = np.c_[FOLD + x, x - 0.0055 * x**2]
    sheet = flat(np.r_[[(0, 0)], under, under[::-1] + [0, thick], [(0, thick)]])
    at, long = paper.curve(np.array(LEAF, float))
    side = at(np.linspace(0, long, 40))
    front = flat(np.r_[[(-side[0, 0], -1), (side[0, 0], -1)], side, side[-2::-1] * [-1, 1]])
    return prism(sheet, -40, 40).rotate([90, 0, 0]) ^ prism(front, 0, 60).rotate([90, 0, 90])


def lid(thick=THICK):
    """As it prints, upside down: the flat middle on the bed, the leaves rising from it."""
    grown = lambda cs, d: cs.offset(d, JoinType.Round, 2, 64)
    ring = grown(flat(SKIN.rim()), -paper.WALL - paper.SEAM - PLAY)
    plug = prism(ring - grown(ring, -1.7), THICK - 0.2, THICK + PLUG)
    corner = np.array([FOLD + LEAF[0][0], FOLD - LEAF[0][0]]) / 2**0.5  # where a leaf begins: along the diagonal, and beside it
    end = corner + 1.4 * (corner - [NOTCH, 0.4])
    slit = prism(flat([(NOTCH, -0.4), end * [1, -1], end, (NOTCH, 0.4)]), -1, 30).rotate([0, 0, 45])
    r, collar = STALK[0][0] + foot.GLUE, STALK[2][0] + foot.GLUE
    hole = revolve([(0, -1), (collar + 1, -1), (r, DEEP - STALK[1][1]), (r, 20), (0, 20)])
    return union([around(leaf(thick), 4), plug, cylinder(r + 1.8, 0, DEEP)]) - around(slit, 4) - hole


def stalk():
    """Round, short and thick, and cut off at a slant. The highest point is blunt, or it would end in a splinter."""
    return below(foot.turned(STALK, creases=(1, 2)).trim_by_plane([0.35, 0, -0.94], -0.94 * (DEEP + CUT)), DEEP + CUT + 1.2)


def build():
    top = FOOT + SKIN.height + THICK
    over = move(z=top, roll=180)
    parts = [
        Part("shade", "Persimmon", "white", paper.shell(SKIN, paper.evenly(SKIN, 3.2, 3, 3), np.arange(8) * 45.0), [move(z=FOOT)], (0, 0, 24),
             "Prints as it stands. The three notches in its floor lock it onto the foot."),
        Part("foot", "Foot", "black", foot.solid_foot([(SOLE - 0.8, 0), (SOLE, 0.8), (SOLE, FOOT)]), note="Prints as it stands. The switch of the light goes over the hole."),
        Part("leaves", "Leaves", "black", lid(), [over], (0, 0, 44), "Prints upside down on its flat middle. The ring below keeps it in the mouth of the fruit."),
        Part("stalk", "Stalk", "black", stalk(), [move(z=top - DEEP)], (0, 0, 62), "Prints as it stands, with a brim. Glue it into the leaves."),
    ]
    sketch = {"solids": [("black", lid(40).transform(over[:3])), *((p.colour, *p.placed()) for p in parts if p.name != "leaves")]}
    moves = [Move("Lift the leaves off", ("leaves", "stalk"), shift=(0, 0, 40)), Move("Twist it loose", ("shade", "leaves", "stalk"), turn=60)]
    return Lamp("orchard", "Orchard", "柿", parts, (0, 0, foot.FLOOR + light.FLAME), moves, sketch)
