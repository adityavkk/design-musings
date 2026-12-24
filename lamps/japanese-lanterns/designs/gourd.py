"""Double Gourd: a gourd bottle with a cord round its waist. Pull the stopper, and it throws a patch of light on the ceiling."""
import numpy as np
from manifold3d import Manifold

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, union

FOOT = 3.6  # height of the foot
SOLE = 25.0  # and its radius, 3 mm inside the edge of the gourd, so that only a line of shadow shows
# Outline of the gourd: (radius, height above the foot). No wall leans by more than 49 degrees.
GOURD = [(28, 0), (34.6, 7), (38.4, 14.8), (39.2, 22.8), (37, 31.6), (31, 40.2), (22.6, 48.2), (17, 55.6), (17.8, 61.8), (21.3, 67.6),
         (23.3, 73.6), (22.7, 79.8), (18.9, 86), (13.4, 91.4), (9.4, 95.6), (8, 99.6), (7.8, 103)]
SKIN = paper.Skin(GOURD)
SKIN.columns = 96  # sides of every circle: round to 0.02 mm, and the files stay small in spite of all the hoops
HOOPS = paper.evenly(SKIN, 3.28)
TIED = 20  # the hoop at the narrowest place is left out, and the cord lies there instead

MOUTH = GOURD[-1][0] - paper.WALL
PLUG = MOUTH - paper.SEAM - 0.4  # the stopper goes in loosely, and a slope of 45 degrees rests on the edge of the mouth
DEEP = 5.0
CORK = [(PLUG - 0.5, 0), (PLUG, 0.8), (PLUG, DEEP), (MOUTH + 0.15, DEEP + MOUTH + 0.15 - PLUG), (7.5, 9.6), (7.9, 13), (7.6, 14.1), (6.8, 14.7)]

WAIST_R, WAIST_Z = SKIN.rz(HOOPS[TIED])
CORD = 2.2  # thickness of the cord
CORD_R = WAIST_R + 0.15 + CORD / 2  # radius of its middle line
GAP = 76.0  # degrees left open at the back. To go over the waist it opens by 14 mm, which stretches its material by 1.2 %
PULL = 1.5  # the knot draws the cord this far off the waist, and that leaves room for the back of the knot
LIE = 0.8  # the middle of a cord lies this high above the bed, which cuts a flat strip off its back

TILT = 37.2  # the knot and its ends lean back over the shoulder of the gourd, this far from upright
BACK = 1.2  # how far the middle of the cord lies above the back of the knot
WRAP = [(-2.9, 2.1, 0), (-2.5, 1.7, 1.6), (0, 0, 3.2), (2.5, -1.7, 1.6), (2.9, -2.1, 0)]  # the turn of cord that crosses the knot
# The two ends, from the knot down: (to the side, up). Then how each tassel hangs, in degrees.
ENDS = [([(-1.2, -1), (-2.8, -3.6), (-3.7, -6.8), (-4.1, -9.6)], -5), ([(1.2, -1), (2.6, -3), (3.3, -5), (3.6, -7)], 4)]
TASSEL = [(2.1, 0), (1.95, 2.5), (1.4, 6), (1.2, 6.9), (1.7, 8), (1.55, 9.1), (0.9, 9.7)]  # as from a lathe, its end first


def rope(points, steps=10):
    """A round cord through these points."""
    at, long = paper.curve(np.array(points, float))
    balls = [Manifold.sphere(CORD / 2, 24).translate(p) for p in at(np.linspace(0, long, steps + 1)).tolist()]
    return union([Manifold.batch_hull([a, b]) for a, b in zip(balls, balls[1:])])


def ring():
    """Middle line of the cord, from one side of the opening to the other. The knot sits in the middle of it."""
    a = np.linspace(-1, 1, 81) * (180 - GAP / 2)
    r, a = CORD_R + PULL * (1 - np.cos(np.pi * np.clip((50 - abs(a)) / 38, 0, 1))) / 2, np.radians(a)
    return np.c_[r * np.sin(a), -r * np.cos(a), 0 * a]


def knot(place):
    """The knot and its two ends in one piece, as it prints: on its back. The cord goes into a groove there, and the
    back is cut to the shape of the gourd."""
    parts = [Manifold.sphere(1, 48).scale([3.5, 3.3, 2.9]).translate([0, 0, 1]), rope(WRAP)]
    for points, turn in ENDS:
        tassel = foot.turned(TASSEL).translate([0, 0, -TASSEL[-1][1]]).rotate([-90, 0, turn])
        parts += [rope([(*p, LIE) for p in points]), tassel.translate([*points[-1], LIE])]
    gourd = paper.core(SKIN, -0.3).transform(np.linalg.inv(place)[:3])
    return above(union(parts), 0) - foot.opening(-20, 20, CORD / 2 + 0.2, BACK + CORD / 2 + 0.1) - gourd


def sketch(solids, place):
    """For the small line drawing, where the knot would be lost between two level cuts."""
    there = lambda points: np.array(points) @ place[:3, :3].T + place[:3, 3]
    lines = [("black", CORD / 2, ring() + [0, 0, FOOT + WAIST_Z]), ("black", 3, there([(-0.6, 0, 1), (0.6, 0, 1)]))]
    for points, turn in ENDS:
        end, down = np.array([*points[-1], LIE]), np.array([np.sin(np.radians(turn)), -np.cos(np.radians(turn)), 0])
        lines += [("black", CORD / 2, there([(*p, LIE) for p in points])), ("black", 1.8, there([end + 1.5 * down, end + 8 * down]))]
    return {"solids": solids, "lines": lines}


def build():
    up, lean = move(z=FOOT), np.radians(TILT)
    tied = move(y=-CORD_R - PULL + BACK * np.cos(lean), z=WAIST_Z - BACK * np.sin(lean), roll=90 - TILT)
    parts = [
        Part("shade", "Gourd", "white", paper.shell(SKIN, np.delete(HOOPS, TIED), np.arange(8) * 45.0), [up], (0, 0, 24),
             "Prints as it stands. The three notches in its floor lock it onto the foot."),
        Part("foot", "Foot", "black", foot.solid_foot([(SOLE - 0.8, 0), (SOLE, 0.8), (SOLE, FOOT)]), note="Prints as it stands. The switch of the light goes over the hole."),
        Part("cord", "Cord", "black", above(rope(ring() + [0, 0, LIE], 80), 0), [up @ move(z=WAIST_Z - LIE)], (0, -34, 24),
             "Prints lying flat. It is open at the back and springs over the waist."),
        Part("knot", "Knot", "black", knot(tied), [up @ tied], (0, -50, 24), "One piece with both tassels, printed on its back. The cord goes into the groove there.", bridge=3),
        Part("stopper", "Stopper", "black", foot.turned(CORK, creases=(1, 2, 3)), [up @ move(z=SKIN.height - DEEP - (MOUTH - PLUG))], (0, 0, 44),
             "Prints as it stands. It rests loosely in the mouth."),
    ]
    moves = [Move("Pull the stopper", ("stopper",), shift=(0, 0, 30)), Move("Twist it loose", ("shade", "cord", "knot", "stopper"), turn=60)]
    drawn = [(p.colour, *p.placed()) for p in parts if p.name not in ("cord", "knot")]
    return Lamp("gourd", "Double Gourd", "瓢箪", parts, (0, 0, foot.FLOOR + light.FLAME), moves, sketch(drawn, up @ tied))
