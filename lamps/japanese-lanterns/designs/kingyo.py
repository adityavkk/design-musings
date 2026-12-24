"""Goldfish: a white bowl with a black rim. The fish hang from the rim, and only the light shows them on the wall.

By day you look at them from above. With the light on, their shadows swim round the bowl as you turn the rim.
The pond is drawn flat, the way the light throws it: x runs to the right along the wall as seen from outside, with 0 at
the front, and y is the height above the table. The rim prints upside down, so everything in the water has to hang from
something above it, and no upper edge may lie flatter than 34 degrees.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, OpType
from scipy.interpolate import CubicHermiteSpline, CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, cylinder, revolve, ring, tube, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
LIP = 62.0  # height of the white bowl
RIM = 3.0  # the black rim on top of it
TOP = LIP + RIM
BELLY = 33.0  # where the bowl is widest, so that the wall stands nearly upright behind the fish
wall = CubicHermiteSpline([0, BELLY, LIP], [30.5, 47.2, 43.8], [1.15, 0, -0.32])  # outer radius of the bowl at a height
FOOT = 2.4  # the round starts here, on a foot that stands back from it
FLOOR = 1.6  # the light rests at this height
HOOPS = (4.6, 8.2, 12.4)  # below the shadows, where the light's own body keeps the bowl dark

POND = 42.5  # outer radius of what hangs from the rim: it has to pass the lip and turn there
NEAR = 3.4  # from the fish to the paper where the bowl gets narrower: the nearer, the sharper the shadow
FISH = 4 * LINE  # thickness of the fish
WEED = 6 * LINE  # the leaves are deeper than that, towards the light, where the shadow cannot tell
HOLD = (POND - WEED - 0.1, POND + 0.1)  # the rim takes them between its two faces
SURFACE = 56.4  # height of the water: the rim reaches down to here, so the bowl stays dark above it
ROOTS = 11.0  # the leaves end here


def along(points, n=60):
    """Smooth line through the points. A third column, the width, follows without overshooting."""
    p = np.array(points, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
    t = np.linspace(0, s[-1], n)
    return np.column_stack([CubicSpline(s, p[:, :2])(t), *(PchipInterpolator(s, p[:, k])(t) for k in range(2, p.shape[1]))])


def patch(*edges):
    """Shape between smooth lines that meet in corners."""
    return CrossSection.non_zero(np.concatenate([along(e, 30)[:, :2] for e in edges]))


def stroke(*spots):
    """One stroke of a brush through (x, y, width)."""
    p = along(spots)
    d = np.gradient(p[:, :2], axis=0)
    side = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None] * p[:, 2:] / 2
    return CrossSection.non_zero(np.r_[p[:, :2] + side, (p[:, :2] - side)[::-1]])


def join(shapes):
    return CrossSection.batch_boolean(list(shapes), OpType.Add)


def level(shape, y):
    """Cut off below y. A thin tip that ends level prints cleaner than a pointed one."""
    return shape ^ CrossSection.square((400, 100), True).translate((0, y + 50))


def fin(*spots):
    """A small fin of one stroke."""
    s = stroke(*spots)
    return level(s, s.bounds()[1] + 0.5)


def veil(*keys, folds=7, gap=1.5, start=0.42, fork=0.22, tail=True):
    """Tail or back fin: cloth between key lines that run from its root to its hem. Light falls through its folds."""
    across = CubicSpline(np.linspace(0, 1, len(keys)), [along(k, 40)[:, :2] for k in keys], axis=0)
    steps = np.linspace(0, 1.2 if tail else 1, 50) * 39

    def line(k):  # runs on straight beyond its last point, for the level cut
        q = across(k)
        q = np.r_[q, q[-1] + (q[-1] - q[-2]) * np.arange(1, 9)[:, None]]
        return np.column_stack([np.interp(steps, np.arange(48), c) for c in q.T])

    def ribbon(i):
        k, cloth = (i + 0.5) / folds, CrossSection.non_zero(np.r_[line(i / folds), line((i + 1) / folds)[::-1]])
        hem = 1 - fork * np.exp(-((k - 0.5) / 0.15) ** 2) - 0.04 * (i % 2)  # shorter in the middle, where a tail forks
        return level(cloth, np.interp(hem * 39, np.arange(40), across(k)[:, 1])) if tail else cloth

    def slit(i):  # opens towards the hem, but only where it leaves a good two printed lines on both sides
        a, q, b = (line(k / folds) for k in (i - 1, i, i + 1))
        d = np.gradient(q, axis=0)
        room = np.abs((b - a)[:, 0] * d[:, 1] - (b - a)[:, 1] * d[:, 0]) / 2 / np.linalg.norm(d, axis=1) - 1
        first = max(int((start + 0.2 * (i % 2 == 0)) * 40), np.flatnonzero(np.r_[True, room < 0.15])[-1])
        wide = np.minimum(np.linspace(0.1, gap, 50 - first), room[first:])
        return stroke(*np.column_stack([q[first:], wide])) if first < 46 else CrossSection()

    return join(ribbon(i) for i in range(folds)) - join(slit(i) for i in range(1, folds))


def goldfish(at, turn, size, *cloth):
    """A fish that faces left, nose down by `turn` degrees. `cloth` is everything that floats: fins and tail."""
    back = [(-8, -0.5), (-7.4, 0.6), (-6.2, 1.9), (-4.8, 3), (-3.4, 4.6), (-1.6, 5.9), (0.6, 6.4), (3, 5.8), (5.4, 4), (7.4, 2.2), (8.8, 1.5)]
    belly = [(8.8, -0.6), (7.2, -1.3), (5.2, -2.8), (2.8, -4.8), (0, -5.8), (-2.8, -5.2), (-5.2, -3.6), (-7, -1.9), (-7.9, -1.1), (-8, -0.5)]
    body = patch(back, belly).scale((size, size)).rotate(turn)
    a, b, r = np.radians(turn), np.radians(np.linspace(-45, 225, 30)), 1.12 * size
    x, y = size * np.array([-4.9 * np.cos(a) - 0.2 * np.sin(a), 0.2 * np.cos(a) - 4.9 * np.sin(a)])
    eye = CrossSection.non_zero(np.r_[np.column_stack([x + r * np.cos(b), y + r * np.sin(b)]), [[x, y - 1.42 * r]]])  # closes in a point
    return (join([body, *cloth]) - eye).translate(at)


def waves(x):
    """The surface of the water."""
    a = x / POND
    return SURFACE + 0.7 * np.sin(5 * a + 1) + 0.45 * np.sin(8 * a)


def shoal():
    """Four fish that swim the same way round. Points count from the middle of each fish."""
    crest = dict(start=0.3, gap=0.8, tail=False)  # a back fin
    cruising = goldfish(
        (-4, 33), 0, 1,
        veil([(-1.8, 4.6), (-1.4, 9), (0.4, 13), (3, 16.4)], [(2, 5), (3.4, 9.4), (6, 13.6)], [(5.6, 3.2), (6.6, 6.4), (9.2, 10.4)], folds=4, **crest),
        veil([(6.2, 1.4), (9, 4.4), (12, 7.2), (15.4, 3.6), (18.8, -0.8), (21.8, -6.4), (23.8, -12)],
             [(7.4, 0.9), (10.4, 2.8), (13, 2), (15.4, -1.8), (17.4, -7), (18.4, -14)],
             [(7.4, -0.4), (9.6, -1.4), (11.6, -4.4), (12.4, -9.4), (11.2, -16.4)]),
        fin((1.8, -4, 2.2), (4.8, -7.4, 2.7), (8.2, -11.6, 1)), fin((-4, -3.2, 1.6), (-3.2, -7, 2.4), (-0.8, -10.6, 1)))
    following = goldfish(
        (46, 39.5), 0, 0.76,
        veil([(-1.6, 3.2), (-1.4, 6.4), (0, 9.4), (2.4, 12.2)], [(1.4, 3.6), (2.6, 7), (5, 10)], [(4.2, 2.4), (5, 4.8), (7.4, 7.8)], folds=3, **crest),
        veil([(4.6, 0.8), (7.4, 3), (10, 5), (12.2, 2.4), (14.6, -1.2), (16.4, -6)], [(5.6, 0.7), (8, 2), (10, 1.2), (11.8, -1.8), (13, -6.6)],
             [(5.6, -0.3), (7.4, -1.2), (8.8, -3.6), (9.2, -7), (8.4, -11.4)], folds=5),
        fin((1.4, -3, 1.8), (3.6, -5.4, 2.1), (6, -8.4, 1)), fin((-3, -2.4, 1.3), (-2.4, -5.2, 1.9), (-0.7, -8, 1)))
    foraging = goldfish(
        (99, 25.5), 26, 1,
        veil([(-3.8, 3), (-5.4, 8), (-4.8, 12.8), (-1.4, 17.6)], [(-1.4, 5), (-2.2, 8.6), (-1.4, 12), (0.6, 14.4)], [(1, 5.4), (0.8, 7.4), (1.2, 9.4), (2, 11)], folds=4, **crest),
        patch([(1.4, 12.6), (4.4, 8.2), (7.4, 4.6)], [(7.4, 4.6), (2, 2)]),
        veil([(6.2, 3), (9.6, 8.6), (14.2, 14.4), (17.6, 9.8), (21, 4.4), (23.2, -2)], [(6.6, 3.6), (10.4, 7), (14.2, 7), (17, 2.4), (18, -5)],
             [(7.4, 2.6), (10, 3), (12, 0.6), (13, -4.4), (11.8, -11)]),
        fin((-1.6, -4.4, 1.4), (0.2, -7.4, 2.3), (2.2, -10, 1.4)))
    begging = goldfish(
        (-94, waves(-94) - 6.8), -86, 0.92,
        veil([(3, 3.2), (8.4, -0.8), (13.6, -6.4)], [(3.4, -0.6), (6.6, -3.6), (9.8, -8)], [(2.6, -3.6), (4.4, -5.4), (6.4, -8.6)], folds=3, start=0.3, gap=0.8, fork=0),
        veil([(1.8, -6), (5.2, -9.6), (10, -13.4), (14.8, -18.2), (17.4, -24)], [(0.8, -7), (2.2, -11.4), (5, -16.6), (7.6, -22.4), (8.8, -30.6)],
             [(-0.8, -6.4), (-1.9, -11), (-2, -16.4), (-1, -22), (-0.4, -28.4)]),
        fin((-3.6, 2.8, 1.2), (-6.6, -0.4, 2.2), (-8.4, -4, 1.4)), fin((-3, -3, 2.4), (-5.2, -7, 2.2), (-6, -11.8, 1)))
    return join([cruising, following, foraging, begging])


def leaves():
    """The water weed, each leaf as (x, y, width). Its tip floats, goes under at x and runs by way of the points to its root."""
    def leaf(wide, x, *points):
        p = along([(x - 4.5, waves(x - 4.5) + 2), (x, waves(x) - 0.3), *points])
        return np.column_stack([p, wide * np.interp(np.linspace(0, 1, len(p)), [0, 0.12, 0.45, 0.8, 1], [0.8, 1.8, 2.5, 2.1, 1.4])])
    return [
        leaf(1, -7, (-0.2, 48.6), (9.4, 39.4), (17.8, 32), (24, 22.4), (27.2, 10)),
        leaf(0.88, 20, (24.8, 48), (25, 38), (23.8, 28), (22, 19), (22.6, 10)),
        leaf(0.92, 42.6, (48.8, 50.8), (56.6, 44.1), (64, 35), (68.2, 23), (67.6, 10)),
        leaf(0.9, 86.4, (95.6, 46.4), (100.2, 37.5), (101.8, 28.6), (104.4, 20), (109, 10)),
        leaf(1, 102.6, (112.4, 40.6), (120, 32.6), (126, 24.6), (127.6, 17.4), (126.4, 10)),
        leaf(0.92, -87.6, (-81.8, 47), (-78.4, 38), (-72, 28.6), (-65.8, 19), (-62.8, 10)),
        leaf(0.84, -74, (-69.4, 48), (-69, 38), (-70.4, 28), (-69.8, 19), (-67.4, 10)),
    ]


def plate(shape, deep, edge):
    """A flat drawing, `deep` mm thick, with all its edges broken."""
    shape = shape.simplify(0.02)
    rows = shape.to_polygons()
    ways = np.concatenate([np.roll(p, -1, 0) - np.roll(p, 1, 0) for p in rows])
    inwards = np.column_stack([-ways[:, 1], ways[:, 0]]) / np.linalg.norm(ways, axis=1)[:, None]
    near = cKDTree(np.concatenate(rows))

    def chamfer(v):  # of the four copies of the outline the outer two are drawn in
        k = np.rint(v[:, 2] / deep * 3).astype(int)
        xy = v[:, :2] + inwards[near.query(v[:, :2])[1]] * np.where(k % 3, 0, edge)[:, None]
        return np.column_stack([xy, np.array([0, edge, deep - edge, deep])[k]])

    return shape.extrude(deep, 2).warp_batch(chamfer)


def wrap(p, r):
    """From the flat drawing to a cylinder of radius r."""
    a = p[:, 0] / POND - np.pi / 2
    return np.column_stack([r * np.cos(a), r * np.sin(a), p[:, 1]])


def hung(shape, deep):
    """A flat drawing as a plate that stands close behind the paper."""
    def bend(v):
        outside = np.minimum(POND, wall(np.minimum(v[:, 1], BELLY)) - PAPER - NEAR)
        return wrap(v, outside - deep + v[:, 2])
    return plate(shape, deep, 0.2).refine_to_length(1.6).warp_batch(bend)


def bowl():
    z = np.unique(np.r_[np.linspace(FOOT, LIP, 50), [h + d for h in HOOPS for d in (-1.4, 0, 0.35, 0.6)]])
    hoops = LINE * sum(np.interp(z, [h - 1.4, h, h + 0.35, h + 0.6], [0, 1, 1, 0]) for h in HOOPS)
    low = float(wall(FOOT))
    foot = [(light.SWITCH, 0), (low - 1.9, 0), (low - 1.5, 0.4), (low - 1.5, FOOT - 1.4)]
    inside = [*zip(wall(z[::-1]) - PAPER, z[::-1]), (low - PAPER - 0.8, FLOOR), (light.SWITCH, FLOOR)]
    return revolve([*foot, *zip(wall(z) + hoops, z), *inside]) + ring(light.POCKET, light.POCKET + light.WALL, FLOOR - 0.1, FLOOR + 4)


def pad(r=10.0, slit=13):
    """Lily pad in the plane of the rim, at the front on the right. This is where the finger goes."""
    a = np.radians(np.linspace(slit, 360 - slit, 72))
    leaf = CrossSection.non_zero(np.r_[np.column_stack([r * np.cos(a), r * np.sin(a)]), [[0.12 * r, 0]]])
    soft = leaf.offset(-1.1, JoinType.Round, 2, 32).offset(1.1, JoinType.Round, 2, 32)
    return plate(soft, 1.4, 0.35).rotate([0, 0, 120]).translate([31, 0, TOP - 1.4]).rotate([0, 0, -50])


def rim():
    r, (inner, outer) = float(wall(LIP)), HOLD
    out = r + float(wall(LIP) - wall(LIP - RIM))  # goes on in the line of the wall
    band = revolve([(inner, LIP), (r - 0.3, LIP), (r, LIP + 0.3), (out + 0.4, TOP - 0.4), (out, TOP), (inner + 0.4, TOP), (inner, TOP - 0.4)])
    x = np.linspace(0, 2 * np.pi, 288, endpoint=False) * POND
    skirt = lambda r: np.stack([wrap(np.column_stack([x, y]), r) for y in (waves(x), np.full_like(x, LIP + 0.5))])
    weed = level(join(stroke(*p) for p in leaves()), ROOTS)
    return union([band, tube(skirt(outer), skirt(inner)), pad(), hung(shoal(), FISH), hung(weed, WEED)])


def sketch(bowl, rim):
    """For the small line drawing: bowl and rim in layers, light in the opening, and fish and weed as shadows on the wall."""
    lines = [("black", 0.75, wrap(p[::5], wall(p[::5, 1]) - 0.7)) for p in leaves()]
    for piece in shoal().decompose():
        edge, *holes = sorted(piece.to_polygons(), key=len, reverse=True)
        for eye in holes:  # a sheet has one edge, so the eye joins it by a cut
            d = np.linalg.norm(edge[:, None] - eye[None], axis=2)
            i, j = np.unravel_index(d.argmin(), d.shape)
            edge = np.r_[edge[:i + 1], eye[j:], eye[:j + 1], edge[i:]]
        lines.append(("black", 0, wrap(edge, wall(edge[:, 1]) - 0.2)))
    return {"solids": [("white", bowl), ("black", below(above(rim, LIP), TOP - 1)), ("white", cylinder(HOLD[0], TOP - 1, TOP))], "lines": lines}


def build():
    parts = [
        Part("bowl", "Bowl", "white", bowl(), note="Prints as it stands. Wherever the seam ends up, that side is the back."),
        Part("rim", "Rim with fish", "black", rim().rotate([180, 0, 0]).translate([0, 0, TOP]), [move(z=TOP, roll=180)], (0, 0, 66),
             "Prints upside down, so that the fish grow out of the rim. Give the thin leaves time to cool."),
    ]
    moves = [Move("Turn the rim", ("rim",), turn=-360), Move("Lift the rim off", ("rim",), shift=(0, 0, 72))]
    return Lamp("kingyo", "Goldfish", "金魚", parts, (0, 0, FLOOR + light.FLAME), moves, sketch(*(p.placed()[0] for p in parts)))
