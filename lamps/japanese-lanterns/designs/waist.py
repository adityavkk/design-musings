"""Soft Waist: two soft ovals, one above the other. They meet in a round waist, so the upper one turns on the lower."""
import numpy as np
from manifold3d import CrossSection, Manifold
from scipy.interpolate import CubicSpline

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, cylinder, prism, revolve, ring, tidy, union, wedge

FOOT = 3.6  # height of the black foot
WAIST = 27.0  # radius. Both halves are round and upright here, so they run into each other however they are turned
LEAN = 48.0  # degrees: the most the paper leans out, because more would need support
LOWER = (42.5, 35.5), (31, 29.5)  # half the length of the lower oval at its belly and at its foot, then half its width there
UPPER = (40, 28.5), (29, 19.5)  # the same at the belly and at the mouth of the upper one
PITCH = 3.1  # from hoop to hoop. The gap between the halves takes the place of one

# The joint: a neck on the lower half stands up through a flange in the upper one, and two tabs hold it there.
NECK, HOLE, TAB = 24.45, 24.8, 25.6  # outer radius of the neck, radius of the hole in the flange, reach of the tabs
FLANGE, PLAY = 1.0, 0.4  # thickness of the flange, and the gap between it and the tabs
TABS, SPARE = 60.0, 6.0  # degrees: the width of the two tabs, which lie opposite each other, and how much wider their notches are
ACROSS = -90.0  # how the upper half lies at first. When the ovals lie in line, its seam is at the back with the other one
FREE = -45.0  # how far to turn it from there until it comes off: halfway between lying across and lying in line


def bends(belly, end, n=8):
    """An outline of soft bends, as (radius, height). It stands upright at the waist and at the belly, and leans most
    between them and at the end. The lean follows a sine along the line, as in the bends of a river: no line is softer."""
    line, middle, t = [np.array([[WAIST, 0.0]])], (WAIST + belly) / 2, (np.arange(n) + 0.5) / n * np.pi / 2
    for a, b, lean in ((WAIST, middle, np.sin(t)), (middle, belly, np.cos(t)), (belly, end, np.sin(t))):
        lean = np.radians(LEAN) * lean
        k = (b - a) / np.sin(lean).sum()
        line.append(line[-1][-1] + np.cumsum(np.c_[k * np.sin(lean), abs(k) * np.cos(lean)], 0))
    return np.vstack(line)


def half(length, width, plain, lower=False):
    """The skin of a half and the places of its hoops. It is drawn away from the waist, so the lower half stands on its head."""
    line = bends(*length)
    belly, far = line[2 * len(line) // 3, 1], line[-1, 1]
    along = CubicSpline(line[:, 1], line[:, 0])
    across = CubicSpline([0, belly, far], [WAIST, *width], bc_type=((1, 0), (1, 2 * (width[1] - width[0]) / (far - belly))))
    turned = (lambda z: far - z) if lower else (lambda z: z)
    z = np.linspace(0, far, 201)
    skin = paper.Skin(np.c_[across(turned(z)), z][::10], lambda u, r, z: (along(turned(z)) * np.cos(u), r * np.sin(u)))
    way = np.r_[0, np.cumsum(np.hypot(np.diff(along(z) + across(z)) / 2, np.diff(z)))]  # between the long and the narrow side
    last = way[-1] - plain
    hoops = turned(np.interp(np.linspace(PITCH, last, round(last / PITCH)), way, z))
    v = np.linspace(0, skin.top, 201)
    return skin, np.sort(np.interp(hoops, skin.rz(v)[1], v))


LOW, HIGH = half(*LOWER, plain=4.0, lower=True), half(*UPPER, plain=0.6)
TOP = LOW[0].height


def lower():
    inner, wall = NECK - paper.WALL, WAIST - paper.WALL + 0.4
    under = lambda r: TOP + FLANGE + PLAY + r - HOLE  # the tabs lean out 45 degrees
    end = under(TAB) + 0.6
    neck = revolve([(inner, TOP), (wall, TOP - wall + inner), (wall, TOP), (NECK, TOP), (NECK, end), (inner, end)])
    tabs = revolve([(NECK - 0.3, under(NECK - 0.3)), (TAB, under(TAB)), (TAB, end), (NECK - 0.3, end)])
    return paper.shell(*LOW, locks=(0, 180)) + neck + (tabs ^ union([wedge(a, TABS, 40, TOP, end + 1) for a in (0, 180)]))


def upper():
    m = paper.shell(*HIGH, flange=False) + ring(HOLE, WAIST - 0.4, 0, FLANGE)
    notches = [wedge(a - ACROSS - FREE, TABS + SPARE, WAIST - paper.WALL - 0.1, -1, FLANGE + 1) for a in (0, 180)]
    # Both edges on the bed are eased, because the first layer spreads: the inner one would rub and the outer one show.
    eased = [cylinder(HOLE + 0.4, -0.01, 0.4, HOLE), ring(WAIST - 0.3, WAIST + 9, -1, 0.3) - cylinder(WAIST - 0.3, 0, 0.3, WAIST)]
    return tidy(m - union(notches + eased))


def trial():
    """The joint alone, as two rings."""
    return above(lower(), TOP - 3).translate([-31, 0, 3 - TOP]) + below(upper(), 5).translate([31, 0, 0])


def base():
    """The kit's foot in the shape of the oval above it, so that a dark line of even width runs all round. It has two tabs
    instead of three: however the paper drops onto it, a quarter turn locks it with the ovals in line."""
    oval = lambda gap: CrossSection.circle(1, 144).scale([LOWER[0][1] - gap, LOWER[1][1] - gap])
    body = Manifold.batch_hull([prism(oval(4), 0, 0.1), prism(oval(3), 1, FOOT)])
    return body - cylinder(light.POCKET, foot.FLOOR, 9) - cylinder(light.SWITCH, -1, 9) + foot.lock(FOOT, tabs=(90, 270))


def build():
    parts = [
        Part("lower", "Lower half", "white", lower(), [move(z=FOOT)], (0, 0, 27), "Prints as it stands."),
        Part("upper", "Upper half", "white", upper(), [move(z=FOOT + TOP, turn=ACROSS)], (0, 0, 52), "Prints as it stands, on its waist."),
        Part("foot", "Foot", "black", base(), note="Prints as it stands."),
    ]
    return Lamp("waist", "Soft Waist", "くびれ", parts, (0, 0, foot.FLOOR + light.FLAME),
                [Move("Turn the upper half", ("upper",), turn=90)], trial=trial())
