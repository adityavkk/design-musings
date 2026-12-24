"""Four Moons: a paper box for the evening, and a black box with four moons that goes over it for the night.

The black box is open at both ends. Over the lamp it leaves one moon and a thin line of light at the foot,
where the white floor looks out from under it. Under the lamp it is the stand. The paper box turns on its
foot and takes the black box along, so a quarter turn brings the next moon. Upside down the box shows the
other half of the month: the moons wax, and hang low behind the lines on the paper.
"""
import numpy as np

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, cylinder, filled, flat, prism, revolve, tidy, tube, union

UNIT = 28.0  # a face is 2 units wide and 3 high; the moon sits in the middle of its upper square
SOFT = 8.0  # radius of the corners; every other outline runs parallel to this one
MOON = 16.0  # radius
WANE = (135, 0, 60, 90)  # degrees past full moon: front, left, back, right

WALL = 1.26  # black walls: three printed lines
EDGE = 0.84  # what is left of the wall at the rim of a moon; the rest is cut back from inside
BEVEL = 0.4  # on both ends of the cover, which are alike, so that it goes on either way up
PAPER = 0.84  # white walls: two lines, which glow
LINE = 0.42  # one line: the depth of the horizon, of the dark part of a moon and of the notches in the paper
RIB = 0.84  # two more lines behind each notch, enough to draw it when the lamp is lit

FOOT = 3.0  # height of the black disc: it lifts the box off the table and drops into the stand
FLOOR = 1.2  # floor of the paper box, and the white line under the black
BASE = FOOT + FLOOR
HORIZON = 2 * UNIT  # the middle of the moons
SEAM = HORIZON + 0.2  # the halves of the cover meet here, so that no window needs a roof
SHADE = 0.6  # height of the shadow line under the seam
FADE = 2.5  # over this length the line runs out before it meets the light
TOP = 3 * UNIT
BRIM = TOP - 3  # the paper ends a little lower than the cover
MIST = np.round(5 * (9 + 2.5 * (1.234 ** np.arange(8) - 1) / 0.234)) / 5  # lines on the paper; the next is the horizon

SLIDE, PRESS, REST = 0.4, 0.12, 0.2  # gaps per side: to slide and turn, to press together, where the cover comes to rest
TONGUE = 0.84  # thickness of the inner wall that joins the halves of the cover
LEAN = 0.08  # the tongue leans in by this much, so that it starts easily and ends tight
CLEAR = 2.3  # how far the tongue keeps away from the lit part of a moon: just out of sight from a corner
BACK = WALL + PRESS + TONGUE + LEAN + SLIDE  # from the faces of the cover to the paper
CUP = light.POCKET + light.WALL  # outer radius of the holder, the axle the paper box turns on
LUG = 1.4  # reach of the four lugs that keep the paper box on its foot


def skin(*steps):
    """The outline of the box at several heights: (how far inside the black faces, height), lowest first."""
    ray = lambda degrees: np.c_[np.cos(np.radians(degrees)), np.sin(np.radians(degrees))]
    turn = (np.arange(-90, 1, 5) + 90 * np.arange(4)[:, None]).ravel()
    centre = (UNIT - SOFT) * np.sqrt(2) * ray(np.repeat(90 * np.arange(4) - 45, 19))
    return np.stack([np.c_[centre + (SOFT - inside) * ray(turn), np.full(len(turn), z)] for inside, z in steps])


def on_faces(pieces):
    """One piece for each face, drawn pointing up: tipped forward and set around the horizon."""
    return union([m.rotate([90, 0, 0]).translate([0, 0, HORIZON]).rotate([0, 0, -90 * i]) for i, m in enumerate(pieces)])


def window(age):
    """What to cut out of a face for one moon. It wanes, so its left side stays lit."""
    face, far = UNIT - WALL, 2 * MOON
    disc = revolve([(0, 0), (MOON + CLEAR, 0), (MOON + CLEAR, face), (MOON + WALL - EDGE, face), (MOON, UNIT - EDGE), (MOON, UNIT + 1), (0, UNIT + 1)])
    if age:
        t = np.radians(np.linspace(90, -90, 61))
        limit = np.c_[np.cos(np.radians(age)) * MOON * np.cos(t), MOON * np.sin(t)]  # seen from the side, a circle
        dark = flat(np.r_[[[0, -far], [far, -far], [far, far], [0, far]], limit])
        disc -= prism(dark, face, UNIT - LINE) + prism(dark.translate([CLEAR, 0]), -1, face)
    return disc


def ramp(age):
    """What the shadow line leaves standing: it runs into the dark side of a moon, but runs out before the lit side."""
    cone = cylinder(MOON + 2 * FADE, UNIT - 2 * LINE, UNIT, MOON)
    return cone.trim_by_plane((-1, 0, 0), 0) if age else cone


def cover():
    """Both halves in their place. The tongue finds the upper one and keeps light out of the joint.

    The joint is the horizon: a line in its own shadow that passes behind every moon.
    """
    out, into = WALL + PRESS, WALL + PRESS + TONGUE
    lower = tube(
        skin((BEVEL, BASE), (0, BASE + BEVEL), (0, SEAM), (out, SEAM), (out + LEAN, SEAM + 4)),
        skin((WALL, BASE), (WALL, SEAM - 5), (into, SEAM - 5 + into - WALL), (into, SEAM), (into + LEAN, SEAM + 3.7), (into + LEAN - 0.3, SEAM + 4)),
    )
    upper = tube(skin((0, SEAM), (0, TOP - BEVEL), (BEVEL, TOP)), skin((WALL, SEAM), (WALL, TOP)))
    line = tube(skin((-1, SEAM - SHADE), (-1, SEAM + 1)), skin((LINE, SEAM - SHADE), (LINE, SEAM + 1)))
    moons = on_faces(map(window, WANE))
    return tidy(lower - moons - (line - on_faces(map(ramp, WANE)))), tidy(upper - moons)


def sector(degrees):
    """Upright wedge pointing right, to cut lugs and the gaps that let them pass."""
    y = 40 * np.tan(np.radians(degrees / 2))
    return prism(flat([(0, 0), (40, -y), (40, y)]), 0, 20)


def paper():
    """Box with a floor. A small slope at its foot centres the cover.

    Each line is a notch outside with a rib behind it: a shadow by day, a darker thread when lit, and
    nothing for the cover to catch on.
    """
    back = BACK + PAPER
    outer, inner = [(WALL + REST, FOOT + 0.5), (WALL + REST, BASE), (BACK, BASE + 1.2)], [(back, FOOT + 0.5)]
    for z in MIST:
        outer += [(BACK, z), (BACK + LINE, z), (BACK, z + LINE)]
        inner += [(back, z - RIB), (back + RIB, z), (back + RIB, z + LINE), (back, z + LINE)]
    outer += [(BACK, BRIM - LINE), (BACK + LINE, BRIM)]
    inner += [(back, BRIM - 1.4), (back + LINE, BRIM - 1), (back + LINE, BRIM)]
    floor = filled(skin((0.3, FOOT), (0, FOOT + 0.3), (0, BASE)))
    hole = cylinder(CUP + SLIDE, 0, 20) + around(sector(26) ^ cylinder(CUP + LUG + SLIDE, 0, 20), 4, 45)
    return union([tube(skin(*outer), skin(*inner)), floor - hole])


def foot():
    """Round disc and holder in one. The lugs let go of the paper box only at an eighth of a turn."""
    r, rim = UNIT - WALL - SLIDE, BASE + 3.2
    disc = revolve([(light.SWITCH, 0), (r - 2, 0), (r, 2), (r, FOOT), (CUP, FOOT), (CUP, rim), (light.POCKET, rim), (light.POCKET, 1.6), (light.SWITCH, 1.6)])
    lug = revolve([(CUP - 0.4, BASE - 0.4), (CUP + LUG, BASE + LUG), (CUP + LUG, BASE + LUG + 0.6), (CUP - 0.4, rim)])
    return union([disc, around(lug ^ sector(20), 4)])


def build():
    lower, upper = cover()
    halves = ("cover-lower", "cover-upper")
    apart = TOP + 17  # leaves the same 10 mm between all parts
    parts = [
        Part("foot", "Foot", "black", foot(), note="Holds the light. The hole is for its switch, and to push it out."),
        Part("paper", "Paper box", "white", paper().translate([0, 0, -FOOT]), [move(z=FOOT)], (0, 0, 14),
             "Drops over the foot at an eighth of a turn, then turns freely and stays on."),
        Part("cover-lower", "Cover, lower half", "black", lower.translate([0, 0, -BASE]), [move(z=BASE)], (0, 0, apart),
             "Printed as it stands: every window is still open at the top.", bridge=1.0),
        Part("cover-upper", "Cover, upper half", "black", upper.rotate([180, 0, 0]).translate([0, 0, TOP]), [move(z=TOP, roll=180)],
             (0, 0, apart + 14), "Printed upside down, then pressed onto the tongue of the lower half with a drop of glue.", bridge=1.0),
    ]
    moves = [Move("Turn the cover", ("paper", *halves), turn=90), Move("Lift the cover off", halves, shift=(0, 0, TOP + 4))]
    return Lamp("ariake", "Four Moons", "有明", parts, (0, 0, 1.6 + light.FLAME), moves)
