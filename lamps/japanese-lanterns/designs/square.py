"""Square Lantern: a paper box on a tray, with a handle that comes up out of the tray on both sides.

The paper is closed all round, so the light comes out below: it stands in the round foot, which screws into the tray.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import box, cylinder, flat, prism, revolve

HALF, CORNER = 28.0, 10.0  # half the width of the paper box, and radius of its upright edges
BOW = np.radians(5)  # the sides are very flat arcs that turn this far from their middle to a corner; flat ones would buckle
SHOWS, SHEETS = 74.0, 8  # height of the paper above the tray, and how many sheets it seems to be pasted from
SINK = 2.2  # how deep it goes into the tray
CEILING = 0.6  # thinner than the walls, because it is further from the light

FOOT, FOOT_R = 5.0, 26.0  # height and radius of the round foot
TRAY, LIP = 4.4, 2.4  # height of the tray, and how far it stands out around the paper
BORE, LEAD, PLAY = 21.9, 30.0, 0.35  # the thread between them: middle radius, climb in one turn, gap per side

WIDE, DEEP = 2.6, 5.0  # the handle, seen from the front and from the side
SUNK = 2.2  # it lies in a fold of the paper, this deep, so that it ends level with the lines
REACH, LOOP = 21.0, 18.0  # room for fingers above the paper, and radius of the handle's corners
GLUE = foot.GLUE


def outline(u, half, corner):
    """A square with round corners and slightly bowed sides: its points at the angles u, and the way it faces there."""
    arc = (half - corner * (np.cos(BOW) - np.sin(BOW))) / (1 + np.sin(BOW) - np.cos(BOW))  # radius of the sides
    q = np.round(u / (np.pi / 2)) * np.pi / 2
    s = 4 / np.pi * np.abs(u - q)  # 0 in the middle of a side, 1 in the corner
    side, k = s < 0.5, half - arc + (arc - corner) * np.cos(BOW)
    a = np.where(side, 2 * s * BOW, BOW + (2 * s - 1) * (np.pi / 4 - BOW))
    x = np.where(side, half - arc + arc * np.cos(a), k + corner * np.cos(a))
    y = np.where(side, arc * np.sin(a), k + corner * np.sin(a)) * np.sign(u - q)
    a = q + a * np.sign(u - q)
    return (x * np.cos(q) - y * np.sin(q), x * np.sin(q) + y * np.cos(q)), (np.cos(a), np.sin(a))


def section(u, r, z):
    """The outline of the box, moved inwards evenly where r is smaller than HALF."""
    return [p + (r - HALF) * n for p, n in zip(*outline(u, HALF, CORNER))]


def grown(cs, d):
    return cs.offset(d, JoinType.Round, 2, 64)


# The box prints upside down, so its outline begins with the ceiling.
SKIN = paper.Skin([(HALF - 5, 0), (HALF - 2.6, 2.3), (HALF - 1, 5), (HALF - 0.2, 8.5), (HALF, 13), (HALF, 30), (HALF, 60), (HALF, SHOWS + SINK)], section)
SKIN.columns = 160
PLAN = flat(SKIN.rim())
FOLDS = [CrossSection.square([SUNK + GLUE + 1, DEEP + 2 * GLUE]).translate([HALF - SUNK - GLUE, -DEEP / 2 - GLUE]).rotate(a) for a in (0, 180)]


def lantern():
    v = np.linspace(0, SKIN.top, 500)
    lines = np.interp(SHOWS / SHEETS * np.arange(1, SHEETS), SKIN.rz(v)[1], v)  # evenly spaced in height
    inside = paper.core(SKIN, 0.3)
    m = paper.shell(SKIN, lines, flange=False) + (inside ^ box(-99, 99, -99, 99, 0, CEILING))
    for f in FOLDS:
        m = m + (prism(grown(f, paper.WALL), 0, 99) ^ inside) - prism(f, -1, 99)
    return m


def screw(r, z0, z1, deep=0.6):
    """A round bar with three soft corners that turns as it rises: a thread."""
    a, turn = np.radians(np.arange(0, 360, 3)), 360 / LEAD
    q = r + deep * np.cos(3 * a)
    bar = flat(np.c_[q * np.cos(a), q * np.sin(a)]).extrude(z1 - z0, int(np.ceil((z1 - z0) * turn / 5)), (z1 - z0) * turn)
    return bar.rotate([0, 0, z0 * turn]).translate([0, 0, z0])


def tray():
    """Drawn at its height in the lamp. The paper goes into a groove, and the ends of the handle into two slots beside it."""
    top, rim, walls = FOOT + TRAY, grown(PLAN, LIP), PLAN - FOLDS[0] - FOLDS[1]
    body = Manifold.batch_hull([prism(grown(rim, -d), z, z + 0.01) for z, d in ((FOOT, 0.6), (FOOT + 0.6, 0), (top - 0.4, 0), (top - 0.01, 0.4))])
    thread = screw(BORE + PLAY, FOOT - 1, top + 1) + cylinder(BORE + PLAY + 0.9, FOOT, FOOT + 1.6, r2=BORE + PLAY - 0.7)  # wide on the bed, where layers spread
    groove = grown(walls, GLUE) - grown(walls, -paper.WALL - GLUE)
    slot = box(HALF - SUNK - GLUE, HALF - SUNK + WIDE + GLUE, -DEEP / 2 - GLUE, DEEP / 2 + GLUE, FOOT + 1, 99)
    return body - thread - prism(groove, top - SINK, 99) - slot - slot.rotate([0, 0, 180])


def base():
    """The light stands in it. Its edge is finely ribbed, so that fingertips can turn it."""
    a, top = np.radians(np.arange(0, 360, 1)), FOOT + TRAY - 0.4
    q = FOOT_R - 0.2 * (1 + np.cos(72 * a))
    disc = revolve([(0, 0), (FOOT_R - 0.6, 0), (FOOT_R, 0.6), (FOOT_R, FOOT - 0.4), (FOOT_R - 0.4, FOOT), (0, FOOT)]) ^ prism(flat(np.c_[q * np.cos(a), q * np.sin(a)]), 0, FOOT)
    thread = revolve([(0, FOOT - 1), (BORE + 1, FOOT - 1), (BORE + 1, top - 0.8), (BORE + 0.2, top), (0, top)]) ^ screw(BORE, FOOT - 1, top)
    return disc + thread - cylinder(light.POCKET, foot.FLOOR, 30) - cylinder(light.SWITCH, -1, 30)


def loop(top, inset=0.0):
    """Outline of the handle from one end to the other. Above, it is the outline of the box once more, with rounder corners."""
    x, low = HALF - SUNK + WIDE, FOOT + 1
    p, n = (np.stack(v, -1) for v in outline(np.linspace(0, np.pi, 121), x, LOOP))
    return np.vstack([[x - inset, low], p - inset * n + [0, top - x], [inset - x, low]])


def build():
    ceiling = FOOT + TRAY + SHOWS
    top = ceiling + REACH + WIDE
    band = foot.lying(flat(np.vstack([loop(top), loop(top, WIDE)[::-1]])), DEEP)
    parts = [
        Part("box", "Paper box", "white", lantern(), [move(z=ceiling, roll=180)], (0, 0, 42), "Prints upside down, on its ceiling. It is closed all round and glued into the tray."),
        Part("tray", "Tray", "black", tray().translate([0, 0, -FOOT]), [move(z=FOOT)], (0, 0, 18), "Prints as it stands."),
        Part("handle", "Handle", "black", band, [move(y=DEEP / 2, roll=90)], (0, 0, 132), "Prints lying down. It slides down the two folds in the paper, into the slots of the tray."),
        Part("foot", "Foot", "black", base(), note="Prints as it stands. The light stands in it, with the switch over the hole."),
    ]
    moves = [Move("Twist it off its foot", ("box", "tray", "handle"), turn=540, shift=(0, 0, 1.5 * LEAD))]
    sketch = {"solids": [(p.colour, *p.placed()) for p in parts if p.name != "handle"], "lines": [("black", WIDE / 2, np.insert(loop(top, WIDE / 2), 1, 0, axis=1))]}
    return Lamp("square", "Square Lantern", "手提げ行灯", parts, (0, 0, foot.FLOOR + light.FLAME), moves, sketch)
