"""Handbell: a school bell with a turned handle. Pick it up, and the light stays on the table where the clapper would hang."""
import numpy as np

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import cylinder, revolve, ring

SEAT = 2.4  # the lip floats this far above the table, and the dish hides in its shadow
RIM = 30.4  # radius of the dish
NECK = 1.4  # the straight edge on top of the paper, which goes into the groove of the handle

# The bell from the lip up, (radius, height). It leans to 50 degrees in the shoulder. Any flatter would not print, so
# there the black crown of the handle takes over and closes the dome.
SKIN = paper.Skin([(39.4, 0), (40, 0.5), (40, 2), (35.7, 6.5), (31.9, 13.7), (29.3, 23.1), (27.9, 32.6),
                   (25.8, 41.2), (21.8, 48.1), (16.8, 52.9)], creases=(1, 2), neck=NECK)
# The lip and the dome are plain. The hoops run between two stronger lines, where a founder would set them.
LOW, *HOOPS, HIGH = paper.evenly(SKIN, 3.1, 9, 17.9)


def wire(v, out=0.7, wide=2.0):
    """A soft raised line around the bell at this place along its wall."""
    t = np.linspace(-1, 1, 13)
    r, z = SKIN.rz(v + t * wide / 2)
    return revolve([*zip(r + out * (1 + np.cos(np.pi * t)) / 2, z), *zip(r[::-1] - 0.4, z[::-1])])


def bell():
    """Its floor has a hole for the light. The edge of the hole slopes, so that it finds the ring of the dish by itself."""
    return paper.shell(SKIN, HOOPS, locks=False) + wire(LOW) + wire(HIGH) - cylinder(paper.FREE_R + 0.9, -0.01, 0.9, paper.FREE_R)


def dish():
    """The bell stands on its raised edge."""
    return foot.solid_foot([(RIM - 1.4, 0), (RIM, 1.4), (RIM, SEAT)], tabs=False) - ring(foot.RIM, RIM - 2.4, foot.FLOOR, 9)


def handle():
    """Crown, ferrule, grip and ball, cut in with sharp corners as on a lathe."""
    crown = [(18, 0), (18.3, 0.3), (18.3, 1.1), (15.3, 3.4), (11.6, 5.1), (7.8, 6.1), (6.7, 6.6), (6.7, 8.8), (4.8, 9.8)]
    grip = [(5.2, 14.5), (7, 22.5), (8, 30.5), (7.5, 39), (6, 47.6), (4.75, 55.5)]
    a = np.radians(np.linspace(-43, 90, 9)[1:])
    ball = [*zip(6.5 * np.cos(a), 59 + 5.1 * np.sin(a))]
    return foot.turned(crown + grip + ball, creases=(2, 5, 6, 7, 8, 14)) - foot.groove(SKIN, NECK)


def build():
    parts = [
        Part("bell", "Bell", "white", bell(), [move(z=SEAT)], (0, 0, 24), "Prints as it stands, on its lip and its floor."),
        Part("dish", "Dish", "black", dish(), note="Prints as it stands."),
        Part("handle", "Handle", "black", handle(), [move(z=SEAT + SKIN.height - NECK)], (0, 0, 44),
             "Prints standing on its crown, with full infill, because its neck is thin."),
    ]
    moves = [Move("Pick it up by the handle", ("bell", "handle"), shift=(0, 0, 48))]
    return Lamp("handbell", "Handbell", "振鈴", parts, (0, 0, foot.FLOOR + light.FLAME), moves)
