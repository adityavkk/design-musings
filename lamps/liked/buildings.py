"""Six buildings by Esmaric, New Delhi: painted miniatures on a block of pine, each under a cloth shade.

All heights are counted in layers of the drawing, so that every course of stone gets exactly one. One sees the front and
the right side; the thin lines on the other two are left out. What lies right under a round shade is lit by it: white.
"""
import numpy as np

from kit import Sketch, box, cylinder, flat, turned, union

L = 2.38  # one layer. The tallest lamps have 44 of them and stay just under 105
TURN = -28


def slab(w, d, lo, hi, x=0.0, y=0.0):
    """A box w wide and d deep around (x, y), from layer lo to layer hi."""
    return box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, L * lo, L * hi)


def steps(*courses):
    """Courses of stone, one on the other: (width, depth, first layer, last layer)."""
    return union([slab(*c) for c in courses])


def front(points, colour="pale", r=0.5):
    """A thin line through points (x, y, layer), or with r = 0 a sheet. It comes in a list, ready to be added to others."""
    return [(colour, r, np.asarray(points, float) * [1, 1, L])]


def side(points, colour="pale", r=0.5):
    """The same line on the right side."""
    return front(np.asarray(points, float) @ [[0, 1, 0], [-1, 0, 0], [0, 0, 1]], colour, r)


def both(points, colour="pale", r=0.5):
    """The same line on the front and on the right side."""
    return front(points, colour, r) + side(points, colour, r)


def up(x, y, lo, hi):
    """An upright stroke."""
    return [(x, y, lo), (x, y, hi)]


def gate(w, foot, top, y, x=0.0, peak=0.0):
    """The frame of a plain door, or with a peak that of a niche."""
    return [(x - w / 2, y, foot), (x - w / 2, y, top), *([(x, y, top + peak)] if peak else []), (x + w / 2, y, top), (x + w / 2, y, foot)]


def door(on, w, foot, top, y, rows):
    """A light door with two columns of panels, on the front or on the side."""
    bars = [(x, y - 0.2, z) for z in np.linspace(top, foot, rows + 1)[1:-1] for x in (0, -w / 2, w / 2, 0)]
    return on([(-w / 2, y, foot), (-w / 2, y, top), (w / 2, y, top), (w / 2, y, foot)], r=0) + on([(0, y - 0.2, top), *bars, (0, y - 0.2, foot)], "black", 0.6)


def arch(w, foot, top, y, lobes=9, deep=0.12):
    """A scalloped arch: straight up, then over in small round bites to a point in the middle."""
    s = np.linspace(0, 1, 6 * lobes + 1)
    a, r = np.pi * (1 - s), 1 + deep * np.abs(np.sin(np.pi * lobes * s))
    x, z = r * np.cos(a) * w / 2, (0.8 * r * np.sin(a) + 0.2 * np.clip(1 - 7 * np.abs(2 * s - 1), 0, 1)) * w / 2 / L
    return [(-w / 2, y, foot), *zip(x, 0 * x + y, z + top - z.max()), (w / 2, y, foot)]


def pine(w=40):
    """The thick block of pine that all six stand on."""
    return "pale", slab(w, w, 0, 3)


def drum(r, top):
    """A round shade of plain cloth. The three buildings under it are equally high."""
    return "white", cylinder(r, L * 32, L * 44, top, 18)


def cloth(w, lo, hi, n=4):
    """A square shade of white cloth with a printed border of lace, and a few small suns above it."""
    a, p, t, lines = w / 2 + 0.2, w / n, np.radians([180, 150, 120, 90, 90, 90, 60, 30, 0]), []
    for x in p * (np.arange(n) + 0.5) - w / 2:
        bow = np.c_[x + 0.45 * p * np.cos(t), 0 * t - a, lo + 0.4 + 0.5 * p / L * np.sin(t)]
        bow[4, 2] += 0.8
        lines += both(bow, "black") + both(up(x, -a, lo + 0.6, lo + 0.7), "black", 0.8)
    for x, z in ((-0.25, lo + 5), (0.27, lo + 5.6)):
        lines += both(up(x * w, -a, z, z + 0.05), "black", 0.9)
    return ("white", slab(w, w, lo, hi)), lines


def gopuram():
    """The gate tower of a South Indian temple: five shrinking storeys with a door in each, and a barrel roof."""
    body, lines = [steps((38, 38, 3, 4), (13, 42, 3, 4), (34, 34, 4, 7), (38, 38, 7, 8))], front(gate(9, 4, 7, -17.4), r=0.8)
    for x in (-14.5, -9.5, 9.5, 14.5):
        lines += front(up(x, -17.3, 4.4, 6.8))
    for y in (-8, 0, 8):
        lines += side(up(y, -17.3, 4.4, 6.8))
    for k in range(5):
        z, w = 8 + 3 * k, 36.5 - 3.7 * k
        body.append(steps((w, w, z, z + 1), (w - 4.5, w - 4.5, z + 1, z + 3), (8.6 - 0.4 * k, w + 1, z, z + 3)))
        lines += front(gate(4.6 - 0.2 * k, z + 0.6, z + 2.4, -w / 2 - 0.7))
        near, far = 1.9 + 0.175 * w, 0.4 * w - 1
        for x in (-far, -near, near, far):
            lines += front(up(x, 2 - w / 2, z + 1.4, z + 2.2))
        for y in (-0.2, 0.2):
            lines += side(up(y * w, 2 - w / 2, z + 1.4, z + 2.2))
    y, z = np.array([(-5.6, 0), (-7.8, 1.1), (-7.8, 2.1), (-6, 3.3), (-2.4, 4.1), (0, 4.9), (2.4, 4.1), (6, 3.3), (7.8, 2.1), (7.8, 1.1), (5.6, 0)]).T
    barrel = flat(np.c_[y, L * (z + 23.9)][::-1]).extrude(24).translate([0, 0, -12]).rotate([90, 0, 90])
    lines += front(np.c_[0 * y + 12.3, 0.7 * y, 0.84 * z + 24.4], "white", 0.6) + front(gate(5, 24.2, 25.8, -8.2, peak=1.2), "white", 0.6)
    body += [slab(16, 12, 23, 24), barrel, slab(4, 4, 26, 33)]
    return Sketch("gopuram", [pine(), ("black", union(body)), drum(28.5, 22)], lines, flame=(0, 0, L * 38), turn=TURN)


def vijaya():
    """The stone chariot of Hampi on its four big wheels, a pillared shrine with a wide eave."""
    body = steps((41, 38, 3, 4), (39, 36, 4, 5), (26, 26, 5, 12), (37, 31, 12, 13), (33, 27, 13, 14), (35, 29, 14, 15), (27, 21, 15, 22),
                 (41, 35, 22, 23), (36, 30, 23, 24), (32, 26, 24, 25), (25, 19, 25, 28), (28, 22, 28, 29), (4, 4, 28, 33))
    wheels, lines = [], front([(-17.8, -15.7, 12.5), (18.7, -15.7, 12.5), (18.7, 14.8, 12.5)])
    circle = lambda x, r, n=18: [(x + r * np.sin(a), -18.7, 8.5 + r / L * np.cos(a)) for a in np.linspace(0, 2 * np.pi, n + 1)]
    for x in (-11.8, 11.8):
        wheels += [cylinder(8.2, -1.5, 1.5, seg=24).rotate([90, 0, 0]).translate([x, y, L * 8.5]) for y in (-17, 17)]
        lines += front(circle(x, 8), "black", 0.8) + front(circle(x, 6.2), r=0.6)
        lines += front([p for rim in circle(x, 4, 8) for p in ((x, -18.7, 8.5), rim)])
    for x in (-12.6, -8.6, -4.6, 4.6, 8.6, 12.6):
        lines += front(up(x, -10.8, 15, 22), r=0.7)
    for y in (-3.6, 3.4, 9.8):
        lines += side(up(y, -13.8, 15, 22), r=0.7)
    lines += front(gate(3.6, 16, 19, -10.8, peak=0.8))
    for x in (-8, 0, 8):
        lines += front(gate(4.8, 25.3, 26.7, -9.7, x, 0.9), "white")
    for y in (-4.5, 4.5):
        lines += side(gate(4.8, 25.3, 26.7, -12.7, y, 0.9), "white")
    return Sketch("vijaya", [pine(42), ("black", union([body, *wheels])), drum(27, 23.5)], lines, flame=(0, 0, L * 38), turn=TURN)


def sehar_haveli():
    """A North Indian town house: a white scalloped niche round the door, and above it a railed balcony."""
    shade, lines = cloth(30, 30, 44)
    body = steps((34, 34, 3, 4), (13, 39, 3, 4), (31.5, 31.5, 4, 6), (25.5, 25.5, 6, 9), (22, 22, 9, 18), (25, 25, 18, 19), (28.5, 28.5, 19, 20),
                 (33, 33, 20, 21), (33, 33, 27, 28), (37.5, 37.5, 28, 30))
    niche = arch(16.5, 9, 17.4, -11.3, 7, 0.15)
    lines += front(niche + arch(8.4, 9, 15, -7.6, 5)[::-1], r=0) + side(niche + arch(8.4, 9, 15, -10.2, 5)[::-1], r=0)
    for w, y, z in ((4, -13, 8.8), (5, -16, 6), (6, -19.7, 4)):
        lines += front([(-w, y, z), (w, y, z)])
    for x in (-15.4, -9.2, -3, 3, 9.2, 15.4):
        lines += both(up(x, -15.4, 21, 27), "black", 0.9)
    rail = [p for i, x in enumerate(np.linspace(-15.4, 15.4, 13)) for p in up(x, -15.4, 21, 23)[::1 - i % 2 * 2]]
    lines += both(rail, "black") + both([(-15.4, -15.4, 23), (15.4, -15.4, 23)], "black", 0.7)
    lines += front([(-18, -18.9, 28.5), (18.9, -18.9, 28.5), (18.9, 18, 28.5)], r=0.6)
    return Sketch("sehar-haveli", [pine(), ("black", body), ("pale", slab(24, 24, 21, 27)), shade], lines, flame=(0, 0, L * 37), turn=TURN)


def jaipur():
    """A facade in the Jaipur style: one deep scalloped arch edged in white, a panelled door, a white parapet."""
    shade, lines = cloth(33, 25, 39)
    body = steps((36, 36, 3, 4), (14, 40, 3, 4), (34, 34, 4, 6), (32, 32, 6, 8), (28.5, 28.5, 8, 19), (32, 32, 19, 20), (36, 36, 20, 21), (39, 39, 21, 22),
                 (39, 39, 24, 25))
    lines += front(arch(22, 8, 17.8, -14.6), r=0.8) + front(arch(17, 8, 16, -13.6, 7)) + side(arch(17, 8, 17, -14.6), r=0.8)
    lines += front([(-15.6, -16.2, 7.8), (-5.6, -16.2, 7.8)]) + front([(5.6, -16.2, 7.8), (16.2, -16.2, 7.8), (16.2, 14.6, 7.8)])
    lines += door(front, 6.8, 6.6, 14.6, -10.6, 4) + door(side, 6, 10, 13.4, -13.4, 2)
    row = [(x + u, -19.9, z) for x in np.arange(-19.8, 19, 3.96) for u, z in ((0, 22), (0, 23), (1.98, 23.8), (3.96, 23))]
    lines += both([*row, (19.8, -19.9, 22)], "black")
    return Sketch("jaipur", [pine(), ("black", body), ("pale", slab(39.4, 39.4, 22, 24)), shade], lines, flame=(0, 0, L * 32), turn=TURN)


def aangan():
    """The courtyard of an old Indian house: four pillars round a small planter, open to the light above."""
    shade, lines = cloth(31, 26, 41)
    post = turned((4.4, 0), (3.4, 1.2), (2.2, 3.4), (3.5, 6), (3.3, 9.6), (2.2, 24), (4.4, 28), (4.6, 28.8), seg=6).translate([0, 0, L * 9.5])
    body = steps((42, 42, 3, 4), (40, 40, 4, 9), (37, 37, 22, 24), (40, 40, 24, 26)) - slab(26, 26, 8, 9) - slab(1, 40, 8, 9, 0, 20)
    pillars = [union([slab(8.4, 8.4, 9, 10), post, slab(9, 9, 21, 22)]).translate([x, y, 0]) for x in (-15, 15) for y in (-15, 15)]
    lines += front([(-19.4, -20.2, 6.3), (20.2, -20.2, 6.3), (20.2, 19.4, 6.3)])
    for x, z in ((-11, 6.6), (11, 6.6), (-4, 4.3), (4, 4.3)):
        lines += both(up(x, -20.2, z, z + 1.7))
    leaf = np.array([(0.5, 0), (2, 1.9), (3.7, 4.1), (1.6, 3.2), (0.8, 2.3), (1.2, 3.8), (0, 5.6)])
    lines += front([(x, -0.5, 10.6 + z) for x, z in [*leaf, *leaf[-2::-1] * [-1, 1]]], "black", 0) + front([(-2.6, -0.5, 10.5), (2.6, -0.5, 10.5)], "black", 0.8)
    solids = [pine(43), ("black", union([body, *pillars, slab(5, 5, 9, 10)])), ("white", slab(24.6, 24.6, 8, 9)), shade]
    return Sketch("aangan", solids, lines, flame=(0, 0, L * 33), turn=-22)  # a little less, so that the pillars stand apart


def nagara():
    """A North Indian temple: a curved spire with upright ribs, closed by a ribbed cushion."""
    course = lambda w, lo, hi: steps((w, 0.54 * w, lo, hi), (0.54 * w, w, lo, hi), (0.9 * w, 0.9 * w, lo, hi))  # broader in the middle of every side
    half = lambda z: 13 - 0.2 * (z - 15) - 0.058 * (z - 15) ** 2
    body = [steps((38, 38, 3, 5), (34, 34, 5, 6)), course(30, 6, 11), course(38, 11, 12), course(30, 12, 14), course(32, 14, 15)]
    body += [course(2 * half(z + 0.5), z, z + 1) for z in range(15, 25)]
    body.append(turned((4.2, L * 25), (4.2, L * 26), (6.8, L * 26.5), (7.8, L * 27.5), (6.6, L * 28.7), (3.4, L * 29.2), (3.4, L * 33), seg=12))
    lines, z = both(gate(6.8, 6.6, 9.2, -15.3, peak=1.2)) + both(up(-10.8, -13.7, 7, 10)) + front(up(10.8, -13.7, 7, 10)), np.linspace(15, 25, 8)
    for x in (-0.4, 0.4):
        lines += both(np.c_[x * half(z), -half(z) - 0.2, z])
    for a in np.radians([-140, -115, -90, -65, -40, -15]):
        lines += front([(r * np.cos(a), r * np.sin(a), z) for r, z in ((6.6, 26.4), (8, 27.4), (6.8, 28.5))], "white")
    return Sketch("nagara", [pine(), ("black", union(body)), drum(25.5, 18.5)], lines, flame=(0, 0, L * 38), turn=TURN)


SKETCHES = [gopuram, vijaya, sehar_haveli, jaipur, aangan, nagara]
