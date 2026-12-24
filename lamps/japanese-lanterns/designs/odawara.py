"""Pocket Lantern: a round black box that you pull apart until a paper lantern stands between its halves.

Five white rings lie in the box, one inside the other. Each has a skirt at its wide end and a neck at its narrow end.
Pulled apart, every skirt wedges softly in the next neck, so the lantern stays open on a table. No skirt fits through a
neck, so no ring falls out.
"""
import numpy as np

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import cylinder, flat, revolve, ring as tube, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE
GLUE = 0.2  # gap per side of a glued joint

# Heights. The light decides how high the closed box is.
SKIN = 1.6  # floor and lid
BOX = SKIN + light.TALL + 2 + SKIN  # the 2 above the flame are for the knot of a cord
HALF = BOX / 2
RIM = 0.8  # white edge of each half; two of them make the line around the closed box
BANDS = 19.2, 15.8, 13.6  # what the middle, inner and outer ring show: the pull is strongest in the middle
OPEN = BANDS[0] + 2 * BANDS[1] + 2 * BANDS[2]

# The joints, from the middle outwards: middle ring in inner ring, inner in outer, outer in the box. A skirt and its neck
# have the same slope, so they wedge over the whole height and stay straight. If a gap comes out 0.1 wrong, the skirt
# sits 1 higher or lower and holds all the same: the whole lantern is 6 taller or shorter.
LAPS = np.array([5.6, 4.8, 4.6])  # a skirt reaches down to a raised line, so the double wall fills one field when lit
SLOPE = 0.1  # 6 degrees: flat enough to hold by itself
FREE = 2.0  # from the top of the sloping face to the end of the neck: 1 for a loose skirt, and then the hook
HOOK = 0.4  # how far the end of a neck reaches over the skirt
GAP = 0.25  # between the end of a neck and the ring that slides through it

# Radii, from the light outwards. The rings follow one curve, steep at the box and upright at the waist. They lean just
# enough for their raised lines to slip through the next neck.
WAIST = 20.2  # inside of the middle ring, which slides past the light
SAG = 0.5  # the middle ring is this much wider at its ends
LEAN = 1.1, 1.8  # the inner and the outer ring are this much wider at their skirts
FLARES = SLOPE * (LAPS - FREE) + HOOK + GAP  # how far a skirt stands out from its ring
SKIRTS = np.cumsum([WAIST + SAG, *LEAN] + (PAPER + FLARES))  # their outer radius
GUIDE = SKIRTS[2] + 0.35  # inside of the box
SEAT = SKIRTS[2] + 0.14 + PAPER  # outside of the white rims, which are glued into the box
R = SEAT + GLUE + PAPER  # outside of the box
SHOULDER = 6.0, 9.0  # width and height of its round edge; the rings inside leave no room for more

# The base carries the light and screws into the foot.
PLATE = 1.6
THREAD = 2.2
BORE = light.POCKET + PAPER + 0.66  # middle radius of the thread
LEAD = 24.0  # the lantern rises this much in one turn


def side(z, steep=1.1):
    """Outside of the box: an elliptical shoulder, nowhere flatter than 48 degrees."""
    wide, high = SHOULDER
    cut = high * (1 - steep * high / wide / np.hypot(1, steep * high / wide))
    up = np.clip(z, cut, high)
    return R - wide * (1 - np.sqrt(1 - (1 - up / high) ** 2)) - steep * np.maximum(cut - z, 0)


def half(low, floor):
    """One half of the box from height `low` upwards, closed below `floor`. It stands on its end."""
    z, up = np.linspace(low, SHOULDER[1], 13), np.linspace(floor, SHOULDER[1], 9)
    seat, deep = SEAT + GLUE, HALF - LAPS[2] - 1.4  # room for the rim
    outer = [*zip(side(z), z), (R, HALF - RIM), (seat, HALF - RIM), (seat, deep), (GUIDE, deep)]
    inner = [*zip(np.minimum(GUIDE, side(up) - 3 * LINE), up)]
    return revolve([(0, low), *outer, *inner[::-1], (0, floor)])


def skirt(k):
    """Inner face of the skirt of ring k, which stands on the bed."""
    r, grip = SKIRTS[k] - PAPER, LAPS[k] - FREE
    return [(r, 0), (r - SLOPE * grip, grip), (r - FLARES[k], grip + HOOK + GAP)]


def neck(k, h):
    """Inner face of the neck around ring k. It ends at height h and goes deeper than the skirt, in case that is tight."""
    lip = SKIRTS[k] - FLARES[k] + GAP
    cone = lambda z: (SKIRTS[k] + 0.02 - SLOPE * (z + LAPS[k]), h + z)
    return [cone(-LAPS[k] - 1.2), cone(-0.9), (lip, h - 0.6), (lip, h - 0.2), (lip + 0.2, h)]


def outside(inner):
    """The other face of a wall two printed lines thick. The first layer spreads, so it starts narrower."""
    r, z = np.array(inner).T
    r = r + PAPER
    return [(r[0] - 0.25, 0), (np.interp(0.25, z, r), 0.25), *zip(r[1:], z[1:])]


def paper(inner, lines):
    """A ring of paper, given by its inner face, with raised lines like bamboo hoops at these heights."""
    r, z = np.array(inner).T
    hoop = np.array([(-0.3, -0.63), (0, -0.63), (LINE, -0.21), (LINE, 0.21), (0, 0.63), (-0.3, 0.63)]) + [PAPER, 0]
    return union([revolve([*outside(inner), *inner[::-1]]), *(revolve(hoop + [np.interp(h, z, r), h]) for h in lines)])


def ring(k):
    """Ring 1 slides in ring 2, and ring 2 in the box. The end of the neck is the boldest line."""
    band, h = BANDS[k], BANDS[k] + LAPS[k]
    low, top = skirt(k), neck(k - 1, h)
    (r0, z0), (r1, z1) = low[-1], top[0]
    t, end = np.linspace(0, 1, 6)[1:-1], SLOPE * (z1 - z0)  # the curve runs into the neck without a kink
    curve = zip(r0 + (2 * (r1 - r0) + end) * t - (r1 - r0 + end) * t**2, z0 + (z1 - z0) * t)
    a, b = top[1][0] + PAPER, top[2][0] + 4 * LINE
    edge = revolve([(a - 0.5, h - 1.2), (a, h - 1.2), (b, h - 1.2 + b - a), (b, h - 0.2), (b - 0.2, h), (a - 0.5, h)])
    return paper([*low, *curve, *top], [LAPS[k] - 0.3 + band / 3, LAPS[k] - 0.3 + band * 2 / 3]) + edge


def middle():
    """The only ring with two skirts. The upper one is a collar, or the other rings could not go on."""
    band, q = BANDS[0], np.linspace(-1, 1, 7)
    mid, gap = LAPS[0] + band / 2, (band + 0.6) / 6
    waist = zip(WAIST + SAG * q**2, mid + q * band / 2)
    return paper([*skirt(0), *waist, (WAIST + SAG, LAPS[0] + band + 1.3)], [mid - gap, mid + gap])


def collar():
    """A skirt with a sleeve that is glued into the end of the middle ring."""
    r, step = WAIST + SAG - GLUE, skirt(0)[-1][1]
    sleeve = [(r, step), (r, step + 1.6), (r - PAPER, step + 1.6), (r - PAPER, step)]
    return revolve([*outside(skirt(0)), *sleeve, (SKIRTS[0] - PAPER - SLOPE * 2.4, 2.4), (SKIRTS[0] - PAPER, 0)])


def rim():
    """White edge of the box and neck around the outer ring. It lies on its flat face.

    Both corners of the edge are cut off, so that a fine shadow hides a small step between white and black.
    """
    inner = [(r, -z) for r, z in neck(2, 0)]
    edge = [(R - 0.2, 0), (R, 0.2), (R, RIM - 0.2), (R - 0.2, RIM)]
    return revolve([*edge, (SEAT, RIM), (SEAT, inner[0][1]), *inner])


def screw(r, z0, z1, deep=0.6):
    """Round bar with three soft corners that turns as it rises: a thread."""
    a = np.radians(np.arange(0, 360, 3))
    q = r + deep * np.cos(3 * a)
    turn = lambda h: 360 * h / LEAD
    bar = flat(np.c_[q * np.cos(a), q * np.sin(a)]).extrude(z1 - z0, 8, turn(z1 - z0))
    return bar.rotate([0, 0, turn(z0)]).translate([0, 0, z0])


def base():
    """Floor, holder and thread in one. Three fingertips in the hole turn it, and they reach the switch."""
    top = side(PLATE - 0.2)
    plate = revolve([(0, 0), (side(0.0), 0), (top, PLATE - 0.2), (top - 0.2, PLATE), (0, PLATE)])
    holder = tube(light.POCKET, light.POCKET + PAPER, PLATE - 0.5, PLATE + 4)
    thread = screw(BORE, PLATE - 0.1, PLATE + THREAD - 0.1) - cylinder(light.POCKET, PLATE, 9)
    return plate + holder + thread - screw(light.SWITCH - 1, -1, PLATE + 1, 1.4)


def foot():
    return half(PLATE, PLATE + THREAD) - screw(BORE + 0.3, 0, 9)


def lid():
    """It lies on its top. The hole for the cord has a soft edge."""
    return half(0, SKIN) - cylinder(1.5, -1, 3, seg=32) - cylinder(2.1, 0, 0.6, r2=1.5, seg=32)


def build():
    up, down = (lambda z: [move(z=z)]), (lambda z: [move(z=z, roll=180)])
    tall = BOX + OPEN
    skirts = HALF + np.array([BANDS[2] + BANDS[1], BANDS[2], 0]) - LAPS  # where the lower three stand
    edge = "Prints on its flat face. Glued into the box, it keeps the rings in."
    slides = "Prints standing on its skirt. If it scrapes, file the seam flat."
    parts = [
        Part("base", "Base", "black", base(), note="Prints flat. The light stands in it, and three fingertips screw it in."),
        Part("foot", "Foot", "black", foot().translate([0, 0, -PLATE]), up(PLATE), note="Prints as it stands."),
        Part("rim-lower", "Lower rim", "white", rim(), down(HALF), note=edge),
        Part("outer-lower", "Lower outer ring", "white", ring(2), up(skirts[2]), note=slides),
        Part("inner-lower", "Lower inner ring", "white", ring(1), up(skirts[1]), note=slides),
        Part("middle", "Middle ring", "white", middle(), up(skirts[0]), note="Prints standing on its skirt. The other rings go on over its bare end."),
        Part("collar", "Collar", "white", collar(), down(tall - skirts[0]), note="Glue it into the middle ring when all the other rings are in place."),
        Part("inner-upper", "Upper inner ring", "white", ring(1), down(tall - skirts[1]), note=slides),
        Part("outer-upper", "Upper outer ring", "white", ring(2), down(tall - skirts[2]), note=slides),
        Part("rim-upper", "Upper rim", "white", rim(), up(tall - HALF), note=edge),
        Part("lid", "Lid", "black", lid(), down(tall), note="Prints on its top. A cord goes through the hole."),
    ]
    z = 0
    for p in parts:  # taken apart, they stand in one column with even gaps
        box = p.placed()[0].bounding_box()
        p.explode = (0, 0, z - box[2])
        z += box[5] - box[2] + 5
    names = [p.name for p in parts]
    low = PLATE + THREAD + 0.1  # in the closed box the lower inner ring stands on the foot, and the upper one on its neck
    inner = skirts[1] - low, tall - skirts[1] - low - 2 * (BANDS[1] + LAPS[1])
    way = np.array([BANDS[2], inner[0], OPEN / 2, OPEN / 2, inner[1], OPEN - BANDS[2], OPEN, OPEN])  # that each part comes down
    moves = [
        Move("Press it shut", tuple(names[3:]), shift=(0, 0, -OPEN), share=tuple((way / OPEN).tolist())),
        Move("Screw it off its base", tuple(names[1:]), turn=720, shift=(0, 0, 2 * LEAD)),
    ]
    return Lamp("odawara", "Pocket Lantern", "小田原提灯", parts, (0, 0, SKIN + light.FLAME), moves)
