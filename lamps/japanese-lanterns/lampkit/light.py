"""The LED tea light: how big it is and how a lamp holds it.

Only battery lights. PLA softens at about 55 degrees, so a real candle would sag the walls and can set
them alight.
"""
import numpy as np

from .solids import cylinder, ring, union

DIAMETER = 39.0  # the widest common ones; many are 36 to 38
BODY = 18.0  # height of the body
TALL = 42.0  # with its plastic flame, the tallest common ones
FLAME = 25.0  # height of the glowing middle above the light's own foot
PLAY = 0.5  # gap per side around the body
SWITCH = 14.0  # radius of the hole under the light, to reach its switch and to push it out
POCKET = DIAMETER / 2 + PLAY  # inner radius of the holder
WALL = 1.2  # wall of the holder


def cup(z, floor=1.6, deep=4.0):
    """Holder: a floor with a hole for the switch and a low rim. The light's foot rests at z + floor."""
    return union([ring(SWITCH, POCKET + WALL, z, z + floor), ring(POCKET, POCKET + WALL, z, z + floor + deep)])


def body(z, tall=TALL):
    """The room a light needs when its foot rests at height z. Nothing else may be inside it."""
    return union([cylinder(DIAMETER / 2, z, z + BODY), cylinder(9.0, z + BODY - 1, z + tall)])


def frame(stem):
    """3x3 matrix that stands a light up along `stem`, the way from its foot to its flame."""
    up = np.asarray(stem, float) / np.linalg.norm(stem)
    side = np.cross((0, 1, 0) if abs(up[1]) < 0.9 else (1, 0, 0), up)
    side /= np.linalg.norm(side)
    return np.stack([side, np.cross(up, side), up], 1)
