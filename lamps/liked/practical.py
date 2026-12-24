"""Retro and practical."""
import numpy as np
from kit import Sketch, ball, box, cylinder, loop, prism, rounded, turned  # noqa: F401


def cosylux():
    """A half ball over a smaller bowl that hides the bulb, on a thin pole."""
    foot = turned((13, 0), (13, 1.5), (12.2, 5), (9.6, 9), (5.5, 11.8), (1, 13))
    bowl = turned((2, 102), (6.5, 103.4), (9.6, 106.8), (10.6, 111), (10.6, 113))
    dome = turned((20, 112.6), (19.6, 117), (17.2, 123.4), (12.4, 128.6), (6, 131.6), (1.8, 132.4), (1.8, 135), (1, 136))
    return Sketch("cosylux", [("black", foot + dome), ("white", bowl)], [("black", 1.1, [(0, 0, 12), (0, 0, 103)])], flame=(0, 0, 110))


def vastmarke():
    """A shallow bowl of white glass that glows all over, with a flat round charger on a dark ring in its middle."""
    glass = turned((21, 0), (22, 0.9), (27, 2.4), (30, 4.4), (17, 4.7), (12.5, 6.6))
    puck, ring = turned((10.2, 8.3), (10.2, 13)), turned((11.6, 6.6), (11.6, 8.3))
    # Cut into layers a bowl would look like a lid, so its wall is a stack of white hoops with fine dark ones between them.
    hoops = [("white", 1.3, 30.6, 4.6), ("white", 1.3, 32, 6), ("black", 0.25, 33.1, 6.2), ("white", 1.3, 33.2, 7.6), ("white", 1.3, 34, 9.2),
             ("black", 0.25, 35.2, 9.4), ("white", 1.3, 34, 10.7), ("black", 0.3, 32.6, 11.2), ("black", 0.2, 10.2, 13)]
    wall = [(colour, thick, loop(r, z=z, upright=False, steps=36)) for colour, thick, r, z in hoops]
    return Sketch("vastmarke", [("white", glass), ("white", puck), ("black", ring)], wall, flame=(0, 0, 8))


def litra_beam():
    """A slim light bar with round ends on a flat pole with a round foot. Its front and its back glow, the body between them is dark."""
    z, a = 92, np.radians(np.arange(-90, 91, 22.5))
    front, body, back = ("white", -4.8, -1.6), ("black", -1.6, 2), ("white", 2, 4.8)

    def side(x, y):
        """The round end on the right (x = 39) or on the left (-39), going round to the left."""
        way = np.sign(x)
        return [(x + way * 5.2 * np.cos(b), y, z + way * 5.2 * np.sin(b)) for b in a]
    slabs = [(colour, prism(rounded(88, 11, 5.3, 8), -y1, -y0).rotate([90, 0, 0]).translate([0, 0, z])) for colour, y0, y1 in (front, body, back)]
    # The left end is made of sheets, because layers would leave it ragged.
    ends = [(colour, 0, [*side(-39, y0), *side(-39, y1)[::-1]]) for colour, y0, y1 in (back, body, front)]
    rim = ("black", 0.3, [*side(39, -5), *side(-39, -5), side(39, -5)[0]])
    neck = [("black", 2.3, [(0, 0, 5), (0, 0, 77)]), ("black", 1, [(0, 0, 76), (0, 0, 88)]), ("black", 1.3, [(-2.2, 0, 83), (2.2, 0, 83)])]
    return Sketch("litra-beam", [*slabs, ("black", turned((18, 0), (18, 4), (17, 5.4)))], [*neck, *ends, rim], flame=(0, 0, z))


SKETCHES = [cosylux, vastmarke, litra_beam]
