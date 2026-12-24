"""Small paper-like lanterns by Annie Tang of Tangent Objects, California."""
import numpy as np
from kit import Sketch, box, flat, turned


def smooth(*points, n=6):
    """A smooth curve through a few (radius, height) points. A waist is sharp where two of these curves meet."""
    p = np.asarray(points, float)
    q, t = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]), np.arange(n)[:, None] / n
    curves = [(2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3) / 2 for a, b, c, d in zip(q, q[1:], q[2:], q[3:])]
    return [*np.vstack(curves), p[-1]]


def lathe(*profile, at=(0, 0), n=12, turn=0):
    """A round part at its spot. Of its n sides one looks to the left and one to the right, which keeps the outline calm."""
    return turned(*profile, seg=n).rotate([0, 0, 180 / n - turn]).translate([*at, 0])


def edge(profile, side, low, high, at=(0, 0), n=12):
    """A thin line on the left (180) or right (0) side of a round shade, where it has to stand out from a white one behind it."""
    a = np.radians(side + (1 if side else -1) * (180 / n + 1))
    return ("black", 0.3, [(at[0] + (r + 0.5) * np.cos(a), at[1] + (r + 0.5) * np.sin(a), z) for r, z in profile if low < z < high])


def legs(n, top, foot, height, at=(0, 0), turn=0, r=0.8):
    """Straight legs, `foot` away from the middle on the ground and `top` away under the lantern."""
    a = np.radians(turn + 360 / n * np.arange(n))
    return [("black", r, [(at[0] + foot * c, at[1] + foot * s, r), (at[0] + top * c, at[1] + top * s, height)]) for c, s in zip(np.cos(a), np.sin(a))]


def handle(w, h, corner, z, at=(0, 0), turn=0, r=0.5):
    """A wire handle, w wide and h high. A corner higher than half the width makes it a loop."""
    a, side, t = np.radians(np.arange(0, 91, 15)), min(corner, w / 2), np.radians(turn)
    u, v = w / 2 - side + side * np.cos(a), h - corner + corner * np.sin(a)
    u, v = np.r_[w / 2, u, -u[::-1], -w / 2], np.r_[0, v, v[::-1], 0]
    near = 0.32 * w / 2  # a little towards the eye, so that both feet stand in front of the rim
    return ("black", r, np.stack([at[0] + u * np.cos(t) - near * np.sin(t), at[1] - u * np.sin(t) - near * np.cos(t), z + v], -1))


def group(key, white, black, lines, **more):
    """White paper and black feet and collars. Every lantern stays a solid of its own."""
    return Sketch(key, [("white", m) for m in white] + [("black", m) for m in black], lines, **more)


def advent():
    """Three of the twelve: a tall egg, a double gourd with a loop handle, and in front a cube whose loop stands against the light of the egg."""
    t, egg, gourd, cube, k = 28, (-12.5, 19.1), (23.9, -10.4), (-19.1, -21.1), 15.2
    bulges = [*smooth((14.6, 3), (21, 9), (22.6, 17.5), (19.4, 26.4), (11.4, 33)), *smooth((11.4, 33), (15.8, 41.6), (12.6, 49), (6.4, 52.6))]
    roof = flat([(-k, -k), (k, -k), (k, k), (-k, k)]).extrude(6.8, 0, 0, (0.5, 0.5)).translate([0, 0, 28])
    white = [lathe(*smooth((17.6, 5), (21.8, 12), (24.4, 24), (23.2, 38), (18.2, 50.5), (8.6, 60)), at=egg, turn=t), lathe(*bulges, at=gourd, turn=t),
             (box(-k, k, -k, k, 0, 28) + roof).translate([*cube, 0])]
    black = [lathe((17.6, 0), (17.6, 5.4), at=egg, turn=t), lathe((14.6, 0), (14.6, 3.4), at=gourd, turn=t), lathe((6.8, 52.2), (6.8, 56.6), at=gourd, turn=t),
             box(-7.8, 7.8, -7.8, 7.8, 35.6, 38.2).translate([*cube, 0])]
    # The edges of the cube, and the middle of the two sides that one sees.
    panes = [("black", 0.3, [(cube[0] + r * x, cube[1] + r * y, z) for r, z in [(k + 0.2, 0.6), (k + 0.2, 28), (7.8, 34.4)]]) for x, y in [(-1, 0.9), (-1, 0), (-1, -1), (0, -1), (0.96, -1)]]
    lines = [*panes, handle(18, 9.5, 5, 59.6, egg, t), handle(11.6, 15, 8, 56.6, gourd, t), handle(13.6, 19.5, 9, 38, cube, r=0.7)]
    return group("advent", white, black, lines, flame=(0, 0, 28), turn=t)


def pagoda():
    """Three ribbed bulges, each smaller than the one below, on a thin ring with four short legs, and a small handle."""
    shade = lathe(*smooth((20.5, 19.4), (29, 28), (32, 39), (29.5, 46.5), (21, 52.5)), *smooth((21, 52.5), (25.2, 62), (22.3, 69.5), (14.5, 74)),
                  *smooth((14.5, 74), (18.2, 81.5), (15.8, 88), (9, 92)), n=20)
    ring = lathe((21.5, 17), (21.5, 19.8), n=20)
    return group("pagoda", [shade], [ring], [*legs(4, 20, 22.5, 18, turn=-31, r=1), handle(19.4, 7.5, 4, 91.6)], flame=(0, 0, 48), turn=0)


def tamago_taiko():
    """An egg on three short legs and, a step behind it, a drum on three long splayed ones, both with a small handle."""
    egg, drum = (-21, -20), (22.8, 7.8)
    shell = smooth((17.8, 16.6), (23, 24), (26, 33.8), (25, 44.4), (21.2, 54), (14.6, 62.2), (5.8, 68.4))
    white = [lathe(*shell, at=egg, n=14), lathe((19, 32.4), (23.2, 33.8), (25, 37.2), (25.2, 43.4), (25.2, 56), (24.8, 62.8), (23.6, 66.2), (15.4, 69), (6.8, 70.2), at=drum, n=14)]
    black = [lathe((18.8, 14.4), (18.8, 17), at=egg, n=14), lathe((19.4, 29), (19.4, 32.8), at=drum, n=14), lathe((6.6, 69.6), (6.6, 73.6), at=drum, n=14)]
    lines = [edge(shell, 0, 29, 60, egg, 14), *legs(3, 17, 20, 15.4, egg, 40), handle(12.4, 6, 3, 68, egg), *legs(3, 14.6, 21.4, 28.6, drum, 98), handle(11.6, 6, 3, 73.6, drum)]
    return group("tamago-taiko", white, black, lines, flame=(0, 0, 45), turn=0)


def momo_mochi_tokkuri():
    """A flask with sloping sides and a tall loop, behind it two bulges on short legs and a flattened globe on long splayed legs."""
    mochi, flask, momo = (-34, 12), (-2, -14), (33.3, 6)
    bottle = [*smooth((13.6, 5.8), (19.4, 8.8), (21.7, 14.6)), *smooth((21.7, 14.6), (19.6, 24.4), (17, 34), (7.8, 41))]
    white = [lathe(*smooth((14, 13.6), (18, 19), (19.4, 24.8), (16, 31)), *smooth((16, 31), (18.8, 37.4), (15.2, 43.6), (6.4, 49)), at=mochi),
             lathe(*bottle, at=flask), lathe(*smooth((14, 23.8), (19.4, 31), (22.2, 41.8), (18.4, 49.6), (8.2, 53.4)), at=momo)]
    black = [lathe((14.5, 11.4), (14.5, 14), at=mochi), lathe((13.6, 0), (13.6, 6.2), at=flask), lathe((7.6, 40.4), (7.6, 44.6), at=flask),
             lathe((14.4, 20.8), (14.4, 24.2), at=momo), lathe((8, 53), (8, 57), at=momo)]
    lines = [*legs(3, 13, 16, 11.6, mochi, 25), *legs(3, 11.6, 17.5, 22, momo, 104), handle(15, 6.5, 3, 57, momo),
             edge(bottle, 180, 16, 40, flask), edge(bottle, 0, 26, 40, flask), handle(14, 19.5, 10.5, 44.6, flask)]
    return group("momo-mochi-tokkuri", white, black, lines, flame=(0, 0, 32), turn=0)


SKETCHES = [advent, pagoda, tamago_taiko, momo_mochi_tokkuri]
