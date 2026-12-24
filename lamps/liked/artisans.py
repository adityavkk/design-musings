"""Lamps by Indian makers and artisans."""
from kit import Sketch, box, cylinder, filled, flat, loop, np, prism, rounded

# Directions around a turned body, in degrees as the viewer sees them: 0 is right, 270 is the front. The eye sees an
# outline bend most at the far left and right, so most points are there. The back needs them only where a top shows.
ROUND = (0, 16, 38, 64, 90, 116, 142, 164, 180, 196, 218, 244, 270, 296, 322, 344)
FRONT = (0, 90, 180, 201, 232, 270, 308, 339)
BALL = (0, 24, 60, 120, 156, 180, 203, 235, 270, 305, 337)


def spun(*profile, turn=28, x=0.0, y=0.0, sides=FRONT):
    """A turned body from (radius, height) points, with few points in each layer."""
    a, p = np.radians(np.array(sides) - turn), np.array(profile, float)
    r = p[:, :1]
    return filled(np.stack([x + r * np.cos(a), y + r * np.sin(a), np.broadcast_to(p[:, 1:], (len(p), len(a)))], -1))


def behind(w, h, z, turn, x=0.0, colour="white"):
    """An oval sheet that faces the viewer, for the outline of a round body: its layers alone would show as steps. It
    stands a little behind the middle, so that the layers cover it, and lower, so that it is seen at the same place."""
    a, t, back = np.radians(np.linspace(0, 360, 21)), np.radians(turn), 0.3 * w
    across, up = w * np.cos(a), h / 0.966 * np.sin(a) - 0.266 * back
    return colour, 0, np.stack([x + across * np.cos(t) + back * np.sin(t), back * np.cos(t) - across * np.sin(t), z + up], -1)


def globe(r, z, turn, x=0.0):
    """A ball and the sheet behind it. The ball is a little flatter, so that its last layers stay inside the outline."""
    ball = [((r - 0.3) * np.sin(b), z - (r - 1.4) * np.cos(b)) for b in np.linspace(0.35, np.pi - 0.35, 19)]
    return spun(*ball, turn=turn, x=x, sides=BALL), behind(r, r, z, turn, x)


def upright(shape, y0, y1):
    """A solid from its outline as seen from the front, between two depths."""
    return prism(shape, -y1, -y0).rotate([90, 0, 0])


def near(step, turn, first=270.0):
    """Directions, in radians, every so many degrees around a body, without those that stay out of sight on its far side."""
    a = np.radians(first - turn + np.arange(0, 360, step))
    return a[np.sin(a + np.radians(turn)) < 0.12]


def rib(a, profile, x=0.0, y=0.0):
    """Points up the side of a turned body in direction a, from (radius, height) points."""
    return [(x + (r + 0.3) * np.cos(a), y + (r + 0.3) * np.sin(a), z) for r, z in profile]


def soft(points):
    """A closed outline with its corners cut off."""
    p = np.array(points, float)
    q = np.roll(p, -1, 0)
    return np.stack([0.75 * p + 0.25 * q, 0.25 * p + 0.75 * q], 1).reshape(-1, 2)


def parabola():
    """A very narrow upright arch with a globe on its crown; tiles run up the inside of one leg and the outside of the other."""
    arch = lambda r, z: np.array([(-r, z), *loop(r, z=103, start=180, stop=0, steps=12)[:, [0, 2]], (r, z)])
    wood = upright(flat(arch(12, 0)[::-1]), -6.6, 6.6) - upright(flat(arch(6.8, 3.2)[::-1]), -7, 7)
    tiles = [("pale", 1.1, [(x, -4.6, z), (x, 4.6, z)]) for x, top in ((-6.5, 94), (12.3, 70)) for z in np.arange(6, top, 3.6)]
    edges = [("pale", 0.5, [(x, -6.8, z) for x, z in arch(r, z)]) for r, z in ((12, 1), (6.8, 4))]
    ball, outline = globe(9.8, 125.8, -31)
    return Sketch("parabola", [("black", wood + cylinder(5.6, 113, 118.2, seg=10)), ("white", ball)], [outline, *tiles, *edges],
                  flame=(0, 0, 126), turn=-31)


def frond(a, reach, up, down, z, wide=2.0):
    """A leaf, as the edge of a sheet: it leaves the trunk in direction a, rises and droops."""
    t = np.r_[np.linspace(0, 1, 7), np.linspace(1, 0, 7)[1:-1]]
    side = np.where(np.arange(12) < 7, 1, -1) * wide * np.sin(np.pi * t ** 1.1) ** 0.8
    r, h, a = 1.5 + (reach - 1.5) * t, z + up * t - down * t ** 2, np.radians(a - 28)
    return ("black", 0, np.stack([r * np.cos(a) - side * np.sin(a) * 0.8, r * np.sin(a) + side * np.cos(a) * 0.8, h + side * 0.7], -1))


def royal_palm():
    """A slim palm trunk cut in diamonds on a turned foot, three tiers of arching leaves, and a white cone shade above them."""
    foot = [(10.5, 0), (10.5, 5), (8, 6.2), (4.6, 8.6), (2.8, 10), (4.6, 11.6), (4.6, 13), (3, 13.7), (5.6, 14.7), (7.2, 16.4), (7.4, 17.6), (7, 18.8), (5.4, 20), (3.4, 21)]
    bark = [(4.2, 21), (5, 30), (5.2, 38), (4.8, 46), (4.2, 53)]
    stand = spun(*foot, *bark, (2.4, 55), (2.4, 57), (4.2, 58.6), (4.2, 61))
    z = np.linspace(21.5, 52.5, 14)
    r = np.interp(z, [h for _, h in bark], [r for r, _ in bark]) + 0.3
    cuts = []
    for a, twist in [(a, s) for s in (4.6, -4.6) for a in np.radians(range(0, 360, 60))]:
        b = a + twist * (z - z[0]) / 31
        p = np.stack([r * np.cos(b), r * np.sin(b), z], -1)[np.sin(b + np.radians(28)) < 0.3]  # only what one sees
        cuts += [("pale", 0.45, p)] if len(p) > 1 else []
    leaves = [frond(a, 16.5, 22, 12, 62) for a in (2, 178)] + [frond(a, 18.5, 13, 14.5, 60.5) for a in (348, 192, 35, 145)]
    leaves += [frond(a, 17, 4.5, 15, 59.5) for a in (335, 205, 290, 240)]
    return Sketch("royal-palm", [("black", stand), ("white", spun((23.5, 82), (11, 105), sides=ROUND))],
                  [("black", 1.4, [(0, 0, 60), (0, 0, 84)]), *cuts, *leaves], flame=(0, 0, 92))


def nila():
    """A fluted glass urn in a brass ring on splayed feet and a square block in two steps, under a wide pleated shade with a border."""
    block = box(-16.4, 16.4, -16.4, 16.4, 0, 4.4) + box(-13.4, 13.4, -13.4, 13.4, 4, 8.6)
    bowl = [(3.4, 23), (6.4, 26), (9.8, 31), (12.4, 38), (13.6, 45.5)]
    neck = [(13.6, 47.4), (11.6, 47.5), (11.6, 49.8), (9.8, 49.9), (9.8, 52), (6, 54.2), (6, 56.6), (9.4, 59), (9.4, 61.4), (6.8, 61.5), (6.8, 63.8), (4.6, 63.9), (4.6, 66), (2, 68)]
    urn = spun((7.8, 8), (7.8, 14), (8.4, 14.4), (7.2, 16.6), (3.2, 20), *bowl, *neck, turn=20)
    lines = [("black", 0.5, rib(a, [(23.8, 73), (17.2, 104)])) for a in near(12, 20)]
    lines += [("black", 1.2, [(0, 0, 66), (0, 0, 74)]), ("black", 1, loop(23.4, z=76.6, upright=False, steps=16))]
    lines += [("pale", 0.5, rib(a, bowl)) for a in near(24, 20)] + [("pale", 0.7, loop(8.6, z=13.4, upright=False, steps=16))]
    lines += [("pale", 0.8, rib(a, [(8.4, 13), (9.4, 10.6), (11, 9.5), (13, 9.7)])) for a in np.radians([172, 292])]
    return Sketch("nila", [("black", block + urn), ("white", spun((24, 72), (17, 105), turn=20, sides=ROUND))], lines, flame=(0, 0, 88), turn=20)


def chettinad():
    """An old carved panel, a vase and a flower between two birds, standing on a low block under a big drum shade."""
    vase = [[(5.4, 9.6), (4.2, 11.8), (2.4, 12.8)], [(2.8, 14.2), (6, 16.6), (7, 20)], [(7, 21.8), (5.6, 25.2), (2.6, 27.2), (2.8, 28.4), (5, 30)]]
    bird = [(3.6, 34.6), (3.2, 38.6), (4.6, 42.6), (7.8, 45), (11, 44.2), (12.6, 41.2), (11.6, 38.6), (9.6, 34.6),
            (9, 30.4), (9.6, 26), (8, 28), (6.8, 32), (7.2, 36), (8.2, 39), (6.8, 40.2), (5.4, 38.4)]
    wing = [(12.4, 38), (14.6, 32.6), (14.2, 26.4), (11.6, 21), (11, 26.4), (10.8, 31), (11.2, 35)]
    scroll = [(10.8, 22.6), (9.8, 18), (9.8, 14), (11.2, 11), (13.4, 10.8), (14.2, 13), (12.8, 14.8)]
    carved = [("pale", 0, half + [(-x, z) for x, z in half[::-1]]) for half in vase] + [("pale", 0.7, [(0, 31.4), (0, 38)])]
    for s in (1, -1):
        carved += [("pale", 0, soft(bird) * [s, 1]), ("pale", 0, soft(wing) * [s, 1]), ("pale", 0.8, np.array(scroll) * [s, 1])]
    for a in np.radians(range(90, 450, 72)):
        x, z = 2.4 * np.cos(a), 42 + 2.4 * np.sin(a)
        carved.append(("pale", 1.2, [(x - 0.1, z), (x + 0.1, z)]))
    panel = prism(rounded(40, 18, 8.5, 6), 0, 8) + box(-16, 16, -5, 5, 7, 48)
    return Sketch("chettinad", [("black", panel), ("white", spun((26.5, 60.5), (22, 103), turn=16, sides=ROUND))],
                  [("black", 1.4, [(0, 0, 47), (0, 0, 63)])] + [(c, r, [(x, -5.4, z) for x, z in p]) for c, r, p in carved], flame=(0, 0, 81), turn=16)


def niraba():
    """A thatched hut with straw hanging over its doorway; inside, a drum of metal loops shines in the dark."""
    side = [(27, 0), (25.6, 20), (25, 46), (23.6, 62), (20.4, 73), (15.4, 82), (11, 87)]
    radius = lambda z: np.interp(z, [h for _, h in side], [r for r, _ in side])
    door = lambda z: 17.6 * np.sqrt(np.clip(1 - (z / 47) ** 2.6, 0, 1))  # half the width of the doorway
    skin = lambda *points: np.array([(x, -np.sqrt((radius(z) + 0.4) ** 2 - x * x), z) for x, z in points])
    nearer = np.array([-np.sin(np.radians(8)), -np.cos(np.radians(8)), 0.266]) * 5.8  # to the eye and up: the same spot in the picture, drawn later
    w = door(42.8)
    lines = [("black", 0, skin((-w, 42.8), (-6, 45.4), (-3, 46.7), (0, 47), (3, 46.7), (6, 45.4), (w, 42.8), (0, 42.8)))]
    for i, z in enumerate(np.arange(3.4, 42, 6.2)):  # a strip of dark for each row, because a sheet hides every line that ends lower than itself
        low, high = max(0, z - 3.9), z + 2.3
        foot = [(u * door(low), low) for u in ((-1, 0, 1) if i else (-1, -0.5, 0, 0.5, 1))]
        lines.append(("black", 0, skin(*foot, (door(high), high), (0, high), (-door(high), high))))
        for c in np.arange(-26 + 6.5 * (i % 2), 27, 13):
            a, b = skin(*[(x, z) for x in np.clip([c - 3.6, c + 3.6], 3.3 - door(z), door(z) - 3.3)])
            if b[0] - a[0] > 1:
                lines += [("white", 2.4, [a, b]), ("black", 0.95, [a, (a + b) / 2 + nearer, b])]
    lines += [("pale", 2.8, skin((x, 47), (x, z))) for x, z in ((-10.2, 41.4), (-3.6, 47.1), (3.1, 47.1), (9.6, 42))]  # four ends of straw
    for a in near(15, 8, 277.5):
        seam = np.array(rib(a, [(radius(z), z) for z in np.arange(89, 0, -2)]))
        lines.append(("black", 0.5, [p for p in seam if p[1] > 0 or abs(p[0]) > door(p[2])]))
    return Sketch("niraba", [("pale", spun(*side, turn=8)), ("black", spun((13, 86), (10, 91), (3.4, 96), turn=8, sides=BALL))], lines, flame=(0, 0, 25), turn=8)


def rabbit():
    """A pale stone rabbit that leans back and looks up, with dark spots, one long ear, and a glowing ball for a tail."""
    rows = np.array([(9, 0.4, 20), (23, 0.8, 19), (35, 1.6, 17.4), (48, 3, 15.4), (60, 4.4, 13.4), (68, 5.4, 12), (74, 5.4, 11.4),
                     (79, 4.2, 12), (84, 2, 12.6), (88.5, -0.6, 11.8), (92.5, -3, 10), (96, -4.8, 7.8), (97.8, -5.4, 6)]) - [0, 16, 0]
    a = np.radians(np.array((0, 50, 130, 180, 201, 232, 270, 308, 339)) + 8)
    body = filled(np.array([[(x + r * np.cos(b), min(r, 11.5) * np.sin(b), z) for b in a] for z, x, r in rows]))
    tail, outline = globe(16.6, 43.8, -8, x=25.5)
    # The first sheet closes the head: its last layer would look like the end of a tube. The second one carries the tail.
    head = [(-28.4, 97), (-27.9, 99.4), (-25.8, 101.5), (-22.6, 102.1), (-18.9, 101.2), (-15.4, 99.3), (-12.2, 96.9), (-14.9, 95.3), (-20.5, 94.7), (-26.2, 95.3)]
    lines = [outline, ("pale", 0, [(x, -3, z) for x, z in head]), ("black", 0, [(x, 6, z) for x, z in ((0, 37.7), (0, 46.7), (12, 46.7), (12, 37.7))])]
    for x, z, w, h in ((-4, 87, 2.4, 2.8), (6.5, 76, 2.2, 2.4), (-3.6, 64.5, 1.9, 2.4), (12, 63, 2, 2.6), (3, 53, 2.4, 2.4), (-9, 42, 2, 2.6),
                       (13.2, 40, 2.2, 2.7), (-1, 29, 2.5, 2.5), (-13.4, 19, 1.9, 2.5), (11.6, 18.5, 2.6, 2.5)):
        spot = []
        for t in np.radians(np.arange(7) * 360 / 7):
            u, v = x - 16 + w * np.cos(t), z + h * np.sin(t)
            mid, r = (np.interp(v, rows[:, 0], rows[:, i]) for i in (1, 2))
            spot.append((u, -0.4 - min(r, 11.5) * np.sqrt(max(0, 1 - ((u - mid) / r) ** 2)), v))
        lines.append(("black", 0, spot))
    ear = [(-4, 88.4), (5, 91), (14, 91.2), (22, 88.4), (28, 83.6), (31.8, 78), (30, 76.8), (22, 78.6), (14, 80.8), (6, 81.8), (-0.4, 81.4)]
    # The light line in the ear starts high on the head, where one does not see it, or the ear would hide it.
    lines += [("black", 0, [(x, 0, z) for x, z in soft(ear)]), ("pale", 0.7, [(-12, 0, 91.4), (0, 0, 87), (9, 0, 87), (17, 0, 85.4), (23.5, 0, 82.4)])]
    for b, z in zip(np.radians([214, 226, 241, 257, 275, 293, 310, 328]), (4, 6.2, 3, 5.4, 3.4, 6, 3.2, 5)):
        x, y = 26.3 * np.cos(b) - 16, 26.3 * np.sin(b)
        lines.append(("pale", 0.6, [(x - 0.1, y, z), (x + 0.1, y, z)]))
    return Sketch("rabbit", [("black", spun((25, 0), (26, 3), (25, 9), turn=-8, x=-16, sides=BALL)), ("pale", body), ("white", tail)],
                  lines, flame=(25, 0, 44), turn=-8)


class Coarse(Sketch):
    """Cut into fewer layers, because two tall bodies in the usual ones would be too heavy."""

    def row(self, name, step=3.6, tolerance=0.25):
        return super().row(name, step, tolerance)


def mushroom():
    """Two tall mushrooms of ribbed fabric, stem and cap glowing alike."""
    solids, lines = [], []
    for x, y, tall in ((13, 5, 133), (-23, -6, 95.7)):
        body = lambda *profile: spun(*profile, turn=6, x=x, y=y)
        neck = tall - 38
        stem = [(8.6, 3), (12, 8), (13, 17), (11.6, 11 + 0.35 * neck), (8.6, 4.3 + 0.75 * neck), (7.8, neck - 1)]
        cap = [(17.6, neck + 7.4), (17, neck + 14), (14.4, neck + 22), (10.9, neck + 28.4), (6.8, neck + 32), (5.6, neck + 34.6)]
        solids += [("white", body(*stem, (7.8, neck + 1))), ("white", body((12, neck), (16, neck + 2), *cap)),
                   ("black", body((9.6, 0), (9.6, 4.4)) + body((5.6, neck + 34.4), (5, neck + 37), (2, neck + 38)))]
        for a in near(36, 6):
            edge = (16, neck + 0.6 + 1.3 * abs(np.cos(a + 0.1)))  # the lower edge of the cap, seen a little from above
            lines += [("black", 0.5, rib(a, stem, x, y)), ("black", 0.5, rib(a, [edge, *cap], x, y))]
        lines.append(("black", 0.9, [(x, y, tall - 1), (x, y, tall + 1)]))
    return Coarse("mushroom", solids, lines, flame=(0, 0, 72), turn=6)


def cove():
    """A black floor lamp: a rough tapered column, a brass bead, and a tall tapered head with arched paper windows."""
    wall = lambda z: 18.5 - 7 * (z - 75) / 60  # radius of the head: 18.5 at its foot, 11.5 at its top
    sill, spring, apex, half = 79, 120, 128, np.radians(29)
    window = lambda z: half * (np.sqrt(np.clip(1 - ((z - spring) / (apex - spring)) ** 2, 0, 1)) if z > spring else 1 - 0.35 * np.clip((sill + 4 - z) / 4, 0, 1) ** 2)
    shape = [(0, 76.6), (0, sill)] + [(window(z), z) for z in (sill, sill + 1.6, sill + 4, spring, 123, 125.8, 127.3)] + [(0, apex), (0, 129.4)]
    frame = []
    for a in np.radians(-66 + 72 * np.arange(-3, 2)):  # a sheet for each bar, with half a window cut out on both sides
        side = lambda s: [rib(a + s * (np.pi / 5 - w), [(wall(z), z)])[0] for w, z in shape]
        frame.append(("black", 0, side(-1) + side(1)[::-1]))
    body = lambda *profile, sides=FRONT: spun(*profile, turn=12, sides=sides)
    dark = body((12, 0), (6.8, 60)) + body((6.4, 67.6), (6.4, 70), (11, 70.6), (14.4, 74), (18.5, 75), (wall(78), 78)) + body((12.5, 127.8), (11.5, 135), sides=ROUND)
    bead = body((8.6, 60.4), (8.6, 61.6), (11.6, 63.8), (8.6, 66.1), (8.6, 67.4))
    return Sketch("cove", [("black", dark), ("pale", bead), ("white", body((wall(77), 77), (wall(128.6), 128.6)))],
                  [behind(11.9, 5.9, 63.8, 12, colour="pale"), *frame], flame=(0, 0, 102), turn=12)


SKETCHES = [parabola, royal_palm, nila, chettinad, niraba, rabbit, mushroom, cove]
