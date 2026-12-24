"""Evening Boat: a pleasure boat with a paper-walled cabin. It is a lamp, and it floats in a bowl of water.

x runs from the stern to the bow, y across, z up. The hull is drawn where it stands; the cabin, its windows and the
roof are drawn around the middle of the cabin.
"""
import numpy as np
from scipy.interpolate import CubicSpline

from lampkit import light
from lampkit.export import DENSITY
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, below, box, filled, flat, prism, ring, rounded, tidy, tube, union

# The hull as a boat builder writes it down: x, half width and height of three lines at six stations, from the
# stern to the stem. Planks run straight from line to line. Broad at the water, because the roof wants to tip it.
CHINE = [(-57.5, 16, 0), (-40.5, 19.4, 0), (-11.5, 21.5, 0), (12.5, 19, 0), (29.5, 10, 0), (38.5, 2, 0)]
KNUCKLE = [(-61.9, 22.4, 11), (-42.5, 27.4, 9), (-13.5, 29, 8.2), (16.5, 27, 9.2), (39.5, 14.5, 16), (55.5, 2, 30)]
SHEER = [(-69.26, 24.8, 29.4), (-45.5, 29.4, 24.7), (-15.5, 31, 23.4), (17.5, 29.2, 25), (44.5, 17.5, 34.6), (67.5, 2, 57)]
STERN, RAKE = -57.5, 0.4  # the planks end on this plane: x at the table, and how far it leans back per mm of height
BOARD = 2.6  # the board that closes the stern sits this far inside the ends of the planks
PLANK = 1.26  # three printed lines keep water out
FLOOR = 1.4  # seven layers
RAIL = 0.84  # the top edge stands out by two lines
BLUNT = 0.6  # what sharp corners lose, because a nozzle cannot draw a point

PAPER = 0.84  # two printed lines glow; two more behind them make a line that shows when the light is on
PITCH, BAYS = 15.5, (5, 3)  # one window with its post; windows along and across
POST, BAR = 2.1, 0.84
FRAME, FINE = 1.2, 0.6  # thickness of the window walls; their fine bars lie back against the paper
LENGTH, WIDTH = (n * PITCH + POST for n in BAYS)  # outside of the cabin, so that a corner is as wide as any other post
LONG, WIDE = LENGTH - 2 * FRAME - 0.1, WIDTH - 2 * FRAME - 0.1  # outside of the paper box
MID = -16.5  # the cabin and its light stand over the middle of the water plane, so the boat lies level
DECK, SEAT = 20.0, 18.4  # the cabin stands 1.6 deep in the deck
SILL, HEAD = 26.0, 42.2  # bottom of the windows, and their top if the roof were flat

EAVE, SKIN = 45.0, 1.26  # top of the roof's edge amidships, and its thickness
SWEEP, SWELL = 2.3, 4.2  # how far the roof lifts at its ends, a quieter copy of the sheer line, and in its middle
OVER, FORE, AFT = 3.2, 5.0, 3.6  # how far the roof stands out at the sides, the front and the back


def curve(table, n=91):
    """A smooth line through the stations, run straight on past the stern, where one cut then trims all planks."""
    p = CubicSpline(np.linspace(0, 1, len(table)), np.array(table, float))(np.linspace(0, 1, n))
    return np.concatenate([10 * p[:1] - 9 * p[1:2], p])


def outline(rows, out):
    """The given lines once around the boat, each moved out by its share, level, as the printer lays its lines."""
    half = np.stack(rows)
    g = np.concatenate([half * [1, -1, 1], half[:, ::-1]], 1)
    up = np.gradient(g, axis=0)
    side = [np.cross(e, up)[..., :2] for e in (g - np.roll(g, 1, 1), np.roll(g, -1, 1) - g)]
    a, b = (s / np.maximum(np.linalg.norm(s, axis=-1, keepdims=True), 1e-9) for s in side)
    g[..., :2] += np.reshape(out, (-1, 1, 1)) * (a + b) / (1 + (a * b).sum(-1, keepdims=True))
    return g


C, K, S = curve(CHINE), curve(KNUCKLE), curve(SHEER)
UP = (S - K) / (S - K)[:, 2:]  # along the upper plank, per mm of height
OUTSIDE = outline([C, K, S - 2.9 * UP, S - 2.0 * UP, S], [0, 0, 0, RAIL, RAIL])


def inside(gap):
    """The room between the planks, `gap` in from their outer face and open upwards."""
    return filled(outline([C, K, S + 9 * UP], [-gap] * 3))


def profile(points, half=40.0):
    """An outline drawn in side view (x, z), either way round, as thick as 2 * half across the boat."""
    p = np.asarray(points, float)
    return (flat(p) + flat(p[::-1])).extrude(2 * half).rotate([90, 0, 0]).translate([0, half, 0])


def ahead(m, d):
    """What lies more than d in front of the plane the planks end on."""
    return m.trim_by_plane([1, 0, RAKE], (STERN + d) / np.hypot(1, RAKE))


def planks():
    """Sides and floor. The sides run in towards the stern and would end there on a sharp inner edge, so that edge is
    cut parallel to the boat, and the tips of the rail are cut level."""
    end = ahead(inside(PLANK), BLUNT) - ahead(inside(PLANK), BLUNT + 0.01)
    tips = box(-90, STERN, -40, 40, SHEER[0][2] - BLUNT, 60)
    sides = tube(OUTSIDE, outline([C, K, S], [-PLANK] * 3)) - (end + end.translate([-9, 0, 0])).hull() - tips
    return ahead(sides + below(filled(OUTSIDE), FLOOR), 0)


def decks():
    """The cabin drops into an opening in the deck. It stands on two ledges, one on a bulkhead under the foredeck and
    one at the stern. All ledges lean out at 45 degrees, so they print without support."""
    d, w, lip = LENGTH / 2 + 0.2, WIDTH / 2 + 0.2, FRAME + PAPER + 1.2
    seat = [(d, DECK), (d, SEAT), (d - lip, SEAT), (d - lip, SEAT - 0.6)]
    fore = profile([*seat, (d, SEAT - 0.6 - lip), (d, 0), (d + PLANK, 0), (d + PLANK, DECK - 1), (90, DECK - 1), (90, DECK)])
    aft = profile([*seat, (d + 9, SEAT - 9.6 - lip), (d + 9, DECK)]).mirror([1, 0, 0])
    side = profile([(w, DECK), (w, SEAT), (w + 9, SEAT - 9), (w + 9, DECK)], d + 1)
    prop = box(d + 12.2, d + 12.2 + PAPER, -40, 40, 0, DECK - 0.5)  # halves the gap under the foredeck
    cuts = [box(-90, 90, y - 0.25, y + 0.25, DECK - 0.4, 90) for y in np.arange(-17.5, 18, 7)]  # seams between the boards
    cuts.append(box(-45, 60, -2, 2, 0, 4.4))  # and a drain, so that no water stays under the foredeck
    boards = union([fore, aft, prop, side.rotate([0, 0, 90]), side.rotate([0, 0, 270])]).translate([MID, 0, 0])
    return ahead(boards - union(cuts), BOARD)


def stem():
    """The post at the bow, a little proud of the planks. Its head is cut square, then level for the last bit."""
    foot = np.array([line[-1] for line in (CHINE, KNUCKLE, SHEER)])
    x = np.poly1d(np.polyfit(foot[:, 2], foot[:, 0], 2))
    low, high = np.linspace(-1, 58.6, 30), np.linspace(60, -1, 30)
    post = profile([*zip(x(low) + 1, low), *zip(x(high) - np.interp(high, [0, 60], [5.0, 2.6]), high)], 1.9)
    return above(below(post, 60 - BLUNT), 0)


def hull():
    """Everything black below the cabin, in one piece."""
    room = above(inside(0.5), 0.5)  # what goes inside bites into the planks and the floor
    board = below(ahead(room, BOARD) - ahead(room, BOARD + 1.6), 26)
    wedge = flat([(0, 0), (40, -44), (40, 44)])
    holder = ring(light.POCKET, light.POCKET + PLANK, FLOOR, 5.0) ^ prism(wedge + wedge.rotate(180), 0, 9)
    return tidy(union([planks(), board, decks() ^ room, stem(), holder.translate([MID, 0, 0])]))


def crown(x, y):
    """How far the roof rises above its edge amidships. Across the boat it runs out flat at the eaves."""
    q = np.clip(y / (WIDTH / 2 + OVER), -1, 1)
    return SWEEP * (x / (LENGTH / 2)) ** 2 + SWELL * (0.3 * (1 - q**2) + 0.35 * (1 + np.cos(np.pi * q)))


def roof():
    """Drawn flat, bent, and laid on its long edge, so that its layers run along the boat like boards. Four tabs drop
    into the corners of the paper box and keep the roof in place; anything wider would shade the gables."""
    edge = (WIDTH / 2 + OVER) * np.linspace(-1, 1, 41)
    ridge = 2.6 * (1 - np.linspace(-1, 1, 41) ** 2)  # the ridge is longer than the eaves
    skin = prism(flat([*zip(LENGTH / 2 + FORE + ridge, edge), *zip(-LENGTH / 2 - AFT - ridge, -edge)]), -SKIN, 0)
    x, y = LONG / 2 - PAPER - 0.35 - PLANK / 2, WIDE / 2 - PAPER - 0.35 - 3
    tab = profile([(-3.5, 0.5 - SKIN), (3.5, 0.5 - SKIN), (0.5, -SKIN - 2.5), (-0.5, -SKIN - 2.5)], PLANK / 2).rotate([0, 0, 90])
    board = union([skin, *(tab.translate([i * x, j * y, 0]) for i in (-1, 1) for j in (-1, 1))]).refine_to_length(2.0)
    bent = board.warp_batch(lambda v: np.c_[v[:, :2], v[:, 2] + crown(v[:, 0], v[:, 1])])
    return bent.rotate([90, 0, 0]).translate([0, 0, edge[-1]])


def paper():
    """The white box. Three level lines on its inside show only when the light is on; they grow out at 45 degrees."""
    wall = lambda a, b: rounded(LONG - 2 * a, WIDE - 2 * a, 0.5) - rounded(LONG - 2 * b, WIDE - 2 * b, 0.3)
    lines = [prism(wall(0.4, PAPER + 0.21 * k), SILL - SEAT + z + 0.2 * k, SILL - SEAT + z + 1.2) for z in (3.2, 7.6, 12.0) for k in (1, 2, 3, 4)]
    # The walls end just under the roof, level across their thickness, so that the last layer is still two lines wide.
    x, y = np.linspace(-LONG / 2, LONG / 2, 61), np.linspace(-WIDE / 2 + 0.6, WIDE / 2 - 0.6, 41)
    top, end = EAVE - SKIN - SEAT - 0.05, LONG / 2 - PAPER
    walls = prism(wall(0, PAPER), 0, 50) ^ profile([(-LONG, -1), *zip(x, top + crown(x, WIDE / 2)), (LONG, -1)])
    gable = profile([(y[0], 20), *zip(y, top + crown(end, y)), (y[-1], 20)], PAPER / 2).rotate([0, 0, 90])
    return union([walls, *lines, *(gable.translate([s * (end + PAPER / 2), 0, 0]) for s in (-1, 1))])


def lattice(bays, half, rise):
    """One black window wall, lying with its paper side on the bed; `rise` lifts its top edge to follow the roof."""
    x = np.linspace(half, -half, 41)
    sheet, glass = (flat([(-half, a - SEAT), (half, a - SEAT), *zip(x, b - SEAT + rise(x))]) for a, b in ((SEAT, EAVE - SKIN - 0.2), (SILL, HEAD)))
    left, step = [i * PITCH - (bays * PITCH - POST) / 2 for i in range(bays)], (PITCH - POST + BAR) / 3
    down = [box(a, a + PITCH - POST, 0, 60, FINE, 9) for a in left]  # each window down to its fine bars
    through = [box(a + k * step, a + (k + 1) * step - BAR, 0, 60, -1, 9) for a in left for k in range(3)]
    return prism(sheet, 0, FRAME) - (prism(glass, -1, 9) ^ union(down + through))


def sketch(hull, cabin):
    """For the small line drawing: the roof without its hollow, plain bands above and below the windows, and their posts and bars as lines."""
    edge = (WIDTH / 2 + OVER) * np.linspace(-1, 1, 41)
    board = prism(flat([*zip(0 * edge + LENGTH / 2 + FORE, edge), *zip(0 * edge - LENGTH / 2 - AFT, -edge)]), -SKIN, 0).refine_to_length(2.0)
    heap = board.warp_batch(lambda v: np.c_[v[:, :2], v[:, 2] + np.where(v[:, 2] > -SKIN / 2, crown(v[:, 0], v[:, 1]), 0)])
    band = box(-LENGTH / 2, LENGTH / 2, -WIDTH / 2, WIDTH / 2, SEAT, EAVE - SKIN) - box(-LONG / 2, LONG / 2, -WIDE / 2, WIDE / 2, 0, 99) - box(-99, 99, -99, 99, SILL, HEAD)
    out, step = [], (PITCH - POST + BAR) / 3
    for bays, reach, along in ((BAYS[0], WIDE / 2, True), (BAYS[1], LONG / 2, False)):
        posts = [i * PITCH - bays * PITCH / 2 for i in range(bays + 1)]
        bars = [p + POST / 2 + k * step - BAR / 2 for p in posts[:-1] for k in (1, 2)]
        for s in posts + bars:
            for d in (-reach - FRAME / 2, reach + FRAME / 2):
                x, y = (s, d) if along else (d, s)
                out.append(("black", 0.9 if s in posts else 0.42, [(MID + x, y, SILL - 1), (MID + x, y, HEAD)]))
    return {"solids": [("black", hull), ("white", cabin), ("black", band.translate([MID, 0, 0])), ("black", heap.translate([MID, 0, EAVE]))], "lines": out}


def build():
    a, b = LONG / 2 + 0.05, WIDE / 2 + 0.05
    sides = lattice(BAYS[0], LENGTH / 2, lambda x: crown(x, WIDTH / 2))
    ends = lattice(BAYS[1], WIDE / 2, lambda x: crown(a + 0 * x, WIDTH / 2))
    parts = [
        Part("hull", "Hull", "black", hull(), note="Its planks are three printed lines thick, to keep water out.", bridge=10.5),
        Part("cabin", "Paper cabin", "white", paper(), [move(MID, 0, SEAT)], (0, 0, 34), "It drops into the opening in the deck."),
        Part("side-windows", "Side windows", "black", sides, [move(MID, -b, SEAT, roll=90), move(MID, b, SEAT, roll=90, turn=180)],
             [(0, -22, 34), (0, 22, 34)], "The side that lay on the bed goes against the paper."),
        Part("end-windows", "End windows", "black", ends, [move(MID + a, 0, SEAT, roll=90, turn=90), move(MID - a, 0, SEAT, roll=90, turn=-90)],
             [(22, 0, 34), (-22, 0, 34)], "They fit between the side windows."),
        Part("roof", "Roof", "black", roof(), [move(MID, -WIDTH / 2 - OVER, EAVE, roll=-90)], (0, 0, 66), "Printed on its long edge, so that its layers run like boards."),
    ]
    return Lamp("yakata", "Evening Boat", "屋形船", parts, (MID, 0, FLOOR + light.FLAME), [Move("Lift the roof off", ("roof",), shift=(0, 0, 40))],
                sketch(*(m for p in parts[:2] for m in p.placed())))


def weigh(m):
    """Volume of a solid, and its middle."""
    mesh = m.to_mesh()
    t = np.asarray(mesh.vert_properties, float)[:, :3][np.asarray(mesh.tri_verts)]
    v = np.linalg.det(t) / 6
    return v.sum(), v @ t.sum(1) / 4 / v.sum()


def float_test(lamp, light_grams=15.0):
    """Draught, freeboard and metacentric height in mm, in fresh water with a light on board. MID keeps the boat level."""
    plastic, middle = weigh(union(lamp.solids()))
    grams = plastic * DENSITY + light_grams
    weight = (plastic * DENSITY * middle[2] + light_grams * (FLOOR + 9)) / grams  # height of its middle, light included
    closed = lamp.parts[0].placed()[0] + ahead(filled(OUTSIDE), BOARD)  # the hull with its room, which stays dry
    low, high = 0.0, DECK
    while high - low > 0.01:
        z = (low + high) / 2
        low, high = (z, high) if below(closed, z).volume() < 1000 * grams else (low, z)
    water, push = weigh(below(closed, z))
    x, y = max(closed.slice(z).to_polygons(), key=len).T
    u, w = np.roll(x, -1), np.roll(y, -1)
    spread = (x * w - u * y) @ (y * y + y * w + w * w) / 12  # of the water plane; it is what rights a leaning boat
    return z, S[:, 2].min() - z, push[2] + spread / water - weight
