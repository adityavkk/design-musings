"""Drum: a paper drum between two black caps, after the old lantern whose paper folds flat into its caps.

Here it is the hoop that folds away. It is half of the rim of the upper cap, and stands up to carry the lamp.
"""
import numpy as np
from manifold3d import Manifold

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import box, cylinder, flat, polygon, prism, revolve, ring

R = 34.0  # foot, cap and hoop all end on this circle
CAP = 6.2  # height of the foot's rim and of the cap
SHOWS = 64.0  # of the paper, between them
EDGE, SWELL = 31.9, 1.1  # radius of the paper in the caps, and how much it swells in the middle
SEAT = 2.4  # the paper stands on the floor of the foot, behind its rim
SINK = 1.2  # and goes this deep into the cap. Any deeper, and the groove would come too close to the holes for the pins
LID, HOLE = 1.8, 15.0  # thickness of the cap inside its rim, and radius of its opening

WIDE, THICK = 2.4, 3.8  # the hoop when folded: how far it reaches inwards, and its height
PIN = 1.2  # its two pins are eight-sided and lie on the print bed, so their middle is this far from one face
REACH = 2.0  # their length
AXIS = CAP - THICK + PIN  # height of their middle
LEDGE = AXIS - PIN - 0.2  # the folded hoop lies on this step. Those 0.2 are the room it needs to turn
PLAY = 0.35  # between the hoop and the cap
SOFT = 1.0  # radius of the upper edge

TALL = CAP - SEAT + SHOWS + SINK
STEPS = np.linspace(0, 1, 9)
SKIN = paper.Skin(np.c_[EDGE + SWELL * np.sin(np.pi * STEPS) ** 2, TALL * STEPS])


def soft(r, z):
    """A round upper edge, for an outline that comes up at radius r and goes on inwards at height z."""
    a = np.linspace(0, np.pi / 2, 5)
    return np.c_[r - SOFT + SOFT * np.cos(a), z - SOFT + SOFT * np.sin(a)]


def shade():
    pitch = SHOWS / round(SHOWS / 3.1)
    return paper.shell(SKIN, paper.evenly(SKIN, pitch, CAP - SEAT + pitch, SINK + pitch), np.arange(8) * 45 + 22.5)


def base():
    """A shallow tray: the light stands in its middle, and its rim hides the lower edge of the paper."""
    inner = EDGE + 0.4
    rim = revolve([(inner, SEAT - 1), (R, SEAT - 1), (R, CAP - 0.4), (R - 0.4, CAP), (inner + 0.4, CAP), (inner, CAP - 0.4)])
    return foot.solid_foot([(R - 0.8, 0), (R, 0.8), (R, SEAT)]) + rim


def cap():
    """A shallow tray too, and it prints as it stands. Half of its rim is missing: that is the hoop."""
    wall = R - WIDE - PLAY
    inner = wall - REACH - 1  # that much stays behind the pins
    body = revolve([(HOLE, 0.3), (HOLE + 0.3, 0), (R - 0.3, 0), (R, 0.3), *soft(R, CAP), (inner + 0.4, CAP), (inner, CAP - 0.4),
                    (inner, LID), (HOLE + 0.4, LID), (HOLE, LID - 0.4)])
    room = ring(wall, R + 9, LEDGE, CAP + 1) ^ box(-99, 99, -99, THICK - PIN + PLAY, 0, 9)
    hole = cylinder(PIN / np.cos(np.pi / 8) + 0.4, wall - REACH, wall + 1, seg=32).rotate([0, 90, 0]).translate([0, 0, AXIS])
    return body - room - foot.groove(SKIN, SINK) - hole - hole.mirror([1, 0, 0])


def hoop():
    """Half a ring with a pin at each end. It prints lying down, and springs open to go over the cap."""
    inner, e = R - WIDE, 0.4
    band = revolve([(inner + e, 0), (R - e, 0), (R, e), *soft(R, THICK), (inner + e, THICK), (inner, THICK - e), (inner, e)])
    heel = [(0.6 - PIN, 0), (99, 0), (99, THICK), (-PIN, THICK), (-PIN, 0.6)]  # square on one side, so that the hoop stands on it
    band ^= prism(flat(heel), -99, 99).rotate([90, 0, 90])
    band = band.trim_by_plane([0, -1, 1], (1.2 - R) / np.sqrt(2))  # a flat for a fingernail
    pin = Manifold.batch_hull([prism(polygon(8, 2 * PIN - d), 0, h) for d, h in ((0, REACH), (1.0, REACH + 0.5))])
    pin = pin.rotate([0, -90, 0]).translate([inner + 0.5, 0, PIN])
    return band + pin + pin.mirror([1, 0, 0])


def build():
    top = CAP + SHOWS
    axis = top + AXIS
    a = np.linspace(0, np.pi, 40)
    arch = np.c_[(R - WIDE / 2) * np.cos(a), 0 * a, axis + (R - WIDE / 2) * np.sin(a)]
    parts = [
        Part("shade", "Paper drum", "white", shade(), [move(z=SEAT)], (0, 0, 26), "It locks onto the foot with a sixth of a turn."),
        Part("foot", "Foot", "black", base(), note="Prints as it stands. The switch of the light goes over the hole."),
        Part("cap", "Cap", "black", cap(), [move(z=top)], (0, 0, 46), "Prints as it stands. The paper is glued into the groove underneath.", bridge=2),
        Part("hoop", "Hoop", "black", hoop(), [move(y=-PIN, z=axis, roll=90, turn=180)], (0, 0, 66), "Prints lying down. Its two pins click into the rim of the cap."),
    ]
    moves = [Move("Fold the hoop down", ("hoop",), turn=90, axis=(1, 0, 0), pivot=(0, 0, axis)),
             Move("Twist it loose", ("shade", "cap", "hoop"), turn=60)]
    sketch = {"solids": [(p.colour, *p.placed()) for p in parts[:3]], "lines": [("black", WIDE / 2, arch)]}
    return Lamp("drum", "Drum", "箱提灯", parts, (0, 0, foot.FLOOR + light.FLAME), moves, sketch)
