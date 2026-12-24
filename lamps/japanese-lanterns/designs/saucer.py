"""Flying Saucer: a ring of portholes, a cockpit and an antenna. It stands loose on its landing gear and can take off."""
import numpy as np
from manifold3d import Manifold

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, below, cylinder, flat, revolve, union

LEAN = 50.0  # degrees from upright, inwards or outwards. A saucer should be flat, and flatter than this would not print
SLOPE = np.tan(np.radians(LEAN))
BASE = 37.5  # radius of the saucer where it stands on the print bed
# The wall from there up: how long each stretch is, how it leans at its start and how at its end
BELLY, RIM, DECK = (11.4, LEAN, LEAN), (6.1, LEAN, -LEAN), (29.6, -LEAN, -LEAN)
DOME = (1.0, 0, 0), (16.0, 0, -LEAN), (8.4, -LEAN, -LEAN)
NECK = 1.4  # the straight edge on top, which goes into the groove of the antenna

HOLES, HOLE = 24, 2.3  # how many portholes, and their radius
BESIDE = 4.0  # from the middle of the portholes to the ribs above and below them

# The landing gear prints upside down, so its heights here run down from the face that carries the saucer.
CONE = 30.5, 36.0  # this face, and how far the cone below it widens. The saucer slides down it into its place
SEAT = 34.5  # radius of the edge in the floor of the saucer that rests on the cone
SINK = 10.5  # how deep the light stands in its pot. Any higher, and its own body would keep the light off the belly
HATCH = 16.4  # radius of the hole under the light
TALL = 25.5  # from the face down to the table
STANCE = 40.0  # radius on which the three pads stand
ANKLE = TALL - 4.6  # where a leg meets its pad
RODS = (3.1, 1, 13), (2.2, 12, ANKLE)  # the sleeve and the rod of a leg: radius, from here, to here


def outline(*stretches):
    """Points (radius, height) of a wall that leans as told."""
    line = [np.array([[BASE, 0.0]])]
    for long, a, b in stretches:
        n = max(2, round(long / 0.8))
        lean = np.radians(a + (b - a) * (np.arange(n) + 0.5) / n)
        line.append(line[-1][-1] + np.cumsum(np.c_[np.sin(lean), np.cos(lean)] * long / n, 0))
    return np.vstack(line)


HULL = outline(BELLY, RIM, DECK)
SKIN = paper.Skin(outline(BELLY, RIM, DECK, *DOME), creases=(len(HULL) - 1,), neck=NECK)
MIDDLE = BELLY[0] + RIM[0] / 2  # where the portholes sit along the wall


def porthole():
    """Round, but its sides close in no faster than a layer can follow, and the last gap at the top is 1.2 mm wide."""
    a = np.radians(56)
    t = np.linspace(-np.pi - a, a, 41)
    top = HOLE * np.sin(a) + (HOLE * np.cos(a) - 0.6) / np.tan(a)
    shape = flat([*zip(HOLE * np.cos(t), HOLE * np.sin(t)), (0.6, top), (-0.6, top)])
    return shape.extrude(20).transform([[0, 0, 1, 35], [1, 0, 0, 0], [0, 1, 0, SKIN.rz(MIDDLE)[1]]])


def saucer():
    """Ribs on the deck and, by day unseen, inside the belly. The rim and the dome stay plain."""
    belly = np.arange(MIDDLE - BESIDE, 1.5, -3.1)[::-1]
    deck = np.linspace(MIDDLE + BESIDE, BELLY[0] + RIM[0] + DECK[0] - 2.8, 9)
    floor = [(SEAT + 0.2, 0), (BASE - 0.4, 0), (BASE + 1, 1.2), (SEAT - 1.2 * SLOPE, 1.2)]
    return paper.shell(SKIN, [*belly, *deck], flange=False) + revolve(floor) - around(porthole(), HOLES)


def middle(z):
    """How far out the middle of a leg is at this height. Below the ankle the pad takes over."""
    return 25 + (STANCE - 25) * (z - 2) / (ANKLE - 2)


def pad():
    """It widens from the end of the rod by as much as a wall may lean."""
    half = [(0, ANKLE - 0.6), (2.2, ANKLE - 0.6), (2.8, ANKLE), (6.5, TALL - 1.2), (6.5, TALL - 0.4), (6.1, TALL), (0, TALL)]
    return revolve(half, 48).translate([STANCE, 0, 0])


def leg():
    """Like a shock absorber: a sleeve, a thinner rod and a round pad."""
    oval = np.hypot(1, (STANCE - 25) / (ANKLE - 2))  # a round rod that leans is an oval when cut level
    rod = lambda r, a, b: Manifold.batch_hull([cylinder(r, z, z + 0.01, seg=48).scale([oval, 1, 1]).translate([middle(z), 0, 0]) for z in (a, b)])
    return union([rod(*r) for r in RODS] + [pad()])


def gear(legs):
    """A low cone with a pot in the middle. The light stands on the slope at the bottom of the pot, which centres it."""
    face, wide = CONE
    edge = (wide - face) / SLOPE
    outside = revolve([(0, 0), (face, 0), (wide, edge), (wide, edge + 0.8), (22.3, edge + 0.8),
                       (21.8, SINK + 0.6), (18.4, SINK + 4.2), (0, SINK + 4.2)])
    hollow = revolve([(22, 2), (face - 1, 2), (wide - 1.9, 2 + (wide - 0.9 - face) / SLOPE), (wide - 1.9, 9), (22, 9)])
    inside = revolve([(0, -1), (22, -1), (20, 1), (20, SINK), (HATCH, SINK + (20 - HATCH) / SLOPE), (HATCH, 30), (0, 30)])
    return outside - hollow + around(legs, 3, 30) - inside


def antenna():
    """A lid that carries on the curve of the dome, and a mast that is thick enough to be a handle."""
    edge, collar = SKIN.points[-1, 0] + 1.4, 3.4
    r = np.linspace(edge, collar, 16)
    lid = zip(r, 1.4 + 3.8 * (1 - ((r - collar) / (edge - collar)) ** 1.6))
    a = np.radians(np.linspace(-50, 90, 15))
    ball = zip(2.8 * np.cos(a), 20.6 + 2.8 * np.sin(a))
    return revolve([(0, 0), (edge, 0), *lid, (collar, 6), (1.8, 6.5), *ball]) - foot.groove(SKIN, NECK)


def build():
    lift, over = TALL - (SEAT - CONE[0]) / SLOPE, move(z=TALL, roll=180)
    parts = [
        Part("saucer", "Saucer", "white", saucer(), [move(z=lift)], (0, 0, 34), "Prints as it stands.", bridge=1.2),
        Part("gear", "Landing gear", "black", gear(leg()), [over], note="Prints upside down, with its legs in the air."),
        Part("antenna", "Antenna", "black", antenna(), [move(z=lift + SKIN.height - NECK)], (0, 0, 52), "Prints as it stands."),
    ]
    # In the small line drawing the legs are lines that begin under the cone, and the dome ends where the lid begins.
    hull, lid = parts[0].placed()[0], parts[2].placed()[0]
    solids = [("white", below(hull, lid.bounding_box()[2])), ("black", gear(pad()).transform(over[:3])), ("black", lid)]
    lines = [("black", r, [(middle(z) * np.cos(t), middle(z) * np.sin(t), TALL - z) for z in (max(a, 8), b)])
             for t in np.radians((90, 210, 330)) for r, a, b in RODS]
    return Lamp("saucer", "Flying Saucer", "空飛ぶ円盤", parts, (0, 0, TALL - SINK - 0.5 / SLOPE + light.FLAME),
                [Move("Let it take off", ("saucer", "antenna"), shift=(0, 0, 45))], {"solids": solids, "lines": lines})
