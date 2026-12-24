"""Airtight Chest: a plain white box with two drawers, one white and one black, each with a knob in the colour of the other.

Both drawers fit so closely that the air behind them is shut in. Push the black one in, and that air pushes the white one
out, with the light in it. By day the fronts are blank but for their knobs. The grain of the wood is on the inside of the
white drawer, where it shows only when the light is on, and where it leaves the bores smooth: any line in there would let
the air past. The black knob is the knot in this wood.
"""
import numpy as np
from manifold3d import Manifold

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import below, box, cylinder, filled, flat, prism, revolve, rounded, union

LINE, LAYER = 0.42, 0.2  # what the printer lays down: width and height
PAPER = 2 * LINE  # every upright wall: thin enough to glow
FACE = 0.8  # the front of a drawer, which lies flat on the print bed

CUBE = 46.0  # each drawer is a cube, just large enough for a light that lies on its side
GAP = 0.25  # per side, tighter than anything else in the family: with 0.1 more, about half of the push would be lost
LIFT = 0.2  # height of two runners that hold a drawer in the middle of its bore; flat on the floor it would lose about twice the air
BORE = CUBE + 2 * GAP
PUSH = 28.0  # the weight of the white drawer and its light sits 28 mm behind its front: any further out it would droop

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

KNOB, FOOT, OUT = 7.0, 5.0, 4.0  # a round knob in the middle of each front: how wide it is, how wide where it meets the front, how far it stands out
HOLE, PIN = 3.4, 3.0  # it is glued in, all the way round: with both holes open, about half of the push would be lost
CLEAR = 1.6  # the light begins this far behind the front of its drawer: the darkest rings reach up to it, and the pin of the knob ends before it

# The grain is a drawing in thickness. Year rings from the bottom of the front to its top: how high each one is at the sides,
# counted from the middle of the front, and how dark it is, in layers of the print. Any closer, and they would run into each
# other where they crowd above the knob.
YEARS = [(-19.6, 3), (-14.4, 4), (-11.4, 2), (-8.0, 2), (-4.9, 4), (-1.0, 4), (4.0, 2), (9.0, 4), (12.0, 2), (15.0, 2), (19.2, 3)]
RISE = 7.2  # so much does the ring next to the knob rise to get over it. Those below it stay level: bent on both sides, the rings would draw an eye


def shaped(*rows):
    """Convex solid through rows of (width, depth, radius, height)."""
    return Manifold.batch_hull([prism(rounded(w, d, r), z, z + 0.001) for w, d, r, z in rows])


def chest():
    """Lies on its back, both bores open upwards. Its floor is at the back of the bed, like the undersides of the drawers:
    with the seam set to the back, all three have it underneath."""
    out, half, r, side = SOFT + GAP + PAPER, BORE / 2, BORE / 2 - LEDGE, ARCH / 2
    body = shaped((WIDE - 2 * EDGE, HIGH - 2 * EDGE, out - EDGE, 0), (WIDE, HIGH, out, EDGE), (WIDE, HIGH, out, DEEP - 0.001))
    bore = prism(rounded(BORE, BORE, SOFT + GAP), BACK + ROOM, DEEP + 1) + box(-r, r, -r, r, BACK, DEEP)
    # The openings for the air end in a point, so that nothing has to bridge them.
    arch = flat([(-side, BACK), (side, BACK), (side, BACK + 1.5), (0, BACK + 1.5 + side), (-side, BACK + 1.5)])
    air = arch.extrude(6).transform([[0, 0, 1, -3], [1, 0, 0, 0], [0, 1, 0, 0]])
    runner = Manifold.hull_points([(a * w, half - h, z) for a in (-1, 1) for w, h, z in (
        (1.1, -0.1, DEEP - 1), (0.7, LIFT, DEEP - 3), (1.1, -0.1, BACK + ROOM), (0.7, LIFT, BACK + ROOM))])
    cuts = [air.translate([0, BORE / 3 * i, 0]) for i in (-1, 0, 1)] + [bore.translate([s * SIDE, 0, 0]) for s in (-1, 1)]
    return body - union(cuts) + union([runner.translate([s * SIDE + x, 0, 0]) for s in (-1, 1) for x in (-16, 16)])


def ring(along, u, height, deep, fade=0.25):
    """One year ring on the inside of a flat wall, two lines wide, as a solid over (along the wall, up, into the drawer).
    It is sharp above and may fade over some more lines below. `u` says where `along` is on the way round the drawer, so
    that the ring goes on where the walls meet."""
    deep, foot = np.broadcast_to(deep, along.shape), np.full(along.shape, -0.01)
    middle = height + 0.5 * np.sin(u / 13 + height / 20 + 0.3) - 0.015 * u
    if height > -3:  # over the knob, less and less further up, and not the same on both sides, or it would look like a hat
        up = max(height, 0)
        side = u - 0.12 * up
        middle += RISE * np.exp(-(side / np.where(side < 0, 7, 9.5)) ** 2 - up / 10)
    wide = LINE * np.hypot(1, np.gradient(middle, along))  # as wide where it climbs as where it is level
    wide[[0, -1]] /= 2  # blunt at both ends, as the nozzle would make it anyway
    return filled(np.stack([np.c_[along, middle + k * wide, c] for k, c in ((-1 - fade, foot), (1.25, foot), (1, deep), (-1, deep))], 1))


def grain():
    """The rings run across the front and on along both sides, as in a block of wood, and none comes out at the top. In the
    corners nothing touches, or each wall would show the ends of the rings on the next one."""
    inner = CUBE / 2 - PAPER
    # `x` runs across the front, and `d` backwards from it: the ribs begin where their ends do not show at its edges.
    x = np.r_[0.15 - inner, np.linspace(0.35 - inner, inner - 0.35, 44), inner - 0.15]
    d = np.r_[2.6, np.linspace(3.1, RIM - 0.2, 16), RIM]
    out = []
    for height, dark in YEARS:
        out.append(ring(x, x, height, dark * LAYER, fade=dark).transform([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 1, FACE]]))
        # In a wall that stands up in print a rib comes out solid only if it is about square: two lines wide, one deep.
        out += [ring(d, s * (CUBE / 2 + d), height, LINE * (d > 2.6)).transform([[0, 0, -s, s * inner], [0, -1, 0, 0], [1, 0, 0, 0]]) for s in (-1, 1)]
    return union(out) ^ box(-inner - 0.1, inner + 0.1, -inner - 0.1, inner + 0.1, FACE - 0.1, RIM)


def drawer():
    """Lies on its face, open at the back. The hole for the knob is wider at the bed, for the glue."""
    body = shaped((CUBE - 2 * EDGE, CUBE - 2 * EDGE, SOFT - EDGE, 0), (CUBE, CUBE, SOFT, EDGE), (CUBE, CUBE, SOFT, CUBE - 0.001))
    inner, r = CUBE - 2 * PAPER, 0.3
    mouth = inner - 2 * LIP
    room = shaped((inner, inner, r, FACE), (inner, inner, r, RIM), (mouth, mouth, r, CUBE - 1))
    hole = cylinder(HOLE / 2, -1, 3) + cylinder(HOLE / 2 + 2 * EDGE, -EDGE, EDGE, HOLE / 2)
    return body - room - prism(rounded(mouth, mouth, r), CUBE - 1.1, CUBE + 1) - hole


def knob():
    """Lies on its front with the pin up: widest just behind the front, narrower towards the drawer, so that a fingernail gets behind it."""
    z = np.linspace(0, OUT, 13)
    r = (KNOB + FOOT) / 4 + (KNOB - FOOT) / 4 * np.cos(np.pi * (z - 1.3) / (OUT - 1.3))
    end = OUT + CLEAR - 0.2
    return revolve([(0, 0), *zip(r, z), (PIN / 2, OUT), (PIN / 2, end), (0, end)], 64)


def fit_test():
    """A slice of one bore and the front of a drawer, both 8 mm high. The bore gets a broken edge below, because in the chest
    it never touches the bed."""
    bore = (chest() ^ box(-WIDE, PAPER / 2, -HIGH, HIGH, 20, 28)).translate([SIDE, 0, -20])
    edge = shaped((BORE + 2 * EDGE, BORE + 2 * EDGE, SOFT + GAP, 0), (BORE, BORE, SOFT + GAP, EDGE))
    return bore - edge + below(drawer(), 8).translate([BORE + 5, 0, 0])


def build():
    middle = PAPER + LIFT + CUBE / 2  # height of the middle of a drawer
    place = lambda side, out: move(side * SIDE, FRONT - out, middle, roll=-90)
    parts = [
        Part("chest", "Chest", "white", chest(), [move(y=-FRONT, z=HIGH / 2, turn=180, roll=-90)], (0, 50, 0),
             "Prints lying on its back, so that both bores are smooth all the way in."),
        Part("white-drawer", "White drawer", "white", drawer() + grain(), [place(1, 0)], (0, -32, 0),
             "Prints on its face, with the grain on the inside."),
        Part("black-drawer", "Black drawer", "black", drawer(), [place(-1, PUSH)], (0, -34, 0), "Prints on its face, and has room for spare batteries."),
        Part("black-knob", "Black knob", "black", knob(), [place(1, OUT)], (0, -44, 0), "Prints on its front. Glue it into the white drawer."),
        Part("white-knob", "White knob", "white", knob(), [place(-1, PUSH + OUT)], (0, -46, 0), "Prints on its front. Glue it into the black drawer."),
    ]
    # The light stays where it is and the chest goes back, so the white drawer comes out of it.
    moves = [Move("Push the black drawer in", ("chest", "black-drawer", "white-knob"), shift=(0, PUSH, 0), share=(1, 2, 2))]
    # For the small line drawing: a box without its bores, the black drawer only where it stands out, and the knobs as thick dots.
    closed = parts[0].placed()[0].hull()
    dot = lambda side, out: [(side * SIDE, FRONT - out - y, middle) for y in (0.5, OUT - 1.5)]
    sketch = {"solids": [("white", closed), ("black", parts[2].placed()[0] - closed)],
              "lines": [("black", KNOB / 2, dot(1, 0)), ("pale", KNOB / 2, dot(-1, PUSH))]}
    # The light lies on its side, flame to the front: standing, its body would shade the lower part.
    flame = (SIDE, FRONT + CLEAR + light.TALL - light.FLAME, 2 * PAPER + LIFT + light.DIAMETER / 2)
    return Lamp("kiridansu", "Airtight Chest", "桐箪笥", parts, flame, moves, sketch, stem=(0, -1, 0), trial=fit_test())
