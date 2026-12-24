"""Tall Egg: a soft-boiled egg in its cup, with the top knocked off. The egg lifts out of the cup.

Cracks run down from the broken edge. They are lines on the inside of the shell, so from outside they show only when the
light is on.
"""
import numpy as np
from scipy.ndimage import grey_opening

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import below, cylinder, filled, prism, revolve, tidy, union

# The whole egg, blunt end down: half its length, half its width, and how much it is blunter below than above.
LONG, WIDE, BLUNT = 47.0, 35.0, 6.0
MIDDLE = 36.5  # half its length is here. Heights in the egg start where it is cut level, out of sight in the cup
OPEN = 71.5  # height of the broken edge
SEEDS = 4, 1  # of the broken edge and of the cracks

SEAT = 14.4  # height of the egg in the cup
FLOOR = 10.0  # height of the light in the cup, as low as the bowl allows
LIP = 21.0  # upper edge of the cup
PLAY = 0.5  # between its lip and the egg

ROLL = 30.0  # the cracks are drawn on a flat sheet, which is then rolled up to this radius
CRACKS = -84, -30, 38, 112, 190  # direction of each in degrees; it begins at the deepest notch nearby
FINE, BOLD = 0.4, 0.8  # how far cracks stand out inside: one printed line, and two for the upper part of each
STEP = 0.1  # they are built from sheets this thick, each a little higher than the one before, so that nothing hangs
RISE = 0.15


def egg(z):
    """Radius of the egg at a height."""
    x = np.asarray(z, float) - MIDDLE
    return WIDE * np.sqrt(np.maximum(LONG**2 - x**2, 0) / (LONG**2 + 2 * BLUNT * x + BLUNT**2))


def edge(rng):
    """Height of the broken edge at every half degree: straight chips of all sizes on a slow wave."""
    at = [0]
    while at[-1] < 354:
        at.append(at[-1] + rng.choice([3, 5, 8, 13, 21]) * rng.uniform(0.8, 1.2))
    z = 1.1 * np.sin(np.radians(2 * np.array(at) + rng.uniform(0, 360))) + rng.uniform(-1.8, 1.8, len(at))
    z = np.interp(np.arange(0, 360, 0.5), [*at, 360], [*z, z[0]])
    return OPEN + grey_opening(z, 7, mode="wrap")  # makes every tip at least two printed lines wide


def lid(edge):
    """Everything above the broken edge, which is level across the shell, so that the last layers are whole."""
    a = np.radians(np.arange(0, 360, 0.5))
    rows = (0.5, edge), (60, edge), (60, 0 * a + 99), (0.5, 0 * a + 99)
    return filled(np.stack([np.stack([r * np.cos(a), r * np.sin(a), z], -1) for r, z in rows]))


def crack(rng, start, way, long, bold=True):
    """[(points, bold)] of a crack that zigzags down from `start`, and of its branches. `way` is in degrees from straight down."""
    path, side, out = [np.array(start)], rng.choice([-1, 1]), []
    while long > 0:
        a, step = np.radians(way + side * rng.uniform(12, 44)), rng.uniform(2.5, 6.5)
        path.append(path[-1] + step * np.array([np.sin(a), -np.cos(a)]))
        long, side = long - step, -side
        if len(path) > 2 and long > 6 and rng.random() < (0.5 if bold else 0.2):
            out += crack(rng, path[-1], way - side * rng.uniform(40, 62), 0.6 * long, False)
    return [(np.array(path), bold), *out]


def cracks(rng, edge):
    """Drawn flat, as seen from inside, and rolled up in the shell."""
    drawn = []
    for angle in CRACKS:
        near = np.arange(2 * angle - 27, 2 * angle + 28)  # half degrees
        k = near[edge[near % 720].argmin()]
        for path, bold in crack(rng, (-np.radians(k / 2) * ROLL, edge[k % 720] - 0.5), rng.uniform(-12, 12), rng.uniform(24, 40)):
            drawn.append((foot.wire(path, 0.85), FINE))
            if bold:
                n = max(2, 2 * len(path) // 3)
                drawn.append((foot.wire(path[:n], np.linspace(1.4, 1.0, n)), BOLD))
    sheets = [prism(line ^ line.translate([0, RISE * k]), -0.3, STEP * (k + 1)) for line, deep in drawn for k in range(round(deep / STEP))]

    def roll(v):
        a, r = -v[:, 0] / ROLL, egg(v[:, 1]) - paper.WALL - v[:, 2]
        return np.stack([r * np.cos(a), r * np.sin(a), v[:, 1]], -1)

    return union(sheets).refine_to_length(1.5).warp_batch(roll)


def shell():
    skin = paper.Skin([(egg(z), z) for z in np.linspace(0, OPEN + 6, 28)])
    form, lines = (np.random.default_rng(s) for s in SEEDS)
    broken = edge(form)
    return tidy(paper.shell(skin, locks=False) + cracks(lines, broken) - lid(broken)).simplify(0.01)


def cup():
    """A bowl on a round foot. Its lip follows the egg."""
    at, long = paper.curve(np.array([(20.2, 0), (20.6, 0.8), (18.8, 3.4), (19.6, 6), (25.2, 11.6), (30, 17.2), (31.4, LIP - 0.4)]))
    inside = [(egg(z) + PLAY, SEAT + z) for z in np.linspace(LIP - SEAT, 0, 12)]
    body = revolve([(0, 0), *at(np.linspace(0, long, 48)), *inside, (0, SEAT)])
    return body - cylinder(light.POCKET, FLOOR, 99) - cylinder(light.SWITCH, -1, 99) + foot.lock(SEAT, tabs=False)


def sketch(egg_, cup):
    """For the small line drawing: the broken edge as one line, because level cuts through its chips would only leave crumbs."""
    z = edge(np.random.default_rng(SEEDS[0]))
    a, r = np.radians(np.arange(0, 360, 0.5)), egg(z)
    line = np.stack([r * np.cos(a), r * np.sin(a), z + SEAT], -1)
    return {"solids": [("white", below(egg_, SEAT + z.min() - 0.5)), ("black", cup)], "lines": [("black", 0.3, np.vstack([line, line[:1]]))]}


def build():
    parts = [
        Part("egg", "Egg", "white", shell(), [move(z=SEAT)], (0, 0, 36), "Prints as it stands."),
        Part("cup", "Cup", "black", cup(), note="Prints as it stands. The switch of the light goes over the hole."),
    ]
    return Lamp("egg", "Tall Egg", "半熟卵", parts, (0, 0, FLOOR + light.FLAME), [Move("Lift the egg out", ("egg",), shift=(0, 0, 60))],
                sketch(*(p.placed()[0] for p in parts)))
