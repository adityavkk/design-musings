"""Knotted Letter: a strip of paper, tied in a knot and pressed flat, which always makes a perfect pentagon.

By day two fine cuts in its front show how the strip runs. Held against the light, such a knot shows a star, because more
layers of paper lie on top of each other there. One of its lines is missing until you fold the loose end over once more.
This knot has the same layers on the inside, where nobody sees them by day. Four of the five lengths of strip are printed
in one piece. The fifth is the loose end on the table, and its shadow is the missing line: it stops short until you push
the end in. The light lies on its side behind the middle of the knot, so that all five points of the star get the same.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, flat, prism, revolve, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # the walls, thin enough to glow
SIDE = 44.6  # of the pentagon: a light in its middle then has room for a fingertip all round
ONE = 0.8  # a single sheet, and also the front where only two layers cross
MORE = 0.6  # every further layer: a step the eye finds easily when the light is behind it

# Depths, counted from the face of the front.
FACE = 0.4  # its edges are broken by this much, and the two cuts are as deep
RIB = 0.4  # as much paper again on the inside of a cut, or it would shine at night
HEM = ONE + 2 * MORE + RIB  # the thickest place of the front, where four layers cross behind a cut
END = HEM + 0.4  # here the loose end slides
RAIL = END + ONE + 0.2  # and here the left wall begins, behind it
FRONT = 27.5  # the middle of the flame, which points forwards: the further back it is, the more evenly it lights the star
FOOT = FRONT + light.FLAME + 0.3  # the light lies in front of this
BACK = 1.2  # the plate that holds it
DEEP = FOOT + BACK

# Everything flat is drawn as you see it from the front: x to the right, y up from the table.
SLOPE = np.radians(72)  # of the two lower sides
CORNERS = SIDE / 2 * np.array([[np.cos(a), np.sin(a)] for a in np.radians(-126 + 72 * np.arange(5))]) / np.sin(np.pi / 5)
MIDDLE = np.array([0, -CORNERS[0, 1]])  # the light is here
CORNERS += MIDDLE
LEFT, RIGHT, EAST, TOP, WEST = CORNERS  # the two on the table, then on round by way of the top
STAND = move(y=-FRONT, roll=-90)  # from the print bed to the table

SHADE = 1 - (END + ONE) / FRONT  # the loose end is this much smaller than the shadow it throws on the face
LOW = PAPER + 0.1  # its lower edge, just above the bottom wall
HIGH = MIDDLE[1] + (WEST[1] - MIDDLE[1]) * SHADE  # and its upper edge: the shadow runs from corner to corner
FREE = PAPER + 0.5  # it stops this far from the outside of the right wall
PLAY = 0.4  # round everything that slides
CURB = PAPER + 1.6  # the left wall stays this high at the table and keeps the loose end in; any higher, and it would not go in

RISE = 36.0  # length of the end that stands up
SEAM, HOLD = 0.3, 1.3  # the stroke of ink stays this far from the front, and the paper goes this deep into it
RIDGE = 6  # fine lines divide the sides into this many parts, like the edges of folded paper


def on(side, y, out=0.0):
    """A point at this height, `out` mm beside the left (-1) or right (1) lower side."""
    return np.array([side * (SIDE / 2 + y / np.tan(SLOPE) + out), y])


INSIDE = 0.35  # the long cut lies this far inside an edge of the star, on the thicker side
MEET = on(1, WEST[1], INSIDE / np.sin(SLOPE)) - [SIDE, 0]  # where the short cut meets it
OPEN = on(1, HIGH, -FREE)[0] - (MEET[0] + 0.5) * SHADE  # how far the loose end comes out: its shadow then ends under the long cut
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


def rising(long):
    """Outline of the strip that stands up in the end: from the table along the right side, and `long` mm past the knot."""
    up = (EAST - RIGHT) / SIDE * long
    return np.array([LEFT, RIGHT, EAST + up, TOP + up])


def pile(*sides):
    """Where at least 0, 1, 2 ... lengths of strip cross. The one along side k covers all but the corner across from it."""
    out = [flat(CORNERS)] + [CrossSection()] * len(sides)
    for k in sides:
        for i in reversed(range(len(sides))):
            out[i + 1] += out[i] ^ flat(CORNERS[[k - 1, k, (k + 1) % 5, (k + 2) % 5]])
    return out


def cuts(wide):
    """Outlines of the two edges of the strip that a real knot shows. The long one goes up to just short of the top corner and
    lies just inside its strip, where the front is thicker. The other runs level and ends at the long one."""
    out = []
    for a, b, short in ((LEFT, TOP, 1.25), (WEST, MEET, 0)):
        way = (b - a) / np.linalg.norm(b - a)
        near, far = (np.array([way[1], -way[0]]) * (INSIDE + side * wide / 2) for side in (-1, 1))
        # Right in a corner, a tip too thin to print would be left beside them. If one ran out there, the slicer would put brim in it.
        a, b = a + 1.25 * way, b - short * way
        out.append(np.array([a + far, b + far, b + near, a + near]))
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
    What is left of the wall above and below it leans 49 degrees where it begins, so that it prints without supports."""
    high, lean = HIGH + PLAY, np.tan(np.radians(90 - 49)) / np.sin(SLOPE)
    side = flat([(PAPER, ONE), (high, ONE), (high, RAIL), (CURB, RAIL + (high - CURB) * lean),
                 (CURB, RAIL + (CURB - PAPER) * lean), (PAPER, RAIL)]).offset(-gap, JoinType.Miter)  # height and depth
    side = side.extrude(60).transform([[0, 0, 1, -60], [-1, 0, 0, 0], [0, 1, 0, 0]])
    wide = (PAPER + PLAY - gap) / np.sin(SLOPE)
    return side ^ lay(flat([(-60, 0), on(-1, 0, -wide), on(-1, 60, -wide), (-60, 60)]), 0, DEEP)


def letter():
    """The knot and the end that stands up, in one piece. The front is a sheet that gets thicker where a third and a fourth
    length of strip cross."""
    whole, layers = flat(CORNERS), pile(1, 2, 3, 4)  # side 0 is on the table: its strip is the loose one
    ribs = CrossSection.batch_boolean([flat(c) for c in cuts(1.4)], OpType.Add) ^ whole
    return union([
        sheet(CORNERS), sheet(rising(RISE)),
        *(lay(layers[n], ONE / 2, ONE + (n - 2) * MORE) for n in (3, 4)),
        *(lay(layers[n].offset(0.4, JoinType.Miter) ^ ribs, ONE / 2, ONE + (n - 2) * MORE + RIB) for n in (3, 4)),
        lay(whole - whole.translate((1.3, 0)), ONE / 2, HEM),  # a hem along the open side, for the loose end to slide on
        shell() - tail(),
    ]) - union([layered((c, 0.2, -0.1), (c, 0, FACE)) for c in cuts(0.5)])  # wider at the face, where the first layer spreads


def end():
    """The loose end, drawn where it is when it has been pushed in. Its tail is folded back and closes the left wall. The heel at
    its lower corner is caught by the curb, so that the end stays in when somebody lifts and tilts the lamp. To get it past
    there, let the outer end hang down by about 15 degrees."""
    paper = sheet([on(-1, LOW, SEAM + HOLD), on(1, LOW, -FREE), on(1, HIGH, -FREE), on(-1, HIGH, SEAM + HOLD)])
    x = on(-1, LOW, -PAPER / np.sin(SLOPE))[0] + OPEN + 0.2  # it is stopped where its shadow has just reached the long cut
    heel = lay(flat([(x, LOW), on(1, LOW, -FREE), on(1, 4, -FREE), (x, 4)]), ONE / 2, ONE + 4)
    return paper + heel + above(shell() ^ tail(PLAY), END + ONE / 2).translate([0, 0, -END])


def holder():
    """Keeps the light in the middle from behind. Drawn lying on its back, so the light points up. The plate closes the back of
    the letter up to the level line of the star. Above that there is room for a finger."""
    r, wide, top = light.POCKET, light.POCKET + 3 * LINE, BACK + light.BODY + 0.6
    higher = lambda y: flat([(-60, y), (60, y), (60, y + 90), (-60, y + 90)])
    plate = flat(CORNERS).offset(-PAPER - 0.2, JoinType.Miter) - higher(WEST[1] - 0.4)
    window = CrossSection.circle(r, 144).translate(MIDDLE) ^ higher(MIDDLE[1] - r + 0.8)  # a low sill keeps the light in
    trough = revolve([(r, 0), (wide, 0), (wide, top + 2), (r - 1.8, top + 2), (r - 1.8, top + 1.6), (r, top)])  # with a lip in front
    wedge = flat([(0, 0), (-39, -60), (39, -60)])  # any wider, and the trough would shade the side walls
    return prism(plate - window, 0, BACK) + (trough ^ prism(wedge, 0, 60)).translate([*MIDDLE, 0])


def stroke():
    """The line of ink that closed such a letter. It is wide enough at the top to pull the loose end, which sits in a
    pocket, so that it can only be glued in at the right height."""
    fit, deep = 0.15, SEAM + HOLD + 0.2
    pocket = flat([on(-1, LOW - fit, deep), on(-1, LOW - fit), on(-1, HIGH + fit), on(-1, HIGH + fit, deep)])
    return lay(flat(INK), END - fit - PAPER, END + ONE + fit + PAPER) - lay(pocket, END - fit, END + ONE + fit)


def sketch():
    """For the small line drawing: the knot as a block, the loose end, the ink, the front and the strip that stands up as sheets,
    and fine lines for the two cuts and for the right edge of that strip."""
    at = lambda points, depth, out=0: [(x - out, depth - FRONT, y) for x, y in points]
    loose = [on(-1, 0, OPEN), on(-1, 0), on(-1, HIGH), on(-1, HIGH, OPEN)]
    sheets = [("white", at(loose, END)), ("black", at(INK, END, OPEN)), ("white", at(CORNERS, -0.1)), ("white", at(rising(RISE), -0.1))]
    fine = [[MEET, WEST, TOP, LEFT, WEST], rising(RISE)[1:3] + [0.5, 0]]
    return {"solids": [("white", lay(flat(CORNERS), 0, DEEP).transform(STAND[:3]))],
            "lines": [(c, 0, p) for c, p in sheets] + [("black", 0.1, at(p, -0.2)) for p in fine]}


def build():
    out = move(x=-OPEN)
    cap = move(tip=-np.degrees(np.arctan2(*(INK[3] - INK[0])[::-1])), roll=180)  # the stroke prints on its outer edge
    ink = stroke().transform(STAND[:3]).transform(np.linalg.inv(cap)[:3])
    low = ink.bounding_box()[2]
    parts = [
        Part("letter", "Letter", "white", letter(), [STAND], (0, 0, 0),
             "Prints on its face, so give it a smooth, clean bed. Use full infill, or its pattern shows through the front when it is lit."),
        Part("holder", "Holder", "black", holder(), [move(y=DEEP - FRONT, roll=90)], (44, 62, 0),
             "Prints on its back. It is glued into the open back of the letter, flush with its edge."),
        Part("end", "Loose end", "white", end(), [out @ move(y=END - FRONT, roll=-90)], (-30, 0, 0),
             "Prints on its face, with the tail and the heel standing up."),
        Part("stroke", "Ink stroke", "black", ink.translate([0, 0, -low]), [out @ cap @ move(z=low)], (-46, 0, 0),
             "Prints with the pocket upwards, on a brim. A drop of glue holds the loose end in it."),
    ]
    moves = [Move("Push the loose end in", ("end", "stroke"), shift=(OPEN, 0, 0))]
    return Lamp("musubibumi", "Knotted Letter", "結び文", parts, (0, 0, MIDDLE[1]), moves, sketch(), stem=(0, -1, 0))
