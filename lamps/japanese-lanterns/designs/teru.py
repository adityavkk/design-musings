"""Fair Weather: a teru teru bozu, the doll that is asked for sunshine tomorrow.

Everything white is one square cloth: drawn over a ball, tied at the neck, falling in folds to the hem. The face is
empty. The cord ends in two black beads, and on the day the wish comes true they become the eyes. Seen from above, the
head and its folds are a sun.
"""
import numpy as np
from manifold3d import Manifold
from scipy.spatial.transform import Rotation

from lampkit import light
from lampkit.model import Lamp, Move, Part, move
from lampkit.solids import around, box, cylinder, filled, flat, prism, revolve, union

LINE = 0.42  # one printed line
PAPER = 2 * LINE  # thin enough to glow
STEEP = 1.4  # steepest overhang, sideways over up (54 degrees)
FIT, SLIDE = 0.12, 0.4  # gaps per side: pressed in, turning

# Heights are measured from the hem, which lies on the print bed.
FLOOR = 1.6  # thickness of the foot, which holds the hem this far above the table
NECK = 44.0  # middle of the cord; the tallest plastic flame ends just below it
THROAT = 13.9  # outer radius of the cloth under the cord; leaves more than 24 mm for the light to pass
HEAD = 20.5  # radius of the ball
CHIN = NECK + 0.5  # the ball starts behind the cord, so the cord sits right under it
RISE = CHIN + np.sqrt(HEAD**2 - THROAT**2)  # middle of the ball
LEVEL = 0.2  # cut off the top, so that the slot for the loop has a wall all round in the last layer too
TILT, ASIDE = 7.0, 1.0  # the head leans, as if it were asking: degrees, and how far its middle moves to the side

VALLEY, SIDE, CORNER = 29.5, 36.0, 42.0  # radii at the hem: between the folds, on a small fold, at a corner of the cloth
TURNED = 35.0  # degrees from the right to the first corner
HUB, CROWN = 5.5, 1.9  # radius and thickness of the disc under the loop; the printer bridges it
TAB = 2.0  # height of the four tabs that hold the foot

ROPE, BAND = 1.0, 1.1  # radius of the cord, half the height of its ring
OPEN = 38.0  # half of the opening in the ring, in degrees; at the back, where the cord runs inside the cloth
EYE, PIN = 2.95, 0.8  # radii
THICK, DEEP = 1.0, 1.0  # of an eye, and how far its pin goes in
WIDE, UP = 18.5, 2.0  # where the eyes sit on the ball: degrees to the side and up

FACE = move(ASIDE, 0, RISE, tip=TILT)  # the leaning head, seen from the middle of the ball
CHEST = move(0, -6.0, NECK - 21.8, tip=-16, roll=-30)  # the same head, moved until its eyes lie on the ends of the cord
PIVOT = (0, 927, -649)  # found by trying: on the way from chest to face the pins then leave and arrive straight
TOP = move(ASIDE, 0, RISE + HEAD - LEVEL, tip=TILT)  # where the loop stands
ARC = np.radians(np.linspace(-26, 206, 25))
LOOP = np.array([(0.55, 0, 0.3), *np.c_[3.1 * np.cos(ARC), 0 * ARC, 6.2 + 3.1 * np.sin(ARC)], (-0.55, 0, 0.3)])  # its line, seen from there


def smooth(x, a, b):
    """0 at a, 1 at b, soft at both ends."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fold(a):
    """Where in its fold the cloth is at angle a, and how far that fold stands out at the hem."""
    c = a - np.radians(TURNED)
    phase = 12 * c - 0.75 * np.sin(4 * c) + 0.5 * np.sin(a + 0.7) + 0.35 * np.sin(2 * a + 2.1)
    reach = SIDE - VALLEY + (CORNER - SIDE) * np.abs(np.cos(2 * c)) ** 3
    return phase, reach * (1 + 0.1 * np.sin(3 * a + 1))


def skirt(a, z):
    """Radius of the cloth below the cord: many small gathers at the neck run together into twelve folds."""
    phase, reach = fold(a)
    s = np.clip(1 - z / (NECK - 1.2), 0, 1)
    wave = 0.5 + 0.5 * np.cos(phase + 0.35 * s * np.sin(2 * a + 1.3))
    base = THROAT + 1.7 * (1 - np.exp(-30 * s)) + (VALLEY - THROAT - 1.7) * s**1.1
    return base + reach * wave * s**1.25 + 0.4 * np.cos(2 * phase) * smooth(s, 0, 0.05) * smooth(s, 0.75, 0.2)


def sheet():
    """The cloth as a solid, and the same without its hollow. It is drawn as closed lines, one above the other."""
    a = np.linspace(0, 2 * np.pi, 264, endpoint=False)
    ray = np.stack([np.cos(a), np.sin(a)], -1)
    gathers = 0.4 * np.cos(2 * fold(a)[0])
    over = (2.4 + gathers) * smooth(np.abs(a - np.pi / 2), np.radians(OPEN), np.radians(OPEN - 12))  # cloth over the cord
    rows = []

    def line(z, r, wall, x=0.0):
        """One line around the cloth at radius r, and its partner on the inner face. The wall is measured square to it."""
        p = np.broadcast_to(r, a.shape)[:, None] * ray
        d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
        q = p + wall * np.stack([-d[:, 1], d[:, 0]], -1) / np.linalg.norm(d, axis=1, keepdims=True)
        p += (over * smooth(abs(z - NECK), 3.1, 0))[:, None] * ray
        rows.append([np.c_[edge + [x, 0], np.full(len(a), z)] for edge in (p, q)])

    for z in (0, 0.6, 1.2, 1.6, 2, *np.linspace(2.8, NECK - 1.2, 52)):  # doubled at the hem and at the neck
        line(z, skirt(a, z), PAPER * (1 + smooth(z, 2.0, 1.2) + smooth(z, NECK - 5, NECK - 1.2)))
    for z in np.linspace(NECK - 0.9, CHIN - 0.2, 5):
        line(z, THROAT, 2 * PAPER)
    for u in np.linspace(np.arccos((CHIN - RISE) / HEAD), 0.04, 58):  # angle from the top of the ball
        out, up = HEAD * np.sin(u), HEAD * np.cos(u)
        near = RISE + up - NECK
        hollow = HEAD - PAPER * max(np.sin(u), 1 - 0.27 * u)  # two lines side by side, or four layers where it lies flat
        wall = out - np.sqrt(max(hollow**2 - up**2, 0)) + PAPER * smooth(near, 3, 0)
        line(RISE + up, out + gathers * smooth(near, 0.5, 2.5) * smooth(near, 11, 3), wall, ASIDE * smooth(near, 0, 12))
    outer, inner = np.array(rows).swapaxes(0, 1)
    inner = inner[inner[:, 0, 2] < RISE + HEAD - PAPER]
    full = filled(outer).trim_by_plane([0, 0, -1], LEVEL - RISE - HEAD)
    return full - filled(np.r_[inner[:1] - [0, 0, 1], inner]), full


def rays():
    """What carries the crown while it prints: a disc under the loop and thin fins. Lit, they are a small sun."""
    fin = Manifold.batch_hull([cylinder(LINE, -CROWN - (r - HUB) / STEEP, 5, seg=16).translate([r, 0, 0]) for r in (HUB, 30)])
    return (cylinder(HUB, -CROWN, 5) + around(fin, 24)).translate(TOP[:3, 3].tolist())


def wedge(half):
    """A slice of cake, so many degrees to either side."""
    y = 40 * np.tan(np.radians(half))
    return prism(flat([(0, 0), (40, -y), (40, y)]), 0, 99)


def seat(side):
    """Where an eye sits on the ball; z points outwards."""
    return move(turn=side * WIDE, roll=90 - UP) @ move(z=HEAD)


def tongue(play=0.0):
    """The part of the loop that goes into the crown, not through it: a printer cannot bridge around a hole."""
    return box(-1.5 - play, 1.5 + play, -0.7 - play, 0.7 + play, -1.2 - play, 0.3 + play)


def cloth():
    shell, full = sheet()
    tabs = around(wedge(10), 4, TURNED + 45).trim_by_plane([0, 0, -1], -TAB) - cylinder(light.POCKET + light.WALL + SLIDE, -1, 3)
    r, deep = PIN + FIT, DEEP + 0.1  # of the holes for the eyes; the sockets behind them taper, so they hardly show when lit
    socket = cylinder(r + PAPER, -deep, -0.3, seg=48) + cylinder(r, -deep - PAPER, -deep, r + PAPER, seg=48)
    eyes = [(FACE @ seat(side))[:3] for side in (-1, 1)]
    solid = union([shell, union([rays(), tabs, *(socket.transform(m) for m in eyes)]) ^ full])
    holes = [cylinder(r, -deep, 9, seg=32).transform(m) for m in eyes]
    return (solid - union([*holes, tongue(FIT).transform(TOP[:3])])).simplify(0.01)


def rope(points, r=ROPE):
    balls = [Manifold.sphere(r, 24).translate([float(v) for v in p]) for p in points]
    return union([Manifold.batch_hull(pair) for pair in zip(balls, balls[1:])])


def loop():
    """Drawn standing on the crown. It prints lying down, with a flat above and below."""
    return rope(LOOP, 0.9).trim_by_plane([0, 1, 0], -0.7).trim_by_plane([0, -1, 0], -0.7) + tongue()


def ends():
    """The two ends of the cord: the points each runs through, bowed a little to clear the folds, and the seat of its bead."""
    t = np.linspace(0, 1, 9)[:, None]
    for side in (-1, 1):
        at, knot = CHEST @ seat(side), np.array([0.6 * side, -THROAT - 1.9, NECK - 0.7])
        yield knot + t * ((at @ [0, 0, -1.1, 1])[:3] - knot) - 3 * t * (1 - t) * [0, 1, 0], at


def cord():
    """An open ring that clips round the neck, a knot, and two ends that carry the beads."""
    r, low = THROAT + 0.1, NECK - BAND
    ring = revolve([(r + x, low + z) for x, z in ((0, 0.3), (0.3, 0), (1.4, 0), (2, 0.6), (2, 1.8), (1.7, 2.2), (1, 2.2), (0, 1.2))])
    knot = Manifold.sphere(1, 24).scale([2.3, 1.7, 1.8]).translate([0, -r - 1.9, NECK])
    out, room = [ring - wedge(OPEN).rotate([0, 0, 90]), knot], []
    for line, at in ends():
        drop = [cylinder(k, -d, 0, seg=48).transform(at[:3]) for k, d in ((1.4, 2.2), (2.5, 0.5))]
        out += [rope(line), Manifold.batch_hull([rope(line[-4:-1]), *drop])]
        room.append((cylinder(PIN + FIT, -DEEP - 0.1, 1, seg=32) + cylinder(EYE + 0.1, 0, 4)).transform(at[:3]))
    return union(out).trim_by_plane([0, 0, -1], -NECK - BAND) - union(room)


def eye():
    """Prints face down, so the side you see is the smooth one."""
    return union([cylinder(EYE - 0.2, 0, 0.2, EYE, seg=64), cylinder(EYE, 0.2, THICK, seg=64), cylinder(PIN, 0.5, THICK + DEEP, seg=32)])


def foot():
    """Disc and cup in one. After an eighth of a turn four lugs reach over the tabs of the cloth, so that it can hang."""
    cup, z = light.POCKET + light.WALL, FLOOR + TAB
    dish = revolve([(light.SWITCH, 0), (27.6, 0), (28, 0.4), (28, FLOOR), (cup, FLOOR), (cup, z + 3), (light.POCKET, z + 3),
                    (light.POCKET, FLOOR), (light.SWITCH, FLOOR)])
    lugs = revolve([(cup - 0.4, z - 0.4), (cup + 1.4, z + 1.4), (cup + 1.4, z + 2), (cup, z + 3), (cup - 0.4, z + 3)])
    return dish + (lugs ^ around(wedge(10), 4, TURNED))


def sketch(foot, cloth):
    """For the small line drawing: foot and cloth in layers, and as lines what is too thin for that: loop, cord and beads."""
    a, r = np.radians(np.linspace(90 + OPEN, 450 - OPEN, 40)), THROAT + 0.1 + ROPE
    thin = [(0.9, TOP, LOOP), (ROPE, np.eye(4), np.c_[r * np.cos(a), r * np.sin(a), 0 * a + NECK])]
    for line, at in ends():
        thin += [(ROPE, np.eye(4), line), (EYE, at, np.array([(0, 0, 0), (0, 0, THICK)]))]
    return {"solids": [(p.colour, *p.placed()) for p in (foot, cloth)],
            "lines": [("black", k, p @ m[:3, :3].T + m[:3, 3] + [0, 0, FLOOR]) for k, m, p in thin]}


def build():
    stand, top = move(z=FLOOR), NECK + BAND
    beads = [stand @ CHEST @ seat(side) for side in (-1, 1)]
    parts = [
        Part("foot", "Foot", "black", foot(),
             note="Prints as it stands. An eighth of a turn hooks it under the cloth, so that the lamp can hang."),
        Part("cloth", "Cloth", "white", cloth(), [stand], (0, 0, 40),
             "Prints standing on its hem. The fins that carry its crown show only when it is lit.", bridge=2 * HUB),
        Part("cord", "Cord", "black", cord().rotate([180, 0, 0]).translate([0, 0, top]), [stand @ move(z=top, roll=180)], (0, -60, 40),
             "Prints upside down. Its ring is open at the back, so it clips round the neck from the front.", bridge=1.0),
        Part("eye", "Eye", "black", eye(), [m @ move(z=THICK, roll=180) for m in beads], (0, -72, 22),
             "Prints face down. Its pin fits the end of the cord and the face."),
        Part("loop", "Loop", "black", loop().rotate([-90, 0, 0]).translate([0, 0, 0.7]), [stand @ TOP @ move(y=0.7, roll=90)], (0, 0, 58),
             "Prints lying down. A drop of glue holds it in the crown."),
    ]
    way = stand @ FACE @ np.linalg.inv(stand @ CHEST)  # from the cord to the face
    spin = Rotation.from_matrix(way[:3, :3]).as_rotvec(degrees=True)
    turn = float(np.linalg.norm(spin))
    moves = [
        Move("Give it its eyes", ("eye",), turn, tuple((way @ [*PIVOT, 1])[:3] - PIVOT), tuple(spin / turn), PIVOT),
        Move("Lift it off its light", ("cloth", "cord", "eye", "loop"), shift=(0, 0, 62)),
    ]
    return Lamp("teru", "Fair Weather", "てるてる坊主", parts, (0, 0, FLOOR + light.FLAME), moves, sketch(*parts[:2]))
