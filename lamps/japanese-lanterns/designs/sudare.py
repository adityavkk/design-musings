"""Two Blinds: a tube of white paper behind two blinds of black reeds.

The inner blind leans one way and the outer blind the other, so their gaps line up only in places: three pools
of light, one above the other. Turn the outer blind by a single reed and every pool climbs to the place of the
next. Nothing is glued: the paper, in one piece with its roof, plugs into the stand and keeps the outer blind on.
"""
import numpy as np
from manifold3d import CrossSection, OpType

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import revolve, ring, rounded, union

WALL = 0.84  # paper: two printed lines, so that it glows
PAPER = 21.5  # its outer radius; the light just passes inside
WIDE, DEEP = 1.26, 1.68  # one reed: three printed lines wide and four deep, its corners rounded by one
BACK, HIGH = 1.26, 0.8  # depth and height of the threads that hold the reeds; the reeds stand out in front of them
FIT, SLIDE = 0.12, 0.4  # gaps per side: paper pressed into its socket, and everything that slides or turns
INNER = PAPER + SLIDE  # inside of the inner blind
OUTER = INNER + DEEP + SLIDE  # inside of the outer blind
DISC = OUTER + DEEP + 5  # roof and foot have the same radius; the roof stands out far enough to pull it up by
REEDS = 47, 52  # a reed every 3 mm on both blinds: that keeps the pools level from wherever you look

BAND, BANDS = 32.0, 3  # from one pool of light to the next; over this height each blind leans by half a gap
FOOT = 2.4  # thickness of the disc on the table
AIR = 2.0  # the outer blind hangs this far from the foot and from the roof
LOW = 17.0  # the paper comes into view here, a little below the top of the light's body
SEAT = LOW - 4  # and stands here, in its socket
TOP = LOW + BANDS * BAND  # the inner blind ends here and carries the outer one
LIP = 1.6  # height of the ring that the outer blind hangs by
ROOF = TOP + LIP + AIR
THREADS = [LOW + BAND / 2 * i for i in range(2 * BANDS)]  # any further apart and the reeds would sway under the nozzle
FACE = 24  # the pools stand whole when you look from here, in degrees to the right of the front


def blind(inside, count, side, low, high, threads, start=0.0):
    """Reeds from `low` to `high` that lean to one side, 1 or -1, and their threads. `start` moves them round by part of a gap."""
    step = 360 / count
    lean = side * step / 2 / BAND  # degrees per mm of height
    turn = lambda z: FACE - 90 + step * start + lean * (z - LOW)
    reed = rounded(DEEP, WIDE, 0.42, 3).translate([inside + DEEP / 2, 0])
    flat = CrossSection.batch_boolean([reed.rotate(turn(low) + step * i) for i in range(count)], OpType.Add)
    reeds = flat.extrude(high - low, 1, lean * (high - low)).translate([0, 0, low])  # one joint halfway keeps them on the round
    return union([reeds] + [ring(inside, inside + BACK, z - HIGH / 2, z + HIGH / 2, count).rotate([0, 0, turn(z)]) for z in threads])


def lines(inside, count, side, low, high, threads, start=0.0):
    """The same blind for the small line drawing."""
    step, r = 360 / count, inside + DEEP / 2
    at = lambda i, z: (r * np.cos(a := np.radians(FACE - 90 + step * (i + start + side * (z - LOW) / 2 / BAND))), r * np.sin(a), z)
    return [("black", 0.8, [at(i, low), at(i, high)]) for i in range(count)] + [("black", 0.45, [at(i, z) for i in range(count + 1)]) for z in threads]


def holder():
    """Foot, holder for the light and socket for the paper."""
    room, neck, wide = light.POCKET, light.POCKET + 1.26, INNER + DEEP
    return revolve([
        (light.SWITCH, 0), (DISC - 1.4, 0), (DISC, 1.4), (DISC, FOOT), (neck, FOOT), (wide, LOW - 2), (wide, LOW),
        (INNER, LOW), (PAPER + FIT, LOW - 0.6), (PAPER + FIT, SEAT), (room + 0.6, SEAT), (room, SEAT - 0.6), (room, 1.6), (light.SWITCH, 1.6)])


def stand():
    """The holder and the inner blind, in one piece."""
    return union([holder(), blind(INNER, REEDS[0], 1, LOW, TOP, THREADS), ring(INNER, INNER + DEEP, TOP - 1.2, TOP)])


OUTSIDE = OUTER, REEDS[1], -1, FOOT + AIR, TOP + LIP, [LOW - BAND / 4, *THREADS], 0.5  # one more thread keeps the free tips short and strong


def outer_blind():
    return union([blind(*OUTSIDE), ring(INNER, OUTER + BACK, TOP, TOP + LIP)])


def paper():
    """Tube and roof. The middle of the roof is as thin as the walls and glows as well."""
    inside, top = PAPER - WALL, ROOF + 1.4
    return revolve([(0, top - 0.8), (inside, top - 0.8), (inside, SEAT), (PAPER, SEAT), (PAPER, ROOF),
                    (DISC - 1, ROOF), (DISC, ROOF + 1), (DISC, top), (0, top)])


def upside_down(name, title, colour, m, up, note, **more):
    """A part that prints with its top on the bed."""
    top = m.bounding_box()[5]
    on_bed = m.rotate([180, 0, 0]).translate([0, 0, top])
    return Part(name, title, colour, on_bed, [move(z=top, roll=180)], (0, 0, up), note, **more)


def build():
    parts = [
        Part("stand", "Stand with the inner blind", "black", stand().simplify(0.01), bridge=2.0,
             note="Prints as it stands. The light drops in from above, its switch over the hole."),
        upside_down("blind", "Outer blind", "black", outer_blind().simplify(0.01), 2 * BAND,
                    "Prints upside down, on the ring it hangs by.", bridge=2.0),
        upside_down("paper", "Paper and roof", "white", paper(), 4 * BAND,
                    "Prints upside down, roof on the bed. It holds in the stand without glue."),
    ]
    # Every reed that goes by lifts the pools to the next place. Four of them are enough to see it.
    moves = [Move("Turn the outer blind", ("blind",), turn=4 * 360 / REEDS[1]), Move("Lift the paper out", ("paper",), shift=(0, 0, 110))]
    return Lamp("sudare", "Two Blinds", "簾", parts, (0, 0, 1.6 + light.FLAME), moves, {
        "solids": [("black", holder()), ("white", paper())], "lines": lines(INNER, REEDS[0], 1, LOW, TOP, []) + lines(*OUTSIDE)})
