"""Bar Curtain: half a paper lantern with a cloth hung over the cut, and under the cloth the legs of three guests.

By day nobody can say who sits there. The light throws their backs on the cloth, and the last guest has round ears.
The guests are flat. They are drawn from behind, the way you see them from the street: x to the right, z up.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType
from scipy.interpolate import CubicSpline

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, box, cylinder, prism, revolve, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow

# From front to back.
CLOTH = -24.4  # middle of the cloth, straight below the rail
EDGE = -23.2  # the two edges of the lantern. They stop the cloth before it touches anybody.
BACKS = -22.8  # of the guests, hardly more than 1 mm behind the cloth: the closer, the sharper their shadows
THICK = 3.0  # thickness of a guest
MIDDLE = -18.0  # of the round lantern: the cut runs just in front of it
COUNTER = -14.8  # its front
FLAME = 9.0  # the light stands as far back as it can

# From the table up.
FLOOR = 2.0  # thick enough for the slots that hold the guests
HEM = 26.0  # The counter ends at this height too. It hides the light, but the flame looks over it at the whole cloth.
HEART = FLOOR + light.FLAME  # middle of the flame
SEAM = 68.0  # above this the three widths of cloth hang together
TOP = 82.0  # of the cloth and of the lantern
RAIL = 87.6  # middle of the rail

ROUND = 50.0  # radius of the lantern
HALF = np.sqrt(ROUND**2 - (EDGE - MIDDLE) ** 2)  # half its width at the cut
HOOP = 4.1  # from hoop to hoop
BULGE = 0.45  # of the paper between two hoops
POST = 2.4  # thickness of the two edges
PANEL = 35.0  # one width of cloth
SLIT = 0.6  # so narrow that its flat top prints without help
FOLD = 1.4  # depth of the folds at the hem
ROD = 1.75  # radius of the rail
FLAT = 0.83 * ROD  # from its middle to the narrow side it is printed on
LOOPS = np.linspace(-43.4, 43.4, 5)  # the outer two sit next to the hooks, which keeps the cloth in the middle
SEAT = PANEL * (FLAME - BACKS) / (FLAME - CLOTH)  # from guest to guest, so that each shadow falls on the middle of its panel


def disc(x, z, r, seg=64):
    return CrossSection.circle(r, seg).translate((x, z))


def oblong(x0, x1, z0, z1):
    return CrossSection.square((x1 - x0, z1 - z0)).translate((x0, z0))


def join(*shapes):
    return CrossSection.batch_boolean(list(shapes), OpType.Add)


def grow(shape, d):
    return shape.offset(d, JoinType.Round, 2, 48)


def through(points, n):
    """Smooth line through points. Only the first two numbers of each are its place; a width may follow."""
    p = np.array(points, float)
    s = np.r_[0, np.cumsum(np.sqrt(np.hypot(*np.diff(p[:, :2], axis=0).T)))]
    return CubicSpline(s, p, bc_type="periodic" if (p[0] == p[-1]).all() else "not-a-knot")(np.linspace(0, s[-1], n))


def outline(*half):
    """Smooth outline, the same on both sides, from its right half listed from the top down."""
    points = [*((-x, z) for x, z in half if x), *half[::-1]]
    return CrossSection.non_zero(through([*points, points[0]], 160)[:-1])


def brush(*spots):
    """One stroke through (x, z, width)."""
    dots = [disc(x, z, w / 2) for x, z, w in through(spots, 24)]
    return join(*(CrossSection.batch_hull([a, b]) for a, b in zip(dots, dots[1:])))


def egg(x, z, w, h, turn):
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    return CrossSection([np.c_[w / 2 * np.cos(a) * (1 + 0.1 * np.sin(a)), h / 2 * np.sin(a)]]).rotate(turn).translate((x, z))


def seated(body, turn, *rest):
    """An upper body, softened at its inner corners and tipped by some degrees, on the stool that all three have."""
    foot = join(oblong(-4.2, 4.2, FLOOR + 0.2, 3.2), oblong(-2.9, 2.9, 0.4, 3))  # it covers its slot in the floor
    stool = join(grow(oblong(-7.7, 7.7, 22.7, 23.3), 1.1), oblong(-1.2, 1.2, 1, 23), foot)
    body = grow(grow(body, 1.3), -1.3).translate((0, -24)).rotate(turn).translate((0, 24))
    return join(grow(grow(join(body, stool), 0.3), -0.3), *rest)


def man():
    back = outline((0, 51), (3.3, 50.2), (5.9, 48.1), (9.2, 46.6), (11.4, 42.8), (11.9, 36.4), (11.2, 32), (8.8, 29.2), (7.9, 26), (6.4, 23.8), (0, 23.4))
    head = join(egg(2.3, 56.3, 10.6, 13, -7.5), egg(-3, 55.4, 2.8, 4, 9.5), egg(7.6, 54.3, 2.8, 4, -24.5))  # with crisp corners at the ears
    legs = [brush((s * 4.4, 22, 4.3), (s * 6, 14, 3.9), (s * 7.2, 5, 3.4)) for s in (-1, 1)]
    shoes = [brush((s * 7.4, 3.6, 4), (s * 8.4, 3.2, 4)) ^ oblong(-20, 20, FLOOR + 0.3, 9) for s in (-1, 1)]
    return seated(join(back, brush((0, 46, 7), (0.9, 53, 6.8))), -2.5, head, *legs, *shoes)


def woman():
    back = outline((0, 50), (1.9, 49.4), (3.6, 47.4), (6.4, 45.6), (8.4, 41.8), (8.8, 36.4), (8.2, 32), (6.9, 29.4), (7.2, 26.4), (6, 23.8), (0, 23.4))
    head = join(egg(-0.6, 55.8, 9.2, 11.4, 5), disc(0.6, 63.2, 2.9))
    legs = [brush((x, 22, 2.9), (x - 0.5, 16.5, 2.8), (x - 2.4, 8.6, 1.7)) for x in (-6.4, -2.9)]
    shoes = [brush((x - 2.5, 7.8, 2), (x - 4.6, 5.8, 1.5)) for x in (-6.4, -2.9)]
    return seated(join(back, brush((0, 46, 3.8), (-0.6, 52, 3.6)), head), 2, *legs, *shoes)


def raccoon_dog():
    """No neck, broad cheeks, small ears far apart, and legs too short for the stool. He sits up very straight."""
    back = outline((0, 50), (5.6, 48.6), (8.2, 44), (10.2, 37), (11.2, 31.4), (10.2, 26.6), (6.8, 24), (0, 23.4))
    head = outline((0, 58.2), (4.4, 57.8), (7.8, 55.6), (9.8, 52.4), (11.4, 49.2), (9.8, 47.4), (5.2, 46.8), (0, 46.6))
    ears = [brush((s * 7, 55.2, 4.6), (s * 7.8, 57, 4.2)) for s in (-1, 1)]
    legs = [brush((s * 4.5, 22, 4.5), (s * 4.6, 16, 4.4), (s * 4.8, 11.4, 3.8)) for s in (-1, 1)]
    paws = [brush((s * 4.8, 9.9, 4), (s * 6, 9.5, 3.6)) for s in (-1, 1)]
    tail = brush((-6.4, 25.6, 3.2), (-10.4, 22.4, 4), (-12.8, 16.6, 5.4), (-14.2, 10.6, 6.6), (-16.4, 7.4, 5.4))
    return seated(join(back, head), 0, *ears, *legs, *paws, tail)


def along(shape, x0, x1):
    """Something drawn from the side, in (y, z), and drawn out from x0 to x1."""
    return shape.extrude(x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def guest(shape, x):
    """A guest lying on his back on the bed, and his place in the lamp. Above the hem his edges follow the rays of the
    light, so that nothing but his outline draws the shadow. His knees hook over the counter and keep him upright."""
    flat = grow(grow(grow(shape, -0.3), 0.6), -0.3).scale((-1, 1)).translate((-x, -HEART))  # the light is at (0, 0)
    far, bar = 1 - THICK / (FLAME - BACKS), COUNTER - BACKS
    body = flat.extrude(THICK) ^ (flat.extrude(THICK, 0, 0, (far, far)) + box(-99, 99, -HEART, HEM - 1 - HEART, 0, THICK))
    knee = CrossSection.non_zero(np.array([(-1.2, 2.8), (-1.2, bar - 0.25), (0.1, bar - 0.25), (0.1, bar + 1), (-1.7, bar + 2.8),
                                           (-1.7, bar + 3.2), (1.8, bar + 3.2), (1.8, 2.8)]) + [HEM, 0])
    # The knees sit a little nearer to the light than the stool, so that his back hides them.
    knees = [along(knee, 0.09 * x + s - 1.4, 0.09 * x + s + 1.4) for s in (-2.8, 2.8)]
    return union([body.translate([x, HEART, 0]), *knees]), [move(x, BACKS, 0, roll=90, turn=180)]


def ground():
    """The half round floor with a strip of street in front."""
    street = oblong(1.5 - HALF, HALF - 1.5, CLOTH + 0.3, EDGE + 2)
    return join(disc(0, MIDDLE, ROUND, 180) ^ oblong(-99, 99, EDGE, 99), grow(street, 1.5))


def lantern():
    z = np.linspace(0, TOP, 5 * round(TOP / HOOP) + 1)
    r = ROUND + BULGE * np.abs(np.sin(np.pi * z / HOOP))
    rim = np.where(z > TOP - 1, LINE, 0)
    wall = revolve([*zip(r + rim, z), *zip(r[::-1] - PAPER, z[::-1])], 180)
    return wall.translate([0, MIDDLE, 0]).trim_by_plane([0, 1, 0], EDGE)


def stall():
    foot = Manifold.batch_hull([prism(grow(ground(), -0.4), 0, 0.1), prism(ground(), 0.4, FLOOR)])
    counter = prism(ground() ^ oblong(-99, 99, COUNTER, COUNTER + PAPER), 0, HEM)
    # Each edge of the lantern is a post that ends in a hook for the rail.
    hook = CrossSection.batch_hull([disc(CLOTH, RAIL, ROD + 1.7), oblong(EDGE, EDGE + POST, TOP - 0.2, TOP + 1)]) ^ oblong(-99, 0, 0, RAIL + 1.2)
    hook -= join(disc(CLOTH, RAIL, ROD + 0.2), oblong(-99, CLOTH + ROD + 0.2, RAIL, 99))
    post = join(oblong(EDGE, EDGE + POST, 0, TOP), hook)
    posts = [along(post, x, x + POST) for x in (-HALF - 0.2, HALF + 0.2 - POST)]
    slots = [box(x - 3.2, x + 3.2, BACKS - 0.25, BACKS + THICK + 0.25, -1, 9) for x in (-SEAT, 0, SEAT)]
    hole = cylinder(light.SWITCH, -1, 9).translate([0, FLAME, 0])
    return union([foot, lantern(), counter, *posts]) - union([hole, *slots]) + light.cup(0, FLOOR).translate([0, FLAME, 0])


def cloth():
    """Three widths of cloth, sewn together at the top. The folds swell outwards only, away from the guests."""
    wide, high = PANEL - SLIT, SEAM - HEM
    x = np.linspace(0, wide, 60)
    fold = lambda x: FOLD * (1 - np.cos(5 * np.pi * x / wide)) / 2  # two and a half, so at a slit one edge stands in front of the other
    ease = lambda v: np.c_[v[:, 0], v[:, 1] + fold(v[:, 0]) * (1 - np.maximum(1 - v[:, 2] / high, 0) ** 1.5), v[:, 2]]  # they fade out upwards
    sheet = CrossSection.non_zero(np.r_[np.c_[x, -LINE - fold(x)], np.c_[x, LINE - fold(x)][::-1]])
    width = sheet.extrude(high, 14).warp_batch(ease) + sheet.translate((0, -LINE)).extrude(1.4).warp_batch(ease)  # with its hem
    end = 1.5 * PANEL - SLIT / 2
    return union([width.translate([x, CLOTH, HEM]) for x in (-end, -end + PANEL, -end + 2 * PANEL)] + [box(-end, end, CLOTH - LINE, CLOTH + LINE, SEAM, TOP)])


def curtain():
    """The cloth with its loops. They hang on the rail, so all their play lies below it, and close like a gable to print well."""
    r, low, end, soft = ROD + 0.35 + PAPER, RAIL - 0.45, 3.0, 0.25
    peak = low + r / np.cos(np.radians(42))
    band = CrossSection.batch_hull([disc(CLOTH, low, r), disc(CLOTH, peak, 0.01), oblong(CLOTH - LINE, CLOTH + LINE, TOP - 0.4, TOP)])
    hole = band.offset(-PAPER, JoinType.Miter)
    band ^= oblong(-99, 0, 0, peak - 0.5)
    outside = Manifold.batch_hull([along(band, soft - end, end - soft), along(grow(band, -soft), -end, end)])
    flare = Manifold.batch_hull([along(hole, end - soft - 0.01, end - soft), along(grow(hole, soft), end, end + 0.01)])
    loop = outside - union([along(hole, -end, end), flare, flare.mirror([1, 0, 0])])
    return union([cloth(), *(loop.translate([x, 0, 0]) for x in LOOPS)])


def rail():
    return above(Manifold.batch_hull([along(disc(0, FLAT, r), -x, x) for r, x in ((ROD, 61.5), (ROD - 0.5, 62))]), 0)


def sketch(parts):
    """For the small line drawing: the guests only below the hem, and half rounds within half rounds as seen from above."""
    shell, *guests = (p.placed()[0] for p in parts[:4])
    room = ground() ^ oblong(-99, 99, COUNTER, 99)
    nest = [("white", prism(grow(grow(room, -d - 4), 4), z, z + 3)) for d, z in ((4, 4), (9, 8), (13, 12), (17, 16))]
    solids = [("white", below(shell, TOP + 1)), *nest, ("white", cloth()), *(("black", below(m, HEM - 1)) for m in guests)]
    loops = [("white", 3.0, [(x, CLOTH - ROD - 1, TOP), (x, CLOTH - ROD - 1, RAIL + 1)]) for x in LOOPS]
    return {"solids": [*solids, ("black", rail().translate([0, CLOTH, RAIL - FLAT]))], "lines": loops}


def build():
    up = (0, 0, 82)
    parts = [
        Part("stall", "Stall", "white", stall(), note="Prints as it stands, and all its walls are upright."),
        Part("bald-man", "Bald man", "black", *guest(man(), -SEAT), up, "Prints lying on his back. The slanted edges follow the rays of the light."),
        Part("woman-with-bun", "Woman with a bun", "black", *guest(woman(), 0), up, "Prints lying on her back. Her knees hook over the counter."),
        Part("last-guest", "Last guest", "black", *guest(raccoon_dog(), SEAT), up, "Prints lying on his back. The left slot is no use to him, his tail would hit the wall."),
        Part("curtain", "Curtain", "white", curtain().translate([0, 0, -HEM]), [move(z=HEM)], (0, -60, 0), "Prints standing on its hem, with a wide brim."),
        Part("rail", "Rail", "black", rail(), [move(y=CLOTH, z=RAIL - FLAT)], (0, -60, 10), "Prints lying on its flat side, and a brim keeps it there."),
    ]
    moves = [Move("Lift the curtain", ("curtain",), turn=-75, axis=(1, 0, 0), pivot=(0, CLOTH, RAIL)),
             Move("Send the last guest home", ("last-guest",), shift=(0, 6, 90))]
    return Lamp("noren", "Bar Curtain", "暖簾", parts, (0, FLAME, HEART), moves, sketch(parts))
