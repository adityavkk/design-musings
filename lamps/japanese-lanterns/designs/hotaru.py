"""Firefly Bell: one long white bell on a black stem that leans out of a small dish, with the light under it.

By day the bell is plain. Its freckles sit on the inside, as in the real flower, and show through only when the light
is on. The stem ends in a little ball inside the calyx, and the bell hangs on it by its own weight: touch it, and it bows.
"""
import numpy as np
from manifold3d import Manifold
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import fsolve

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, box, cylinder, filled, flat, polygon, prism, revolve, tube, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow

# Heights in the finished lamp.
FLOOR = 1.4  # the light rests here
DISH, LIP = 17.0, 8.5  # height of the dish, and how much its lip rises above that towards the stem
PIVOT = 110.0  # middle of the ball that the bell hangs on
CROWN = PIVOT - 5.6  # flat top of the white bell
HEAD = PIVOT + 4.2  # top of the calyx
SINUS = 34.5  # the mouth between two lobes
LOBE = 11.0  # from there down to the points

# Outline of the bell: height, radius, slope. It never leans more than 49 degrees from upright, so that its shoulder prints without supports.
OUTLINE = (SINUS - LOBE - 1, 28.2, -1.05), (SINUS, 23.2, -0.21), (46, 22.3, 0), (CROWN - 33, 23.7, 0), (CROWN - 17, 21, -0.38), (CROWN - 8, 16, -0.9), (CROWN, 8, -1.12)
FIRST = 180  # one of the five ribs points to the left, so that the stem passes between two lobes
RIB = 0.05  # how far the ribs stand out, as a share of the radius
SEED = 7  # of the freckles
POINT = 14.0  # length of the five points of the calyx, measured downwards
SKIN = 1.2  # their thickness

BALL = 3.0  # radius
PRESS = 0.12  # gap per side between the stem and its socket: it holds by itself and can be pulled out
GLUE = 0.2  # gap per side between the calyx and the bell
NECK, FOOT = 2.4, 6.2  # width of the stem at the flower and at the dish
THIN, THICK = 3.6, 4.8  # the same from front to back
STAND, BEND = 25.6, 19.5  # the stem stands upright in the dish, this far to the right, up to this height
LEAN = 27.0  # degrees; from there it leans out over the lip
TAPER = 2.0  # its foot gets this much narrower towards the table, like the dish
EARLY = 0.36  # share of its bend that is spread evenly; the rest gathers near the flower
HANG = 7.0  # the last bit is straight, so that the bell can be lifted

radius = CubicHermiteSpline(*zip(*OUTLINE))
HALF = np.array([0, 0.9, 1.7, 2.6, 4, 6, 8.5, 11, 13.5, 16, 18.5, 21, 23.5, 26, 28.5, 31, 33, 34.6, 35.6])  # degrees beside a rib
ROUND = np.radians(FIRST + (72 * np.arange(5)[:, None] + np.r_[HALF, 36, 72 - HALF[:0:-1]]).ravel())


def fifth(a, turn=0.0):
    """How far an angle is from the nearest rib: 0 on it, 1 halfway to the next."""
    return np.abs((np.degrees(a) - FIRST - turn + 36) % 72 - 36) / 36


def mouth(u):
    """Height of the lower edge: five short lobes with full sides."""
    return SINUS - LOBE * (1 - u) ** 0.72


def skin(a, z, out):
    """Points on the bell at angle a and height z, moved outwards by `out` at right angles to the paper."""
    def at(a, z):
        r = radius(z) * (1 + (RIB * (1 - fifth(a)) ** 1.5 - RIB / 4) * np.clip((CROWN - z) / 34, 0, 1))
        return np.stack([r * np.cos(a), r * np.sin(a), z], -1)

    a, z, out = np.broadcast_arrays(a, np.asarray(z, float), out)
    n = np.cross(at(a + 2e-3, z) - at(a - 2e-3, z), at(a, z + 1e-3) - at(a, z - 1e-3))
    return at(a, z) + out[..., None] * n / np.linalg.norm(n, axis=-1, keepdims=True)


def layer(z, out):
    """One closed line around the bell, `out` from the paper, whose points all end up at height z."""
    h = z
    for _ in range(8):
        h = h + z - skin(ROUND, h, out)[:, 2]
    return skin(ROUND, h, out)


def freckles():
    """Spots on the inside, scattered as in the real flower: large and close at the mouth, fine and rare further up."""
    rng, dots, sunk = np.random.default_rng(SEED), [], 0.3  # each one starts a little inside the paper
    for rib in range(5):
        spots = []
        for _ in range(3000):
            t = rng.random() ** 1.7  # 0 at the mouth, 1 at the highest spot
            side, z = rng.normal(0, 13 - 9 * t), 26 + 54 * t  # degrees from the rib, height
            wide = 0.65 + (0.6 - 0.5 * t) * rng.random() ** 0.5  # radius
            free = min((np.hypot(0.4 * (side - s), z - y) for s, y in spots), default=99)
            if 3.2 < abs(side) < 30 and z > mouth(abs(side) / 36) + 2.4 and free > 2.8 + 2.6 * t:
                spots.append((side, z))
                a = np.radians(FIRST + 72 * rib + side)
                foot, top = skin(a, z, sunk - PAPER), skin(a, z, -LINE - PAPER)
                inward = (top - foot) / (sunk + LINE)
                across = np.cross(inward, [0, 0, 1]) / np.linalg.norm(inward[:2])
                dot = Manifold.cylinder(sunk + LINE, wide + sunk, wide - LINE, 20)  # sloping sides, or its edge would hang
                dots.append(dot.transform(np.stack([across, np.cross(inward, across), inward, foot], 1)))
    return union(dots)


def bell():
    # The points are blunt by half a millimetre and all edges are level across the paper, so the last layers are whole.
    edge = np.maximum(mouth(fifth(ROUND)), SINUS - LOBE + 0.5)
    rows = [CROWN + (edge - CROWN) * t**1.25 for t in np.linspace(1, 0, 40)]  # closer together on the shoulder
    vein = LINE * np.exp(-(fifth(ROUND) * 36 / 1.7) ** 4)
    paper = tube(np.stack([layer(z, vein * np.clip((CROWN - z - 1) / 5, 0, 1)) for z in rows]), np.stack([layer(z, -PAPER) for z in rows]))
    crown = cylinder(radius(CROWN), CROWN - 1.2, CROWN)
    hole = prism(polygon(5, 10 + 2 * GLUE, FIRST + 90), CROWN - 9, CROWN + 9)
    return (union([paper, crown, freckles()]) - hole).simplify(0.01).trim_by_plane([0, 0, -1], -CROWN)


def calyx():
    """A black star over the shoulder. Its five-sided plug sets it between the ribs; the keyhole is at the back."""
    slope, t = -float(radius(CROWN, 1)), np.linspace(0, 1, 12)[:, None]
    root = np.array([radius(CROWN), CROWN]) + SKIN * np.array([1, slope]) / np.hypot(1, slope)
    sweep = (1 - t) ** 2 * root + 2 * t * (1 - t) * [4.7, root[1] + (root[0] - 4.7) / slope] + t**2 * [4.5, PIVOT + 2]
    edge = CROWN - np.minimum(0.6 + POINT * (1 - fifth(ROUND, 36)) ** 2.2, POINT - 0.8)
    under = [layer(CROWN + (edge - CROWN) * k, GLUE) for k in np.linspace(0, 1, 16)]
    over = [layer(edge + (root[1] - edge) * k, SKIN) for k in np.linspace(0, 1, 16)[:-1]]
    neck = [np.stack([r * np.cos(ROUND), r * np.sin(ROUND), 0 * ROUND + z], -1) for r, z in (*sweep, (4.5, HEAD - 0.2), (4.3, HEAD))]
    star = filled(np.stack(under + over + neck))
    room = revolve([(0, PIVOT - 4.2), (3.4, PIVOT - 4.2), (3.4, PIVOT + 0.85), (1.85, PIVOT + 2.4), (0, PIVOT + 2.4)])
    slot = Manifold.batch_hull([box(-1.5, 1.5, -2.1, 12, PIVOT, PIVOT + 0.1), box(-2.1, 2.1, -2.75, 12, HEAD, HEAD + 0.1)])
    way_in = prism(flat([(-3.4, 0.4), (-3.4, -3.3), (-3.1, -4.2), (3.1, -4.2), (3.4, -3.3), (3.4, 0.4)]), 0, 12).rotate([90, 0, 180]).translate([0, 0, PIVOT])
    plug = prism(polygon(5, 10, FIRST + 90), CROWN - 2, CROWN + 1)
    return (star + plug - room - slot - way_in).simplify(0.01).trim_by_plane([0, 0, -1], -HEAD)


def rim(x):
    """Height of the dish: level around the light, rising towards the stem, and level again where the stem comes out."""
    t = np.clip(x / 30, 0, 1)
    return DISH + LIP * t**5 * (6 - 5 * t)


def stalk(n=161):
    """Middle line of the stem from the dish to the neck. It turns faster and faster towards the flower, as a real one does."""
    u, foot, tip = np.linspace(0, 1, n), [STAND, BEND], [0, PIVOT + HANG]

    def bend(p):
        way = np.radians(90 - LEAN + (180 + LEAN) * (EARLY * u + (1 - EARLY) * u ** p[1]))
        way = (way[1:] + way[:-1]) / 2
        step = np.stack([np.cos(way), np.sin(way)], -1) * p[0] / (n - 1)
        return np.vstack([[0, 0], np.cumsum(step, 0)]) + foot

    return bend(fsolve(lambda p: bend(p)[-1] - tip, (140, 6))), u


def stem():
    line, u = stalk()
    line = np.vstack([[STAND - TAPER / 2, FLOOR + 0.4], line, [0, PIVOT]])
    u = np.r_[0, u, 1]
    wide, deep = FOOT + (NECK - FOOT) * u, THICK + (THIN - THICK) * u
    wide[0] -= TAPER
    d = np.gradient(line, axis=0)
    d[0], d[-1] = [0, 1], [0, -1]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.stack([d[:, 1], -d[:, 0]], -1)
    c, front = 0.27 * np.minimum(wide, deep), -THIN / 2
    corner = lambda x, y: np.insert(line + side * x[:, None], 1, front + y, axis=1)
    w = wide / 2
    grid = [corner(*p) for p in ((c - w, 0 * c), (w - c, 0 * c), (w, c), (w, deep - c), (w - c, deep), (c - w, deep), (-w, deep - c), (-w, c))]
    ball = Manifold.sphere(BALL, 64).translate([0, 0, PIVOT]) ^ box(-9, 9, front, -front, PIVOT - 1.2, 200)
    return filled(np.stack(grid, 1)) + ball


def dish():
    """A bowl with a lip. Seen from above it is an egg: a ring around the light that swells into the socket of the stem."""
    a = np.radians(np.arange(0, 360, 2))
    egg = np.stack([4.2 + 27.6 * np.cos(a), 24 * np.sin(a) * (1 - 0.13 * np.cos(a))], -1)
    way = np.roll(egg, -1, 0) - np.roll(egg, 1, 0)
    inward = np.stack([-way[:, 1], way[:, 0]], -1) / np.linalg.norm(way, axis=1, keepdims=True)
    line = lambda p, z: np.insert(p, 2, z, axis=1)
    top = egg + 0.6 * inward
    grid = [line(egg + 3.3 * inward, 0), line(egg + 2.2 * inward, 1), line(egg, rim(egg[:, 0]) - 0.6)]
    grid += [line(top * k, rim(top[:, 0] * k)) for k in np.linspace(1, 0.02, 20)]
    room = revolve([(0, FLOOR), (light.POCKET, FLOOR), (light.POCKET, 9), (light.POCKET + 1, DISH), (light.POCKET + 1, 40), (0, 40)])
    left, right, sill, slope = STAND - FOOT / 2 - PRESS, STAND + FOOT / 2 + PRESS, BEND + 2.5, np.tan(np.radians(LEAN))
    ledge = rim(left - 0.9)  # level, or the slope would run out in slivers beside the stem; outside, the wall ends at the sill
    socket = [(left, FLOOR), (right - TAPER, FLOOR), (right, BEND - 0.7), (right + (sill - BEND + 0.7) * slope, sill), (50, sill), (50, 50), (left - 2, 50), (left - 2, ledge), (left, ledge)]
    socket = prism(flat(socket), THIN / 2 - THICK - PRESS, THIN / 2 + PRESS).rotate([90, 0, 0])
    return filled(np.stack(grid)) - room - cylinder(light.SWITCH, -1, 9) - socket


def sketch(dish, bell, calyx):
    """For the small line drawing: the stem as lines, thicker below, and the bell without the tips that coarse layers cut to crumbs."""
    line, u = np.vstack([stalk(80)[0], [0, PIVOT]]), np.linspace(0, 1, 81)
    stem = [("black", (FOOT + (NECK - FOOT) * u[k + 5]) / 2, np.insert(line[k:k + 11], 1, 0, axis=1)) for k in range(0, 80, 10)]
    return {"solids": [("black", dish), ("white", above(below(bell, CROWN - 1.5), SINUS - 8.5)), ("black", calyx)], "lines": stem}


def build():
    lying = np.array([[1, 0, 0, 0], [0, 0, 1, -THIN / 2], [0, -1, 0, 0], [0, 0, 0, 1.0]])  # the stem prints on its front
    parts = [
        Part("dish", "Dish", "black", dish(), note="Prints as it stands. The switch of the light goes over the hole."),
        Part("stem", "Stem", "black", stem().transform(np.linalg.inv(lying)[:3]), [lying], (0, 0, 30),
             "Prints lying on its front. It is only pushed into the dish, so that the flower can come out."),
        Part("bell", "Bell", "white", bell().rotate([180, 0, 0]).translate([0, 0, CROWN]), [move(z=CROWN, roll=180)], (-30, 0, 16),
             "Prints standing on its shoulder, points up. Give it a brim."),
        Part("calyx", "Calyx", "black", calyx().rotate([180, 0, 0]).translate([0, 0, HEAD]), [move(z=HEAD, roll=180)], (-30, 0, 40),
             "Prints upside down. Glue it onto the bell, each point between two ribs.", bridge=7.0),
    ]
    moves = [
        # Straight over the lobe at the front left: that way the bell clears the tallest flame.
        Move("Nudge it", ("bell", "calyx"), turn=10, axis=(-0.588, 0.809, 0), pivot=(0, 0, PIVOT)),
        Move("Lift the flower out", ("stem", "bell", "calyx"), shift=(0, 0, 50)),
    ]
    return Lamp("hotaru", "Firefly Bell", "蛍袋", parts, (0, 0, FLOOR + light.FLAME), moves,
                sketch(*[p.placed()[0] for p in parts if p.name != "stem"]))
