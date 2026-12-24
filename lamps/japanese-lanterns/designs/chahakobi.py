"""Tea Carrier: the clockwork servant that sets off when you put a cup on its tray.

Here the weight on the tray makes the whole figure bow. There is no joint and no spring. The hem is cut to two flat faces
that meet in an edge. The figure stands on the one behind the edge and bows onto the one in front of it. The tea light sits
low and far back, with a thick heel of plastic behind it, and pulls it up again.

The sums, with full infill and a light of 14 g: all in all it weighs 36.5 g, and the middle of that weight lies 7.4 mm
behind the edge. The tray is 47 mm in front of it, so 6 g are enough. After the bow the middle is still 2.3 mm behind the
edge, so it gets up. With a light of 10 g that is 1.2 mm, and the edge prints to about half a millimetre.

Everything is drawn from that edge: x is to its left hand, y runs backwards, z is the height above the table.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType
from scipy.interpolate import CubicSpline

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import box, cylinder, filled, flat, prism, revolve, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
FIT = 0.15  # gap per side of what slides in

BOW = 12.0  # degrees between the two faces
BACK = 14.5  # from the edge to the middle of the light; further back it takes more to make it bow, further forward it stays down
FOOT = 4.0  # height of the floor it stands on
RIM = 10.0  # height of the wall round it
REACH = 47.0  # from the edge to the middle of the tray
DISH = 17.5  # its radius
HAND = 35.0  # height of the arms
MIDDLE = 10.0  # the edge lies this far behind the middle of the lamp

COLLAR = 71.0  # height of the robe
THROAT, WIDE = 7.6, 7.2  # middle and radius of its opening
ROBE = np.array([  # height, back, front, half the width
    (0, 44, -26, 26.5), (10, 40.2, -21.4, 25.2), (25, 34.6, -15.4, 23), (46.5, 25, -8.2, 19.4), (56, 20.8, -5, 17.4), (63, 17.6, -2, 13.6),
    (COLLAR, THROAT + WIDE, THROAT - WIDE, WIDE)])
SIDE = [(-36, 2.2, 27), (4, 2.2, 56), (34, 2.2, 54), (60, 2, 52)]  # folds: degrees from the left hand to the back, depth at the hem, where they begin
FOLDS = [(-100, -1, 0.9, 400), *((a, 1, *f) for a, *f in SIDE), *((180 - a, -1, *f) for a, *f in SIDE)]  # its left side lies over its right one
STEP, SWEEP = 0.35, 20.0  # how sharp a fold falls back, and how far the folds trail behind on their way down, in degrees

ARM = 11.2  # from the middle to the middle of an arm
MOUTH = -31.0  # where the sleeves end
SEAM = np.array([(27, -42, 1.8), (34, -24, 2.2), (46, -10, 3), (58, -22, 3.6), (66.5, -50, 3)])  # where they leave the robe: height, degrees from the left hand to the back, roundness

HEAD = np.array([0, 5.2, 83])  # middle of the ball
BALL = 8.6  # its radius
SEAT = 63.0  # the neck stands here, in the collar
HAIRLINE = 42.0  # degrees between the lid of the head and the table


def loft(z, y, deep, half, a=np.linspace(0, 2 * np.pi, 96, endpoint=False)):
    """Solid through ellipses at the heights z, listed from the bottom up: their middle, half their depth, half their width."""
    y, deep, half = (np.reshape(v, (len(z), -1)) for v in (y, deep, half))
    return filled(np.stack(np.broadcast_arrays(half * np.cos(a), y + deep * np.sin(a), z[:, None]), -1))


def folds(z, t, inside):
    """How far the cloth stands out at the heights z and the angles t. Each fold rises slowly and falls back in a sharp step.
    On the inside the step moves over by the thickness of the wall, given here in degrees."""
    steps = sorted((angle + way * d, i, d < 0) for i, (angle, way, *_) in enumerate(FOLDS) for d in (-STEP, STEP))
    high = np.array([deep * np.clip(1 - z / top, 0, 1) for *_, deep, top in FOLDS])
    out = np.array([np.interp(t, [a for a, *_ in steps], [h[i] * up for _, i, up in steps], period=360) for h in high.T])
    for angle, way, *_ in FOLDS:
        past = (way * (angle - t) + 180) % 360 - 180
        out[:, (past > -STEP) & (past < inside)] = 0
    return out


def oval(z):
    """The robe without its folds at the heights z: middle, half the depth, half the width."""
    back, front, half = CubicSpline(ROBE[:, 0], ROBE[:, 1:])(z).T
    return (back + front) / 2, (back - front) / 2, half


def cloth(z, inset=0.0):
    """Outlines of the robe at the heights z, all with the same number of points."""
    inside = np.degrees(inset / 28)  # the robe is about 28 mm in radius where its folds are deep
    t = np.unique(np.r_[np.arange(-180, 180, 2), [(a - way * inside + d + 180) % 360 - 180 for a, way, *_ in FOLDS for d in (-STEP, STEP)]])
    out, z = folds(z, t, inside) - inset, z[:, None]
    middle, deep, half = (v[:, None] for v in oval(z[:, 0]))
    a = np.radians(t - SWEEP * z / COLLAR * np.cos(np.radians(t)))
    return np.stack(np.broadcast_arrays((half + out) * np.cos(a), middle + (deep + out) * np.sin(a), z), -1)


def robe(inset=0.0):
    """The cone of the robe, or the room inside it."""
    return filled(cloth(np.linspace(0, COLLAR, 90), inset))


def sleeve(inset=0.0):
    """The one on its left, or the room inside it: cloth drawn over balls. One row of them touches the robe from inside, along
    the seam, so that the cloth leaves it without a step. The others make the inner side, the hand and the lower corner."""
    z = np.linspace(SEAM[-1, 0], SEAM[0, 0], 25)
    a, r = CubicSpline(SEAM[:, 0], SEAM[:, 1:])(z).T * [[np.pi / 180], [1]]
    middle, deep, half = oval(z)
    corner = [(11, -27 - 4 * np.sin(b), 23 - 4 * np.cos(b), 1.3) for b in np.radians(range(0, 91, 18))]
    balls = [*np.c_[(half - r) * np.cos(a), middle + (deep - r) * np.sin(a), z, r], (10.2, 0, HAND + 3, 2.7), (ARM, MOUTH, HAND + 0.6, 3.7), *corner]
    return Manifold.batch_hull([Manifold.sphere(r - inset, 48).translate([x, y, z]) for x, y, z, r in balls])


def hem(m, over=0.0):
    """Cut to the two faces that meet in the edge, or to a line that runs this far over them."""
    a = np.radians(BOW)
    return m.trim_by_plane([0, 0, 1], over).trim_by_plane([0, np.sin(a), np.cos(a)], over)


def level():
    """Cuts the hem once more, level across the thickness of the cloth. Without it the layers in front would end in slivers."""
    columns = cloth(np.arange(0, 8, 0.25)).transpose(1, 0, 2)
    x, y, z = np.array([[np.interp(0, c[:, 2] + np.tan(np.radians(BOW)) * c[:, 1], v) for v in c.T] for c in columns]).T
    return filled(np.array([np.c_[x * r, 9 + (y - 9) * r, h] for r, h in ((2, 0 * z - 9), (2, z), (0.5, z))]))


def kimono():
    """The robe with its sleeves, two lines thick, open below."""
    both = lambda m: m + m.mirror([1, 0, 0])
    outline = sleeve().rotate([90, 0, 0]).slice(MOUTH).offset(-PAPER, JoinType.Round, 2, 32)
    mouth = prism(outline, MOUTH - 1, MOUTH + 1.5).rotate([-90, 0, 0])
    slot = box(ARM - 2.5 - FIT, ARM + 2.5 + FIT, MOUTH, MOUTH + 4, HAND - 0.6 - FIT, HAND + 0.6 + FIT)
    # Light enters the sleeve through two windows in the robe. The strip between them holds down the end of the arm.
    low, high = [(-5.2, 0.6 + FIT), (3.8, FIT - 7), (12.8, 0.6 + FIT)], [(7, 2.6), (17, 12.6), (17, 40), (-12, 40), (-12, 21.6)]
    low, high = (prism(flat(w), -20, 20).rotate([90, 0, 33]).translate([ARM, -9, HAND]) for w in (low, high))
    inside = both(sleeve(PAPER).trim_by_plane([0, 1, 0], MOUTH + 1.5 + PAPER)) - (robe() - both(low + high))
    lip = [hem(robe(PAPER + 0.28 * (2 - i)), 2.2 + 0.2 * i) for i in range(3)]  # the hem is two lines thicker, and the sole rests on that
    room = [robe(PAPER + 2 * LINE), *lip, inside, both(mouth + slot)]
    bore = revolve([(0, 60), (WIDE - PAPER - 0.8, 60), (WIDE - PAPER - 0.8, SEAT - 0.64), (WIDE - PAPER, SEAT + 0.16), (WIDE - PAPER, 80), (0, 80)])
    bore = bore.translate([0, THROAT, 0])  # with a step for the neck
    socket = (cylinder(WIDE, SEAT - 1.4, COLLAR).translate([0, THROAT, 0]) - bore) ^ robe()
    vee = prism(flat([(-1.4, SEAT + 0.6), (4.6, COLLAR + 1), (-4.8, COLLAR + 1)]), 0, 30).rotate([90, 0, 0]).translate([0, 6, 0])
    return hem(robe() + both(sleeve().trim_by_plane([0, 1, 0], MOUTH)) - union(room) + socket - vee - bore) - level()


def lid(m, under):
    """The head ends in a slanted lid that the hair sits on."""
    a = np.radians(HAIRLINE)
    n = np.array([0, np.sin(a), np.cos(a)])
    return m.trim_by_plane((-n).tolist(), under - float(n @ HEAD))


def head():
    def skin(d):
        keys = np.array([  # height, middle, half the depth, half the width. The nape runs straight up into the hair.
            (-13, 2.3, 4.2, 4.2), (-11.2, 1.8, 4.4, 4.4), (-8.4, 0.5, 5.7, 5.8), (-5.6, -0.2, 6.75, 7.3), (-2.8, 0, 8.1, 8.2), (0, 0, BALL, BALL)])
        z = np.linspace(-13, 0, 40)
        y, deep, half = CubicSpline(keys[:, 0], keys[:, 1:])(z).T
        return (loft(z, y, deep - d, half - d) + Manifold.sphere(BALL - d, 96).trim_by_plane([0, 0, 1], -0.5)).translate(HEAD.tolist())
    plug = revolve([(5.2, SEAT), (6.2, SEAT), (6.2, 69), (4.2, 71), (3.4, 71), (3.4, 69.8), (5.2, 68)]).translate([0, THROAT, 0])
    place = (move(*HEAD) @ move(roll=-HAIRLINE))[:3]
    boss = cylinder(7.6, 0, 0.6, 6.4).transform(place)  # keeps the hair in the middle
    edge = revolve([(BALL, 0), (BALL + 1, -1), (BALL + 1, 0.1), (BALL, 0.1)]).translate([0, 0.4, 0]).transform(place)  # so that the forehead ends level
    return union([lid(skin(0), 0) - lid(skin(PAPER), PAPER) - edge, plug, boss])


def hair():
    """Seen from the middle of the ball, its own axis upright. The topknot is tied like the whisk that tea is beaten with."""
    r = BALL + 0.35
    room = revolve([(0, -1), (7.75, -1), (7.75, 1.6), (7.2, 3.4), (2.8, 7.1), (0, 7.1)])
    knot = [(2.6, -1.2), (1.75, 0.2), (1.45, 1.4), (1.7, 2.6), (2.45, 4.1), (2.75, 5), (2.4, 5.7), (1.3, 6.1), (0, 6.2)]
    knot = CubicSpline(range(len(knot)), knot)(np.linspace(0, len(knot) - 1, 33)) + [0, r]
    return Manifold.sphere(r, 96).trim_by_plane([0, 0, 1], 0) - room + revolve([(0, r - 1.2), *knot], 48)


def tray():
    """The arms run on into the sleeves, through a slot in each mouth, and end under a strip of the robe."""
    join = lambda *shapes: CrossSection.batch_boolean(list(shapes), OpType.Add)
    dish = CrossSection.circle(DISH, 144).translate((0, -REACH))
    arms = join(*(CrossSection.square((5, 34)).translate((s * ARM - 2.5, 10 - REACH)) for s in (-1, 1)))
    soft = join(dish, arms).offset(4, JoinType.Round, 2, 64).offset(-4, JoinType.Round, 2, 64)  # the corners between them, as far as the sleeves
    plate = join(dish, arms, soft ^ CrossSection.square((60, 60)).translate((-30, MOUTH - 60.4)))
    rim = revolve([(DISH - 1.5, 0.8), (DISH, 0.8), (DISH, 2.6), (DISH - 0.9, 2.6)]).translate([0, -REACH, 0])
    return prism(plate, 0, 1.2) - cylinder(DISH - 1.5, 1, 2).translate([0, -REACH, 0]) + rim


def sole():
    """The floor behind the edge. It holds the light and clicks in over the thicker hem with three tabs, one at the heel and
    one on each side. Everywhere else it goes through the hem freely. At the heel the wall round the light is thick, as
    ballast. Its top falls away there, so that it keeps less light from the robe."""
    low, cup, z = FOOT - 1.6, light.POCKET + light.WALL, np.array([0.0, 9])
    middle, deep, half = oval(z)
    reach = loft(z, middle, deep - 1.9, half - 1.9) + box(-11, 11, 20, 60, 0, 9) + box(-40, 40, 0, 9.5, 0, 9)
    floor = [robe(PAPER + FIT + 0.4 - d) ^ reach ^ box(-40, 40, 0, 60, low + d, FOOT - d) for d in (0, 0.2, 0.4)]
    up = np.array([FOOT, RIM - 2])
    heel = loft(up, sum(oval(up)[:2]) - 2 - cup, cup + 0 * up, cup + 0 * up)  # leans like the back of the robe, 2 mm inside it
    wall = Manifold.batch_hull([cylinder(cup, low, RIM).translate([0, BACK, 0]), heel])
    room = cylinder(light.POCKET, FOOT, RIM + 1) + cylinder(light.SWITCH, 0, FOOT + 1)
    return union([*floor, wall]) - room.translate([0, BACK, 0])


def build():
    shift, names = move(y=MIDDLE), ("sole", "robe", "tray", "head", "hair")
    parts = [
        Part("sole", "Sole", "black", sole().translate([0, 0, 1.6 - FOOT]), [shift @ move(z=FOOT - 1.6)], (0, 0, 0),
             "Prints flat, with full infill, because the thick heel helps the figure up. The light stands in the ring, and in front "
             "there is room for a finger to pull it all out again."),
        Part("robe", "Robe", "white", kimono().rotate([180, 0, 0]).translate([0, 0, COLLAR]), [shift @ move(z=COLLAR, roll=180)], (0, 0, 32),
             "Prints upside down on its collar, so give it a wide brim.", bridge=6),
        Part("tray", "Tray", "black", tray(), [shift @ move(z=HAND - 0.6)], (0, -32, 32),
             "Prints flat. The arms run on through the sleeves, and a drop of glue holds them."),
        Part("head", "Head", "white", head().translate([0, 0, -SEAT]), [shift @ move(z=SEAT)], (0, 0, 48),
             "Prints on its neck. The slanted lid throws light into the face and carries the hair."),
        Part("hair", "Hair", "black", hair(), [shift @ move(*HEAD) @ move(roll=-HAIRLINE)], (0, 5, 60),
             "Prints on its flat side. Glue it to the lid, topknot to the back.", bridge=7),
    ]
    moves = [Move("Put something on the tray", names, turn=BOW, axis=(1, 0, 0), pivot=(0, MIDDLE, 0))]
    # The small line drawing goes up in steps of 3 mm and would miss the tray.
    dish = [(DISH * np.cos(a), MIDDLE - REACH + DISH * np.sin(a), HAND + 2) for a in np.linspace(0, 2 * np.pi, 40, endpoint=False)]
    arms = [("black", 1.5, [(s * ARM, MIDDLE - y, HAND) for y in (REACH - 0.7 * DISH, -MOUTH)]) for s in (-1, 1)]
    sketch = {"lines": [*arms, ("black", 0, dish)]}
    return Lamp("chahakobi", "Tea Carrier", "茶運び", parts, (0, BACK + MIDDLE, FOOT + light.FLAME), moves, sketch)
