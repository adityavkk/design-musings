"""Fugu: a round paper lantern laid on its side. The lower opening has grown a tail, the upper one says oh.

The paper is one print that stands on its tail, so the hoops run round the fish from tail to mouth. Its belly is
a true ball and lies loosely in a black ring: push the fish and it looks up, down or at its neighbour. The light
stands on a solid piece of the same ball. That piece turns along, but lift the fish and it stays in the ring.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import box, cylinder, flat, prism, revolve, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
R = 36.0  # radius of the paper ball; the light with its plastic flame stands in the middle of it
ROLL = R + LINE  # radius over the hoops: the ball that turns in the ring
SPACING = 4.5  # of the hoops, along the paper

# How far the paper may lean from upright while it prints, in degrees. Past that the ball goes over into cones.
OUT, IN = 52.0, 55.0  # towards the tail each layer hangs out over the last; towards the mouth only the hidden inside does
REACH = 54.5  # what the printer can follow on the outside
MOUTH = 6.5  # outer radius of the paper at the mouth
ROOT, BEND, SLIM = 6.6, 26.0, 18.0  # the same at the tail, the radius of the curve that leads there, and its last lean

REST, LOOK = 5.0, 25.0  # degrees: how far the fish looks up by itself, and how much more it can
HALL = light.DIAMETER / 2 + light.PLAY  # radius of the opening in the belly; the fish is lifted off over the light
BRIM = -26.4  # the opening widens downwards from here, so the fish finds its place on the belly (0 is the ball's middle)
STAGE = BRIM - 1.0  # the light stands here; the paper's edge just above keeps it from sliding when the fish looks up

HOLD = 25.0  # degrees from straight down: where the ring touches the ball
BAND = 2.4  # half the thickness of the ring
HIGH = ROLL + 0.8  # height of the ball's middle; its lowest point stays off the table

FLAT = 2.4  # thickness of the black piece on the back
GROOVE = -17.0  # its groove runs from the tail to here
GLUE = 0.15  # gap per side
EYE = 3.7  # radius


def lean(a):
    return np.array([np.sin(np.radians(a)), np.cos(np.radians(a))])


# The fish is drawn the way it prints: mouth up, its back towards y, the ball's middle at the origin.
# A point of its outline is (distance from the middle line, height).

ball = lambda a: R * lean(a)[::-1]
knee = ball(-OUT) - [ROOT + BEND * (lean(SLIM)[1] - lean(OUT)[1]), 0]  # what is left for a straight cone at the tail
DOWN = -knee[1] + knee[0] / np.tan(np.radians(OUT)) + BEND * (lean(OUT)[0] - lean(SLIM)[0])  # from the middle to the tail's end
UP = ball(IN)[1] + (ball(IN)[0] - MOUTH) / np.tan(np.radians(IN))  # and to the mouth

EYES = [move(tip=a, roll=-27) for a in (-46, 46)]  # from the mouth to the sides, then up: they sit wide and high
FINS = [move(turn=a) for a in (-8, 188)]  # one on each side, a little below the middle


def edge(on=0.0):
    """Outline of the paper from the tail to the mouth, and a little further on if need be."""
    stalk = [[ROOT, -DOWN] + BEND * (lean(a) - lean(SLIM))[::-1] * [-1, 1] for a in np.linspace(SLIM, OUT, 14)]
    return np.array([*stalk, *(ball(a) for a in np.linspace(-OUT, IN, 46)), (MOUTH - on * np.tan(np.radians(IN)), UP + on)])


def both(p):
    """The outline and its mirror image, filled."""
    return flat(np.r_[p, p[::-1] * [-1, 1]])


def ridge(q, t, n, high, foot):
    """Section of a raised line on the paper at q, where t runs along the paper and n away from it."""
    top = q + high * n
    back = t - n if t[1] > n[1] else np.array([-1 / n[0], 0])  # the upper side falls back at 45 degrees, but never below level
    return flat([top - 0.32 * t - foot, top - 0.32 * t, top + 0.32 * t, top + 0.32 * t + 1.1 * high * back, q - 0.4 * n - 0.72 * t][::1 if n[0] > 0 else -1])


def hoops(p):
    """Raised lines along the outline: what they add outside, and what of them has to go inside.

    Below each line the paper swells out no faster than the printer can follow. Towards the tail, where it leans
    out a lot already, there is no room for that and the line moves to the inside.
    """
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    at = lambda s: np.array([np.interp(s, run, c) for c in p.T])
    outside, inside = [], []
    for s in np.interp(0, p[:, 1], run) + SPACING * np.arange(-12, 13):
        if not 2.5 < s < run[-1] - 2.5:
            continue
        t = at(s + 0.1) - at(s - 0.1)
        t /= np.hypot(*t)
        n, spare = np.array([t[1], -t[0]]), np.sin(np.radians(REACH - np.degrees(np.arctan2(*t))))
        high = min(LINE, 2.6 * spare)
        outside.append(ridge(at(s), t, n, high, ((high + 0.1) / spare + 0.3) * lean(REACH)))
        if LINE - high > 0.05:
            inside.append(ridge(at(s) - PAPER * n, t, -n, LINE - high, 0.4 * t))
    return [CrossSection.batch_boolean(m, OpType.Add) for m in (outside, inside)]


def gate(*levels):
    """Solid in the shape of the opening in the belly, upright, from its (height, radius) at two levels.

    Its front is on top while the fish prints, so there the circle goes over into a low gable with a ridge of 8 mm.
    """
    a, k, points = np.radians(np.arange(0, 360, 3)), np.tan(np.radians(54)), []
    for z, r in levels:
        top = 4 / k - r * np.hypot(1, 1 / k)
        points += [(r * np.cos(b), r * np.sin(b), z) for b in a] + [(-4, top, z), (4, top, z)]
    return Manifold.hull_points(np.array(points))


def fan(r, soft=1.2):
    """Every fin is a fan with soft corners: its point at the origin, open towards y."""
    a = np.radians(np.linspace(50, 130, 25))
    cs = flat(np.r_[[(0, 0)], np.c_[r * np.cos(a), r * np.sin(a)]])
    return cs.offset(-soft, JoinType.Round, 2, 40).offset(soft, JoinType.Round, 2, 40)


def within(y0, y1, z0, z1):
    return CrossSection.square([y1 - y0, z1 - z0]).translate([y0, z0])


def across(cs, half):
    """Solid from a shape in the side view of the fish, as thick to the left of the middle as to the right."""
    return prism(cs, -half, half).rotate([90, 0, 90])


def copies(m, places):
    return union([m.transform(p[:3]) for p in places])


def body():
    """The paper with all its openings, in one piece."""
    side, (outside, inside) = both(edge()), hoops(edge())
    skin = (side + outside).revolve(144)
    room = (both(edge(2)).offset(-PAPER, JoinType.Miter, 4) - inside).revolve(144)
    room = room.trim_by_plane([0, 0, 1], 1.6 - DOWN)  # closed at the tail
    room = room.trim_by_plane([0, *lean(REST)[::-1]], BRIM + 1.6)  # thicker around the opening

    # The black piece lies in a white channel, so no light slips past it and nothing black shows through the mouth.
    groove = ((side.offset(9) - side.offset(-2.8)) ^ within(0, 60, -60, GROOVE)) + within(-5.2, 7, -60, 6.2 - DOWN)
    room -= across(groove.offset(PAPER, JoinType.Miter, 4) ^ within(-60, 60, -60, GROOVE), FLAT / 2 + GLUE + PAPER)

    rim = cylinder(EYE + 1.9, R - 0.6, R + 1.2, EYE + 0.9, 48)
    pit = revolve([(0, R + 0.05), (EYE + GLUE, R + 0.05), (EYE + GLUE, R + 0.7), (EYE + 9, R + 9.55), (0, R + 9.55)], 48)  # leaves the paper whole
    cuts = [
        (gate((-60, HALL + BRIM + 60), (BRIM, HALL)) + gate((BRIM, HALL), (-15, HALL))).rotate([REST - 90, 0, 0]),  # for belly and light
        cylinder(MOUTH - 1.1, 0, 60),
        across(groove, FLAT / 2 + GLUE),
        copies(pit, EYES),  # wider at the top, or its edge would be too thin to print
        copies(box(30, 60, -3.65, 3.65, -3.01, -1.45), FINS),
    ]
    return skin + copies(rim, EYES) - room - union(cuts)


def belly():
    """The piece that is missing in the ball. It prints on its flat side, and the light stands on that.

    It is smooth and a little rounder than the paper: level with it at the seam, with the hoops at the bottom.
    """
    whole = Manifold.sphere(ROLL - 1.87, 144).translate([0, 0, -1.87])
    return whole ^ gate((-60, HALL + BRIM + 59.8), (STAGE, HALL + BRIM - STAGE - 0.2))


def back():
    """Tail, back fin and the line between them, seen from the side."""
    whole = both(edge())
    line = (whole.offset(1.0) - whole.offset(-2.6)) ^ within(0, 90, -DOWN, GROOVE - 0.2)
    end = fan(19).rotate(180).translate([0, 7.4 - DOWN]) ^ within(-90, 90, -90, -DOWN)  # just clears the table when the fish looks up
    top = fan(14).rotate(-142).translate((R - 4.5) * lean(32)[::-1] * [1, -1]) - whole.offset(-2.6)
    return (line + end + top).offset(2.5, JoinType.Round, 2, 48).offset(-2.5, JoinType.Round, 2, 48)  # soft inner corners


def tail():
    """One flat piece that slides into its groove from behind."""
    whole = both(edge())
    under = np.sqrt((R - PAPER) ** 2 - GROOVE ** 2) - 0.3
    tongue = within(under - 1.8, under, GROOVE - 2, GROOVE + 3)  # goes under the paper; straight, or it could not slide in
    stem = whole.offset(-PAPER - 0.7) ^ within(-5, 90, -DOWN - 1, 6 - DOWN)
    return prism(back() + tongue + stem, 0, FLAT)


def blade():
    return fan(13.8, 2.4).translate([0, -4.2]) ^ within(-30, 30, 0, 60)


def side_fin():
    """The blade lies on the bed, and a tab for the slot in the paper rises from its root at 45 degrees."""
    t = 3 * LINE
    fold = np.array([(0, 0), (t, t), (t - 4, t + 4), (-4, 4)]) * np.sqrt(0.5)
    return prism(blade(), 0, t) + across(flat(fold), 3.5)


def mouth():
    """Lies on its face; the sleeve goes into the paper."""
    r, sleeve = MOUTH + 0.4, MOUTH - 1.25
    return revolve([(r - 2.5, 1.0), (r - 2.0, 0.5), (r - 1.4, 0), (r - 0.8, 0), (r - 0.2, 0.5), (r, 1.0), (r, 2.1), (sleeve, 2.1), (sleeve, 4.5), (r - 2.5, 4.5)], 64)


def eye():
    """Lies on its face. Through the small hole the paper behind it shows: with the light on, a spark in the eye."""
    return revolve([(0, 0), (EYE - 0.4, 0), (EYE, 0.4), (EYE, 1.3), (0, 1.3)], 48) - cylinder(0.75, -1, 2, 1.2, 24).translate([1.2, 1.2, 0])


def ring():
    """A round band with a flat foot."""
    a = np.radians(np.arange(0, 360, 7.5))
    r, z = (ROLL + 0.1 + BAND) * lean(HOLD) * [1, -1]
    return revolve(np.c_[r + BAND * np.cos(a), np.maximum(z + BAND * np.sin(a), -HIGH) + HIGH])


def sketch(parts):
    """For the small line drawing: ring, belly and paper in layers, the fins as sheets, mouth and eyes as lines."""
    a = np.radians(np.arange(0, 361, 15))
    level = lambda cs, z=0.0: [(x, y, z) for x, y in max(cs.to_polygons(), key=len)]
    of = {p.name: p for p in parts}
    thin = [("tail", 0, level(back(), FLAT / 2)), ("side-fin", 0, level(blade())), ("eye", EYE - 0.4, [(0, 0, 0.6), (0, 0, 0.1)]),
            ("mouth", 1.3, np.c_[(MOUTH - 0.7) * np.cos(a), (MOUTH - 0.7) * np.sin(a), 0 * a + 1])]
    return {"solids": [(p.colour, p.placed()[0]) for p in parts[:3]],
            "lines": [(of[n].colour, r, np.asarray(p) @ m[:3, :3].T + m[:3, 3]) for n, r, p in thin for m in of[n].places]}


def build():
    fish = move(z=HIGH, roll=90 - REST)
    parts = [
        Part("ring", "Ring", "black", ring(), note="Prints as it stands. The fish only lies in it, like a ball in a dish."),
        Part("belly", "Belly", "white", belly().rotate([180, 0, 0]).translate([0, 0, STAGE]), [move(z=HIGH + STAGE, roll=180)], (0, 0, 16),
             "Prints flat side down. Its short straight edge goes to the front."),
        Part("body", "Fish", "white", body().translate([0, 0, DOWN]), [fish @ move(z=-DOWN)], (0, 0, 44),
             "Prints standing on its tail, which is only 13 mm wide, so give it a brim.", bridge=8),
        Part("side-fin", "Side fin", "white", side_fin(), [fish @ m @ move(R, 0, -1.6, turn=90, roll=-135) for m in FINS],
             [(16, 0, 44), (-16, 0, 44)], "The folded tab goes into the slot with a drop of glue, and the blade points back."),
        Part("tail", "Tail and back fin", "black", tail(), [fish @ move(-FLAT / 2, turn=90, roll=90)], (0, 26, 44),
             "Prints lying down. It slides into its groove straight from behind."),
        Part("mouth", "Mouth", "black", mouth(), [fish @ move(z=UP + 2.1, roll=180)], (0, -20, 44), "Prints on its face. The sleeve goes into the paper."),
        Part("eye", "Eye", "black", eye(), [fish @ m @ move(z=R + 1.35, tip=180) for m in EYES], [(m[0, 2] * 16, -m[2, 2] * 16, 44 + m[1, 2] * 16) for m in EYES],
             "Prints on its face. The small hole belongs at the upper left in both."),
    ]
    whole = tuple(p.name for p in parts[2:])
    moves = [
        Move("Let it look up", ("belly", *whole), turn=LOOK, axis=(-1, 0, 0), pivot=(0, 0, HIGH)),
        Move("Let it look aside", ("belly", *whole), turn=40),
        Move("Lift the fish", whole, shift=(0, 0, 64)),
    ]
    return Lamp("fugu", "Puffer", "ふぐ提灯", parts, (0, 0, HIGH + STAGE + light.FLAME), moves, sketch(parts))
