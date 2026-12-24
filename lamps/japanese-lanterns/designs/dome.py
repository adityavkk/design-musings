"""Pleated Dome: a paper umbrella that stands open on its pole, with the light under it.

By day its paper is plain. With the light on it shows a pale ring, like the old umbrellas with a snake's eye, because the
paper is thinner there on the inside. The canopy only rests on the hub, so it can be twirled.
"""
import numpy as np
from manifold3d import Manifold

from lampkit import foot, light, paper
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, around, box, cylinder, filled, flat, polygon, prism, revolve, ring, tube, union

PANELS = 20  # sheets of paper, and as many ribs
FIRST = 180 / PANELS  # angle of the first rib in degrees, so that the first sheet lies on the x axis
EDGE, TIP = 45.6, 1.6  # radius of the canopy at its lower edge, and how far the ribs stand out there
MOUTH = 34.5  # height of its upper edge, inside the cap
SINK = 8.0  # the light stands this far below the lower edge, which leaves room for flatter ribs
LEAN = 43.5, 47.0  # slope of the ribs from vertical, at the lower edge and beside the tip of the flame
SAG = 0.022  # the paper hangs in between two ribs by this share of the radius

PALE = 34.5, 28.0  # radius of the ring where it begins and where it ends. Its paper is two printed lines thick
MORE = 0.85, 3.05, 0.25  # how much thicker it is below the ring, above it, where the flame is close, and at the mouth
FADE = 7.6  # height over which it gets thicker above the ring. On a shorter way the inside would hang

RIB, SPOKE = 1.3, 1.6  # width of ribs and stretchers, three printed lines, and height of the spokes under the canopy
CAP, TOP = 13.8, 50.0  # radius of the canopy where the cap begins, and height of the cap's top above the edge of the paper
POLE, SHOWS = 5.6, 30.0  # width of the eight-sided pole, and how much of it shows
WALL, LEDGE = foot.RIM, 26.0  # outer radius of the cup for the light, and of the ledge the canopy rests on
UNDER, SILL = -SINK - foot.FLOOR, 17.0  # underside of the cup, and radius of the hole in its floor
HUB, RUNNER, SOCKET = 25.0, 5.2, 6.5  # height of the hub below the canopy, radius of its lower end, depth of its hole for the pole
FOOT_R, FOOT = 21.0, 10.4  # radius of the foot, and its height up to the pole

LOW, HIGH = np.tan(np.radians(LEAN))
BOW = (HIGH - LOW) / 2 / (light.TALL - SINK)
radius = lambda h: EDGE - LOW * h - BOW * h * h  # of a rib, at a height above the lower edge
height = lambda r: (np.sqrt(LOW * LOW + 4 * BOW * (EDGE - r)) - LOW) / 2 / BOW


def section(u, r, z):
    """Flat sheets that sag a little between the ribs. Under the cap they run out into a circle."""
    half = np.pi / PANELS
    a = (u + half) % (2 * half) - half
    k = np.cos(half) / np.cos(a) - SAG * (1 - (a / half) ** 2)
    k = 1 + (k - 1) * np.clip((r - 11) / 6, 0, 1)
    return r * k * np.cos(u), r * k * np.sin(u)


HEIGHTS = np.linspace(0, MOUTH, 9)
SKIN = paper.Skin(np.c_[radius(HEIGHTS), HEIGHTS], section)
SKIN.columns = 8 * PANELS


def ribs(side):
    """Flat bars of this (radius, height) outline, one under every rib of the canopy."""
    return around(flat(side).extrude(RIB).translate([0, 0, -RIB / 2]).rotate([90, 0, 0]), PANELS, FIRST)


def shade():
    """The canopy. Spokes on the print bed join it to the ring it turns on, and go on as the tips of the ribs."""
    u, v = np.arange(SKIN.columns) * 2 * np.pi / SKIN.columns, np.linspace(-2.5, SKIN.top + 2.5, 120)[:, None]
    at, out = SKIN.xyz(u, v), paper.level(SKIN, u, v)[0]
    start, end = height(np.array(PALE))
    more = np.interp(at[..., 2:], [start - 0.4, start + 0.4, end, end + FADE, height(CAP), MOUTH], [MORE[0], 0, 0, MORE[1], *MORE[1:]])
    inner = at - paper.WALL * out - more * np.stack([np.cos(u), np.sin(u), 0 * u], -1)
    lines = around(box(0, 90, -paper.SEAM_W / 2, paper.SEAM_W / 2, 0, height(CAP)), PANELS, FIRST) ^ (filled(inner + 0.05 * out) - filled(inner - paper.SEAM * out))
    tip = EDGE + TIP
    spokes = ribs([(24, 0), (tip, 0), (tip, 0.6), (tip - 1, SPOKE), (24, SPOKE)])
    return SKIN.trim(above(tube(at, inner) + lines, 0)) + spokes + ring(paper.FREE_R, 25, 0, SPOKE)


def cap():
    """It sits on the canopy cone on cone, and gets slimmer until it is as wide as the pole."""
    low, flame = height(CAP), light.TALL - SINK
    outer = foot.turned([(CAP + 1.4, low), (CAP + 1.4, low + 0.4), (radius(flame) + 1.5, flame + 0.4), (7.4, 38.6), (4.8, 42.6), (POLE / 2, 48)], [1])
    stub = Manifold.batch_hull([prism(polygon(8, POLE), 46, TOP - 0.6), prism(polygon(8, POLE - 1.2), 46, TOP)])
    room = [(radius(h) + foot.GLUE, h) for h in np.linspace(low - 1, flame, 9)]
    room = revolve([(0, low - 1), *room, (0, flame + room[-1][0] / 1.12)])  # its roof leans 48 degrees
    return (outer + stub - room).translate([0, 0, -low])


def socket(z0, z1):
    return prism(polygon(8, POLE + 2 * foot.GLUE), z0, z1)


# The outer line of a stretcher: from the pole to the lower corner of the cup, and on to the ledge.
STRETCH = [(RUNNER - 0.3, 1.5 - HUB), (WALL + 0.5, UNDER + 0.45), (LEDGE, -0.8), (LEDGE, 0)]


def hub():
    """A cup for the light on twenty stretchers. Drawn downwards from the edge of the canopy, printed as it stands."""
    r, x, z = light.POCKET, *STRETCH[0]
    cup = revolve([(SILL, UNDER), (WALL, UNDER), (WALL, WALL - LEDGE - 0.8), (LEDGE, -0.8), (LEDGE, 0), (WALL, 0), (WALL, foot.TALL), (r, foot.TALL), (r, -SINK), (SILL, -SINK)])
    side = [*STRETCH, (WALL - 0.5, 0), (WALL - 0.5, UNDER + 0.5), (SILL, UNDER + 0.5), (SILL, UNDER), (x - WALL + SILL, z)]
    # At the top two stretchers meet in a pointed arch, so that the floor of the cup does not hang between them.
    half, tall = RIB / 2, np.pi * WALL / PANELS - RIB / 2
    arch = flat([(-half, -tall), (half, -tall), (half + tall, 0.2), (-half - tall, 0.2)]).extrude(WALL).rotate([90, 0, 90]).translate([0, 0, UNDER])
    runner, end = cylinder(RUNNER, -HUB, SOCKET - HUB + 0.8), SOCKET - HUB
    stop = cylinder(POLE / 2 + foot.GLUE, end, end + 3, r2=0)  # the hole for the pole gets narrower here
    m = union([cup, runner, ribs(side), around(arch, PANELS, FIRST) ^ revolve(side)])
    return (m - socket(-HUB - 1, end) - stop).translate([0, 0, HUB])


def base():
    r = FOOT_R
    body = foot.turned([(r - 0.8, 0), (r, 0.8), (r, 2.4), (r - 1.4, 3.9), (r - 4, 4.4), (11, 5.3), (6.6, 7.1), (4.9, FOOT)], [1, 2])
    return body - socket(foot.FLOOR, FOOT + 1)


def build():
    edge = FOOT + SHOWS + HUB  # height of the lower edge of the canopy
    pole = prism(polygon(8, POLE), 0, FOOT + SHOWS + SOCKET - foot.FLOOR).rotate([90, 0, 0]).translate([0, 0, POLE / 2])
    parts = [
        Part("shade", "Umbrella", "white", shade(), [move(z=edge)], (0, 0, 50), "Prints as it stands, solid. It only rests on the hub, so that it can turn."),
        Part("cap", "Cap", "black", cap(), [move(z=edge + height(CAP))], (0, 0, 62), "Prints as it stands. It is glued onto the umbrella."),
        Part("hub", "Hub", "black", hub(), [move(z=edge - HUB)], (0, 0, 28), "Prints as it stands, with a brim. The light stands in its cup."),
        Part("pole", "Pole", "black", pole, [move(y=-POLE / 2, z=foot.FLOOR, roll=-90)], (0, 0, 15), "Prints lying down. It is glued into the foot and the hub."),
        Part("foot", "Foot", "black", base(), note="Prints as it stands, solid, because it is the weight of the lamp."),
    ]
    moves = [Move("Twirl the umbrella", ("shade", "cap"), turn=360), Move("Lift it off its light", ("shade", "cap"), shift=(0, 0, 60))]
    turns = np.radians(FIRST + 360 / PANELS * np.arange(PANELS))
    lines = [("black", RIB / 2, [(r * np.cos(a), r * np.sin(a), edge + z) for r, z in STRETCH]) for a in turns]
    solids = [(p.colour, *p.placed()) for p in parts if p.name not in ("hub", "pole")] + [("black", ring(light.POCKET, WALL, edge + UNDER, edge))]
    sketch = {"solids": solids, "lines": [("black", POLE / 2, [(0, 0, FOOT), (0, 0, FOOT + SHOWS)]), *lines]}
    return Lamp("dome", "Pleated Dome", "蛇の目傘", parts, (0, 0, edge - SINK + light.FLAME), moves, sketch)
