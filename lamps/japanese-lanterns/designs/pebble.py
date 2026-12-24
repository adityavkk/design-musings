"""Pebble: a river stone on a carved stand, as collectors in Japan show theirs. The stone lifts off.

It is made of layers of uneven thickness, and a vein runs round it at a slant. The vein is only a thicker strip on the inside
of the wall, so you see it when the light is on.
"""
import numpy as np
from scipy.interpolate import RectBivariateSpline

from lampkit import light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, cylinder, filled, tube

# The stone as it prints, upside down on its flat top. It began as a block with these faces, before the river rounded it: its
# sides, its shoulders and its underside. Each has a direction in degrees (0 is right, 90 the front), a lean over the bed
# (minus: inwards), and a distance from the middle of the block.
FACES = np.array([
    (0, 10, 64), (48, 6, 48.5), (94, 12, 37.5), (140, 10, 48.5), (182, 12, 61), (236, 10, 38.5), (296, 8, 41),
    (-6, 41, 43), (26, 41, 38.5), (56, 41, 33), (86, 41, 31), (116, 41, 32.5), (146, 41, 38.5), (176, 41, 46), (206, 41, 42), (236, 41, 34),
    (266, 41, 30), (296, 41, 31.5), (326, 41, 37.5),
    (2, -44, 45), (56, -41, 35), (106, -40, 31), (140, -40, 36.5), (180, -41, 39.5), (225, -40, 33.5), (262, -38, 29.5), (308, -40, 34)], float)
MIDDLE = 26.0  # height of the middle above the bed
WORN = 7  # how much the river has left of the edges: at 20 they are sharp
DEEP = 54.0  # higher than any part of the print

# From the print bed onto the stand. There the stone is tilted: its flat top falls away to the back, out of sight from the front.
UP = move(-11.2, 6.1, 44.0, roll=180 - 11, tip=-12)
BACK = np.linalg.inv(UP)

LAYERS = np.array([0, 5.6, 8.4, 13.2, 15.4, 17.2, 23.0, 28.6, 30.6, 35.4, 37.2, 39.4, 45.4, 48.6, 52.0, 99])
SWELL = 0.42  # how far a thick layer stands out at its lower edge; thin layers do less and look fainter
EXTRA = 0.35  # one more printed line in the wall along this edge
DARK = 1.2  # how much thicker the vein makes the wall
# Direction, height and half the width of the vein and of its branch, in the print
VEIN = np.array([(8, 35, 0.9), (24, 32.5, 1.4), (39, 28.5, 1.0), (51, 24, 1.1), (62, 20.5, 1.7), (71, 16.5, 1.0), (83, 13, 1.3), (102, 9, 1.0),
                 (146, 6.5, 0.8), (204, 6, 1.1), (255, 12, 0.9), (282, 17.5, 1.4), (310, 25, 1.0), (331, 31, 1.3), (351, 34.5, 0.9)])
BRANCH = np.array([(15, 24, -0.3), (25, 23.5, 0), (35, 21, 0.25), (44, 21.5, 0.4), (52, 19.5, 0.6), (63, 19.5, 0.8), (64, 19.5, -2)])

SEAT = 3.6  # height of the stone in the stand
PLAY = 0.8  # room round it, half of which the layers fill
WOOD = 1.8  # width of the stand's upper edge
LIP = 5.8  # height of this edge between the feet
FEET = -146, -52, 12, 84, 166  # directions on the lamp


def reach(u, z, frame=np.eye(4)):
    """How far the stone reaches in direction u at height z. `frame` leads from these coordinates to those of the print."""
    a, lean = np.radians(FACES[:, :2].T)
    face = np.stack([np.cos(lean) * np.cos(a), np.cos(lean) * np.sin(a), -np.sin(lean)], -1) / FACES[:, 2:]
    u, z = (x[..., None] for x in np.broadcast_arrays(np.asarray(u, float), np.asarray(z, float)))
    turned = face @ frame[:3, :3]
    grow = turned[:, 0] * np.cos(u) + turned[:, 1] * np.sin(u)
    start = turned[:, 2] * z + face @ (frame[:3, 3] - [0, 0, MIDDLE])
    r = np.full(u.shape[:-1], 90.0)
    for _ in range(24):  # Newton's method: on the surface the powers of the distances to all faces add up to 1
        near = np.maximum(grow * r[..., None] + start, 0)
        r = r - ((near**WORN).sum(-1) - 1) / (WORN * grow * near ** (WORN - 1)).sum(-1)
    return r


def skin():
    z, u = np.linspace(-4, DEEP + 4, 146), np.radians(np.arange(-20, 381, 2.5))
    at = RectBivariateSpline(z, u, reach(u, z[:, None]))

    def section(u, _, z):
        r = at.ev(z, np.mod(u, 2 * np.pi))
        return r * np.cos(u), r * np.sin(u)

    return paper.Skin([(40, 0), (40, 30), (40, DEEP)], section)  # only the heights of this outline count


SKIN = skin()


def ridge(u, z, path):
    """1 along a path of (direction, height, half the width) and 0 beside it. Its lower side slopes, so that it does not hang."""
    middle, half = (np.interp(np.degrees(u), path[:, 0], path[:, k], period=360) for k in (1, 2))
    return np.clip(np.minimum((z - middle + half) / 2.4, (middle + half - z) / 0.5) + 0.5, 0, 1)


def rim(u):
    """Height in the print where the stone ends, so that it stands level on its stand."""
    z = np.linspace(20, DEEP, 120)[:, None]
    p, out = SKIN.xyz(u, z), paper.level(SKIN, u, z)[0]
    high = [((p + d * out) @ UP[:3, :3].T)[..., 2] + UP[2, 3] for d in (SWELL, -paper.WALL - EXTRA)]  # both edges of the wall
    return np.array([np.interp(-SEAT, -h, z[:, 0]) for h in np.minimum(*high).T])


def wall():
    """The wall with its layers. Each one swells towards its lower edge and steps back there. Along this edge the wall is one line
    thicker, which shows dark: inside where the wall leans out over the bed, outside where it leans in, so that nothing hangs."""
    u = np.arange(240) * 2 * np.pi / 240
    z = np.unique(np.r_[np.arange(0, DEEP, 0.3), (LAYERS[1:, None] - [0, 0.01, 0.06, 0.15, 0.3, 0.45, 0.6]).ravel()])
    z = np.minimum(z[z < DEEP, None], rim(u))
    k = np.searchsorted(LAYERS, z, "right")
    low, high = LAYERS[k - 1], LAYERS[k]
    worn = np.minimum(0.7, (high - low) / 4)  # the edge is rounded off over this height
    swell = np.minimum(SWELL, 0.18 * (high - low - worn))
    end = np.sqrt(1 - np.clip((z - high + worn) / worn, 0, 1) ** 2)
    early, late = np.minimum(swell, 0.18 * (z - low)) * end, swell * (z - low) / (high - low) * end
    edge = np.clip(np.maximum(1 - (z - low) / 1.2, 1 - (high - z)), 0, 1)
    out, lean = paper.level(SKIN, u, z)
    over = np.clip((lean + 5) / 15, 0, 1)
    vein = np.maximum(ridge(u, z, VEIN), 0.8 * ridge(u, z, BRANCH))
    outside, inside = over * early + (1 - over) * late, over * (early - EXTRA * edge) - DARK * vein - paper.WALL
    p = SKIN.xyz(u, z)
    return tube(p + outside[..., None] * out, p + inside[..., None] * out)


def stone():
    m = wall() + below(paper.core(SKIN, 0.3), 0.8)
    return above(m.simplify(0.005), 0)  # a third fewer triangles, and level again underneath


def lip(a):
    """Upper edge of the stand in directions a: how far out, how high, and where its feet are (1 in the middle of a foot)."""
    aside = [((a - f + np.pi) % (2 * np.pi) - np.pi) * reach(a, 6, BACK) for f in np.radians(FEET)]
    foot = sum(np.exp(-((d / 6) ** 2)) for d in aside)
    top = LIP + 2.4 * foot
    return reach(a, top, BACK) + PLAY + WOOD, top, foot


def stand():
    """Cut to the stone. Its upper edge rises over each of the feet, and between them its side is hollowed out."""
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    edge, top, foot = lip(a)
    t = np.linspace(0, 1, 12)[:, None]  # up the hollow, which is 4 mm deep at the table; the feet reach out by 1 mm there
    r = edge - 4 * (1 - t * t * (3 - 2 * t)) * (1 - foot) + foot * (1 - t) ** 2
    r, z = np.vstack([r, edge]), np.vstack([5.2 * t + 0 * a, top])
    m = filled(np.stack([r * np.cos(a), r * np.sin(a), z], -1))
    for less, floor in (-PLAY, SEAT), (2.6, 1.6):  # room for the stone, and a hollow that leaves a ledge for its rim
        m -= above(paper.core(SKIN, less).transform(UP[:3]), floor)
    return m - cylinder(light.SWITCH, -1, 9) + light.cup(0)


def sketch(stone, stand):
    """For the small line drawing: the lip of the stand as one line, because level cuts through its waves would only leave bars."""
    a = np.linspace(0, 2 * np.pi, 121)
    r, top, _ = lip(a)
    line = np.stack([(r - WOOD / 2) * np.cos(a), (r - WOOD / 2) * np.sin(a), top - WOOD / 2], -1)
    return {"solids": [("white", stone), ("black", below(stand, LIP))], "lines": [("black", WOOD / 2, line)]}


def build():
    parts = [
        Part("stone", "Stone", "white", stone().rotate([0, 0, 180]), [UP @ move(turn=180)], (0, 0, 26), "Prints upside down on its flat top, with its back to the rear."),
        Part("stand", "Stand", "black", stand(), note="Prints as it stands. The switch of the light goes over the hole."),
    ]
    return Lamp("pebble", "Pebble", "水石", parts, (0, 0, 1.6 + light.FLAME), [Move("Lift the stone", ("stone",), shift=(0, 0, 60))],
                sketch(*(p.placed()[0] for p in parts)))
