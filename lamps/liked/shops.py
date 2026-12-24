"""One typical lamp from each of five Indian shops."""
import numpy as np
from scipy.spatial import Voronoi

from kit import Sketch, ball, cylinder, filled, loop, turned, union


def upright(profile, angle):
    """The line at `angle` (degrees) from the foot of a turned shape to its top."""
    a = np.radians(angle)
    return np.array([(r * np.cos(a), r * np.sin(a), z) for r, z in profile])


def casa_carigar():
    """A slim totem of seven glass vessels, some milky and some clear, with small glass handles, on a low round base."""
    at = lambda k: 0.3 + 2.444 * (k - 0.5)  # halfway between two layers of the drawing, so that every step is crisp
    drum = lambda r, a, b, corner=2: turned((r - corner, at(a)), (r, at(a) + 2), (r, at(b) - 2), (r - corner, at(b)), seg=12)
    milky = [drum(11.6, 3, 10), turned((3, at(10)), (3, at(18)), seg=6), drum(11.6, 18, 24), drum(8, 25, 31),
             drum(11.2, 32, 37), drum(13.6, 35, 38, 1), drum(10, 37, 39), drum(11.2, 40, 44), drum(13.2, 43, 46, 1), drum(9.6, 47, 49, 1)]
    black = [turned((15, 0), (15, at(3)), seg=16)] + [cylinder(r, at(k), at(k + 1), seg=12) for r, k in ((7, 24), (7, 31), (8.5, 39), (8.5, 46))]
    # In the top jar stands a mushroom: a stem, and a dome of four round-ended lines that share a flat foot.
    lines = [("white", 3, [(0, 0, 122), (0, 0, 126)])]
    lines += [("white", r, [(-x, 0, z), (x, 0, z)]) for r, x, z in ((1.3, 7.2, 126.6), (2.3, 5.7, 127.5), (3.2, 3.4, 128.4), (3.4, 1.4, 128.6))]
    lines += [("pale", 0.5, loop(9.8, z=z, upright=False, steps=16)) for z in (24.7, 41.9, 134.5)]
    lines += [("black", 0.4, loop(r, z=z, upright=False, steps=16)) for r, z in ((12.2, at(35)), (12, at(43)))]
    for low, high in ((24.7, 41.9), (119.5, 134.5)):
        lines += [("pale", 0.5, upright([(9.8, low), (11.4, low + 2), (11.4, high - 2), (9.8, high)], a)) for a in (0, 180)]
    for side, x, z in ((1, 11.4, 33.3), (-1, 11.4, 33.3), (1, 8, at(28)), (-1, 8, at(28))):
        end = side * (x + 4.4)
        lines += [("pale", 0.5, [(side * x, 0, z), (end, 0, z)]), ("pale", 1.6, [(end, 0, z - 2.5), (end, 0, z + 2.5)])]
    return Sketch("casa-carigar", [("black", union(black)), ("white", union(milky))], lines, flame=(0, 0, 67), turn=0)


def beruru():
    """A pear of upright slats between two rings, with a round handle; clean light shows between the slats and in the open top."""
    turn = 16
    pear = np.array([(10.6, 4.5), (14.2, 9.3), (17.5, 13.5), (19.6, 17), (21, 22), (21.7, 28.5), (21.5, 34), (20.3, 42), (17.8, 53.5), (14.4, 67), (11.9, 81)])
    light = np.c_[pear[::2, 0] - 1.2, np.clip(pear[::2, 1], 5.3, 80.4)]
    glow = [("white", 0, np.r_[upright(light, a), upright(light[::-1], a + 180)]) for a in np.arange(3) * 60 - turn]
    # Light in the open top and on the floor. A flat sheet counts as facing the way of the point where it starts and ends: here the front.
    glow += [("white", 0, loop(r, z=z, upright=False, start=-90 - turn, stop=270 - turn, steps=12)) for r, z in ((11.4, 81.5), (10, 5.4))]
    slats = []
    for a in np.arange(-180, 180, 15):  # 0 is the front; the slats behind need fewer points
        line, side = pear if abs(a) < 110 else pear[::2], 0.75 * upright([(1, 0)], a - turn)
        slats.append(("black", 0, np.r_[upright(line, a - turn - 90) + side, upright(line[::-1], a - turn - 90) - side]))
    ring = ("black", 2, loop(12.6, z=81.5, upright=False, steps=16))
    handle = ("black", 1.3, np.r_[[(12.9, 0, 81)], loop(14.2, z=88.8, start=-24, stop=204, steps=20), [(-12.9, 0, 81)]])
    return Sketch("beruru", [("black", turned((11.6, 0), (11.6, 6.4), seg=12))], [*glow, *slats, ring, handle], flame=(0, 0, 28), turn=turn)


def gharko():
    """A drum shade on a short column of marble. The veins are the borders between a few random spots on the stone."""
    rng = np.random.default_rng(11)
    round_ = 2 * np.pi * 14
    spots = np.array([(x + 5 * (i % 2) + rng.uniform(-3, 3), z + rng.uniform(-3, 3)) for i, z in enumerate((3, 13, 23, 33, 43)) for x in np.arange(6) * round_ / 6])
    wide = np.r_[spots, spots + [round_, 0], spots - [round_, 0]]
    net, veins = Voronoi(wide), []
    for a, b in net.ridge_vertices:
        p, q = net.vertices[a], net.vertices[b]
        if a < 0 or b < 0 or not (0 <= (p[0] + q[0]) / 2 < round_ and 3 < p[1] < 43 and 3 < q[1] < 43):
            continue
        t = np.linspace(0, 1, 3)[:, None]
        path = p + (q - p) * t + np.r_[[(0, 0)], rng.uniform(-1.2, 1.2, (1, 2)), [(0, 0)]]
        veins.append(("black", rng.choice([0.3, 0.5, 1]), np.c_[14.2 * np.cos(path[:, 0] / 14), 14.2 * np.sin(path[:, 0] / 14), path[:, 1]]))
    stone, foot = turned((14, 2.6), (14, 48), seg=16), turned((13, 0), (13, 2.5), seg=16)
    shade, lid = turned((32, 45), (32, 86), seg=20), turned((9, 86), (9, 88.6), seg=12)
    return Sketch("gharko", [("black", foot), ("pale", stone), ("white", shade), ("black", lid)], veins, flame=(0, 0, 62), turn=0)


def ikiru():
    """Four pleated double cones on a pleated foot: the two upper ones glow, the two lower ones are dark."""
    dark = np.array([(12.2, 0), (12.2, 6), (22.8, 18), (12.2, 30), (22.2, 42), (12, 53.8)])  # the waists lie on layers
    light = np.array([(11.6, 53.8), (21, 65), (11.6, 76.7), (21, 88), (11.4, 100)])
    folds = np.r_[[(10.6, 53.2), (12.6, 55)], light[1:-1], [(12.6, 98.5)]]
    pleats = []
    for i in range(20):  # by turns on an edge and on a face of a body with ten sides
        out = [1 if i % 2 else np.cos(np.pi / 10), 1]
        pleats += [("black", 0.4, upright(folds * out, 18 * i + 18)), ("pale", 0.3, upright(dark * out, 18 * i + 18))]
    return Sketch("ikiru", [("black", turned(*dark, seg=10)), ("white", turned(*light, seg=10))], pleats, flame=(0, 0, 78), turn=9)


def house_of_things():
    """A knobbly cream tree trunk with three short branches; the top and every branch end in a small glowing ball."""
    rng = np.random.default_rng(7)
    height, middle, radius = np.array([
        (3, 0, 8), (8, 0.2, 6.6), (16, 0.8, 5.4), (28, 1.4, 5.2), (38, 0, 5.6), (44, -1.4, 7), (50, 0, 6.2), (55, 2, 5.2), (66, 3.2, 5.4),
        (76, 2.2, 6.2), (84, 0.8, 5.2), (92, 2, 6.2), (98, 3.8, 5.2), (106, 4.6, 6.2), (113, 3.8, 5.2), (124, 3, 5.2)]).T

    def skin(z, turn, out):
        r = out * np.interp(z, height, radius)
        return np.stack([np.interp(z, height, middle) + r * np.cos(turn), r * np.sin(turn), z + 0 * r], -1)

    z = np.arange(2.8, 125, 2.4)[:, None]
    trunk = filled(skin(z, np.radians(np.arange(9) * 40), rng.uniform(0.86, 1.14, (len(z), 9))))
    lines = [("pale", 2.8, [(-1, 0, 42), (-8.5, -1, 49.5)]), ("pale", 1.6, [(3, -1, 82), (7.6, -2, 83)])]  # a broken branch and a knob
    for i in range(20):  # pale strokes over the layers turn them into bark
        up = np.linspace(4 + 5.2 * i, min(26 + 5.2 * i, 121), 4)
        lines.append(("pale", 1.2, skin(up, np.radians(137.5 * i + rng.uniform(-24, 24, 4)), 0.95)))
    for foot, tip, r in (((3, 0, 52), (23, -8, 61), 5.8), ((1, 0, 91), (-18, -7, 98), 5.8), ((4, 0, 104), (23, -8, 114), 5.8), ((3, 0, 118), (3, 0, 129.8), 7.2)):
        foot, tip = np.array(foot), np.array(tip)
        lines += [("pale", 2.6, [foot, tip - (r + 1.6) * (tip - foot) / np.linalg.norm(tip - foot)])]
        lines += [("black", r + 0.4, [tip - [0, 0, 0.6], tip - [0, 0, 0.5]]), ("white", r, [tip, tip + [0, 0, 0.1]])]
    return Sketch("house-of-things", [("pale", trunk + turned((10, 0), (10, 3), seg=16))], lines, flame=(0, 0, 94), turn=0)


SKETCHES = [casa_carigar, beruru, gharko, ikiru, house_of_things]
