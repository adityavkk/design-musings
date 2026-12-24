"""Warm Table: a kotatsu, the low table with a quilt between its frame and its top.

The quilt is not drawn. A flat sheet of eleven by eleven squares falls over the table in fall(), and its folds are where
the cloth itself wants them. Under it a cat lies around the light and holds it. By day one sees only the end of its tail.
When the light is on, the rest of it shows through the quilt, which has a few more printed lines there.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter, map_coordinates

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, box, cylinder, filled, flat, prism, revolve, rounded, solid, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
STEEP = 1.15  # steepest overhang, sideways over up (49 degrees)
FIT, SLIDE = 0.15, 0.4  # gaps per side: glued, only lying together

HIGH = light.TALL + 1.0  # underside of the table top; the tallest plastic flame ends just below it
TABLE = 30.9  # from the middle to the edge that the quilt falls over
TOP, ROUND, BOARD = 66.0, 9.0, 2.4  # the table top: its width, the radius of its corners, its thickness
OPEN = 58.0  # width of the opening under it, wide enough for a hand to fetch the light

SQUARE, COUNT = 14.4, 11  # the quilting: size of a square, squares along each side of the sheet
SEAM, PUFF = 1.4, 2.0  # thickness of the quilt at its seams, and how much more it has in the middle of a square
SIDE, TIP, BEND = 52.0, 63.5, 11.0  # the hem on the floor: from the middle to its sides and to its corners, and their radius
HELD = 54.0  # somebody has pulled the sides of the sheet straight: this far from the middle
SPARE = 0.7  # the sheet lies this much too high on the table; the board's weight, a flat cut, takes it off again
FINE = 6  # points of the falling sheet per square; the printed one has three times as many

HEAD, LOOK = 225, -68  # where the cat's head is, in degrees from the right, and where it looks: at whoever lifts the quilt
BACK = [(215, 27, 7.6), (192, 29, 9), (150, 30.2, 10), (105, 30.6, 10.7), (50, 31.6, 10.9), (0, 34, 11.6), (-30, 35.2, 12),
        (-54, 34, 11.4)]  # its body from the neck to the haunch: degrees, outer radius, height
TAIL = [(15, -24, 2), (9.4, -30.6, 1.6), (4.6, -38, 1.6), (3, -46.4, 1.6), (5, -55, 1.6), (10.4, -61.3, 1.6), (17, -64.1, 2.3),
        (22, -64, 5.6), (24, -62.7, 10.6), (25.5, -61.2, 15.4), (29.6, -60.6, 18.9)]  # a line through these points
THIN = 2.0  # half the thickness of the tail
DARK = 5 * LINE  # thickness of the quilt where the cat shows through it

FRUIT = -8.0, 6.0  # where the mandarin lies on the table
SEAT, SUNK, FAT = 5.5, 1.4, 8.9  # its radius at the table top, how deep it sits in it, how far it stands out of it


def smooth(x, a, b):
    """0 at a, 1 at b, soft at both ends."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(points, count):
    """A soft line through some points, as `count` points."""
    p = np.array(points, float)
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return make_interp_spline(way, p, 3)(np.linspace(0, way[-1], count))


def string(lumps):
    """Lumps with the space between neighbours filled."""
    return union([Manifold.batch_hull(pair) for pair in zip(lumps, lumps[1:])])


def grow(shape, d):
    """A flat shape made larger all round, or smaller, with round corners."""
    return shape.offset(d, JoinType.Round, 2, 48)


def finish(shape):
    """Fewer triangles, and a flat base again."""
    return shape.simplify(0.01).trim_by_plane([0, 0, 1], 0.005).translate([0, 0, -0.005])


def fall():
    """The sheet at rest, as a grid of points from its middle to one corner: a net of threads that keep their length."""
    m = 6  # rows beyond the two middle lines that mirror the others, so that the sheet is as stiff there as anywhere
    n = COUNT * FINE // 2 + 1 + m
    u = SQUARE / FINE * (np.mgrid[:n, :n].reshape(2, -1).T - m)  # the points on the flat sheet
    over = np.maximum(np.abs(u) - TABLE, 0)
    p = np.c_[np.clip(u, -TABLE, TABLE) + 0.8 * over, np.maximum(HIGH - SEAM + SPARE - 0.6 * np.hypot(*over.T), 0)]
    free = 1.0 * (np.hypot(*np.maximum(np.abs(u) - TABLE + 8, 0).T) > 8.01)  # the rest lies on the table and stays there
    for x, y in ((0, 1), (1, 0)):
        side = (u[:, y] > u.max() - 0.1) & (np.abs(u[:, x]) < 2.1 * SQUARE)
        p[side, x], p[side, y], p[side, 2], free[side] = u[side, x], HELD, 0, 0
    kinds = [(1, 0, 1), (0, 1, 1), (1, 1, 0.15), (1, -1, 0.15)]  # steps both ways and stiffness: the weave and its diagonals
    kinds += [(k * a, k * b, 0.8) for k in (2, 4, 6) for a, b in ((1, 0), (0, 1))]  # long threads, which make the sheet thick
    at, threads = np.arange(n * n).reshape(n, n), []
    for i, j, stiff in kinds:
        one = at[:n - i, max(-j, 0):n - max(j, 0)].ravel()
        go = (one // n // i if i else one % n // j) % 2  # in two goes, so that no point is pulled from both sides at once
        for f in (one[go == 0], one[go == 1]):
            t = f + i * n + j
            if max(i, j) > 1:  # no long threads across the edge of the table, where the sheet has to bend
                both = free[f] * free[t] > 0
                f, t = f[both], t[both]
            share = stiff / np.maximum(free[f] + free[t], 1)
            threads.append((f, t, np.hypot(*(u[f] - u[t]).T), share, free[f, None], free[t, None]))
    before = p
    for _ in range(400):
        p, before = p + free[:, None] * (0.95 * (p - before) - [0, 0, 0.1]), p  # the air slows it, its weight pulls
        for _ in range(6):
            for f, t, long, share, ff, ft in threads:
                way = p[t] - p[f]
                pull = (share * (1 - long / np.maximum(np.sqrt((way * way).sum(1)), 1e-9)))[:, None] * way
                p[f] += ff * pull
                p[t] -= ft * pull
            g = p.reshape(n, n, 3)
            g = (g + g.transpose(1, 0, 2)[..., [1, 0, 2]]) / 2
            g[..., 2] = np.maximum(g[..., 2], 0)
            g[m, :, 0] = g[:, m, 1] = 0
            g[:m] = g[2 * m:m:-1] * [-1, 1, 1]
            g[:, :m] = g[:, 2 * m:m:-1] * [1, -1, 1]
            p = g.reshape(-1, 3)
    return g[m:, m:]


def hem(x, y):
    """How far a place on the floor is inside the outline of the quilt, which is that of a cushion."""
    x, y = np.abs(x), np.abs(y)
    wide = SIDE + (TIP - SIDE) * smooth(np.minimum(x, y), 20, TIP) - BEND
    x, y = x - wide, y - wide
    return BEND - np.hypot(np.maximum(x, 0), np.maximum(y, 0)) - np.minimum(np.maximum(x, y), 0)


def outline():
    a, r = np.linspace(0, 2 * np.pi, 480, endpoint=False), np.linspace(SIDE - 1, 1.5 * TIP, 3000)
    r = r[(hem(np.outer(np.cos(a), r), np.outer(np.sin(a), r)) > 0).sum(1)]
    return flat(np.c_[r * np.cos(a), r * np.sin(a)])


def under(p):
    """Everything under a sheet, down to the floor."""
    n, p = len(p), p.reshape(-1, 3)
    g = np.arange(n * n).reshape(n, n)
    a, b, c, d = g[:-1, :-1].ravel(), g[1:, :-1].ravel(), g[1:, 1:].ravel(), g[:-1, 1:].ravel()
    other = (a // n < n // 2) != (a % n < n // 2)  # two of the four corners fold along the other diagonal of the squares
    rim = np.r_[g[:-1, 0], g[-1, :-1], g[:0:-1, -1], g[0, :0:-1]]
    low, mid = n * n + np.arange(len(rim)), np.full(len(rim), n * n + len(rim))
    rim_, low_ = np.roll(rim, -1), np.roll(low, -1)
    tris = np.r_[np.c_[a, b, np.where(other, d, c)], np.c_[np.where(other, b, a), c, d],
                 np.c_[rim, low, low_], np.c_[rim, low_, rim_], np.c_[low, mid, low_]]
    body = solid(np.r_[p, p[rim] * [1, 1, 0] - [0, 0, 1], [[0, 0, -1]]], tris)
    return body.trim_by_plane([0, 0, 1], 0).trim_by_plane([0, 0, -1], -HIGH)


def even(shape, count=48):
    """An outline as `count` even steps for each eighth of a turn, so that outlines above each other match."""
    p = max(shape.to_polygons(), key=len)
    p = np.roll(p, -int(np.argmax((p[:, 0] > 0) & (p[:, 1] >= 0) & (np.roll(p[:, 1], 1) < 0))), axis=0)
    start = p[:1] + (p[-1:] - p[:1]) * p[0, 1] / (p[0, 1] - p[-1, 1])  # exactly to the right of the middle
    p = np.r_[start, p, start]
    way = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    turn = np.maximum.accumulate(np.unwrap(np.arctan2(p[:, 1], p[:, 0])))
    marks = np.interp(np.pi / 4 * np.arange(9), turn, way)
    s = np.concatenate([np.linspace(a, b, count, endpoint=False) for a, b in zip(marks, marks[1:])])
    return np.c_[np.interp(s, way, p[:, 0]), np.interp(s, way, p[:, 1])]


def hollow(body):
    """The room under the quilt. Every layer leaves two printed lines of cloth, or more where the next one needs support."""
    last, room = HIGH, rounded(OPEN, OPEN, 8)
    rows = [np.insert(even(room), 2, z, 1) for z in (HIGH + 1, HIGH)]
    for z in np.r_[np.arange(HIGH - 1, 3.4, -1), np.arange(3, -0.1, -0.5)]:  # finer at the hem
        room = (grow(room, STEEP * (last - z)) ^ grow(body.slice(max(z, 0.02)), -PAPER)).simplify(0.01)
        last = z
        rows.append(np.insert(even(room), 2, z, 1))
    return filled(np.array([rows[-1] - [0, 0, 1], *rows[::-1]])).simplify(0.03)


def shadow():
    """The cat as the light draws it on the front of the quilt. Its haunch ends where the real tail comes out."""
    oval = lambda x, z, wide, high: CrossSection.circle(1, 72).scale([wide, high]).translate([x, z])
    paws, chest, head = oval(-30, 0, 9, 3.5), oval(-22, 0, 7.5, 18), oval(-24.5, 18, 7.8, 5.9)
    back, haunch = oval(-8, 0, 17, 10.5), oval(0, 0, 10.5, 13.5)
    body = grow(grow(paws + chest + head + back + haunch, 3.4), -3.4)  # soft where they meet
    ear = flat([(1, 3.6), (7.7, 0.6), (7, 10.6)])
    return grow(grow(body + (ear + ear.mirror([1, 0])).translate([-24.5, 18]), -0.6), 0.6)  # blunt tips, which print better


def quilt():
    p = fall()
    p = np.concatenate([p[:0:-1] * [-1, 1, 1], p])
    p = np.concatenate([p[:, :0:-1] * [1, -1, 1], p], 1)  # all four quarters
    p = gaussian_filter(p, (0.8, 0.8, 0), mode="nearest")
    at = np.mgrid[:3 * len(p) - 2, :3 * len(p) - 2] / 3
    p = np.stack([map_coordinates(p[..., i], at, order=3, mode="nearest") for i in range(3)], -1)
    edge = hem(p[..., 0], p[..., 1])
    tail = [(x, y) for x, y, z in curve(TAIL, 160) if z < 2]  # as far as it lies on the floor
    lift = (2 * THIN + 0.4) * np.exp(-(np.min([np.hypot(p[..., 0] - x, p[..., 1] - y) for x, y in tail], 0) / 4.5)**2)
    p[..., 2] = np.hypot(p[..., 2] * smooth(edge, 0, 14), lift)  # flat towards the hem, but over the tail
    out = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    out /= np.linalg.norm(out, axis=-1, keepdims=True)
    pressed = smooth(p[..., 2], HIGH - 6, HIGH)  # by the table top: the seams are less deep there
    across = at / FINE % 1  # place in a square of the quilting
    thick = SEAM + 0.8 * pressed + PUFF * (1 - np.abs(2 * across - 1)**2.4).prod(0) * smooth(edge, 1.5, 9)
    seam = LINE * np.clip(1.4 - np.minimum(across, 1 - across).min(0) * SQUARE / 1.2, 0, 1)  # one more line inside, dark when lit
    cloth, inner = (under(p + t[..., None] * out) for t in (thick, thick - seam * (1 - pressed)))
    foot, less = outline(), (1 - 1 / SIDE,) * 2
    cut = prism(foot, 0, 0.5) + foot.extrude(1, scale_top=less).translate([0, 0, 0.5]) + prism(foot.scale(less), 1.5, HIGH)
    way = cylinder(THIN + 0.5, -1, 1.5, seg=32) + Manifold.sphere(THIN + 0.5, 32).translate([0, 0, 1.5])
    body = cloth ^ cut
    behind = body.translate([0, DARK, 0])
    floor = grow(grow(behind.slice(2.5), -8), 8)
    behind = behind.trim_by_plane([0, 0, 1], 2.5) + prism(floor, -1, 2.5)  # upright at the hem, where the cloth lies too flat to print
    dark = shadow().extrude(80).rotate([90, 0, 0]) ^ (body - behind)
    return finish(body - hollow(inner ^ cut) + dark - string([way.translate([x, y, 0]) for x, y in tail[::4]]))


def loaf(x, y, w, h):
    """A rounded lump with a flat base: half its width and its height."""
    return Manifold.sphere(1, 32).scale([w, w, 0.58 * h]).translate([x, y, 0.42 * h])


def cat():
    turn, wide, high = curve([(a / 2, r, h) for a, r, h in BACK], 40).T
    turn, mid = np.radians(2 * turn), (light.POCKET - 0.6 + wide) / 2
    body = string([loaf(m * np.cos(t), m * np.sin(t), w - m, h) for m, t, w, h in zip(mid, turn, wide, high)])
    thick = np.interp(np.linspace(0, 1, 60), (0, 0.3, 1), (5.5, THIN, 0.85 * THIN))
    tail = string([Manifold.sphere(r, 24).translate(p.tolist()) for r, p in zip(thick, curve(TAIL, 60))])
    ear = Manifold.batch_hull([box(-2.4, 0.4, 0.8, 6.6, 6, 8.5), cylinder(0.5, 14.9, 15.3, seg=16).translate([-1.6, 5.6, 0])])
    head = union([Manifold.batch_hull([loaf(0, 0, 7.2, 11.2), loaf(2.6, 0, 5, 8)]), ear, ear.mirror([0, 1, 0])])
    place = move(27.6 * np.cos(np.radians(HEAD)), 27.6 * np.sin(np.radians(HEAD)), turn=LOOK)
    return finish((union([body, tail, head.transform(place[:3])]) - cylinder(light.POCKET, -1, 30)).trim_by_plane([0, 0, 1], 0))


def table_top():
    """Lies on its upper face. The mandarin sits in a cone, through which the light gets into it."""
    slab = lambda w, r, z0, z1: prism(rounded(w, w, r), z0, z1)
    plate = Manifold.batch_hull([slab(TOP - 1, ROUND - 0.5, 0, BOARD), slab(TOP, ROUND, 0.5, BOARD - 0.5)])
    ridge = slab(OPEN - 2 * SLIDE, 8 - SLIDE, 1, BOARD + 1.5) - slab(OPEN - 2 * SLIDE - 3.2, 6, 0, 9)
    seat = cylinder(SEAT + FIT + 0.1, -0.1, BOARD + 0.1, SEAT + FIT - BOARD - 0.1).translate([FRUIT[0], -FRUIT[1], 0])
    return plate + ridge - seat


def mandarin():
    """Lies on the rim of its dimple, where the stalk was. Ten lines inside are its segments; they show when it is lit."""
    z = np.r_[np.linspace(0, FAT, 20), FAT + SUNK]
    above, below = 7 * np.sqrt(1 - ((5.5 - z) / 6.8)**2), 7 * np.sqrt(1 - ((np.minimum(z, FAT) - 5.5) / 5.5)**2)
    r = np.where(z < 5.5, above, below) - np.maximum(z - FAT, 0)
    skin = lambda less, z0: revolve([(0, z0), *((a - less, b) for a, b in zip(r, z) if b >= z0), (r[-1] - less, 99), (0, 99)], 72)
    segments = around(box(2, 8, -LINE, LINE, 0, 99), 10) - skin(PAPER + 0.7, 2)
    a = np.pi / 5 * np.arange(10)
    star = flat(np.c_[np.cos(a), np.sin(a)] * np.where(np.arange(10) % 2, 0.9, 2)[:, None])
    stalk = cylinder(2.9, -0.01, 1, 2) + prism(star, 0, 3)
    return finish((skin(0, 0) - (skin(PAPER, 2) - segments) - stalk).trim_by_plane([0, 0, -1], -z[-1]))


def build():
    lid = move(z=HIGH + BOARD, roll=180)
    parts = [
        Part("cat", "Cat", "black", cat(), note="Prints as it lies. The light stands in the ring of its body.", bridge=1),
        Part("quilt", "Quilt", "white", quilt(), explode=(0, 0, 44), note="Prints as it stands, with nothing inside.", bridge=2),
        Part("table-top", "Table top", "black", table_top(), [lid], (0, 0, 70), "Prints upside down. The ridge keeps it over the opening."),
        Part("mandarin", "Mandarin", "white", mandarin(), [lid @ move(FRUIT[0], -FRUIT[1], -FAT)], (0, 0, 86),
             "Prints upside down and is glued into its seat.", bridge=1),
    ]
    moves = [Move("Lift the table top", ("table-top", "mandarin"), shift=(0, 0, 40)),
             Move("Look for the cat", ("quilt", "table-top", "mandarin"), shift=(0, 0, 70))]
    tail = curve(TAIL, 60)
    plug = cylinder(3.5, 0, 4.5).translate([3.2, -48, 0])  # shuts the tunnel of the tail, or the outlines would run on inside
    drawn = [("white", parts[1].solid + plug), *((p.colour, *p.placed()) for p in parts[2:])]  # does not give the cat away
    sketch = {"solids": drawn, "lines": [("black", THIN, tail[tail[:, 1] < -SIDE])]}
    return Lamp("kotatsu", "Warm Table", "炬燵", parts, (0, 0, light.FLAME), moves, sketch)
