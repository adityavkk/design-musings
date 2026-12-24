"""Snow Country: one long ridge, half of it bare rock, half of it under snow, and a small train inside that carries the light.

Both ends of the train are walls with three windows, and they just fit the opening in the black wall at the border. With
the train in the black half, only its windows look out into the snow. Push it through, and the snow lights up.

Everything is drawn where it stands: x runs along the ridge from the black mouth to the white one, with 0 at the border.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, box, cylinder, filled, flat, ring, rounded, union

LINE = 0.42  # one printed line
PAPER, ROCK = 2 * LINE, 3 * LINE  # the snow glows, the rock does not

# The train. Its end walls are as wide as the holder of the light and just high enough to let the light through.
WIDE = light.POCKET + light.WALL  # half its width
SPRING, ROOF = 20.0, 46.0  # above the table: an end wall is upright up to here, then turns round to its top
WAY = 44.0  # from one end wall to the other, and so the way it travels: at both stops one of them closes the border
NOSE = 8.0  # the end of a carriage stands out from each wall
CAR = 33.0, 42.0, 7.0  # its width, height and corners
WINDOWS = (-9.2, 0, 9.2), 28.5, (6.6, 8.6)  # where they sit across, how high above the floor, and their size
DECK = 1.0  # the floor

# The border. The floors of the two halves lie on top of each other there, and the train runs level across both.
LAP = 4.0  # the black half goes this far into the white one
GAP = 0.2  # around it, for the glue
DOOR = 1.6  # thickness of the wall at the border
PLAY = 0.4  # around the end walls, where they pass it
STOP = LAP - DOOR / 2  # here an end wall closes the border
RAIL = 2 * PAPER + GAP  # height of the rails

# The land, in millimetres of bare rock.
SNOW = 3.0  # so much more on the white half
TOP, FOOT = 49.0, 57.0  # the mouths lean: how far they are from the border at the top of the tunnel, and on the ground
# The ridge, as (x, height, how far behind the middle). It wanders, and at both ends it dives into the tunnel.
RIDGE = np.array([(-62, 14, 0), (-49, 35, 0), (-41, 49, 0), (-33, 53, -2.5), (-22, 58.5, -5), (-14, 65, -6), (-6, 57.5, -2), (0, 55, 0),
                  (5, 59.3, 1.3), (14, 68, 6.5), (21, 62.5, 6), (27, 57, 4.5), (34, 55, 2.5), (40, 50, 0.5), (47, 35, 0), (62, 14, 0)], float)
# One spur runs down from each ear, and not straight: x on the ridge, on the shoulder of the tunnel, half way down and on
# the ground, then how far out it is there and how far it stands out from the tunnel half way down. The other rows are the
# ends and the border. The far side is the same, seen from behind.
SPURS = np.array([(-47, -50, -53, -56, 22, 0), (-14, -25, -21, -33, 38, 4), (0, 0, 0, 0, 25, 0), (14, 26, 22, 35, 38, 4), (47, 50, 53, 56, 22, 0)], float)
LEVELS = 0, 0.3, 0.6, 1
BARE, DEEP = 0.2, 2.2  # the edges of the rock are sharp, and the snow rounds the same edges off
CONTOURS = np.arange(9.4, 60, 11.5)  # heights of the lines on the snow. They cross the ridge only where it is steep
RAISED = [(LINE * k / 4, 1.64 - k / 5) for k in (1, 2, 3, 4)]  # a drawn line, as (height, width) from its foot to its top
ACROSS = np.linspace(-1, 1, 141) * np.abs(np.linspace(-1, 1, 141)) ** 0.3  # far foot, ridge, near foot; closer near the ridge


def arch(out=0.0):
    """Outline of an end wall of the train, bigger all round by `out`, from the ground on the right over the top to the left."""
    u = np.sin(np.linspace(0, np.pi / 2, 90))
    upright = np.linspace(0, SPRING, 30, endpoint=False)
    right = np.r_[np.c_[np.full(30, WIDE + out), upright], np.c_[(WIDE + out) * (1 - u**2.6) ** (1 / 2.6), SPRING + (ROOF + out - SPRING) * u]]
    return np.r_[right, right[-2::-1] * [-1, 1]]


def between(u, at, soft):
    """How much each of the points `at` counts at u, going straight from one to the next, with the corners rounded."""
    d = np.linspace(-1, 1, 9)
    w = 1 - 0.9 * np.abs(d)
    return np.array([np.interp(u + soft * d, at, row) for row in np.eye(len(at))]) @ w / w.sum()


def downhill(u, more, soft):
    """A line over the land, from its far foot over the ridge at u to its near foot, beside the spurs. Seen along the tunnel
    it runs straight from the ridge to the ground, and where the tunnel is wider the tunnel shows through."""
    high, back = between(u, RIDGE[:, 0], soft) @ RIDGE[:, 1:] + [more, 0]
    share, side = between(u, SPURS[:, 0], soft), ACROSS > 0
    near, far = share @ SPURS, share @ (SPURS[::-1] * [-1, -1, -1, -1, 1, 1])
    x = u - near[0] + np.where(side, np.interp(abs(ACROSS), LEVELS, near[:4]), np.interp(abs(ACROSS), LEVELS, far[:4]))
    wide, belly = np.where(side, near[4], far[4]) + more, np.where(side, near[5], far[5]) * np.minimum(abs(ACROSS) / 0.36, 1)
    angle = np.interp(ACROSS, [-1, 0, 1], [0, np.arctan2(high, back), np.pi])
    c, s = np.cos(angle), np.sin(angle)
    slope = 1 / ((np.hypot(c - s * back / high, 0.02) - 0.02) / wide + s / high)  # the ridge is not quite sharp
    skin = np.interp(abs(x), [LAP, 16], [4.2, 1.9]) if more else np.interp(abs(x), [0, 8], [1.7, 2.2])  # from the end wall to the outside
    slim, thick = (np.interp(angle, np.arctan2(z, y), np.hypot(y, z)) for y, z in (arch(0).T, arch(5).T))
    r = (slope**12 + (slim + (thick - slim) * skin / 5 + belly) ** 12) ** (1 / 12)  # the larger of the two, without an edge between them
    y, z = r * c, r * s
    return np.c_[x, np.clip(y, y[z > 0.5].min(), y[z > 0.5].max()), z]  # no knife edge on the ground


def land(x0, x1, more, soft, inwards=0.0):
    """Everything under the land from x0 to x1, or what is left of it `inwards` of its surface. It goes on below the ground.
    There is a line at every bend of the ridge, so that its edges and the spurs come out clean."""
    bends, even = RIDGE[:, 0], np.linspace(x0 - 3, x1 + 3, 76)
    us = np.union1d(even[abs(np.subtract.outer(even, bends)).min(1) > 0.2], bends[(bends > x0 - 3) & (bends < x1 + 3)])
    g = np.array([downhill(u, more, soft) for u in us])
    n = np.cross(np.gradient(g, axis=1), np.gradient(g, us, axis=0))
    g = g - inwards * n / np.linalg.norm(n, axis=-1, keepdims=True)
    g = np.concatenate([g, g[:, [-1, 0]] * [1, 1, 0] - [0, 0, 3]], 1)
    return filled(g) ^ box(x0, x1, -90, 90, -9, 90)


def bar(shape, x0, x1):
    """A flat shape in y and z as a bar from x0 to x1."""
    return shape.extrude(x1 - x0).rotate([90, 0, 90]).translate([x0, 0, 0])


def seen(*points):
    """What fills this convex outline in x and z, seen from the front, through the whole depth."""
    return CrossSection.hull_points(np.array(points, float)).extrude(180).rotate([90, 0, 0]).translate([0, 90, 0])


def turned(m):
    """The same at the black end."""
    return m.mirror([1, 0, 0])


def neck(out, x0, x1):
    """The black half where it goes into the white one, bigger all round by `out`."""
    y = downhill(0, 0, BARE)[:, 1:]
    return bar(flat(np.r_[y, y[[-1, 0]] * [1, 0] - [0, 3]]).offset(out, JoinType.Round, 2, 32), x0, x1)


def step(x, z):
    """What lies below the black floor at the border, up to z. To the left of x it slopes down at 45 degrees."""
    return seen((x - z - 9, -9), (x, z), (9, z), (9, -9))


def beyond(back=0.0):
    """What is cut away at the white mouth. The top of the cut is upright, so that the print ends level there."""
    top, foot = TOP - back, FOOT - back
    return seen((foot, 1), (top, 42), (top, 90), (150, 90), (150, 1)) + box(foot, 150, -90, 90, -9, 1)


def drawn(solid, where):
    """Raised lines: the parts of a thicker solid that lie in `where`, in small steps, so that no layer hangs in the air."""
    return union([solid(up) ^ where(wide) for up, wide in RAISED])


def tracks(x0, x1, stop):
    """Two rails for the train, a low guide on either side, and a bump on the rails where an end wall stops. The carriage
    is narrower and passes between the bumps."""
    long = lambda z: seen((x0, 0), (x0 + z, z), (x1 - z, z), (x1, 0))
    bump = seen((stop - RAIL, 0), (stop + 0.7, RAIL + 0.7), (stop + 1.1, RAIL + 0.7), (stop + 1.8 + RAIL, 0))
    one = (long(RAIL) + bump) ^ box(x0, x1, CAR[0] / 2 + 0.5, CAR[0] / 2 + 2.5, 0.4, 9)
    one += long(RAIL + 1.6) ^ box(x0, x1, WIDE + 0.35, WIDE + 0.35 + ROCK, 0.4, 9)
    return one + one.mirror([0, 1, 0])


def snow():
    solid = lambda up=0.0: land(0, FOOT, SNOW, DEEP, -up)
    contours = drawn(solid, lambda wide: union([box(-1, 90, -90, 90, z - wide / 2, z + wide / 2) for z in CONTOURS]))
    hem = drawn(solid, lambda wide: beyond(0.5 + wide) - beyond())
    room = land(PAPER, FOOT + 3, SNOW, DEEP, PAPER + 0.02) + neck(GAP, -1, LAP)  # the mesh cuts corners, hence the 0.02
    return above(union([solid(), contours, hem]), 0) - above(room, PAPER) + tracks(LAP + GAP, FOOT - 3, STOP + WAY + ROCK / 2 + 0.1) - beyond()


def rock():
    solid = lambda up=0.0: land(-FOOT, 0, 0, BARE, -up)
    hem = drawn(solid, lambda wide: turned(beyond(0.5 + wide) - beyond()))
    room = above(land(-FOOT - 3, 0.01, 0, BARE, ROCK) + neck(-ROCK, 0, LAP - DOOR), PAPER) - step(-0.55, RAIL)
    shell = above(union([solid(), neck(0, -0.01, LAP), hem]), 0) - room + turned(tracks(-LAP, FOOT - 3, WAY - STOP + ROCK / 2 + 0.1))
    return shell - step(-0.2, PAPER + GAP) - above(bar(flat(arch(PLAY)), 1, 9), RAIL) - turned(beyond())


def end():
    """One end of the train: the wall, its middle at x = 0, and the end of a carriage that stands out from it to the right."""
    wide, high, corner = CAR
    front = rounded(wide, 2 * high, corner)
    edged = lambda shape, x0, x1, edge: Manifold.batch_hull([bar(shape, x0 + edge, x1 - edge), bar(shape.offset(-edge, JoinType.Round, 2, 48), x0, x1)])
    wall = edged(flat(np.r_[arch() - [0, RAIL], [[-WIDE, -9], [WIDE, -9]]]), -ROCK / 2, ROCK / 2, 0.2)
    room = bar(front.offset(-ROCK, JoinType.Miter), -9, NOSE - ROCK) ^ seen((-9, DECK), (NOSE - ROCK, DECK), (NOSE - ROCK, 33.4), (-0.6, 40.7), (-9, 40.7))
    holes = [rounded(*WINDOWS[2], 1).translate([y, WINDOWS[1]]) for y in WINDOWS[0]] + [CrossSection.circle(1.6, 32).translate([0, 37.4])]
    bevel = lambda h: Manifold.batch_hull([bar(h, NOSE - 0.4, NOSE), bar(h.offset(0.4, JoinType.Round, 2, 32), NOSE, NOSE + 1)])
    whole = (wall + edged(front, -9, NOSE, 1)) ^ box(-ROCK / 2, NOSE, -90, 90, 0, 90)
    return whole - room - union([bar(h, 0, NOSE) + bevel(h) for h in holes])


def train():
    one = end().translate([WAY / 2, 0, 0])
    deck = box(-WAY / 2, WAY / 2, -WIDE, WIDE, 0, DECK) + ring(light.POCKET, WIDE, 0, DECK + 4)
    return union([deck - cylinder(light.SWITCH, -1, 9), one, one.rotate([0, 0, 180])])


def sketch():
    """For the small line drawing: the land without an inside, the end of the train, and its windows and the tips of the ears
    as sheets. The ground has a waist at the border, so that from above neither half passes for the whole lamp."""
    hole, face = above(bar(flat(arch(1.2)), TOP + 1, 99), 2), STOP + WAY + NOSE
    white, black = land(0, FOOT, SNOW, DEEP) - beyond() - hole, land(-FOOT, 0, 0, BARE) - turned(beyond() + hole)
    waist = CrossSection.hull_points([(-9, 45), (9, 45), (0, 22)])
    ground = (white + black).slice(0.5) - waist - waist.mirror([0, 1])
    solids = [("black", ground.extrude(1)), ("black", above(bar(rounded(CAR[0], 2 * (CAR[1] + RAIL), CAR[2]), TOP + 1, face), 1))]
    across, high, (w, h) = WINDOWS
    sheets = [("white", 0, [(face + 0.2, y + i * w, RAIL + high + k * h) for i, k in ((-0.4, -0.4), (-0.4, 0.4), (0.4, 0.4), (0.4, -0.4))]) for y in across]
    for colour, m, (x, top, back) in ("white", white, RIDGE[9] + [0, SNOW, 0]), ("black", black, RIDGE[5]):  # the two ears
        foot = m.slice(top - 7).to_polygons()[0]
        solids.append((colour, above(m, 1) - above(m, top - 7)))
        sheets += [(colour, 0, [(*foot[foot[:, k].argmin()], top - 7), (x, back, top), (*foot[foot[:, k].argmax()], top - 7)]) for k in (0, 1)]
    return {"solids": solids, "lines": sheets}


def build():
    sun = STOP + WAY / 2
    white, black = move(turn=-90, roll=-90), move(x=LAP, turn=90, roll=-90)  # both print standing on the border, their floors to the back
    lay = lambda m, place: above(m.simplify(0.01).transform(np.linalg.inv(place)[:3]), 0)
    parts = [
        Part("rock", "Bare half", "black", lay(rock(), black), [black], (-50, 0, 0),
             "Prints standing on the border, its mouth up and its floor to the back."),
        Part("snow", "Snowy half", "white", lay(snow(), white), [white], (-28, 0, 0),
             "Prints the same way. It goes over the neck of the bare half, and its floor goes under it."),
        Part("train", "Train", "black", train(), [move(x=sun, z=RAIL)], (52, 0, 0), "Prints on its floor. It goes in and out through either mouth.", bridge=5),
    ]
    moves = [Move("Send the train back", ("rock", "snow"), shift=(WAY, 0, 0))]
    return Lamp("yukiguni", "Snow Country", "雪国", parts, (sun, 0, RAIL + DECK + light.FLAME), moves, sketch())
