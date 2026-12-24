"""Go Board: a thick white block on four feet, and on top of it a night sky with 81 stars.

The light hangs in a black bowl between the feet. The ceiling of the block glows, the black plate on it lets
the light out only where the lines of the board cross. A black stone keeps it in. Under the white stones the
holes go right through the ceiling, so that the light shines into the stones themselves and they glow all over.
"""
import numpy as np
from manifold3d import Manifold
from scipy.interpolate import PchipInterpolator

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import box, cylinder, filled, prism, revolve, rounded, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
LAYER = 0.2

STEP = np.array([9.8, 10.5])  # between the lines; a real board, too, is a little longer than wide
STARS = [(x * STEP[0], y * STEP[1]) for x in range(-4, 5) for y in range(-4, 5)]
WIDE, DEEP = 91.0, 97.0  # the lines and a margin of about 6 mm
CORNER = 2.0
FEET = 13.0  # height of the feet; the block starts here
TOP = 54.0  # and ends here
PLATE = 1.2  # the black sky on it, thick enough to keep the light in
ARM = 2.0  # the frame that joins the feet, hidden by the block
LEDGE = 1.8  # the block rests on the frame with a ledge this wide
SLIDE = 0.4  # gap per side between frame and block
CORNERS = [(sx * (WIDE / 2 - 11.5), sy * (DEEP / 2 - 11.5), 0) for sx in (1, -1) for sy in (1, -1)]  # middles of the feet
LOW = 6.0  # height of the light; the further it is from the ceiling, the more alike the stars are

# Black has just played x. The five white stones have one free star left, below their last stone. White can run
# from there, and the lone stone in the corner makes sure that Black does not catch them.
POSITION = """
. . . . . . . . .
. . . . . . . . .
. . . . . X . . .
. . . . X O X . .
. . . X O O X . .
. . x O o X . . .
. . . . X . . . .
. O . . . . . . .
. . . . . . . . .
"""

STAR = 2.0, 3.85  # radius of a star and of the funnel around it, in which a stone centres itself
MOON = 3.2, 4.2  # the same under a white stone, right through the ceiling: behind the paper of a star a stone would only glimmer
FOOT, WELL, EDGE, TALL = 3.72, 2.4, 4.4, 3.2  # radii of a stone at its foot, its opening and its edge, and its height
HILL = [43, 35.5, 28.5, 24, 20, 16, 12, 7]  # inside each of these radii the ceiling is one layer thicker: the light is close there

TREE = -22.0, -160.0  # x and z of the middle of the tree that the block might be cut from
YEARS = np.cumsum([182.4, 8.6, 7.8, 7.0, 6.3, 5.6])  # radii of its rings
RIDGE = 0.66  # half the height of the raised line that draws a ring; its flanks lean 32 degrees


def outline(grow=0.0):
    return rounded(WIDE + 2 * grow, DEEP + 2 * grow, max(CORNER + grow, 0.3), 6)


def slab(grow, z):
    return prism(outline(grow), z, z + 0.01)


def points():
    """{letter: [(x, y), ...]} of POSITION."""
    out = {}
    for row, text in enumerate(POSITION.split("\n")[1:-1]):
        for col, letter in enumerate(text.split()):
            out.setdefault(letter, []).append(((col - 4) * STEP[0], (4 - row) * STEP[1]))
    return out


def stone(hollow):
    """A lens on a foot. Its edge floats a little above the board, so that a fingernail gets under it."""
    a, waist, roof = np.linspace(0, np.pi / 2, 9), 1.3, TALL - 3 * LAYER
    out = [(FOOT, 0), (EDGE - 0.18, 0.95), *zip(EDGE * np.cos(a), waist + (TALL - waist) * np.sin(a))]
    room = [(0, roof), (EDGE - PAPER - (roof - waist) * 1.19, roof), (EDGE - PAPER, waist), (WELL, 0.3), (WELL, 0)]
    return revolve([*out, *(room if hollow else [(0, 0)])], 48)


def moons():
    """Where White's stones lie."""
    at = points()
    return at["O"] + at["o"]


def plate():
    """The lines are only one layer deep: daylight finds them, the lamp does not."""
    w, d = 4 * STEP
    lines = [box(x - 0.25, x + 0.25, -d, d, PLATE - LAYER, 9) for x in np.arange(-4, 5) * STEP[0]]
    lines += [box(-w, w, y - 0.25, y + 0.25, PLATE - LAYER, 9) for y in np.arange(-4, 5) * STEP[1]]
    stars = [cylinder(r, -0.01, PLATE + 0.01, rim, 40).translate([x, y, 0]) for (r, rim), at in ((STAR, STARS), (MOON, moons())) for x, y in at]
    body = Manifold.batch_hull([slab(-0.6, 0), slab(-0.3, 0.3), slab(-0.3, PLATE - 0.4), slab(-0.7, PLATE - 0.01)])
    return body - union([*lines, *stars])


def grain():
    """Raised lines round the block, where it cuts the rings of a tree that lies along the board."""
    line = Manifold.batch_hull([slab(0, -RIDGE), slab(LINE, 0), slab(0, RIDGE)]) - prism(outline(-0.3), -1, 1)
    line, (x, z) = line.refine_to_length(4), TREE
    return union([line.warp_batch(lambda p: np.c_[p[:, :2], p[:, 2] + z + np.sqrt(r * r - (p[:, 0] - x) ** 2)]) for r in YEARS])


def block():
    """A box without a floor. The steps of its ceiling run between the stars, so that each star is even in itself."""
    under, inside, z, (w, d) = TOP - 3 * LAYER, outline(-PAPER), FEET + ARM, STEP / 2
    layers = [(x, y, sum(np.hypot(x, y) < r for r in HILL)) for x, y in STARS]
    room = prism(inside, FEET - 1, under) - union([box(x - w, x + w, y - d, y + d, under - n * LAYER, 99) for x, y, n in layers if n])
    ledge = prism(inside, z, z + LEDGE) - Manifold.batch_hull([slab(-PAPER - LEDGE, z - 0.01), slab(-PAPER, z + LEDGE)])
    holes = union([cylinder(MOON[0], under - 5, TOP + 1).translate([x, y, 0]) for x, y in moons()])
    limits = Manifold.batch_hull([slab(-0.3, TOP - 0.01), slab(LINE, TOP - 0.8), slab(LINE, FEET)])
    return (prism(outline(), FEET, TOP) + grain() ^ limits) - room - holes + ledge


def foot():
    """Shaped after the fruit of the gardenia, as on a real board."""
    keys = [(0, 4.6), (1.0, 6.2), (3.0, 8.6), (5.0, 9.2), (7.2, 8.4), (9.4, 6.2), (10.4, 5.6), (11.2, 6.0), (FEET, 7.4)]
    z, a = np.linspace(0, FEET, 27), np.linspace(0, 2 * np.pi, 96, endpoint=False)
    r = PchipInterpolator(*np.transpose(keys))(z)
    deep = np.interp(z, [0, 2, 8, 11, FEET], [0.24, 0.3, 0.3, 0.15, 0])
    q = r[:, None] * (1 - deep[:, None] * (1 - np.abs(np.sin(3 * a)) ** 0.8))
    return filled(np.stack([q * np.cos(a), q * np.sin(a), np.broadcast_to(z[:, None], q.shape)], -1))


def base():
    """Feet, a frame that reaches into the corners of the block, and a bowl with a cone in which the light centres itself."""
    top, a = FEET + ARM, np.linspace(0, np.pi / 2, 16)
    arms = union([Manifold.batch_hull([cylinder(4, FEET, top), cylinder(8.4, FEET, top).translate([1.11 * v for v in c])]) for c in CORNERS])
    curve = zip(16.6 + 5.6 * np.sin(a) ** 0.8, top - 1 - (top - 1 - LOW + 3) * np.cos(a) ** 0.8)
    bowl = revolve([(20.2, top), (20, LOW + 0.4), (16.6, LOW - 2.3), *curve, (22.2, top)])
    return union([(arms ^ prism(outline(-PAPER - SLIDE), 0, 99)) - cylinder(21, 0, 99), bowl, *(foot().translate(c) for c in CORNERS)])


def sketch():
    """For the small line drawing, whose layers are too coarse for grain and funnels: a plain block, and flat stars and
    stones that lie one of its layers above the plate, so that they are drawn after it."""
    at = points()
    disc = lambda x, y, r, n: [(x + r * np.cos(a), y + r * np.sin(a), TOP + 2.2) for a in 2 * np.pi / n * np.arange(n)]
    shine = [("white", 0, disc(x, y, 1.5, 6)) for x, y in at["."]] + [("white", 0, disc(x, y, 3.9, 14)) for x, y in at["O"] + at["o"]]
    dark = [("black", cylinder(3.6, TOP + 1.5, TOP + 2.5).translate([x, y, 0])) for x, y in at["X"] + at["x"]]
    feet = [("black", foot().translate(c)) for c in CORNERS]
    return {"lines": shine, "solids": [("white", prism(outline(), FEET, TOP)), ("black", prism(outline(), TOP, TOP + PLATE)), *dark, *feet]}


def build():
    at, (white, black) = points(), [TOP + PLATE * (FOOT - r) / (rim - r) for r, rim in (MOON, STAR)]  # where the foot of a stone finds its hold
    over = lambda m, z: m.rotate([180, 0, 0]).translate([0, 0, z])
    put = lambda letter, z: [move(x, y, z) for x, y in at[letter]]
    parts = [
        Part("base", "Base", "black", over(base(), FEET + ARM), [move(z=FEET + ARM, roll=180)],
             note="Prints with its feet in the air. The hole under the bowl leads to the switch of the light."),
        Part("block", "Block", "white", over(block(), TOP), [move(z=TOP, roll=180)], (0, 0, 42),
             "Prints upside down. Its ceiling grows from 0.6 mm at the corners to 2.2 mm in the middle, so that all stars look alike. The six holes are for the white stones."),
        Part("plate", "Night sky", "black", plate(), [move(z=TOP)], (0, 0, 64), "Prints as it lies. The six wide holes go over the holes in the block. Matt black looks best."),
        Part("white-stones", "White stones", "white", stone(True), put("O", white), (0, 0, 84), "Hollow, with an opening in the foot.", 4.5, scatter=12),
        Part("white-stone", "White stone to lift", "white", stone(True), put("o", white), (0, 0, 84), "The same as the other white stones.", 4.5, scatter=12),
        Part("black-stones", "Black stones", "black", stone(False), put("X", black), (0, 0, 84), "Solid, in the same shape."),
        Part("black-stone", "Black stone to lift", "black", stone(False), put("x", black), (0, 0, 84), "The same as the other black stones."),
    ]
    moves = [Move("Lift a black stone", ("black-stone",), shift=(0, 0, 14)), Move("Lift a white stone", ("white-stone",), shift=(0, 0, 14))]
    return Lamp("goban", "Go Board", "碁盤", parts, (0, 0, LOW + light.FLAME), moves, sketch())
