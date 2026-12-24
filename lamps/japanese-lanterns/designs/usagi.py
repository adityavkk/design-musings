"""Snow Rabbit: half an egg of snow, two leaves and two berries on a black tray.

The snow is a paper lantern lying on its side. Its hoops also do a job: a low dome is almost level on top and
would sag while it prints, so inside the back most hoops become shallow pointed arches that carry the paper.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, box, cylinder, filled, flat, prism, ring, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow

# The snow lies along x, tail at -LONG and nose at LONG.
LONG = 47.5
SIDE = 51.0, -0.21, 0.21, 0.14  # height, then the line of the back: low brow, high haunches, blunt ends
PLAN = 36.0, -0.06, 0.20  # half its width, then the outline from above: a little fuller at the tail
SOFT = 1.75  # cross-section: 2 is a half circle, 1 a parabola
HOOPS = np.arange(-43.0, 36, 6)  # 6 apart, so the paper between two arches spans 5.2; the face stays plain
RISE = 0.78  # slope of the arches, up over sideways: 52 degrees from vertical

EYE = 40.6, 0.68  # along x, and up the side in radians
BERRY, PLUG = 3.6, 3.1  # radius of the berry, and of the plug behind it
OUT, BACK = 0.8, 3.6  # from the snow to the middle of the berry, and from there to the end of the plug

EAR = 20.0, 8.0  # where the stems go in: along x, halfway between two hoops, and to each side
STEM, DEEP = 1.7, 4.3  # radius of a stem, and how far it goes in
PLANED = 0.2  # taken off a stem so that it lies well on the bed, and the same opposite
SNUG = 0.15  # play around stems and plugs: they hold, and the stems still turn
# How far it points outwards; then length, width, slope where it leaves the snow and at its tip, and how far its outer edge hangs.
LEFT = 26, (52, 14, 66, 8, 4)  # raised, as if it had heard something
RIGHT = 9, (54, 14.5, 48, -10, 26)  # laid back over the snow

FLOOR = 1.6  # the snow and the light stand this much above the table
TRAY = 124.0, 96.0, 11.0  # length, width, and how much of each corner is cut off
SNOW = move(z=FLOOR, turn=-10) @ move(x=-4)  # it looks a little towards you, and sits back so that the light is nearer its face


def curve(x, high, *k):
    """Half an egg seen from the side."""
    f = lambda t: np.sqrt(np.maximum(1 - t**2, 0)) * (1 + sum(c * t ** (i + 1) for i, c in enumerate(k)))
    return high * f(x / LONG) / f(np.linspace(-1, 1, 401)).max()


def point(x, a):
    """Points of the snow; a runs from 0 to pi over the back."""
    return np.stack(np.broadcast_arrays(x, curve(x, *PLAN) * np.cos(a), curve(x, *SIDE) * np.sin(a) ** (2 / SOFT)), -1)


def height(x, y):
    """Of the snow above a point of its floor."""
    return curve(x, *SIDE) * (1 - (y / curve(x, *PLAN)) ** 2) ** (1 / SOFT)


def egg(out=0.0):
    """Everything under the snow's surface, moved outwards by `out`. It goes 2 mm below the floor, so that cutting it out leaves an opening."""
    p = point(-LONG * np.cos(np.linspace(0.03, np.pi - 0.03, 100))[:, None], np.linspace(0, np.pi, 81)[None])
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    p = p + out * n / np.linalg.norm(n, axis=-1, keepdims=True)
    return filled(np.concatenate([p, p[:, [-1, 0]] * [1, 1, 0] - [0, 0, 2]], 1))


def hoop(x):
    """A raised line, still two printed lines wide where it crosses the flat of the back."""
    p = point(x, np.linspace(0, np.pi, 61))
    up = np.cross(np.gradient(p, axis=0), [1.0, 0, 0])
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    shape = np.array([(0.56, -0.3), (0.56, 0.14), (0.4, LINE), (-0.4, LINE), (-0.56, 0.14), (-0.56, -0.3)])
    return filled(np.array([q + shape[:, 1:] * u + shape[:, :1] * [1.0, 0, 0] for q, u in zip(p, up)]))


def arch(x, crown, wide=PAPER):
    """Everything above two slopes that meet at `crown`, with a chamfered edge. It is a wall under a hoop, or a block between two."""
    half = lambda up, w: flat([(0, up), (50, up - 50 * RISE), (50, 60), (0, 60)]).extrude(w).translate([0, 0, -w / 2])
    one = Manifold.batch_hull([half(crown, wide - 0.36), half(crown + 0.2, wide)])
    return (one + one.mirror([1, 0, 0])).rotate([90, 0, 90]).translate([x, 0, 0])


def eye(side, out):
    """Matrix that stands something on the snow where an eye goes, with its axis level."""
    (x, a), e = EYE, 1e-3
    p = point(x, a)
    n = np.cross(point(x, a + e) - p, point(x + e, a) - p) * [1, 1, 0]
    p = (p + out * n / np.linalg.norm(n)) * [1, side, 1]
    return move(*p, side * np.degrees(np.arctan2(n[1], n[0])), 90)


def snow():
    (x, y), top = EAR, height(*EAR)
    both = lambda m: m + m.mirror([0, 1, 0])
    # Most arches meet above the paper, which leaves the middle free. The two beside the ears are deeper and equally high, and
    # carry a small block around each stem. It starts as a level strip, 1 wide, from one arch to the other.
    crown = lambda h: curve(h, *SIDE) - PAPER + 1.0 if abs(h - x) > 4 else curve(x, *SIDE) - PAPER - 1
    inside = [arch(h, crown(h)) for h in HOOPS if -28 < h < 26]  # nearer the ends the snow is steep enough to print without
    wide = STEM + SNUG + PAPER
    block = arch(x, crown(x), 6) ^ box(x - 3, x + 3, y - wide, y + wide, crown(x) - RISE * (y + wide - 1), 60)
    rim = cylinder(STEM + 0.95, top - 3, top - 0.3).translate([x, y, 0])  # keeps the lower lip of the hole two lines thick
    hole = cylinder(STEM + SNUG, top - DEEP - 0.2, 60, seg=32).translate([x, y, 0])
    seat = cylinder(PLUG + SNUG, -9, 0, seg=48) + Manifold.sphere(BERRY + 0.1, 48)
    shell = union([egg() - egg(-PAPER), union([*inside, both(block)]) ^ egg(-LINE), both(rim)] + [hoop(h) for h in HOOPS])
    return above(shell.simplify(0.01) - both(hole + seat.transform(eye(1, OUT)[:3])), 0)


def blade(side, long, wide, climb, fall, hang):
    """Points of a leaf: its sections from the stem to the tip, each once around, starting at the inner edge.

    On the bed x is backwards, y is up and z is outwards, for the left leaf; the right one is a mirror image.
    """
    s = np.r_[-DEEP, np.linspace(0, 6, 13), np.linspace(6.8, long, 54)]  # along the leaf; the snow is at 0
    f = np.clip(s / long, 0, 1)
    thin = 1 / (1 + np.exp((5.5 - s) / 1.3))  # 0 in the round stem, 1 in the blade
    outline = f**0.95 * (1 - f) ** 1.1
    w = (1 - thin) * 2 * (STEM - PLANED) + thin * (0.3 + (wide - 0.3) * outline / outline.max())

    slope = fall + (climb - fall) * (0.4 * np.exp(-s / 9) + 0.6 * (1 - f))  # most of the bend is near the stem
    slope = np.radians(90 + (slope - 90) * np.clip((s - 0.5) / 5, 0, 1))
    along, up = np.stack([np.cos(slope), np.sin(slope)], -1), np.stack([-np.sin(slope), np.cos(slope)], -1)
    line = np.vstack([[0, 0], np.cumsum((along[1:] + along[:-1]) / 2 * np.diff(s)[:, None], 0)]) - [0, DEEP]

    m, rib = w / 2, np.minimum(0.8, 0.16 * w)
    z = np.stack([0 * w, 0.12 * w, 0.3 * w, m - rib, m, m + rib, 0.7 * w, 0.88 * w, w], 1)
    s, f, thin, off = s[:, None], f[:, None], thin[:, None], np.abs(z - m[:, None])
    half = (0.62 - 0.12 * off / m[:, None]) * (1 - 0.6 * np.clip((f - 0.965) / 0.035, 0, 1))  # half its thickness; the tip is sharp
    half += (1 - thin) * np.maximum(np.sqrt(np.maximum(STEM**2 - off**2, 0)) - half, 0)
    bow = thin * (0.2 * off - np.tan(np.radians(hang)) * z)  # slightly hollow
    ridge = thin * 0.55 * (1 - 0.8 * f) * (np.arange(9) == 4)  # the midrib
    y, z = np.hstack([bow - half, (bow + half + ridge)[:, ::-1]]), np.hstack([z, z[:, ::-1]])
    return np.dstack([line[:, None] + y[..., None] * up[:, None], z]) * [1, side, 1]


def leaf(side, *shape):
    """Prints standing on its long inner edge, so its grain runs from the stem to the tip."""
    return filled(blade(side, *shape)[:, ::-side])


def berry():
    """Prints standing on its plug."""
    return cylinder(PLUG, 0, BACK, seg=48) + above(Manifold.sphere(BERRY, 48).translate([0, 0, BACK]), BACK - 1.6)


def layered(outline, *profile):
    """Convex solid through a flat outline, grown or shrunk at every (offset, height)."""
    return Manifold.hull_points([(x, y, z) for d, z in profile for x, y in outline.offset(d, JoinType.Round, 2, 96).to_polygons()[0]])


def tray():
    """Its edge leans out from a smaller foot, so it seems to float. A low line keeps the snow in its place."""
    w, d, cut = TRAY
    corners = CrossSection.square([(w + d) / 2**0.5 - 2**0.5 * cut] * 2, True).rotate(45)
    outline = (CrossSection.square([w, d], True) ^ corners).offset(-3, JoinType.Miter).offset(3, JoinType.Round, 2, 96)
    dish = layered(outline, (-4, 0), (-0.3, 4.3), (0, 4.7), (-0.3, 5)) - layered(outline, (-4.6, FLOOR), (-1.4, 4.7), (-1, 5.1))
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    inner = flat(np.stack([LONG * np.cos(a), np.sign(np.sin(a)) * curve(LONG * np.cos(a), *PLAN)], -1)).offset(-PAPER - 0.4)
    stop = prism(inner - inner.offset(-1.2), -0.5, 1.2).transform(SNOW[:3])
    cup = ring(light.POCKET, light.POCKET + light.WALL, 1, FLOOR + 4)
    return union([dish, stop, cup]) - cylinder(light.SWITCH, -1, FLOOR + 1)


def build():
    parts = [
        Part("tray", "Tray", "black", tray(), note="Prints as it stands. The hole under the light reaches its switch."),
        Part("snow", "Snow", "white", snow(), [SNOW], (0, 0, 40), "Prints as it stands, open side down, two lines thick.", 5.2),
    ]
    ears = []  # their edges, for the small line drawing
    for name, side, (splay, shape) in (("left", 1, LEFT), ("right", -1, RIGHT)):
        at = SNOW @ move(EAR[0], side * EAR[1], height(*EAR), 180 - side * splay, 0, side * 90) @ move(z=PLANED - STEM)
        parts.append(Part(f"leaf-{name}", f"{name.title()} leaf", "black", leaf(side, *shape), [at], (0, 0, 66),
                          "Prints on its long inner edge. Its stem stays without glue, so it can turn."))
        p = blade(side, *shape)[1:]  # from the snow on
        ears.append(("black", 0, np.r_[p[:, 0], p[::-1, 8]] @ at[:3, :3].T + at[:3, 3]))
    eyes = [SNOW @ eye(side, OUT - BACK) for side in (1, -1)]
    apart = [tuple(26 * m[:3, 2] + [0, 0, 40]) for m in eyes]
    parts.append(Part("berry", "Berry", "black", berry(), eyes, apart, "Prints on its plug. Press it in from outside."))
    moves = [
        Move("Turn an ear", ("leaf-left",), turn=-110, pivot=tuple((SNOW @ [*EAR, 0, 1])[:3])),
        Move("Lift the rabbit off", ("snow", "leaf-left", "leaf-right", "berry"), shift=(0, 0, 70)),
    ]
    dots = [("black", BERRY, [m[:3, 3] + BACK * m[:3, 2], m[:3, 3] + (BACK + 0.5) * m[:3, 2]]) for m in eyes]
    body = [(p.colour, m) for p in parts[:2] for m in p.placed()]
    return Lamp("usagi", "Snow Rabbit", "雪うさぎ", parts, (0, 0, FLOOR + light.FLAME), moves, {"solids": body, "lines": ears + dots})
