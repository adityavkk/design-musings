"""Snow Viewing: a low garden lantern under deep snow.

Switch the light on, and a snow crystal appears: six broad arms of light. Thin walls inside the snow keep the light in
its lanes, and they carry the snow while it prints. Lift the snow off, and the roof is a crystal too, in black. Its arms
go to the corners and the light goes to the sides, so that neither is in the way of the other.

The parts stand on each other, and the ring of windows joins them. It stands in the body, the posts of the roof stand
around it, and its corners reach up into the snow.
"""
import numpy as np
from manifold3d import CrossSection, JoinType

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, cylinder, filled, flat, polygon, prism, revolve, tube, union

FLAT = np.cos(np.pi / 6)  # middle of a side over corner, for anything six-sided
PAPER = 0.84  # two printed lines: the snow
PANE = 2 * PAPER  # the windows are much closer to the light than the snow, and would outshine it if they were as thin
LID = 0.8  # the top of the snow, straight up and down: four layers everywhere, so that it glows evenly
SLOPE = 1.15  # steepest overhang, sideways over up (49 degrees)

# Distances from the middle to the side of a hexagon.
RING = light.POCKET  # inside of the windows: the light just passes
ROOM = RING + PANE + 0.2  # inside of the body and between the posts, which fit around the windows
WALL = ROOM + 2.1  # outside of the body and the posts
EAVE = 52.0  # the roof, more than twice as wide as the body
FEET = 42.5  # the tip of a foot, from the middle

# Heights in the finished lamp.
FOOT = 13.0  # where the light stands, low between the legs
SILL = FOOT + light.BODY  # the windows start where the body of the light ends
HEAD = SILL + 15  # underside of the roof
TOP = HEAD + 2.6  # the snow lies here
SEAT = SILL - 3  # lower edge of the ring of windows, hidden in the body
CATCH = 1.6  # how far the corners of the ring stand up into the snow

# The snow is a pillow with a slightly uneven edge.
LIP = 54.0  # at its widest, a little past the roof
TUCK, NOSE = 2.8, 4.8  # how far its foot lies inside the lip, and how high the lip is
RIM, CROWN = 18.0, 6.0  # how deep it is at the rim, and how much deeper in the middle

LANE = 11.75  # half as wide as an arm of light: the top of the snow never spans more than 11 mm from wall to wall
REACH = 48.6  # where the walls in the snow end: far enough out to carry the shoulder too, where the snow turns over

# The arms of the roof carry twigs in pairs: where a pair starts, and how long it is. Far out they shade little of the snow.
TWIGS = (38.5, 12.0), (46.0, 6.0)


def six(points):
    """Turn a (distance to the side, height) outline with six sides instead of a round."""
    return revolve(np.asarray(points, float) / [FLAT, 1], 6)


def only_corners(ring, z):
    """Cut a six-sided ring down to height z, except at its corners."""
    return ring - union([prism(CrossSection.square([18, 90], True).rotate(60 * k), z, z + 90) for k in range(3)])


def plan(leg, free, inset=0.0, n=8):
    """Points around a hexagon whose corners lie at two distances in turn, moved inwards by `inset`."""
    side = np.sqrt(leg**2 + free**2 - leg * free) / FLAT
    r = np.array([free - inset * side / leg, leg - inset * side / free] * 3)
    a = np.pi / 3 * np.arange(6)
    c = np.stack([r * np.cos(a), r * np.sin(a)], -1)
    f = np.arange(n)[:, None] / n
    return np.concatenate([c[k] * (1 - f) + c[(k + 1) % 6] * f for k in range(6)])


def body():
    """A six-sided cup for the light. Three of its corners sweep out into legs, so its plan turns into a triangle."""
    rest = FOOT + 0.5 / SLOPE  # the light stands on a slope, which brings it to the middle
    low = rest - (RING - light.SWITCH) / SLOPE
    room = six([(0, 0), (light.SWITCH, 0), (light.SWITCH, low), (RING, rest), (RING, SEAT - (ROOM - RING) / SLOPE), (ROOM, SEAT),
                (ROOM, SILL - 0.4), (ROOM + 0.4, SILL), (ROOM + 0.4, SILL + 1), (0, SILL + 1)])
    hem, v = light.SWITCH + 1.2, np.linspace(np.pi / 2, 0, 16)
    belly = np.c_[hem + (WALL - hem) * np.cos(v), low - 1.2 + 9.5 * (1 - np.sin(v))]
    cup = six([(0, low - 1.2), *belly, (WALL, SILL - 0.3), (WALL - 0.3, SILL), (0, SILL)])
    corner, u = WALL / FLAT, np.linspace(1, 0, 36)
    skirt = lambda inset: np.stack([np.c_[plan(corner + (FEET - corner) * k**1.8, corner, inset), np.full(48, (SILL - 1) * (1 - k))] for k in u])
    t = np.linspace(0, np.pi, 49)
    arch = flat([(30, -1), *zip(30 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.7, (FOOT + 4) * np.sin(t)), (-30, -1)])
    legs = tube(skirt(0), skirt(2.52)) - around(arch.extrude(60).rotate([90, 0, 0]), 3, 90)
    return union([cup, legs]) - room


def windows():
    """A white ring. Between its corners it ends just behind the eaves, so that the light can spread under the snow."""
    ring = six([(RING, SEAT), (RING + PANE, SEAT), (RING + PANE, TOP + CATCH), (RING, TOP + CATCH)])
    return only_corners(ring, HEAD + 1)


def roof():
    """A snow crystal in a frame, on six posts that stand on the corners of the body."""
    bar = lambda length, wide: CrossSection.square([length, 0.02]).translate([0, -0.01]).offset(wide / 2 - 0.01, JoinType.Round, 2, 24)
    arm = bar(EAVE / FLAT - 3, 3.36)
    for start, length in TWIGS:
        arm += (bar(length, 2.52).rotate(60) + bar(length, 2.52).rotate(-60)).translate([start, 0])
    frame = polygon(6, 2 * EAVE, r=2) - polygon(6, 2 * EAVE - 6.8, r=24)
    edge = six([(0, HEAD), (EAVE - 1.2, HEAD), (EAVE, HEAD + 1.2), (EAVE, TOP - 0.3), (EAVE - 0.3, TOP), (0, TOP)])
    whole = union([prism(polygon(6, 2 * WALL), SILL, TOP), around(prism(arm, HEAD, TOP), 6)])
    panes = around(prism(CrossSection.square([23, 6], True).translate([0, -WALL]), 0, 90), 6)
    hole = six([(0, 0), (ROOM, 0), (ROOM, TOP - 0.4), (ROOM + 0.4, TOP), (ROOM + 0.4, TOP + 1), (0, TOP + 1)])
    return union([prism(frame, HEAD, TOP) ^ edge, whole - panes - hole])


def surface(n=240):
    """Points over the outside of the snow: rows from its foot, out to the lip, over the shoulder and up to the middle."""
    a = 2 * np.pi * np.arange(n) / n
    sides = sum(np.maximum(np.cos(a - np.pi / 6 - np.pi / 3 * k), 0) ** 6.5 for k in range(6))
    lip = LIP / sides ** (1 / 6.5) + 0.35 * np.sin(2 * a + 0.8) + 0.25 * np.sin(3 * a + 2.1)
    rows = [(lip - TUCK * (1 - u) ** 2, np.full(n, u * NOSE)) for u in np.linspace(0, 1, 9)]
    shoulder = np.cos(np.linspace(0, np.pi / 2, 34)[1:-1]) ** (1 / 7)
    for q in np.r_[shoulder, np.linspace(shoulder[-1], 0, 40)[1:-1]]:
        x, y = q * lip * np.cos(a), q * lip * np.sin(a)
        top = RIM + CROWN * (1 - ((x - 6) ** 2 + (y - 4) ** 2) / LIP**2)  # deepest a little off the middle
        rows.append((q * lip, NOSE + (top - NOSE) * (1 - q**14) ** (1 / 2.3)))
    return np.stack([np.stack([r * np.cos(a), r * np.sin(a), z], -1) for r, z in rows])


def wall(ring, out, over):
    """A thin wall along the x axis, up into the snow. It stands on the bed from `ring` to `out`, and climbs inwards to `over`."""
    post = lambda x, z: cylinder(PAPER / 2, z, 40, seg=24).translate([x, 0, 0])
    return union([(post(ring, 0) + post(out, 0)).hull(), (post(ring, CATCH) + post(over, CATCH + (ring - over) / SLOPE)).hull()])


def snow():
    """A hollow cap, open below, with thin walls inside that all run outwards with the light."""
    skin = surface()
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(skin[:, 0], axis=0), axis=-1))]
    normal = np.cross(np.roll(skin, -1, 1) - np.roll(skin, 1, 1), np.gradient(skin, along, axis=0))
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    inside = skin - normal * np.interp(normal[..., 2:], [0.85, 0.95, 1], [PAPER, 0.95 * LID, LID])  # PAPER where it is steep
    fall = inside[0] - inside[1]
    below = inside[0] - fall * (inside[0] + [0, 0, 1])[:, 2:] / fall[:, 2:]  # the inside runs on through the bed, which leaves the foot open
    outer = filled(skin)
    shell = outer - filled(np.concatenate([below[None], inside]))

    hold = ROOM + 0.2
    collar = only_corners(prism(polygon(6, 2 * (hold + PAPER)) - polygon(6, 2 * hold), 0, CATCH + 0.4), -1)  # around the ring
    side = hold + PAPER / 2
    walls = [wall(side / FLAT, REACH, 3), wall(side, REACH, 13).rotate([0, 0, 30])]  # to a corner, and to the middle of a side
    for way in (-30, 30):  # along both edges of an arm of light
        walls.append(wall(side - 2 * LANE * FLAT, np.sqrt(REACH**2 - LANE**2) - 2 * LANE * FLAT, 0).rotate([0, 0, way]).translate([2 * LANE, 0, 0]))
    return union([shell, collar, around(union(walls), 6) ^ outer])


def build():
    parts = [
        Part("body", "Body", "black", body().rotate([180, 0, 0]).translate([0, 0, SILL]), [move(z=SILL, roll=180, turn=30)],
             note="Prints upside down. The hole under the light reaches its switch."),
        Part("windows", "Windows", "white", windows().translate([0, 0, -SEAT]), [move(z=SEAT, turn=30)], (0, 0, 18),
             "Four printed lines thick, so that it does not outshine the snow. It stands in the body."),
        Part("roof", "Roof", "black", roof().rotate([180, 0, 0]).translate([0, 0, TOP]), [move(z=TOP, roll=180, turn=30)], (0, 0, 50),
             "Prints top down. Glue its posts to the corners of the body and of the windows."),
        Part("snow", "Snow", "white", snow(), [move(z=TOP, turn=30)], (0, 0, 88),
             "Prints as it stands. The walls inside carry its top.", 11),
    ]
    return Lamp("yukimi", "Snow Viewing", "雪見", parts, (0, 0, FOOT + light.FLAME), [Move("Lift the snow off", ("snow",), shift=(0, 0, 60))])
