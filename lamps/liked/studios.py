"""Indian studios that make their own."""
from kit import Manifold, Sketch, above, below, filled, loop, np, turned


def at(r, angle, z):
    """A point at this distance from the axis; 0 degrees is right, 270 is the front."""
    return r * np.cos(np.radians(angle)), r * np.sin(np.radians(angle)), z


def dot(x, y, z):
    """A small ball: a line that is almost a point."""
    return [(x, y, z), (x, y, z + 0.1)]


def soft(points):
    """The same line with its corners cut twice, so that it bends."""
    p = np.asarray(points, float)
    for _ in range(2):
        p = np.r_[p[:1], np.stack([0.75 * p[:-1] + 0.25 * p[1:], 0.25 * p[:-1] + 0.75 * p[1:]], 1).reshape(-1, p.shape[1]), p[-1:]]
    return p


def globes(*places):
    """White balls (radius, x, y, z), as solids and lines. A ball of few layers looks like a barrel, so only its middle is
    cut into layers, and a disc just behind it draws the round outline."""
    solids = [below(above(Manifold.sphere(r - 0.7, 4 * round(1 + r / 3.5)), 2.6 - r), r - 2.6).translate(p) for r, *p in places]
    return [("white", s) for s in solids], [("white", (r + 0.6) / 0.95, dot(x, y + 0.8, z - 0.2)) for r, x, y, z in places]


def delhi_brass():
    """A clear glass bell and bowl above and below a pierced brass band, three candle bulbs, and an openwork drop."""
    bell = [(5.2, 116), (7, 110.8), (9.2, 104.8), (11.2, 98.7), (14.6, 92.7), (19.4, 87.4), (24, 84), (24.8, 80.6), (22, 78.6), (20.4, 78)]
    bowl = [(20.4, 62.4), (24.4, 61.6), (24.8, 56.6), (22.6, 50.4), (18.6, 44.8), (13.6, 39.8), (8.4, 36.4), (4.6, 35)]
    ribs = [soft([at(r, a, z) for r, z in glass]) for glass, angles in ((bell, (0, 180, 240, 300)), (bowl, (0, 180))) for a in angles]
    lines = [("pale", 0.5, p) for p in [*ribs, loop(24.8, z=81.6, upright=False)]]
    # The band is open at the top: a white disc shows the light in it, and the rod runs down through it.
    band = turned((21.6, 61.5), (21.6, 77.2), seg=24) - turned((30, 65.3), (30, 74.9), seg=24)
    lattice, light = turned((20.5, 65.3), (20.5, 74.9), seg=24), turned((19.6, 77.3), (19.6, 79.6), seg=24)
    lines += [("black", 0.55, [at(20.8, a, 65.4), at(20.8, a + d, 75)]) for a in range(0, 360, 20) for d in (-20, 20)]
    cap = turned((5.6, 115), (5.6, 119.6), (1.6, 120.6), seg=12)
    finial = turned((0.8, 20.6), (2.4, 24), (1.2, 27), (3.2, 29.4), (5.4, 31.6), (5.4, 35.6), seg=12)
    lines += [("black", 0.8, [(0, -0.6, low), (0, -0.6, high)]) for low, high in ((71.5, 116), (125, 128), (132.5, 134.2))]  # the rod and the chain
    lines += [("black", 0.5, loop(1) * [w, 1, h] + [0, 0, z]) for w, h, z in ((2.5, 2.5, 122.9), (1.6, 2.8, 130.2))]
    bulbs = []
    for x, y, _ in (at(10.5, a, 0) for a in (85, 205, 325)):
        lines.append(("black", 0.8, soft([(0, 0, 36), (0, 0, 40), (x * 0.6, y * 0.6, 41), (x, y, 42), (x, y, 46)])))
        lines.append(("black", 2, [(x, y, 46), (x, y, 48)]))
        bulbs.append(("white", turned((2, 48.5), (3.1, 50.5), (2.7, 53.5), (0.8, 57.5), seg=10).translate([x, y, 0])))
    drop = [(0, 21.5), (0.9, 19.6), (2.8, 18.4), (4, 16.4), (3.6, 15.4), (5.6, 14.4), (6.6, 11.8), (6, 9.2), (4.2, 8), (4.9, 6.2), (4, 4.2), (2.4, 3.6), (1.6, 1.8), (0, 0)]
    lines.append(("black", 0, [(x, 0, z) for x, z in drop + [(-x, z) for x, z in drop[-2:0:-1]]]))
    for x, z, w, h, lean in ((0, 9.6, 1.2, 4.8, 0), (-3.7, 11.2, 1.3, 2.7, 0.5), (3.7, 11.2, 1.3, 2.7, -0.5), (0, 17.4, 1.3, 1.6, 0)):  # its openings
        lines.append(("pale", 0, [(x + w * np.cos(a) + lean * h * np.sin(a), -0.2, z + h * np.sin(a)) for a in np.radians(range(0, 360, 45))]))
    solids = [("black", band + cap + finial), ("white", lattice), ("white", light), *bulbs]
    return Sketch("delhi-brass", solids, lines, flame=(0, 0, 60), turn=0, hangs=True)


def nara_livin():
    """A half ball on a thin stem of pointed beads, with a round foot."""
    a = np.radians(np.linspace(0, 74, 9))
    dome = turned(*zip(21.5 * np.cos(a), 80 + 20 * np.sin(a)), (5.7, 100), seg=24)
    foot, collar = turned((16.5, 0), (16.5, 6), (16, 6.6), seg=24), turned((5.2, 63), (5.2, 67.5), seg=16)
    bulb = turned((4.4, 67.6), (6.4, 71.5), (6.4, 80), seg=16)
    # The beads are a zigzag card, three times across the axis.
    half = [(0.5 if i % 2 else 3.2, 6.5 + 4.4 * i) for i in range(14)]
    lines = [("black", 0, [at(r, turn, z) for r, z in half + [(-r, z) for r, z in half[::-1]]]) for turn in (0, 60, 120)]
    return Sketch("nara-livin", [("black", dome + foot + collar), ("white", bulb)], lines, flame=(0, 0, 74), turn=0)


def bc_3200():
    """Four pebbles of metal, each smaller than the one below, and a glass ball on top."""
    body, a = turned((7.5, 60), (7.5, 74.4), seg=16), np.radians(np.linspace(-90, 90, 19))
    edges, b = [], np.radians(np.linspace(206, 334, 15))
    for r, middle, low, high in ((26.5, 11.5, 14, 11.8), (23.5, 31.8, 10.2, 10.2), (19.8, 49.8, 8.8, 8.8), (16, 65.2, 7.4, 7.4)):
        body += turned(*zip(r * np.cos(a), middle + np.where(a < 0, low, high) * np.sin(a)), seg=18)
        # A light line where the eye sees one pebble end and the next one begin. The lowest needs none.
        slope = (low / r) ** 2 / np.tan(np.radians(15))
        y = np.sin(b) / np.hypot(1 / r, slope / low)
        edges.append(("pale", 0.5, np.stack([r * np.cos(b), y, middle + slope * y], -1)))
    glass, disc = globes((13, 0, 0, 87.8))
    return Sketch("3200-bc", [("black", above(body, 0)), *glass], edges[1:] + disc, flame=(0, 0, 88), turn=0)


def ek_kalakaar():
    """A totem of turned discs and bowls on a round pot, with two rings of brass beads and a ball of marble on top."""
    radii = [9, 9.4, 10, 10.8, 11.8, 14, 16, 17.6, 18.8, 19.6, 20, 19.8, 18.8, 16.6, 12.6,  # from the ground up, about one for each layer: the pot
             8.6, 8.6, 15, 16.4, 16, 13.6, 10.6, 8.2, 7, 5.6, 7.4, 9.2, 10.4,  # its neck, a disc, a bowl
             5, 7.4, 5, 7.2, 5, 7, 5, 13.6, 12, 13, 14.6, 14, 10.6, 11, 6.4, 3.6, 3.6, 11, 8.6, 10.8, 5.4, 6.2]  # ribs, a spool, a second bowl
    step = 134.4 / 55
    body = turned(*[(r, 0.3 + step * (i + d)) for i, r in enumerate(radii) for d in (-0.45, 0.45)], seg=12)
    beads = [("pale", 1.5, dot(*at(r, a, z))) for r, z, angles in ((11.6, 52.4, range(204, 340, 33)), (15.6, 93.2, range(192, 350, 26))) for a in angles]
    marble, disc = globes((7, 0, 0, 129.4))
    return Sketch("ek-kalakaar", [("black", body), *marble], beads + disc, flame=(0, 0, 129), turn=0)


def manuhita():
    """A white ball under a wide metal cap with a flat top and a straight rim, lit through the gap between them."""
    cap = turned((34.5, 44), (34.5, 48.4), (33.4, 48.6), (24, 66), (11, 66.1), (11, 67.8), seg=22)
    globe = below(above(Manifold.sphere(27, 22).translate([0, 0, 24.6]), 0), 45)
    rim = ("pale", 0.5, loop(34.6, z=47.9, upright=False))
    # The flame lies above the lamp, so that the light is strongest at the gap and fades down over the ball.
    return Sketch("manuhita", [("black", cap), ("white", globe)], [rim], flame=(0, 0, 74), turn=0)


def nitush_aroosh():
    """A tall cone of crumpled steel with small glass balls along its upper half and a large one on its tip."""
    heights, wide = np.array([0, 13, 27, 41, 55, 69, 83, 97, 112]), lambda z: 12.8 - 8.6 * (z / 112) ** 0.9
    i, k = np.meshgrid(range(9), range(10), indexing="ij")
    angle, r = np.radians(36 * k - 18 * i), wide(heights)[i] * (1 + 0.2 * np.random.default_rng(5).uniform(-1, 1, i.shape))
    cone = filled(np.stack([r * np.cos(angle), r * np.sin(angle), heights[i]], -1))
    # Light on the folds: bent leaves on the cone. Angle and height of the middle, half the length, half the width, bend.
    lines, along, side = [], np.array([-1, -0.4, 0.4, 1, 0.4, -0.4]), np.array([0, 1, 1, 0, -1, -1])
    for a, z, h, w, bend in ((302, 11, 9.5, 1.9, 1.5), (287, 26, 8.5, 1.4, -1.5), (303, 39, 8, 1.6, 1.3), (289, 52, 7, 1.1, -1.1), (228, 14, 10, 1, -1.3),
                             (237, 34, 10, 1, 1.3), (262, 8, 4.5, 0.7, 0.6), (225, 53, 6, 0.7, -0.8), (282, 98, 7, 0.7, 0.6), (268, 74, 5, 0.7, -0.6)):
        high, across = z + h * along, bend * np.sin(0.8 * np.pi * along) + w * side
        lines.append(("pale", 0, np.stack(at(wide(high), a + np.degrees(across / wide(high)), high), -1)))
    for z, a, r in ((108, 0, 4), (101, 185, 4.2), (94, 340, 4), (88, 262, 4.6), (79, 300, 4.2), (76, 190, 4.2), (71, 5, 3.8), (62, 250, 4.4)):
        d = wide(z) + 0.7 * r
        lines.append(("white", r, dot(*at(d, a, z))))
        if abs(np.cos(np.radians(a))) > 0.6:
            lines.append(("black", 1.8, dot(*at(d + r, a + 8, z - 3.4))))
    lines += [("white", 3.6, dot(10.6, 0, 127)), ("white", 2.8, dot(-10, 0, 113)), ("black", 1.6, dot(-13.4, 0, 115.6))]
    top, disc = globes((8.4, 0, 0, 119))
    return Sketch("nitush-aroosh", [("black", cone), *top], lines + disc, flame=(0, 0, 96), turn=0)


def one_o_one():
    """A shallow smiling bar on two wires, with five white balls and two fringes of fine chain."""
    def bar(x):
        return 28 + 22 * (abs(x) / 50) ** 2

    lines = [("black", 1.4, [(x, 0, bar(x)) for x in xs]) for xs in (np.linspace(-38.8, 38.8, 21), (-50.3, -53))]
    lines += [("pale", 0.5, [(x, 0, bar(x) + 1), (x, 0, 78)]) for x in (-36, 36.6)]
    lines += [("black", 1.9, dot(x, 0, bar(x) + d)) for x, d in ((-38, -3.4), (-15, 0), (2, 3.4), (38.5, -3.4))]
    for x0, x1 in ((-32, -11), (12, 22.8)):  # a fringe is a dark curtain with a ragged edge and light stripes
        xs = np.linspace(x0, x1, round((x1 - x0) / 1.8) + 1)
        ends = [(x, 1.5, bar(x) - 27 + 2.4 * np.sin(2.4 * x)) for x in xs]
        lines.append(("black", 0, [(x1, 1.5, bar(x1) - 3.5), (x0, 1.5, bar(x0) - 3.5), *ends]))
        lines += [("pale", 0.5, [(x, 1.5, bar(x) - 6), (x, 1.5, bar(x) - 25)]) for x in xs[1:-1]]
        lines += [("black", 0.6, [(x, 0, bar(x)), (x, 0, bar(x) - 4)]) for x in (x0, x1)]
    balls, discs = globes((6, -45, -2.5, bar(45)), (6, -22, 0, bar(22) + 7.6), (6, 3, 0, bar(3) - 7.6), (6, 29, 4, bar(29) + 1), (6, 45, -2.5, bar(45)))
    return Sketch("one-o-one", balls, lines + discs, flame=(0, 0, 36), turn=0, hangs=True)


SKETCHES = [delhi_brass, nara_livin, bc_3200, ek_kalakaar, manuhita, nitush_aroosh, one_o_one]
