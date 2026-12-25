"""Triple Stack: three soft dumplings on a skewer, the top one under a dark glaze. Pull the skewer and the glaze comes off.

The longest drip runs on past the widest place of the top dumpling and lands on the second one, so the glaze cannot go
straight up. It comes off at a slant, towards that drip, and all that lies on the dumplings is drawn free in that direction.
"""
import numpy as np

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, cylinder, filled, revolve

# One dumpling: half its width, and its height above and below the widest place. It sags a little under its own weight.
WIDE, OVER, UNDER = 28.0, 25.4, 22.6
STEEP = np.tan(np.radians(50))  # no wall leans further from upright than this
BASE = 24.6  # radius of the lower edge, just outside the tabs of the dish
MOUTH = 18.4  # radius of the upper edge, hidden under the glaze
SEAT = 3.6  # the dumplings stand this high in the dish

NECK = WIDE / np.hypot(1, STEEP * UNDER / WIDE)  # radius where two of them meet
RISE = (UNDER + OVER) * np.sqrt(1 - (NECK / WIDE) ** 2)  # from the middle of one to the next
MIDDLES = UNDER * np.sqrt(1 - (BASE / WIDE) ** 2) + RISE * np.arange(3)  # above the lower edge

# Heights in the glaze and the skewer are measured from the middle of the top dumpling.
EDGE = OVER * np.sqrt(1 - (MOUTH / WIDE) ** 2)  # the upper edge of the paper, on which the glaze rests
GAP = 0.3  # between the glaze and the paper
THICK, RIM, ROUND = 1.8, 0.8, 2.4  # of the glaze, and of its edge, which is rounded over this width
LINE, SLANT = 14.0, 3.0  # without drips it would end this far above the widest place, lower by SLANT at the longest drip
# Direction of each drip in degrees, how far its end is above the widest place, half its width. The longest comes first.
DRIPS = (-100, -23.0, 3.1), (-78, 4.0, 2.2), (-30, -4.0, 2.8), (32, 7.5, 2.4), (76, 9.3, 2.2), (150, 4.0, 2.7), (218, -2.0, 2.4)
WAY, PULL = np.radians(DRIPS[0][0]), np.radians(21)  # the skewer is pulled towards it, leaning this far

CUT = 23.4  # the glaze ends level here, because it prints lying on this ring
PLUG = 15.9  # radius of the round piece that closes the ring and carries the skewer
STICK, END = 2.0, 45.0  # radius of the skewer, and its upper end


def half(z, more=0.0):
    """Radius of a dumpling at a height above its middle, `more` mm larger all round. Zero outside it."""
    return (WIDE + more) * np.sqrt(np.maximum(1 - (z / np.where(z > 0, OVER + more, UNDER + more)) ** 2, 0))


def skin():
    """Outline of the three dumplings, with a sharp crease where they meet."""
    out, creases, ends = [], [], [0, *(MIDDLES[1:] - RISE * UNDER / (UNDER + OVER)), MIDDLES[2] + EDGE]
    for m, a, b in zip(MIDDLES, ends, ends[1:]):
        if out:
            creases.append(len(out) - 1)
        out += [(half(z - m), z) for z in np.linspace(a, b, 15)[len(out) > 0:]]
    return paper.Skin(out, creases=creases)


def blend(a, b, k):
    """The larger of two lengths, rounded where they are equal, as a liquid would be."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k / 4


def under(u, z):
    """Radius of what the glaze lies on: the top dumpling, below it the way that the longest drip needs, and then the second one."""
    r = 0
    for s in np.arange(0, 26, 0.3):  # steps of the pull
        off, a = s * np.sin(PULL), u - WAY
        r = np.maximum(r, np.sqrt(np.maximum(half(z + s * np.cos(PULL), GAP) ** 2 - (off * np.sin(a)) ** 2, 0)) - off * np.cos(a))
    return blend(r, half(z + RISE, GAP), 3)


def glaze():
    """As it stands on the lamp."""
    # One row of points in the middle of every printed layer, so that no layer ends in a thin edge.
    u, z = np.meshgrid(np.radians(np.arange(0, 360, 0.5)), CUT - 0.1 - 0.2 * np.arange(240, 9, -1))
    r = under(u, z)
    lean = np.hypot(1, np.gradient(r, 0.2, axis=0))  # where the glaze leans, a level cut through it is thicker by this
    up = 0.2 * np.cumsum(lean, 0)  # way along the paper
    up -= up[np.abs(z[:, 0]).argmin()]
    deep, heavy = up - LINE + SLANT * np.cos(u - WAY), 0  # how far inside its outline a point lies
    for angle, end, wide in DRIPS:
        across = r * ((u - np.radians(angle) + np.pi) % (2 * np.pi) - np.pi)
        drop = np.hypot(across, end + wide - up)
        deep = blend(deep, 0.8 * wide - np.hypot(across, np.maximum(end + wide - up, 0)), 7)
        deep = blend(deep, wide - drop, 2)
        heavy = heavy + 0.6 * np.exp(-(drop / wide) ** 2)
    edge = np.sqrt(1 - (1 - np.clip(deep / ROUND, 0, 1)) ** 2)
    outside = r + lean * np.where(deep > 0, RIM + (THICK - RIM + heavy) * edge, np.maximum(6 * deep, -3))
    grid = lambda r: filled(np.stack([r * np.cos(u), r * np.sin(u), z], -1))
    # Further up the glaze would be too flat to print upside down, so a cone goes on from there.
    k = np.argmax(outside[:-1, 0] - outside[1:, 0] > 0.2 * STEEP)
    cone = cylinder(outside[k, 0], z[k, 0], CUT, r2=outside[k, 0] - (CUT - z[k, 0]) * STEEP)
    fit = MOUTH - paper.WALL - GAP  # a ring that finds the middle of the opening; it narrows as much as the pull leans
    ring = revolve([(fit - 2.4, EDGE + 1), (fit - 2.6, EDGE - 3), (fit - 1.2, EDGE - 3), (fit, EDGE), (fit, EDGE + 1)])
    return (below(grid(outside) + cone, CUT) - below(grid(r), EDGE) + ring - plug(foot.GLUE)).simplify(0.01)


def plug(more=0.0):
    """A cone, so that it finds its place by itself."""
    return cylinder(PLUG + more - (CUT - EDGE) * STEEP, EDGE, CUT, r2=PLUG + more)


def skewer():
    """The plug, the rest of the glaze as a low dome, and the end of the stick."""
    dome = [(PLUG, 0), (14, 1.45), (11, 3.05), (8, 4.15), (5.2, 4.8), (3.3, 5.45), (STICK + 0.2, 6.85), (STICK, 9)]
    at, long = paper.curve(np.array(dome) + [0, CUT])
    return plug() + revolve([(0, EDGE), *at(np.linspace(0, long, 50)), (STICK, END - 0.5), (STICK - 0.5, END), (0, END)])


def dish():
    at, long = paper.curve(np.array([(30.6, 0), (33.9, 3), (36.6, 6), (37, 6.7), (36.4, 7), (33.5, 5.5), (30.4, 4.2), (27, SEAT)]))
    return foot.solid_foot(at(np.linspace(0, long, 48)))


def sketch(dumplings, dish, glaze, skewer, top):
    """For the small line drawing: the edge of the glaze, its drips and the stick as lines, because level cuts would only leave
    bars and dots of them."""
    a = np.linspace(0, 2 * np.pi, 61)
    edge = [(2.8, a, 0.92 * (LINE - SLANT * np.cos(a - WAY)) + 2.8)]
    drips = [(0.8 * wide, np.radians(angle), np.linspace(14, 0.92 * end + wide, 12)) for angle, end, wide in DRIPS]
    lines = [("black", STICK, [(0, 0, top + CUT + 5), (0, 0, top + END)])]
    for wide, a, z in edge + drips:
        r = under(a, z) + THICK - 0.6 * wide
        lines.append(("black", wide, np.stack([r * np.cos(a), r * np.sin(a), z + top], -1)))
    cut = [("white", dumplings), ("black", dish), ("black", above(glaze, top + 15.5)), ("black", below(skewer, top + CUT + 4))]
    return {"solids": cut, "lines": lines}


def build():
    top = SEAT + MIDDLES[2]
    parts = [
        Part("dumplings", "Dumplings", "white", paper.shell(skin()).simplify(0.01), [move(z=SEAT)], (0, 0, 24), "Prints as it stands."),
        Part("dish", "Dish", "black", dish(), note="Prints as it stands. The switch of the light goes over the hole."),
        Part("glaze", "Glaze", "black", glaze().rotate([180, 0, 0]).translate([0, 0, CUT]), [move(z=top + CUT, roll=180)], (0, 0, 70),
             "Prints upside down, drips up."),
        Part("skewer", "Skewer", "black", skewer().translate([0, 0, -EDGE]), [move(z=top + EDGE)], (0, 0, 92),
             "Prints as it stands. Glue it into the glaze."),
    ]
    pull = 60 * np.array([np.sin(PULL) * np.cos(WAY), np.sin(PULL) * np.sin(WAY), np.cos(PULL)])
    moves = [Move("Pull the skewer", ("glaze", "skewer"), shift=tuple(pull)),
             Move("Twist it loose", ("dumplings", "glaze", "skewer"), turn=60)]
    return Lamp("stack", "Triple Stack", "みたらし団子", parts, (0, 0, foot.FLOOR + light.FLAME), moves,
                sketch(*(p.placed()[0] for p in parts), top))
