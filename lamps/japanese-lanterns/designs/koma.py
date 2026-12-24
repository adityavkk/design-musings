"""Spinning Top: a paper lantern in the shape of a top. Its black lid lets the light out through 147 small holes.

At rest the holes sit in spirals, like the seeds of a sunflower. Spinning, each of them draws a ring. Holes at the same
distance from the middle share one ring, so a turn shows as seven rings, wide apart inside and close together outside.
"""
import numpy as np
from manifold3d import Manifold

from lampkit import light
from lampkit.export import DENSITY
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, cylinder, flat, prism, revolve, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
WALL = 3 * LINE  # width of a sloping wall in every layer; on these slopes that makes it as thick as paper
GAP = 0.15  # between the paper and the lid, measured level

# Heights are measured from the lower edge of the paper.
BASE = 24.0  # radius of that edge
SOLE = 2.6  # the light stands here, deep in the body
RIM = 43.2, 18.4  # the widest place: radius and height
HEAVY = 6.5  # the rim is solid this far in, because weight far out keeps a top going
BROW = np.array([36.0, 26.8])  # here the shoulder has leaned over to the slope of the lid
SLOPE = 0.8  # of the lid: 51 degrees from upright, and much flatter would not print without supports
STEM, TOP = 3.25, 70.4  # radius of the stem, and how high it goes
MOUTH = 12.0  # the paper goes on under the lid and is open from here inwards

SEEDS, YEARS = 21, 7  # holes in a ring, rings
FIRST = 14.6  # radius of the innermost ring
HOLE = 1.8, 2.2  # width of their holes; outside they are bigger, where they fly past faster
GOLDEN = (3 - np.sqrt(5)) / 2  # each ring is turned by this part of a step against the one before

BORE, LEAD = 21.6, 20.0  # middle radius of the thread, and how far it climbs in one turn
PLAY = 0.35  # gap per side in the thread
NOSE = 3.2  # radius of the tip the top spins on
CONE = np.radians(29)  # slope of the cone above the tip, steep enough to be seen under the body
FOOT, FLOOR = 17.5, 1.6  # radius of the stand, and its thickness under the tip
CRATER = 7.0  # radius of the hollow in the stand


def curve(*p, n=16):
    """Bezier curve through its first and last point."""
    p, t = np.array(p, float), np.linspace(0, 1, n)[:, None]
    while len(p) > 1:
        p = [a + t * (b - a) for a, b in zip(p, p[1:])]
    return p[0]


# The outline from the lower edge of the paper to the grip, as (radius, height). The paper and the lid share it, so the
# two look turned from one piece: a round rim, a shoulder that leans over more and more, a straight slope, and a neck.
down = lambda r: (r, BROW[1] + (BROW[0] - r) * SLOPE)
SHAPE = np.concatenate([[(BASE, 0)], curve((42.4, 16.7), (43.2, 17.4), RIM, n=5), curve(RIM, (42.9, 21), (40.2, 23.4), BROW)[1:],
                        curve(down(16), down(8.5), (STEM, 50.9), (STEM, 58.4))])
WIDEST = 5  # the place of the rim in this list
wide = lambda z: np.interp(z, SHAPE[:, 1], SHAPE[:, 0])  # radius of the outline at a height
high = lambda r: np.interp(-r, -SHAPE[WIDEST:, 0], SHAPE[WIDEST:, 1])  # its height above the rim at a radius

# Raised lines divide the way from the lower edge to the rim into five, and go on beyond it. The lid begins at the seventh.
way = np.r_[0, np.cumsum(np.hypot(*np.diff(SHAPE, axis=0).T))]
*HOOPS, EDGE = np.interp(way[WIDEST] / 5 * np.arange(1, 8), way, SHAPE[:, 1])

under = lambda r: r * np.tan(CONE) - NOSE * (1 / np.cos(CONE) - 1)  # height of the cone above its tip
RISE = under(BORE - 1) + 0.6  # height of the lower edge of the paper above the tip


def side(*marks):
    """The outline moved inwards by a level distance, which changes from mark to mark: (height, distance)."""
    at, by = np.array(marks, float).T
    z = np.unique(np.r_[at, SHAPE[(SHAPE[:, 1] > at[0]) & (SHAPE[:, 1] < at[-1]), 1]])
    return np.c_[wide(z) - np.interp(z, at, by), z]


def screw(r, z0, z1, deep=0.6):
    """Round bar with three soft corners that turns as it rises: a thread."""
    a, turn = np.radians(np.arange(0, 360, 3)), 360 / LEAD
    q = r + deep * np.cos(3 * a)
    bar = flat(np.c_[q * np.cos(a), q * np.sin(a)]).extrude(z1 - z0, int(np.ceil((z1 - z0) * turn / 5)), (z1 - z0) * turn)
    return bar.rotate([0, 0, z0 * turn]).translate([0, 0, z0])


def paper():
    mouth, inset = high(MOUTH + WALL + GAP), WALL + GAP
    # Each raised line swells out slowly from below, so that it prints. It is one line high, measured square to the wall.
    out = [LINE * np.hypot(1, wide(z + 0.5) - wide(z - 0.5)) for z in HOOPS]
    outer = side((0, 0), *(m for z, d in zip(HOOPS, out) for m in ((z - 2.2, 0), (z, -d), (z + 0.5, 0))),
                 (EDGE - 0.01, 0), (EDGE, inset), (mouth, inset))
    # The rim is heavy only below its widest line, so that the shoulder glows. Further up the wall moves in under the lid.
    inner = side((0, WALL), (RIM[1] - 3.8, WALL), (RIM[1] - 1.4, HEAVY), (RIM[1] + 0.4, 2.4), (RIM[1] + 0.41, WALL),
                 (RIM[1] + 3, WALL), (EDGE, inset + PAPER), (mouth, inset + PAPER))
    # The thread for the point, and above it the ring that keeps the light in the middle.
    hold, thick = light.POCKET, light.POCKET + PAPER
    seat = revolve([(BORE - 1, 0), (BASE, 0), (BASE + 2, 1.8), (thick, SOLE + 3.4), (thick, SOLE + 6),
                    (hold, SOLE + 6), (hold, SOLE + 1.8), (BORE + 0.8, SOLE - 0.6), (BORE - 1, SOLE - 0.6)])
    return revolve([*outer, *inner[::-1]]) + seat - screw(BORE + PLAY, -1, SOLE - 0.6)


def point():
    """The black cone the top spins on. The light stands on its flat side, over a hollow that leaves room for the switch."""
    r = BORE + 0.6
    tip = [(NOSE * np.sin(a), NOSE * (1 - np.cos(a)) - RISE) for a in np.linspace(0, CONE, 5)]
    cone = revolve([*tip, (BORE - 1, -0.6), (BORE - 1, SOLE), (14, SOLE), (0, SOLE - 11)])
    edge = revolve([(BORE - 2, -0.6), (BORE - 1, -0.6), (r, 0), (r, SOLE - 0.5), (r - 0.5, SOLE), (BORE - 2, SOLE)])
    return (cone + (edge ^ screw(BORE, -1, SOLE + 1))).simplify(0.01)


def seeds():
    """(radius, turn in degrees, width) of one hole in every ring. Every ring has the same area to itself, like every
    seed in a sunflower, and like every year in a tree that adds the same amount of wood each summer. The edge of the lid
    is where the next ring would be."""
    k = np.arange(YEARS)
    r = np.sqrt(FIRST**2 + (wide(EDGE)**2 - FIRST**2) * k / YEARS)
    return zip(r, 360 / SEEDS * GOLDEN * k, np.linspace(*HOLE, YEARS))


def hole(r, across):
    """One hole of the lid, cut level. Its height matches the slope, so that its edge is round when seen from above. Its top
    and bottom are flat, one line wide, so that every layer has a clean gap or none. Its sides are chamfered at both faces."""
    a = np.radians(np.arange(11.25, 180, 22.5))
    tall, half = np.cos(a) * SLOPE * across / 2, np.sin(a) * across / 2

    def slab(x, more):
        shape = flat(np.r_[np.c_[tall, half + more], np.c_[tall, -half - more][::-1]])
        return shape.extrude(0.01).rotate([0, 90, 0]).translate([x, 0, 0])
    ends = [(-WALL - 0.75, 1), (-WALL + 0.25, 0), (-0.25, 0), (0.75, 1)]
    cut = union([Manifold.batch_hull([slab(*p), slab(*q)]) for p, q in zip(ends, ends[1:])])
    slope = high(r - 0.5) - high(r + 0.5)
    return cut.transform([[1, 0, -1 / slope, r], [0, 1, 0, 0], [0, 0, 1, high(r)]])


def lid(holes):
    inner = side((EDGE, WALL), (50.4, WALL))
    # The first layer spreads a little, so the lowest edge is drawn in to stay flush with the paper.
    outer = side((EDGE, 0.3), (EDGE + 0.4, 0), (58.4, 0))
    body = revolve([*outer, (STEM - 0.4, 61.4), (0, 61.4), (0, 50.4 + inner[-1, 0]), *inner[::-1]])
    a = np.radians(np.arange(0, 360, 2.5))
    q = STEM - 0.2 + 0.2 * np.cos(16 * a)
    grip = prism(flat(np.c_[q * np.cos(a), q * np.sin(a)]), 57.4, TOP) ^ cylinder(STEM + 14, TOP - 14, TOP, r2=STEM - 0.8)
    return (body + grip - union(holes)).simplify(0.01)


def stand():
    """A small foot with a hollow for the tip. Its rim, close under the cone, keeps the resting top from falling over."""
    top = FLOOR + under(CRATER) - 0.2
    hill = curve((CRATER + 0.9, top), (CRATER + 1.4, 1.9), (13, 1.2), n=12)
    return revolve([(0, 0), (FOOT - 0.4, 0), (FOOT, 0.4), (FOOT, 0.8), (FOOT - 0.4, 1.2), *hill[::-1],
                    (CRATER, top), (3.6, FLOOR + 1.2), (1.4, FLOOR), (0, FLOOR)])


def spin(lamp, load=0.015, push=3.0, stroke=0.025):
    """What the numbers say about spinning: with a light of 15 g, and a thumb and a finger that push 3 N each, in opposite
    directions, while 25 mm of skin rolls past the stem. Lengths in metres, weights in kilograms."""
    mass, height, second = load, 0.0, np.zeros((3, 3))
    for m in (m for p in lamp.parts if p.name in lamp.moves[0].parts for m in p.placed()):
        mesh = m.translate([0, 0, -FLOOR]).to_mesh()
        v = np.asarray(mesh.vert_properties, float)[:, :3][np.asarray(mesh.tri_verts)] / 1000
        kilos = np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6 * DENSITY * 1e6  # of the wedge from the tip to each triangle
        s = v.sum(1)
        mass, height = mass + kilos.sum(), height + (kilos * s[:, 2]).sum() / 4
        second += (np.einsum("i,ij,ik", kilos, s, s) + np.einsum("i,inj,ink", kilos, v, v)) / 20
    r, tall = 0.019, 0.014  # the light as a drum; its flame weighs next to nothing
    middle = (RISE + SOLE) / 1000 + tall / 2
    height = (height + load * middle) / mass
    second += load * np.diag([r**2 / 4, r**2 / 4, tall**2 / 12 + middle**2])
    axis = second[0, 0] + second[1, 1]
    across = axis / 2 + second[2, 2]  # around a level line through the tip
    stands = 2 * np.sqrt(across * mass * 9.81 * height) / axis  # below this a top begins to sway
    fingers = np.sqrt(2 * push * 2 * stroke / axis)
    return dict(grams=mass * 1000, height_mm=height * 1000, axis_kgmm2=axis * 1e6, across_kgmm2=across * 1e6,
                stands_per_s=stands / 2 / np.pi, fingers_per_s=fingers / 2 / np.pi)


def sketch(parts):
    """For the small line drawing: the lid without its holes, which would break its layers, and each hole as a short stroke."""
    a = np.radians(360 / SEEDS * np.arange(SEEDS))
    dots = [("white", across / 2, [(q * np.cos(b), q * np.sin(b), high(q) + RISE + FLOOR) for q in (r - 0.3, r + 0.3)])
            for r, turn, across in seeds() for b in a + np.radians(turn)]
    plain = lid([]).translate([0, 0, RISE + FLOOR])
    return {"lines": dots, "solids": [*((p.colour, *p.placed()) for p in parts[:3]), ("black", plain)]}


def build():
    base = RISE + FLOOR
    holes = [around(hole(r, across), SEEDS, turn) for r, turn, across in seeds()]
    parts = [
        Part("stand", "Stand", "black", stand(), note="Prints as it stands."),
        Part("point", "Point", "black", point().rotate([180, 0, 0]).translate([0, 0, SOLE]), [move(z=SOLE + base, roll=180)], (0, 0, 14),
             "Prints upside down, tip up. A tenth of a turn frees it from the paper, with the light standing on it."),
        Part("paper", "Paper", "white", paper(), [move(z=base)], (0, 0, 40),
             "Prints as it stands, with a brim and full infill: the heavy rim keeps the top going."),
        Part("lid", "Lid", "black", lid(holes).translate([0, 0, -EDGE]), [move(z=EDGE + base)], (0, 0, 76),
             "Prints as it stands. Glue it onto the paper, seam opposite seam, so that the two balance.", bridge=1.0),
    ]
    moves = [Move("Spin it", ("point", "paper", "lid"), turn=-3600),
             Move("Twist it off its light", ("paper", "lid"), turn=1080, shift=(0, 0, 3 * LEAD))]
    return Lamp("koma", "Spinning Top", "独楽", parts, (0, 0, base + SOLE + light.FLAME), moves, sketch(parts))
