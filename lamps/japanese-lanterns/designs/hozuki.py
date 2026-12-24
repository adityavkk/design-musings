"""Ground cherry: a paper husk worn down to its veins, with the berry shining inside.

The husk prints standing up without supports, because every vein climbs. It is drawn the way a leaf divides:
the largest opening is split again and again by one more vein, each thinner than the last.
"""
from functools import cache

import numpy as np
from manifold3d import CrossSection, Manifold
from scipy.interpolate import CubicHermiteSpline

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, around, below, box, cylinder, filled, flat, prism, ring, union

# Outline of the husk: height, radius, slope. Full almost to the end, then a short drawn-out point.
OUTLINE = ((0, 23, 1.15), (6.4, 30.2, 1.0), (27, 39.3, 0), (51, 35.4, -0.33), (71, 25, -0.7),
           (85, 13.4, -0.92), (93, 5.8, -0.86), (98.5, 1.9, -0.5), (106, 0.2, -0.08))
SEAT, TIP = 6.4, 106.0  # where the husk stands on the foot, and where its ribs end
FRONT = np.radians(-108)  # one main rib; seen from the front, two ribs frame the berry
HALF = np.pi / 5  # from a main rib to the lesser rib beside it
LOBE = 0.06  # the husk has five soft corners, and the main ribs run along them
BEND, TWIST = -7.0, 0.7  # the tip leans to the left (mm) and turns a little (radians)

LEAN = 1.17  # steepest slope of a vein, sideways over up: 49.5 degrees
BOW = 0.5  # how much a vein turns upwards: it leaves one side wide and slides into the other
OPENING = 150.0  # mm2 of a fair opening where the husk is widest; towards the tip they get smaller
LONG = 4.0  # an opening bigger than this many fair ones is split by a long vein from the main rib
FINE, BOLD, DEEP = 0.6, 1.0, 0.85  # half the width of the last and of the first veins; half the depth of all
SEEDS = 59, 57, 1, 51, 39, 7, 45, 0, 28, 43  # one for each field between two ribs, chosen by eye

BERRY = 26.5  # its outer radius
WALL, CROWN = 0.84, 0.8  # it is two printed lines wide in every layer, and four layers thick on top
FINS, STAR = 1.42, 5.4  # under its crown: the fins lean 55 degrees at most, and meet in a flat star as wide as a printer can bridge
MIDDLE = 21.2  # height of the berry's centre; leaves room for the plastic flame
BERRY_FOOT = 8.0  # height of its lower edge
FLOOR = 1.6  # below the light
STEM = (17, 5.5, -0.5), (30, 2.2, -0.06), (54, 1.75, 0), (60, 2.15, 0.12)  # how far to the right, half its thickness, slope
PLAY = 0.35  # gap per side between parts that lift off

radius = CubicHermiteSpline(*zip(*OUTLINE))
ROUND = np.linspace(0, 2 * np.pi, 180, endpoint=False)
STEP = 0.5
Z = np.arange(SEAT - 1, 95, STEP)  # the net is worked out at these heights
R, K = radius(Z), np.hypot(1, radius(Z, 1))  # radius of the husk there, and its length per mm of height


def skin(a, z, out=0.0):
    """Points on the husk at angle a and height z, moved outwards by `out`."""
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
    r = radius(z) * (1 + LOBE * np.cos(5 * (a - FRONT))) + out
    t = np.clip((z - 45) / (TIP - 45), 0, 1)
    b = a + TWIST * t**2
    return np.stack([r * np.cos(b) + BEND * t**2.4, r * np.sin(b), z], -1)


def measure(lo, hi, sides):
    """An opening between two sides: how many fair ones it holds, and how ragged it is (1 for a square)."""
    wide = ((sides[1] - sides[0]) * R)[lo:hi + 1]
    area = np.sum(wide * K[lo:hi + 1]) * STEP
    edge = wide[0] + wide[-1] + np.sum(np.hypot(np.diff(sides[:, lo:hi + 1]) * R[lo:hi], STEP * K[lo:hi]))
    fair = OPENING * (np.average(R[lo:hi + 1], weights=wide) / R.max()) ** 1.3
    return area / fair, edge**2 / (16 * area)


def split(rng, place, knots, size, lo, hi, sides):
    """Try one random vein across an opening: (how badly it divides it, the vein, its ends, the two new openings) or None."""
    long = size > LONG
    side = 0 if long else rng.integers(2)  # the side it leaves; side 0 is the main rib's
    p, q = np.sort(rng.integers(lo, hi - 4, 2))  # where it leaves, and where it arrives
    a = sides[side, p]
    if rng.random() < 0.3 and np.ptp(sides[:, lo]) > 0.1:  # or it starts on the hoop
        p, a = lo, rng.uniform(*sides[:, lo])
    if q - p < 9:
        return None
    t = np.linspace(0, 1, q - p + 1)
    path = a + (sides[1 - side, q] - a) * (t + BOW * (1 if long else 0.5) * t * (1 - t))
    room = np.array([path - sides[0, p:q + 1], sides[1, p:q + 1] - path]) * R[p:q + 1]
    clear = min(room[side, len(t) // 3:].min(), room[1 - side, :len(t) // 2].min())  # no slivers beside it
    ends = [(path[0], p), (path[-1], q)]
    near = min([np.hypot((x - y) * R[i], (i - j) * STEP) for x, i in ends for y, j in knots] + [9])  # every joint a simple fork
    steps = np.diff(place(path, Z[p:q + 1]), axis=0)
    if room.min() < -1e-6 or clear < 2.4 or near < 4 or np.any(np.hypot(*steps.T[:2]) > LEAN * steps[:, 2]):
        return None
    low, up = sides.copy(), sides.copy()
    low[side, p:q + 1] = up[1 - side, p:q + 1] = path
    new = [(lo, q, low), (p, hi, up)]
    (one, rough1), (two, rough2) = measure(*new[0]), measure(*new[1])
    return 2 * abs(one - two) / size + (rough1 + rough2) / 2, (path, Z[p:q + 1], size), ends, new


def grow(rng, place):
    """Veins between a main rib (angle 0) and a lesser one (HALF), boldest first: [(angles, heights, size of the opening it split)]."""
    cells, veins, knots = [(0, len(Z) - 1, np.outer([0, HALF], np.ones(len(Z))))], [], []
    while cells:
        sizes = [measure(*c)[0] for c in cells]
        size, cell = max(sizes), cells.pop(int(np.argmax(sizes)))
        if size <= 1.5:
            break
        tries = [split(rng, place, knots, size, *cell) for _ in range(200)]
        if best := min(filter(None, tries), key=lambda s: s[0], default=None):
            veins.append(best[1])
            knots += best[2]
            cells += best[3]
    return veins


def bar(points, sideways, wide, deep, seg=12):
    """Bar along a line of points, with an oval section of half width `wide` and half depth `deep`."""
    t = np.gradient(points, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    up = np.cross(sideways, t)
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    b = np.linspace(0, 2 * np.pi, seg, endpoint=False)[:, None]  # which way the corners face; in even steps, so that few sides look round
    grid = [p + (w**2 * np.cos(b) * np.cross(k, u) + d**2 * np.sin(b) * u) / np.hypot(w * np.cos(b), d * np.sin(b))
            for p, k, u, w, d in zip(points, t, up, wide, deep)]
    return filled(np.array(grid)[:, ::-1])


def strand(a, z, out, wide, deep):
    """Bar on the husk. All of them get thinner towards the tip."""
    thin = np.interp(z, (SEAT, 60, TIP), (1.1, 1, 0.5))
    return bar(skin(a, z, out), np.stack([-np.sin(a), np.cos(a), 0 * a], -1), wide * thin, deep * thin)


def rib(h, z):
    """Rib h of ten. The even ones are the main ribs, thicker and further out."""
    thick, out = ((1.4, 0.7), (1.05, 0.3))[h % 2]
    return strand(FRONT + HALF * h + 0 * z, z, out * np.clip(radius(z) / 12, 0, 1), thick, thick)


def vein(a, z, size):
    """A vein is widest where it leaves its parent. The finer it is, the deeper it lies, so that the bolder ones run on past it."""
    i = np.unique(np.r_[np.arange(0, len(z), 4), len(z) - 1])
    first = np.clip((size - 1.5) / 8, 0, 1) ** 0.6  # 1 for the first veins, 0 for the last
    wide = (FINE + (BOLD - FINE) * first) * np.linspace(1, 0.8, len(i))
    flare = 1 + 0.2 * np.exp(-STEP * i / 2.2)
    return strand(a[i], z[i], 0.3 * first, wide * flare, np.maximum(wide, DEEP))


def lobed(*levels):
    """The solid inside the husk's outline, given as pairs of height and distance outwards."""
    return filled(np.array([skin(ROUND, z, out) for z, out in levels]))


def keys(play=0.0):
    """Five teeth on the foot, below the main ribs, that keep the husk in line. They slope, so that it slides on."""
    r = radius(SEAT) * (1 + LOBE) + play
    side = flat([(20, SEAT - 1), (r - 0.1, SEAT - 1), (r - 1.2, BERRY_FOOT + play), (20, BERRY_FOOT + play)])
    return around(side.extrude(3 + 2 * play).rotate([90, 0, 0]).translate([0, 1.5 + play, 0]), 5, np.degrees(FRONT))


@cache
def net():
    """All veins between the ribs: [(angles, heights, size of the opening each one split)]."""
    veins = []
    for h, seed in enumerate(SEEDS):
        main, way = FRONT + 2 * HALF * ((h + 1) // 2), 1 - 2 * (h % 2)  # the field's main rib, and the side of it that it lies on
        veins += [(main + way * a, z, size) for a, z, size in grow(np.random.default_rng(seed), lambda a, z: skin(main + way * a, z))]
    return veins


def hoop():
    return lobed((SEAT, 0.9), (SEAT + 2, 0.9)) - lobed((SEAT - 1, -1.2), (SEAT + 3, -1.2))


def husk():
    parts = [hoop(), Manifold.sphere(0.9, 20).translate([BEND, 0, TIP])]
    parts += [rib(h, np.linspace(SEAT - 2, TIP, 64)) for h in range(10)]
    parts += [vein(*v) for v in net()]
    return above((union(parts) - keys(PLAY)).simplify(0.01), SEAT)  # cut last, so that it stands flat


def lines():
    """Ribs and veins for the small line drawing, thinner towards the tip."""
    ribs = [("black", r * (1.3 if h % 2 else 1.6), skin(FRONT + HALF * h, np.linspace(a, b, 30), 0.4))
            for h in range(10) for a, b, r in ((SEAT, 62, 1), (62, 88, 0.75), (88, TIP, 0.55))]
    return ribs + [("black", 0.55 + 0.35 * min(size / 9, 1), skin(a, z)[::4]) for a, z, size in net()]


def berry():
    """A thin ball. Its crown is too flat to print on its own, so ten fins below it carry the layers. They show only when it is lit."""
    ball = CrossSection.circle(BERRY, 96).translate([0, MIDDLE])
    hollow = ball.translate([WALL, 0]) ^ ball.translate([-WALL, 0]) ^ ball.translate([0, -CROWN])
    top = MIDDLE + np.sqrt(BERRY**2 - STAR**2) - CROWN - 0.1
    low = top - (60 - STAR) / FINS
    room = flat([(-60, low), (60, low), (STAR, top), (-STAR, top)])
    fins = (ball.offset(-0.3) - room).revolve(96)  # their outer edge lies inside the wall
    fins ^= around(box(-30, 30, -WALL / 2, WALL / 2, MIDDLE, 60), 5, np.degrees(FRONT))
    return above(((ball - hollow).revolve(96) + fins).simplify(0.01), BERRY_FOOT)


def foot():
    """The stem end of the husk: a dish with the ten ribs running under it, room for the light, and the stem."""
    dish = lobed((0, 0.9), (2, 0.9), (4, 0.9), (SEAT - 0.6, 0.9), (SEAT, 0.3))  # drawn in at the top, for a line of shadow below the husk
    plate = prism(flat(skin(ROUND, SEAT, -1.2 - PLAY)[:, :2]), SEAT - 1, BERRY_FOOT)
    ribs = below(union([rib(h, np.linspace(-1.5, SEAT + 1.5, 9)) for h in range(10)]), SEAT)
    x = np.linspace(STEM[0][0], STEM[-1][0], 30)
    y = CubicHermiteSpline(x[[0, -1]], (-12.4, -25), (-0.73, 0.35))(x)  # it carries on from the rib above, then swings to the right
    thick = CubicHermiteSpline(*zip(*STEM))(x)
    stem = bar(np.stack([x, y, 0 * x + 1.1], -1), np.array([0, 0, 1.0]), thick, thick, 16)
    stem = stem.trim_by_plane([-0.85, 0.53, 0], -63)  # cut at a slant
    inside = np.sqrt(BERRY**2 - (MIDDLE - BERRY_FOOT) ** 2) - WALL  # of the berry, at its lower edge
    rim = ring(light.POCKET, inside - PLAY, SEAT, BERRY_FOOT + 2.2)
    solid = union([dish, plate, ribs, stem, rim, keys()])
    return above(solid - cylinder(light.POCKET, FLOOR, 30) - cylinder(light.SWITCH, -1, 3), 0)


def build():
    parts = [
        Part("husk", "Husk", "black", husk().translate([0, 0, -SEAT]), [move(z=SEAT)], (0, 0, 78),
             "Prints standing on its hoop. Every vein climbs, so it needs no supports."),
        Part("berry", "Berry", "white", berry().translate([0, 0, -BERRY_FOOT]), [move(z=BERRY_FOOT)], (0, 0, 20),
             "Prints as it stands, two lines thick. The ten fins under its crown show only when it is lit.", bridge=2 * STAR),
        Part("foot", "Foot", "black", foot(), note="Prints as it stands, stem and all. The hole is for the switch of the light."),
    ]
    return Lamp("hozuki", "Ground Cherry", "鬼灯", parts, (0, 0, FLOOR + light.FLAME), [Move("Lift the husk", ("husk",), shift=(0, 0, 58))],
                {"solids": [("black", foot()), ("white", berry()), ("black", hoop())], "lines": lines()})
