"""Plum Year: a bonbori, the six-sided paper lamp on a stand, with one plum branch hidden in its paper.

By day the sides are plain. When the light is on, the branch shows on all six of them, each time at another moment of
the year. It is drawn on the inside, one or two printed lines thicker than the paper, like a watermark. The branch is
the same on every side, so it seems to stand still while you turn the shade, and only the year moves on.
"""
from functools import partial, reduce

import numpy as np
from manifold3d import CrossSection, JoinType, OpType

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, cylinder, filled, flat, polygon, prism, revolve, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
# Every width is measured from the middle to a flat side.
COLLAR = light.POCKET + 3 * LINE  # round wall around the light; the shade turns on it
NECK = COLLAR + 0.4  # inside of the paper at its lower edge
HEAD = 34.4  # the same at its upper edge
PROUD = 1.8  # rim and tray stand out from the paper by the same width
WIDE = NECK + PAPER + PROUD  # tray and foot are the same hexagon

TALL = 57.0  # height of the paper
HEM = 1.8  # its last bit stands upright, so the rim slides straight on
FLOOR = 58.0  # height of the tray's underside
TRAY = 8.0  # deep enough to hide a third of the light's body, so the paper glows almost to its lower edge
BASE = 1.6  # the light rests this much above the tray's underside
SEAT = FLOOR + TRAY  # the paper stands here

SLOPE = (HEAD - NECK) / (TALL - HEM)
SIN, COS = SLOPE / np.hypot(SLOPE, 1), 1 / np.hypot(SLOPE, 1)  # the sides lean 13 degrees

# The drawings are made flat, the way the light shows them: x to the right, y up the paper from its lower edge.
LONG = (TALL - HEM) / COS  # from there to the rim
GAP = 0.7  # the pieces lie side by side like cut paper, with a line of light this wide between them
LEAST = 1.0  # nothing is narrower than this; thinner things would drown in the glow
SOFT = 0.15  # the upper edge of a thicker place is cut off this much, because a nozzle cannot make it sharp
LOW, HIGH = (w * np.tan(np.pi / 6) + 0.1 for w in (NECK, HEAD))  # half the width of a side, and a bit around the corner
SIDE = flat([(-LOW, 0), (LOW, 0), (HIGH, LONG), (-HIGH, LONG)])


def hexagon(*profile):
    """Solid with six flat sides. The profile lists (width, height) from the bottom up."""
    a, p = np.radians(60 * np.arange(6)), np.array(profile, float)
    r = p[:, :1] / np.cos(np.pi / 6)
    return filled(np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(p[:, 1:], (len(p), 6))], -1))


def join(shapes):
    return CrossSection.batch_boolean(list(shapes), OpType.Add)


def grow(shape, d):
    return shape.offset(d, JoinType.Round, 2, 20)


def dot(w):
    return CrossSection.circle(w / 2, 24)


def brush(*spots):
    """One stroke of a round brush through (x, y, width) spots. Its bends are a little softened."""
    p = np.array(spots, float)
    for _ in range(2):
        a, b = p[:-1], p[1:]
        p = np.vstack([p[:1], np.stack([a + 0.14 * (b - a), b + 0.14 * (a - b)], 1).reshape(-1, 3)[1:-1], p[-1:]])
    tips = [dot(w).translate((x, y)) for x, y, w in p]
    return join(CrossSection.batch_hull(list(pair)) for pair in zip(tips, tips[1:]))


# What grows on the branch, or falls past it. Each is drawn at (0, 0), pointing to the right.

def bud(w):
    return brush((0, 0, w / 2), (0.7 * w, 0, w))


def petal(r=4.8, wide=1.0):
    """A drop, pointing away from the middle of its flower. Five of them leave even gaps."""
    s = np.sin(np.pi / 5)
    end = (r * s - 0.3) / (1 + s)
    return brush((2.1, 0, 4.2 * s - 0.6), (r - end, 0, 2 * end)).scale((1, wide))


def blossom(r, left=range(5)):
    return join([dot(1.2), *(petal(r).rotate(72 * k) for k in left)])


def leaf(bend=1.0):
    blade = brush((0, 0, 1), (2.4, 0.5 * bend, 3.7), (4.6, 0.9 * bend, 4.5), (7.2, 0.6 * bend, 3.2), (10, 0, 1))
    return blade - brush((2.6, 0.7 * bend, GAP), (4.6, 0.95 * bend, GAP), (6.8, 0.7 * bend, GAP))


def fruit(w):
    return dot(w) - brush(*((0.22 * w * np.cos(a), 0.22 * w * np.sin(a), GAP) for a in np.radians(range(90, 190, 15))))


def put(draw, *places):
    """The same thing in several places: (x, y, turn, and whatever else it needs to know)."""
    return [draw(*more).rotate(turn).translate((x, y)) for x, y, turn, *more in places]


def beside(shape, step):
    """What is drawn on the next side (1 to the right, -1 to the left), with the corner between them folded flat."""
    apex, fold = NECK / SIN, 2 * np.degrees(np.arctan(SIN * np.tan(np.pi / 6)))
    return shape.translate((0, apex)).rotate(-fold * step).translate((0, -apex))


def lay(below, piece):
    return below - grow(piece, GAP) + piece


# The bough comes round the corner from the side before, dips, and rises into one long shoot.
BOUGH = brush((-23, 19.6, 1.2), (-15.5, 15.6, 2.7), (-8.6, 13.8, 4.2), (-3, 15.6, 2.7), (1.8, 20, 3.2),
              (3.6, 26.4, 1.8), (2.8, 32.4, 2.1), (6, 41.6, 1.3), (9.2, 50, 1.05))
SHOOTS = [brush((3.9, 22.2, 1.05), (8.4, 25.6, 1.5), (13.4, 37.4, 1.05)),
          brush((2.4, 32.8, 1.05), (-2, 37.4, 1.4), (-3.4, 46.1, 1.05)),
          brush((-9, 15.4, 1.05), (-11, 20.4, 1.3), (-9.8, 29.8, 1.05))]
WOOD = reduce(lay, [beside(BOUGH, -1), *SHOOTS, BOUGH, beside(BOUGH, 1)])


def season(*pieces):
    """The branch with these pieces on it. Scraps of wood that would be left between them are swept away."""
    wood, rest = WOOD, CrossSection()
    for p in pieces:
        wood, rest = wood - grow(p, GAP), lay(rest, p)
    return join([rest, *(c for c in wood.decompose() if c.area() > 3)])


def year():
    """The six drawings, each as (what is two lines thicker, what is one line thicker)."""
    closed, ready = partial(bud, 1.9), partial(bud, 2.5)
    buds = season(*put(closed, (3.7, 39.6, 128), (9.2, 45.4, 14), (6.9, 48.8, 122), (-4.4, 42, 158), (9.9, 33.4, 130),
                       (13.7, 38.4, 62), (-12.2, 23.4, 165), (-9.7, 30.9, 80), (-1.9, 18.7, 118)))
    first = season(*put(ready, (3.3, 40.2, 128), (9.8, 46, 14), (-4.8, 42, 158), (-9.7, 31.1, 80), (-2.1, 18.9, 118), (12.1, 29.4, 14)),
                   *put(blossom, (3, 32, 100, 5.4), (12, 38.2, 66, 4.6, (0, 1, 4))))
    bloom = season(*put(ready, (9.4, 51, 68)),
                   *put(blossom, (-2.4, 36.4, 124, 4.2), (12.6, 38.8, 72, 4.2, (0, 1, 4)), (11.5, 30.6, 112, 4.7), (6.6, 41.4, 116, 5.2),
                        (-3.6, 46, 80, 4.4), (1.9, 31.2, 94, 6), (-10.2, 27.6, 104, 5.2), (-3.6, 21.8, 82, 4.7)))
    wind = season(*put(petal, (5.5, 47.8, 172, 4.8, 0.85), (-4.6, 49.8, 196, 4.8, 0.65), (-9.8, 46.5, 232), (-5.6, 42.2, 214, 4.8, 0.6),
                       (-12.8, 40.3, 262, 4.8, 0.8), (-6.2, 36.3, 250), (-14.4, 33.4, 285, 4.8, 0.55), (-6.4, 29.1, 300, 4.8, 0.8)),
                  *put(blossom, (3, 32, 98, 5.4, (0, 3, 4)), (12, 37.6, 70, 4.6, (0, 4)), (8, 46.8, 100, 4.6, (3, 4))))
    ripe = season(*put(leaf, (9.4, 50.6, 262, -1), (5, 41.8, 236), (-3.5, 46.6, 236), (13.2, 38.2, 262, -1), (-9.8, 30.6, 240)),
                  *put(fruit, (-5, 31.4, 0, 5.2), (1.6, 30, 0, 5.8), (9.8, 20.4, 0, 5.4)))
    rain = join(brush((x, y, 1.05), (x - 0.3 * fall, y - fall, 1.05)) for x, y, fall in (
        (-10.6, 53, 19), (-3.4, 54, 9), (4.2, 53, 9), (16.2, 53, 12), (15.8, 31, 13), (-3.4, 27, 8), (0.6, 25.4, 5), (-12, 22.6, 9), (5.4, 18.6, 8)))
    moon = CrossSection.circle(11.3, 90).translate((-4.8, 38))
    mist = brush((-30, 23.6, 3.2), (-8, 23.6, 3.2)), brush((6, 23.6, 3.2), (30, 23.6, 3.2))
    night = join([flat([(-30, 25.2), (30, 25.2), (30, LONG - 0.4), (-30, LONG - 0.4)]), *mist]) - moon
    return [(buds, None), (first, None), (bloom, None), (wind, None), (ripe, rain - grow(ripe, GAP)), (WOOD, night)]


def relief(shape, lines):
    """The drawing as thicker paper. Its undersides slope, so no layer hangs in the air. Its upper sides slope too:
    the paper leans, and a square ledge on it would end in a loose sliver."""
    high, low = lines * LINE * COS, lines * LINE * COS - SOFT  # of the drawing's face and of its cut-off edges
    shape = grow(grow(shape, -LEAST / 2), LEAST / 2)
    slab = lambda s, z0, z1: (s ^ SIDE).extrude(z1 - z0).translate([0, 0, z0])
    lean = lambda m, x, y, h: m.transform(np.array([[1, 0, -x, x * h], [0, 1, -y, y * h], [0, 0, 1, 0]], float))
    body, face = slab(shape, -0.2, low), slab(grow(shape, -SOFT), low - 0.004, high)
    return union([lean(body, 0, y, low) for y in (-0.6, 0.5)] + [lean(face, x, y, high) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))])


def inside(m, k):
    """Put a drawing in its place on the inside of side k; side 0 is the front, side 1 is to its right."""
    a = np.radians(60 * k - 90)
    out, up = np.array([np.cos(a), np.sin(a), 0]), np.array([0, 0, 1])
    return m.transform(np.column_stack([(-np.sin(a), np.cos(a), 0), out * SIN + up * COS, up * SIN - out * COS, out * NECK]))


def shade():
    paper = hexagon((NECK + PAPER, 0), (HEAD + PAPER, TALL - HEM), (HEAD + PAPER, TALL))
    room = hexagon((NECK - SLOPE, -1), (HEAD, TALL - HEM), (HEAD, TALL + 1))
    ink = [inside(relief(s, n), k) for k, both in enumerate(year(), -1) for s, n in zip(both, (2, 1)) if s]  # the first flower faces the front
    return union([paper - room, *ink]).simplify(0.02)


def rim():
    """Lies on its upper face; the paper goes into the groove."""
    out, top = HEAD + PAPER + PROUD + 0.6, HEM + 0.8
    body = hexagon((out - 0.4, 0), (out, 0.4), (out - 0.6, top)) - hexagon((HEAD + 0.36, -1), (HEAD - 1.04, 0.4), (HEAD - 1.04, top + 1))
    return body - (hexagon((HEAD + PAPER + 0.2, 0.8), (HEAD + PAPER + 0.2, top + 1)) - hexagon((HEAD - 0.2, 0), (HEAD - 0.2, top + 2)))


def tray():
    low = WIDE - SLOPE * TRAY  # its sides run on in the line of the paper
    body = hexagon((low - 0.5, 0), (low, 0.6), (WIDE, TRAY - 0.4), (WIDE - 0.4, TRAY))
    collar = revolve([(light.POCKET, BASE), (COLLAR, BASE), (COLLAR, TRAY + 2.6), (COLLAR - 0.4, TRAY + 3), (light.POCKET, TRAY + 3)])
    bump = cylinder(0.8, TRAY - 0.1, TRAY + 0.4, 0.45, 20).translate([23.3, 0, 0])  # the shade hops over it and settles in line
    return body - cylinder(light.POCKET, BASE, TRAY + 1) + collar + bump - prism(polygon(6, 6.0), -1, BASE + 1)


def stand():
    """Foot and post in one. A low gap under each side leaves it standing on its six corners."""
    body = hexagon((WIDE - 0.6, 0), (WIDE, 0.6), (WIDE, 1.8), (WIDE - 1.2, 4.6), (4.2, 4.6), (3.2, FLOOR - 4.8), (8, FLOOR))
    gap = prism(flat([(-6.8, 0), (6.8, 0), (5.2, 1.6), (-5.2, 1.6)]), WIDE - 7, WIDE + 1).rotate([90, 0, 0])
    return body - around(gap, 6) + prism(polygon(6, 5.6), FLOOR - 1, FLOOR + BASE - 0.2)


def build():
    parts = [
        Part("stand", "Stand", "black", stand(), note="Prints standing. The pin on top has six sides, so the tray goes on in line with the foot.", bridge=11),
        Part("tray", "Tray", "black", tray(), [move(z=FLOOR)], (0, 0, 18), "Prints as it stands. A drop of glue holds it on the post."),
        Part("shade", "Shade", "white", shade(), [move(z=SEAT)], (0, 0, 44), "Prints narrow end down. The paper is two lines thick, the drawings inside it are three and four."),
        Part("rim", "Rim", "black", rim(), [move(z=SEAT + TALL + 0.8, roll=180)], (0, 0, 68), "Prints upside down. Glue it onto the upper edge of the shade."),
    ]
    moves = [Move("Turn the shade", ("shade", "rim"), turn=-60), Move("Lift the shade", ("shade", "rim"), shift=(0, 0, 60))]
    return Lamp("bonbori", "Plum Year", "雪洞", parts, (0, 0, FLOOR + BASE + light.FLAME), moves)
