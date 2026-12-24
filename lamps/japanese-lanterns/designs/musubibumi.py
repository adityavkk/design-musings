"""Knotted Letter: a strip of paper, tied in a knot and pressed flat, which always makes a perfect pentagon.

Held against the light, such a knot shows a star, because more layers of paper lie on top of each other there. One of its
lines is missing until you fold the loose end over once more. This knot has the same layers on the inside, where nobody
sees them by day. Four of the five lengths of strip are printed in one piece. The fifth is the loose end on the table, and
its shadow is the missing line: it stops short until you push the end in.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, box, cylinder, flat, prism, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # the walls, thin enough to glow
SIDE = 44.6  # of the pentagon: at the table there is just room for the cup of the light
ONE = 0.8  # a single sheet, and also the front where only two layers cross
MORE = 0.6  # every further layer: a step the eye finds easily when the light is behind it

# Depths, counted from the face of the front.
FACE = 0.4  # its edges are broken by this much; where the standing end meets the knot, that leaves the line of a fold
HEM = ONE + 2 * MORE  # the thickest place of the front, where four layers cross
END = HEM + 0.4  # here the loose end slides
RAIL = END + ONE + 0.2  # and here the left wall begins, behind it
FRONT = 25.0  # the middle of the light
DEEP = FRONT + light.POCKET + light.WALL  # the cup ends flush with the open back
SHADE = 1 - (END + ONE) / FRONT  # the loose end is this much smaller than the shadow it throws on the face

RISE = 36.0  # length of the end that stands up
OPEN = 42.0  # how far the loose end comes out: its shadow then stops beside a line of the star, and its tip still rests inside
PLAY = 0.4  # round everything that slides
SEAM, HOLD = 0.3, 1.3  # the stroke of ink stays this far from the front, and the paper goes this deep into it
RIDGE = 5  # fine lines divide the sides into this many parts, like the edges of folded paper
FLOOR = 1.2  # the light rests this much above the bottom wall
FLAME = PAPER + FLOOR + light.FLAME

# Everything flat is drawn as you see it from the front: x to the right, y up from the table.
SLOPE = np.radians(72)  # of the two lower sides
CORNERS = SIDE / 2 * np.array([[np.cos(a), np.sin(a)] for a in np.radians(-126 + 72 * np.arange(5))]) / np.sin(np.pi / 5)
CORNERS -= [0, CORNERS[0, 1]]
LEFT, RIGHT, EAST, TOP, WEST = CORNERS  # the two on the table, then on round by way of the top
LOW = PAPER + 0.1  # lower edge of the loose end, just above the bottom wall
HIGH = FLAME + (WEST[1] - FLAME) * SHADE  # and its upper edge: the shadow runs from corner to corner
STAND = move(y=-FRONT, roll=-90)  # from the print bed to the table


def on(side, y, out=0.0):
    """A point at this height, `out` mm beside the left (-1) or right (1) lower side."""
    return np.array([side * (SIDE / 2 + y / np.tan(SLOPE) + out), y])


def standing(long):
    """Outline of the end that stands up. It goes on in the direction of the right side."""
    up = (EAST - RIGHT) / SIDE * long
    return np.array([EAST, EAST + up, TOP + up, TOP])


INK = np.array([on(-1, 0, 2.4), on(-1, 0, SEAM), on(-1, WEST[1], SEAM), on(-1, WEST[1], 4)])  # the stroke, wider where the brush began


def lay(shape, near, far):
    """A flat shape as a plate between two depths, the way the letter prints: face down."""
    return prism(shape.mirror((0, 1)), near, far)


def layered(*rows):
    """Convex solid through rows of (outline, how much it grows, depth)."""
    return Manifold.hull_points([(x, -y, z) for p, d, z in rows for x, y in flat(p).offset(d, JoinType.Miter).to_polygons()[0]])


def sheet(outline):
    """A sheet of paper with the edges of its face broken."""
    return layered((outline, -FACE, 0), (outline, 0, FACE), (outline, 0, ONE))


def pile(*sides):
    """Where at least 0, 1, 2 ... lengths of strip cross. The one along side k covers all but the corner across from it."""
    out = [flat(CORNERS)] + [CrossSection()] * len(sides)
    for k in sides:
        for i in reversed(range(len(sides))):
            out[i + 1] += out[i] ^ flat(CORNERS[[k - 1, k, (k + 1) % 5, (k + 2) % 5]])
    return out


def shell():
    """The five walls, with fine lines round them."""
    whole = flat(CORNERS)
    walls = lay(whole - whole.offset(-PAPER, JoinType.Miter), FACE, DEEP)
    inside = lay(whole.offset(-PAPER / 2, JoinType.Miter), 0, DEEP)
    ridges = [layered((CORNERS, 0, z - 0.6), (CORNERS, LINE, z), (CORNERS, LINE, z + 0.2), (CORNERS, 0, z + 0.6)) - inside
              for z in DEEP / RIDGE * np.arange(1, RIDGE)]
    return union([walls, *ridges]).trim_by_plane([0, -1, 0], 0)


def tail(gap=0.0):
    """The room for the tail of the loose end, a corner of the left wall; `gap` makes it smaller all round.
    It ends in one straight line that runs down and back, and leans 49 degrees when the letter prints."""
    high = HIGH + PLAY
    deep = RAIL + (high - PAPER) / np.sin(SLOPE) * np.tan(np.radians(90 - 49))
    side = flat([(PAPER, ONE), (high, ONE), (high, RAIL), (PAPER, deep)]).offset(-gap, JoinType.Miter)  # height and depth
    side = side.extrude(60).transform([[0, 0, 1, -60], [-1, 0, 0, 0], [0, 1, 0, 0]])
    wide = (PAPER + PLAY - gap) / np.sin(SLOPE)
    return side ^ lay(flat([(-60, 0), on(-1, 0, -wide), on(-1, 60, -wide), (-60, 60)]), 0, DEEP)


def letter():
    """The knot and the end that stands up, in one piece. The front is a sheet that gets thicker where a third and a fourth
    length of strip cross."""
    whole, layers = flat(CORNERS), pile(1, 2, 3, 4)  # side 0 is on the table: its strip is the loose one
    # The hole under the light, for its switch, is open to the back, so that nothing has to be bridged.
    switch = cylinder(light.SWITCH, -1, PAPER + 0.1) + box(-light.SWITCH, light.SWITCH, 0, 50, -1, PAPER + 0.1)
    return union([
        sheet(CORNERS), *(lay(layers[n], ONE / 2, ONE + (n - 2) * MORE) for n in (3, 4)),
        lay(whole - whole.translate((1.3, 0)), ONE / 2, HEM),  # a hem along the open side, for the loose end to slide on
        sheet(standing(RISE)), lay(flat(standing(2.4)), FACE, ONE + MORE),  # and one where the other end stands up
        shell() - tail() - switch.transform(np.linalg.inv(STAND)[:3]),
    ])


def end():
    """The loose end, drawn where it is when it has been pushed in. Its tail is folded back and closes the left wall."""
    tip = [on(1, LOW, -PAPER - 0.5), ((EAST[0] + 0.5) * SHADE, HIGH)]  # just long enough for the shadow to reach the right corner
    paper = sheet([on(-1, LOW, SEAM + HOLD), *tip, on(-1, HIGH, SEAM + HOLD)])
    return paper + above(shell() ^ tail(PLAY), END + ONE / 2).translate([0, 0, -END])


def stroke():
    """The line of ink that closed such a letter. It is wide enough at the top to pull the loose end, which sits in a
    pocket, so that it can only be glued in at the right height."""
    fit, deep = 0.15, SEAM + HOLD + 0.2
    pocket = flat([on(-1, LOW - fit, deep), on(-1, LOW - fit), on(-1, HIGH + fit), on(-1, HIGH + fit, deep)])
    return lay(flat(INK), END - fit - PAPER, END + ONE + fit + PAPER) - lay(pocket, END - fit, END + ONE + fit)


def sketch():
    """For the small line drawing: the knot as a block in layers, its front, both ends and the ink as sheets, and one fine
    line round the front."""
    at = lambda points, depth, out=0: [(x - out, depth - FRONT, y) for x, y in points]
    loose = [on(-1, 0, OPEN), on(-1, 0), on(-1, HIGH), on(-1, HIGH, OPEN)]
    return {"solids": [("white", lay(flat(CORNERS), 0, DEEP).transform(STAND[:3]))],
            "lines": [("white", 0, at(loose, END)), ("black", 0, at(INK, END, OPEN)), ("white", 0, at(CORNERS, -0.1)),
                      ("white", 0, at(standing(RISE), -0.1)), ("black", 0.1, at([LEFT, WEST, TOP, EAST, RIGHT], -0.2))]}


def build():
    out = move(x=-OPEN)
    cap = move(tip=-np.degrees(np.arctan2(*(INK[3] - INK[0])[::-1])), roll=180)  # the stroke prints on its outer edge
    ink = stroke().transform(STAND[:3]).transform(np.linalg.inv(cap)[:3])
    low = ink.bounding_box()[2]
    parts = [
        Part("letter", "Letter", "white", letter(), [STAND],
             note="Prints on its face, so give it a smooth, clean bed. Use full infill, or its pattern shows through the front when it is lit."),
        Part("cup", "Cup", "black", light.cup(0, FLOOR, 2.4), [move(z=PAPER)], (44, 62, 0), "Goes in from the back with a little glue, level with the open edge."),
        Part("end", "Loose end", "white", end(), [out @ move(y=END - FRONT, roll=-90)], (-30, 0, 0), "Prints on its face, with the tail standing up."),
        Part("stroke", "Ink stroke", "black", ink.translate([0, 0, -low]), [out @ cap @ move(z=low)], (-46, 0, 0),
             "Prints with the pocket upwards, on a brim. A drop of glue holds the loose end in it."),
    ]
    moves = [Move("Push the loose end in", ("end", "stroke"), shift=(OPEN, 0, 0))]
    return Lamp("musubibumi", "Knotted Letter", "結び文", parts, (0, 0, FLAME), moves, sketch())
