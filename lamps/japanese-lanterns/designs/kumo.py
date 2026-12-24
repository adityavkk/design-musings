"""Evening Shower: a cloud that stands on its own rain.

From the front it is a cloud, from the side it is a drop: the slope that prints without supports gives every swelling the
outline of one. The rain is as flat as it is in a woodblock print, a single sheet of strokes that is printed lying down.
Cloud and rain lean by the same angle. The strokes that reach the ground draw rings in a puddle, and these are as far
apart as the lines on the cloud.
"""
import numpy as np
from manifold3d import Manifold

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, box, cylinder, filled, flat, prism, revolve, ring, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
LEAN = np.tan(np.radians(15))  # rain and cloud lean to the right by this much per mm of height
STEP = 4.6  # from one line on the cloud to the next, and from ring to ring in the puddle

# Height by height, from the table up.
PUDDLE = 2.6
RAIN = 56.0  # from the puddle to the cloud
BELLY = 3.2  # the dark underside of the cloud
FLOOR = 1.6  # the light stands this much above the lowest point of the belly
CLOUD = PUDDLE + RAIN + BELLY  # here the black ends and the white begins

# The swellings of the cloud, from left to right. The highest has to clear the flame.
SWELLINGS = [  # middle, half the depth, height, half the length of the crest
    (-43, 14.5, 20, 11),
    (-19, 21.5, 36.5, 9),
    (6, 27, 47.5, 11),
    (37, 16.5, 26, 11),
]
FLARE, ROOF = 42, 49  # steepest slopes in degrees from upright: under the widest place and above it
CREST = 6.0  # radius of the crest

# The rain, drawn as you see it from the front.
WIDE, TIP, DEEP = 2.2, 1.2, 3.0  # width of a stroke, of the end of a short one, and thickness of the whole sheet
SOFT = 0.45  # edges are cut off this much
STROKES = [  # x under the cloud, and length of the fall; the long ones are 3.5, 6.5 and 4.5 steps apart
    (-44.5, 38), (-37.5, RAIN), (-21.4, RAIN), (-14.4, 24), (1.5, 44), (8.5, RAIN), (29.2, RAIN), (36.2, 30),
]
RINGS = [2, 3, 4, 2]  # how many each long stroke draws in the puddle; the half steps keep them clear of the other strokes
CORNER = 9.0  # radius of the corners where two discs of water have run together

LIGHT = 8.0  # x of the light
LIP = 2.0  # height of the rim that keeps the cloud in place, and of the one around the light
FIT, LOOSE = 0.2, 0.35  # gaps per side: glued joints, and the cloud on its belly
GROOVE = 0.25  # the black edge stands back this much, a fine shadow where white meets black


def drop(half, high):
    """A swelling seen from the side, foot to crest: distance from the middle, and height above the edge of the white."""
    wide = high / 4
    a, b, c = (np.radians(v) for v in (np.linspace(-FLARE, 0, 24), np.linspace(0, ROOF, 40)[1:], np.linspace(ROOF, 88, 16)))
    s, k = np.sin(b[-1]), np.cos(b[-1])
    low = (wide + BELLY) / np.sin(-a[0])
    up, _ = np.linalg.solve([[s, k], [1 - k, s]], [high - wide - CREST * (1 - s), half - CREST * k])  # an arc, then straight up to the crest
    return np.array([np.r_[half - low * (1 - np.cos(a)), half - up * (1 - np.cos(b)), CREST * np.cos(c)],
                     np.r_[wide + low * np.sin(a), wide + up * np.sin(b), high - CREST * (1 - np.sin(c))]])


def skin(x, high, crest, r, z, columns=96):
    """Points on a swelling, r from its middle and z high, and the directions it faces there."""
    up = np.maximum(z, 0) / high
    rise = np.clip((4 * up - 1) / 3, 0, 1)  # from the widest place to the crest
    core = crest * (1 + 0.5 * rise**2 * (3 - 2 * rise)) * np.sqrt(1 - up**10)  # longer on the way up: full shoulders and gentler ends
    t = 2 * np.pi * (np.arange(columns) + 0.5) / columns
    along = core[:, None] * np.tanh(2 * np.cos(t)) / np.tanh(2) + r[:, None] * np.cos(t)  # a soft oval from above, without straight sides
    p = np.stack([x + along + LEAN * z[:, None], r[:, None] * np.sin(t), np.broadcast_to(z[:, None], along.shape)], -1)
    n = np.cross(np.roll(p, -1, 1) - np.roll(p, 1, 1), np.gradient(p, axis=0))
    return p, n / np.linalg.norm(n, axis=-1, keepdims=True)


def swelling(x, half, high, crest):
    """Three solids: the outside with its raised lines, the room inside, and the slice of it that is black."""
    r, z = drop(half, high)
    path = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))]
    lines = np.interp(np.arange(STEP, high - 3.5, STEP), z, path)
    rows = np.linspace(0, path[-1], 60)
    rows = np.sort(np.r_[rows[np.abs(rows[:, None] - lines).min(1) > 1], np.ravel(lines[:, None] + [-0.85, -0.2, 0.2, 0.5])])
    raised = LINE * (np.abs(rows[:, None] - lines).min(1) < 0.3)[:, None, None]
    p, n = skin(x, high, crest, np.interp(rows, path, r), np.interp(rows, path, z))
    room = below(filled(p - PAPER * n), high - 3 * LINE)  # a flat ceiling under the crest, so that one short bridge closes it
    low = np.array([-BELLY, -BELLY / 2, -GROOVE, 0])
    dark, m = skin(x, high, crest, np.interp(low, z, r), low)
    dark[-1, :, :2] -= GROOVE * m[-1, :, :2]
    return filled(p + raised * n), room, filled(dark)


def stroke(x, fall, grow=0.0):
    """One stroke of rain, z = 0 on top of the puddle. Long ones go down into it, short ones thin out as they fall."""
    end = (0.4 - PUDDLE, WIDE) if fall == RAIN else (RAIN - fall, TIP)
    corners = []
    for z, w in ((RAIN + 0.5, WIDE), end):
        for a, b in ((w / 2, DEEP / 2 - SOFT), (w / 2 - SOFT * w / WIDE, DEEP / 2)):
            corners += [(x + LEAN * (z - RAIN) + i * (a + grow), j * (b + grow), z) for i in (-1, 1) for j in (-1, 1)]
    return Manifold.hull_points(np.array(corners))


def bar(grow=0.0):
    """The upper edge of the rain, which fills a slot in the belly. It is deep on both sides of the light and passes under it."""
    left, right = LIGHT - 22, LIGHT + 22
    side = flat([(-47, 0), (45, 0), (45, 3.4), (right, 3.4), (right, 1), (left, 1), (left, 3.4), (-47, 3.4)]).offset(grow)
    return prism(side, -DEEP / 2 - grow, DEEP / 2 + grow).rotate([90, 0, 0])


def belly(dark, edge):
    """The dark underside, z = 0 at its upper edge. `edge` is the room of the cloud at that height."""
    base, half = FLOOR - BELLY, 3.3  # height of the floor, and half the width of the band around the slot
    at = lambda m: m.translate([LIGHT, 0, 0])
    tray = dark + prism(edge.offset(-LOOSE), -1, LIP) - prism(edge.offset(-LOOSE - 3 * LINE), base, LIP + 1)
    holder = at(ring(light.POCKET, light.POCKET + 3 * LINE, base - 0.1, LIP))
    band = (box(-70, 70, -half, half, base - 0.1, 1.4) ^ prism(edge.offset(-1), -BELLY, LIP)) - at(cylinder(light.POCKET + 0.5, base, LIP + 1))
    holes = at(cylinder(light.SWITCH, -BELLY - 1, 1) - box(-20, 20, -half, half, -BELLY - 1, 1))
    slot = bar(FIT) + below(bar(FIT + 0.3), 0.3)  # a little wider where the first layer spreads
    return union([tray, holder, band]) - holes - slot.translate([0, 0, -BELLY])


def puddle():
    """Every stroke that reaches the ground draws its rings, and the puddle ends where the next ring would be."""
    ground = [s for s in STROKES if s[1] == RAIN]
    discs = [(x - LEAN * RAIN, STEP * (count + 1)) for (x, _), count in zip(ground, RINGS, strict=True)]
    a = np.radians(np.linspace(0, 90, 6))
    edge = [(0.4, 0), (0, 0.4), *zip(1.6 * (1 - np.cos(a)), 0.8 + (PUDDLE - 0.8) * np.sin(a))]  # how far in, how high
    ridge = [(0.65, 0), (0.35, LINE), (-0.35, LINE), (-0.65, 0)]
    solids = []
    for (x, r), count in zip(discs, RINGS):
        rings = [(STEP * k + i, PUDDLE + z) for k in range(count, 0, -1) for i, z in ridge]
        solids.append(revolve([(0, 0), *((r - i, z) for i, z in edge), *rings, (0, PUDDLE)], 120).translate([x, 0, 0]))
    dry = revolve([(0, -1), (CORNER + 0.4, -1), *((CORNER + i, z) for i, z in edge), (CORNER + 1.6, 9), (0, 9)], 96)
    for (x, r), (x2, r2) in zip(discs, discs[1:]):  # a round corner: its middle is as far from one disc as from the other
        along = ((r + CORNER) ** 2 - (r2 + CORNER) ** 2 + (x2 - x) ** 2) / 2 / (x2 - x)
        middle = [x + along, np.sqrt((r + CORNER) ** 2 - along**2)]
        corner = prism(flat([(x, 0), (x2, 0), middle]), 0, PUDDLE) - dry.translate([*middle, 0])
        solids += [corner, corner.mirror([0, 1, 0])]
    return union(solids) - union([stroke(*s, FIT) for s in ground]).translate([0, 0, PUDDLE])


def build():
    outside, room, dark = (union(s) for s in zip(*(swelling(*s) for s in SWELLINGS)))
    cloud = above(outside - room, 0.0).simplify(0.01)
    rain = union([bar().translate([0, 0, RAIN]), *(stroke(*s) for s in STROKES)]).rotate([-90, 0, 0]).translate([0, 0, DEEP / 2])
    parts = [
        Part("puddle", "Puddle", "black", puddle(), note="Prints as it stands, rings up. The four long strokes stand in its slots."),
        Part("rain", "Rain", "black", rain, [move(y=DEEP / 2, z=PUDDLE, roll=90)], (0, 0, 14),
             "Prints lying down, which keeps the strokes straight and strong."),
        Part("belly", "Belly", "black", belly(dark, room.slice(0.0).simplify(0.01)).translate([0, 0, BELLY]), [move(z=CLOUD - BELLY)], (0, 0, 30),
             "Prints as it stands. The rain goes into the slot underneath, the light into the ring on top.", bridge=2 * FIT + DEEP),
        Part("cloud", "Cloud", "white", cloud, [move(z=CLOUD)], (0, 0, 60), "Prints as it stands. Put the seam in a fold at the back.", bridge=4.2),
    ]
    moves = [
        Move("Lift the cloud off its rain", ("cloud",), shift=(0, 0, 60)),
        Move("Turn it until it is a drop", tuple(p.name for p in parts), turn=-66),  # a quarter turn, as the page looks at it from 24 degrees
    ]
    falls = [("black", WIDE / 2, [(x, 0, PUDDLE + RAIN), (x - LEAN * fall, 0, PUDDLE + RAIN - fall)]) for x, fall in STROKES]
    sketch = {"lines": falls, "solids": [(p.colour, m) for p in parts if p.name != "rain" for m in p.placed()]}
    return Lamp("kumo", "Evening Shower", "夕立", parts, (LIGHT, 0, CLOUD - BELLY + FLOOR + light.FLAME), moves, sketch)
