"""Airtight Chest: a plain white box with two drawers, one white and one black, and no handles.

Both drawers fit so closely that the air behind them is shut in. Push the black one in, and that air pushes the white one
out, with the light in it. By day all of it is blank. The grain of the wood is on the inside of the white drawer, where
it shows only when the light is on, and where it leaves the bores smooth: any line in there would let the air past.
"""
import numpy as np
from manifold3d import Manifold

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import box, filled, flat, prism, rounded, union

LINE, LAYER = 0.42, 0.2  # what the printer lays down: width and height
PAPER = 2 * LINE  # every upright wall: thin enough to glow
FACE = 0.8  # the front of a drawer, which lies flat on the print bed

CUBE = 46.0  # each drawer is a cube, just large enough for a light that lies on its side
GAP = 0.25  # per side, tighter than anything else in the family: with 0.1 more, about half of the push would be lost
LIFT = 0.2  # height of two runners that hold a drawer in the middle of its bore; flat on the floor it would lose about twice the air
BORE = CUBE + 2 * GAP
PUSH = 28.0  # the weight of the white drawer and its light sits 29 mm behind its front: any further out it would droop

BACK, ROOM = 1.0, 3.5  # the back of the chest, and the empty space between it and the drawers, for the air
DEEP = BACK + ROOM + CUBE  # so that the fronts end flush
WIDE = 2 * BORE + 3 * PAPER
HIGH = BORE + 2 * PAPER
SIDE = (BORE + PAPER) / 2  # from the middle of the chest to the middle of a drawer
FRONT = -DEEP / 2
SOFT = 0.6  # radius of the long edges of a drawer; the bore and the chest run round it in even steps
EDGE = 0.4  # broken edges on the print bed, where the first layer spreads

LEDGE = 1.4  # the drawers come to rest on it
LIP = 1.4  # width of a rim inside the open end of a drawer: keeps it square, and keeps the light in
RIM = CUBE - 2.8  # it begins to rise from the walls here, slowly enough to print in the air
ARCH = 11.0  # width of the three openings at the very back, through which the air goes from one bore to the other
FINGER = 13.0  # width of an opening in the floor under each drawer: if both are ever shut, a fingertip slides one out from below

# The grain is a drawing in thickness. Year rings from the bottom of the front to its top: how far it is to the next one, and
# how dark this one is, in layers of the print. The dark ones go on round the corners.
YEARS = [(3.5, 3), (3.9, 1), (3.0, 2), (3.4, 3), (2.7, 2), (2.0, 1), (2.0, 3), (2.2, 1),
         (2.9, 2), (3.2, 1), (2.5, 3), (2.0, 1), (2.3, 2), (2.1, 3), (1.9, 1), (1.9, 2)]
LOW = -19.5  # the lowest one, counted from the middle of the front


def shaped(*rows):
    """Convex solid through rows of (width, depth, radius, height)."""
    return Manifold.batch_hull([prism(rounded(w, d, r), z, z + 0.001) for w, d, r, z in rows])


def arch(wide, low, high):
    """An opening in an upright wall. It ends in a point, so that nothing has to bridge it."""
    return flat([(-wide / 2, low), (wide / 2, low), (wide / 2, high - wide / 2), (0, high), (-wide / 2, high - wide / 2)])


def chest():
    """Lies on its back, both bores open upwards. Its floor is at the back of the bed, like the undersides of the drawers:
    with the seam set to the back, every part has it underneath."""
    out, half, r = SOFT + GAP + PAPER, BORE / 2, BORE / 2 - LEDGE
    body = shaped((WIDE - 2 * EDGE, HIGH - 2 * EDGE, out - EDGE, 0), (WIDE, HIGH, out, EDGE), (WIDE, HIGH, out, DEEP - 0.001))
    bore = prism(rounded(BORE, BORE, SOFT + GAP), BACK + ROOM, DEEP + 1) + box(-r, r, -r, r, BACK, DEEP)
    # Far enough from the front not to glow there, and near enough that the drawer covers it even when it stands out.
    finger = arch(FINGER, DEEP - 13.5, DEEP - 4).extrude(2).transform([[1, 0, 0, 0], [0, 0, 1, half - 0.5], [0, 1, 0, 0]])
    air = arch(ARCH, BACK, BACK + 7).extrude(6).transform([[0, 0, 1, -3], [1, 0, 0, 0], [0, 1, 0, 0]])
    runner = Manifold.hull_points([(a * w, half - h, z) for a in (-1, 1) for w, h, z in (
        (1.1, -0.1, DEEP - 1), (0.7, LIFT, DEEP - 3), (1.1, -0.1, BACK + ROOM), (0.7, LIFT, BACK + ROOM))])
    cuts = [air.translate([0, BORE / 3 * i, 0]) for i in (-1, 0, 1)] + [(bore + finger).translate([s * SIDE, 0, 0]) for s in (-1, 1)]
    return body - union(cuts) + union([runner.translate([s * SIDE + x, 0, 0]) for s in (-1, 1) for x in (-16, 16)])


def ring(along, u, height, deep, fade=0.25):
    """One year ring on the inside of a flat wall, two lines wide, as a solid over (along the wall, up, into the drawer).
    It is sharp above and may fade over some more lines below. `u` says where `along` is on the way round the drawer, so
    that the ring goes on where the walls meet."""
    deep, foot = np.broadcast_to(deep, along.shape), np.full(along.shape, -0.01)
    middle = height + (0.008 + 0.0006 * height) * u + 0.3 * np.sin(u / 21 + height / 12)
    wide = LINE * np.r_[0.5, np.ones(len(along) - 2), 0.5]  # blunt at both ends, as the nozzle would make it anyway
    return filled(np.stack([np.c_[along, middle + k * wide, c] for k, c in ((-1 - fade, foot), (1.25, foot), (1, deep), (-1, deep))], 1))


def grain():
    """The rings lie level, as in a block of wood: they run across the front and on along both sides, and none comes out
    at the top. In the corners nothing touches, or each wall would show the ends of the rings on the next one."""
    inner = CUBE / 2 - PAPER
    # `x` runs across the front, and `d` backwards from it: the ribs begin where their ends do not show at its edges.
    x = np.r_[0.15 - inner, np.linspace(0.35 - inner, inner - 0.35, 16), inner - 0.15]
    d = np.r_[2.6, np.linspace(3.1, RIM - 0.2, 16), RIM]
    out, height = [], LOW
    for year, dark in YEARS:
        deep = dark * LAYER * (1 + 0.22 * np.sin(x / 17 + 1.7 * height))  # so the darkest ones lose or gain a layer on the way
        out.append(ring(x, x, height, deep, fade=2).transform([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 1, FACE]]))
        if dark > 1:  # in a wall that stands up in print a rib comes out solid only if it is about square: two lines wide, one deep
            out += [ring(d, s * (CUBE / 2 + d), height, LINE * (d > 2.6)).transform([[0, 0, -s, s * inner], [0, -1, 0, 0], [1, 0, 0, 0]]) for s in (-1, 1)]
        height += year
    return union(out) ^ box(-inner - 0.1, inner + 0.1, -inner - 0.1, inner + 0.1, FACE - 0.1, RIM)


def drawer():
    """Lies on its face, open at the back."""
    body = shaped((CUBE - 2 * EDGE, CUBE - 2 * EDGE, SOFT - EDGE, 0), (CUBE, CUBE, SOFT, EDGE), (CUBE, CUBE, SOFT, CUBE - 0.001))
    inner, r = CUBE - 2 * PAPER, 0.3
    mouth = inner - 2 * LIP
    room = shaped((inner, inner, r, FACE), (inner, inner, r, RIM), (mouth, mouth, r, CUBE - 1))
    return body - room - prism(rounded(mouth, mouth, r), CUBE - 1.1, CUBE + 1)


def build():
    base = PAPER + LIFT  # a drawer stands this high
    place = lambda side, out: move(side * SIDE, FRONT - out, base + CUBE / 2, roll=-90)
    parts = [
        Part("chest", "Chest", "white", chest(), [move(y=-FRONT, z=HIGH / 2, turn=180, roll=-90)], (0, 50, 0),
             "Prints lying on its back, so that both bores are smooth all the way in."),
        Part("white-drawer", "White drawer", "white", drawer() + grain(), [place(1, 0)], (0, -32, 0),
             "Prints on its face, with the grain on the inside."),
        Part("black-drawer", "Black drawer", "black", drawer(), [place(-1, PUSH)], (0, -34, 0), "Prints on its face, and has room for spare batteries."),
    ]
    # The light stays where it is and the chest goes back, so the white drawer comes out of it.
    moves = [Move("Push the black drawer in", ("chest", "black-drawer"), shift=(0, PUSH, 0), share=(1, 2))]
    # For the small line drawing: a box without its bores, and the black drawer only where it stands out.
    closed = parts[0].placed()[0].hull()
    sketch = {"solids": [("white", closed), ("black", parts[2].placed()[0] - closed)]}
    # The light lies on its side, flame to the front: standing, its body would shade the lower part.
    flame = (SIDE, FRONT + 1.6 + light.TALL - light.FLAME, base + PAPER + light.DIAMETER / 2)  # just behind the grain
    return Lamp("kiridansu", "Airtight Chest", "桐箪笥", parts, flame, moves, sketch, stem=(0, -1, 0))
