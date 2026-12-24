"""Snow Country: one mountain, half of it bare rock, half of it under snow, and a small train inside that carries the light.

Both ends of the train are walls with three windows, and they just fit the opening in the black wall at the border. With
the train in the black half, only its windows look out into the snow. Push it through, and the snow lights up.

Everything is drawn where it stands: x runs along the tunnel from the black mouth to the white one, with 0 at the border.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import above, box, cylinder, flat, ring, rounded, union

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

# The land, as the inside of the rock has it: three bodies with flat faces, each given by its corners as (x, y, height). The one
# in the middle carries the summit and is widest at the border, so that both halves make one mountain, and on either side of it
# a spur runs down to a mouth. Where two of them meet, a hollow is left between their crests. The first row is always the ridge,
# which wanders a little so that neither end looks like a tent, the second is the front and the third the back.
MIDDLE = [(-13, 0, 56.5), (-9, 1, 60.7), (7, 3, 69.7), (17.5, 2, 59.6),
          (-17, -18, 41.5), (-18, -41.5, 0), (16, -42.5, 0), (-40, -29, 0), (40, -28, 0),
          (-14, 18, 41.5), (-10, 40.5, 0), (5, 40.5, 0), (-40, 29, 0), (36, 27, 0)]
LEFT = [(-6, 0, 57.5), (-20, -2, 56.2), (-44, 0, 46.9),
        (-30, -21.5, 41), (-36, -34.5, 0), (-16, -40, 0), (-50, -21.5, 0),
        (-27, 21.5, 42), (-34, 35.5, 0), (-3, 38, 0), (-50, 21.5, 0)]
RIGHT = [(17, 2, 60.5), (42.5, 0, 43.4),
         (29, -21, 38.5), (36, -35, 0), (16, -41, 0), (49, -18.5, 0),
         (29.5, 20.5, 39), (37, 34, 0), (8, 35.5, 0), (49, 18.5, 0)]
SNOW = 3.0  # it lies this thick on the white half, and rounds the edges that are sharp in the rock
AIR = 1.0  # around the end walls of the train, inside the tunnel
TOP, FOOT = 49.0, 57.0  # the mouths lean: how far they are from the border at the top of the tunnel, and on the ground
CONTOURS = np.arange(8, 68, 7.0)  # heights of the lines on the snow, close enough together to look like a map
RAISED = [(LINE * k / 6, 1.6 * np.sqrt(1 - ((k - 0.5) / 6) ** 2)) for k in range(1, 7)]  # a line in six steps: how far each stands out, and its width


def arch(out=0.0):
    """Outline of an end wall of the train, bigger all round by `out`, from the ground on the right over the top to the left."""
    u = np.sin(np.linspace(0, np.pi / 2, 90))
    upright = np.linspace(0, SPRING, 30, endpoint=False)
    right = np.r_[np.c_[np.full(30, WIDE + out), upright], np.c_[(WIDE + out) * (1 - u**2.6) ** (1 / 2.6), SPRING + (ROOF + out - SPRING) * u]]
    return np.r_[right, right[-2::-1] * [-1, 1]]


def bar(shape, x0, x1):
    """A flat shape in y and z as a bar from x0 to x1."""
    return shape.extrude(x1 - x0).rotate([90, 0, 90]).translate([x0, 0, 0])


def seen(*points):
    """What fills this convex outline in x and z, seen from the front, through the whole depth."""
    return CrossSection.hull_points(np.array(points, float)).extrude(180).rotate([90, 0, 0]).translate([0, 90, 0])


def turned(m):
    """The same at the black end."""
    return m.mirror([1, 0, 0])


def land(x0, x1, more, tunnel):
    """Everything under the land from x0 to x1. A ball runs over the corners: it makes the land thicker by `more` all round, and
    rounds the edges by as much. The tunnel comes out at both ends, bigger than the end walls of the train by `tunnel`."""
    ball = Manifold.sphere(more + 0.01, 48)  # inside the rock no thickness is left, only a point
    bodies = [Manifold.batch_hull([ball.translate(corner) for corner in body]) for body in (MIDDLE, LEFT, RIGHT)]
    return union([*bodies, bar(flat(arch(tunnel)), -90, 90)]) ^ box(x0, x1, -90, 90, -9, 90)


def neck(out, x0, x1):
    """The black half where it goes into the white one, bigger all round by `out`."""
    outline = land(-1, 1, ROCK, AIR + ROCK).rotate([0, 0, -90]).rotate([-90, 0, 0]).slice(0)
    return bar(outline.offset(out, JoinType.Round, 2, 32), x0, x1)


def step(x, z):
    """What lies below the black floor at the border, up to z. To the left of x it slopes down at 45 degrees."""
    return seen((x - z - 9, -9), (x, z), (9, z), (9, -9))


def beyond(back=0.0):
    """What is cut away at the white mouth. The top of the cut is upright, so that the print ends level there."""
    top, foot = TOP - back, FOOT - back
    return seen((foot, 1), (top, 42), (top, 90), (150, 90), (150, 1)) + box(foot, 150, -90, 90, -9, 1)


def drawn(solid, where):
    """Raised lines: the parts of a thicker solid that lie in `where`, in small steps, so that no layer hangs in the air."""
    return union([solid(up) ^ where(wide, up) for up, wide in RAISED])


def tracks(x0, x1, stop):
    """Two rails for the train, a low guide on either side, and a bump on the rails where an end wall stops. The carriage
    is narrower and passes between the bumps."""
    long = lambda z: seen((x0, 0), (x0 + z, z), (x1 - z, z), (x1, 0))
    bump = seen((stop - RAIL, 0), (stop + 0.7, RAIL + 0.7), (stop + 1.1, RAIL + 0.7), (stop + 1.8 + RAIL, 0))
    one = (long(RAIL) + bump) ^ box(x0, x1, CAR[0] / 2 + 0.5, CAR[0] / 2 + 2.5, 0.4, 9)
    one += long(RAIL + 1.6) ^ box(x0, x1, WIDE + 0.35, WIDE + 0.35 + ROCK, 0.4, 9)
    return one + one.mirror([0, 1, 0])


def snow():
    solid = lambda up=0.0: land(0, FOOT, ROCK + SNOW + up, AIR + PAPER + up)
    # Each step of a line lies a little higher than the one below it, so that the line stands square on the leaning flank. The lines
    # run over the ridge, and there a step stops where the ridge has come down to its lower edge, or it would end in a sliver. The
    # ridge falls at 34 degrees, so straight up the snow is 1.2 times as thick as it is at right angles.
    ridge = np.array([RIGHT[1], RIGHT[0], MIDDLE[2]])
    until = lambda low: np.interp(low, ridge[:, 2] + 1.2 * (ROCK + SNOW), ridge[:, 0], left=90)
    contours = drawn(solid, lambda wide, up: union([box(-1, until(low), -90, 90, low, low + wide) for low in CONTOURS + (up - wide) / 2]))
    hem = drawn(solid, lambda wide, up: beyond(0.5 + wide) - beyond())
    room = land(PAPER, FOOT + 3, ROCK + SNOW - PAPER, AIR) + neck(GAP, -1, LAP)
    return above(union([solid(), contours, hem]), 0) - above(room, PAPER) + tracks(LAP + GAP, FOOT - 3, STOP + WAY + ROCK / 2 + 0.1) - beyond()


def rock():
    solid = lambda up=0.0: land(-FOOT, 0, ROCK + up, AIR + ROCK + up)
    hem = drawn(solid, lambda wide, up: turned(beyond(0.5 + wide) - beyond()))
    room = above(land(-FOOT - 3, 0.01, 0, AIR) + neck(-ROCK, 0, LAP - DOOR), PAPER) - step(-0.55, RAIL)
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
    """For the small line drawing: the land without an inside, the end of the train, and its windows as sheets. The ground has a
    waist at the border, so that from above neither half passes for the whole lamp."""
    hole, face = above(bar(flat(arch(1.2)), TOP + 1, 99), 2), STOP + WAY + NOSE
    white, black = land(0, FOOT, ROCK + SNOW, AIR + PAPER) - beyond() - hole, land(-FOOT, 0, ROCK, AIR + ROCK) - turned(beyond() + hole)
    waist = CrossSection.hull_points([(-6, 50), (6, 50), (0, 22)])
    ground = (white + black).slice(0.5) - waist - waist.mirror([0, 1])
    solids = [("black", ground.extrude(1)), ("black", above(bar(rounded(CAR[0], 2 * (CAR[1] + RAIL), CAR[2]), TOP + 1, face), 1))]
    across, high, (w, h) = WINDOWS
    corners = [(-0.4, -0.4), (-0.4, 0.4), (0.4, 0.4), (0.4, -0.4)]
    sheets = [("white", 0, [(face + 0.2, y + i * w, RAIL + high + k * h) for i, k in corners]) for y in across]
    # The drawing would put a round cap on a top this small. So the uppermost millimetres are upright triangles instead, along the
    # ridge, and for the summit another one across it.
    for colour, half, at, last, ways in ("white", white, MIDDLE[2][:2], 9, (0, 1)), ("black", black, (0, 2), 10, (0,)):
        top = half.bounding_box()[5]
        foot = np.array([(*q, top - last) for q in half.slice(top - last).to_polygons()[0]])
        solids.append((colour, above(half, 1) - above(half, top - last)))
        sheets += [(colour, 0, [foot[foot[:, k].argmin()], (*at, top), foot[foot[:, k].argmax()]]) for k in ways]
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
