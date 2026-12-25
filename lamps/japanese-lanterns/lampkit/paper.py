"""Paper shades: thin ribbed walls that stand on a flange, which goes over the ring of the foot in lampkit/foot.py.

A skin is a smooth surface: xyz(u, v), where u runs around the lantern and v runs up the wall in mm. v = 0 is the edge
on the print bed. Thickness is measured level, in the plane of a printed layer, so every layer of a wall is exactly two
lines whatever the slope.
"""
import numpy as np
from scipy.interpolate import CubicSpline

from .solids import above, box, filled, ring, tidy, tube, union, wedge

TAU = 2 * np.pi
LINE = 0.42  # one printed line
WALL = 0.85  # slicers add a weak third line as soon as a wall of two passes 0.88
RIB = 0.35  # a rib makes the wall three lines thick, which shows as a dark line when lit
RIB_TOP = 0.5  # height of a rib along the wall
SEAM = 0.35  # low fins inside the wall, as faint as the joints between strips of paper
SEAM_W = 0.84

# The flange can have three notches: the shade then drops over the tabs of the foot and a sixth of a turn locks it.
FLANGE = 1.2
FLANGE_IN = 24.6  # full thickness out to here
FLOOR = 0.8  # thickness beyond that
FLANGE_R = 21.95  # its hole, clear of the light
FREE_R = 21.6  # the hole when there are no notches: the shade turns freely round the ring and lifts off
NOTCH_R = 23.4
NOTCH = 34.0  # degrees
NOTCHES = 30, 150, 270


class Skin:
    """Made of (radius, height) points, lowest first, joined by a smooth curve.

    It turns sharply at the points numbered in `creases`. `section(u, r, z)` gives x and y of a point at angle u where
    the outline has radius r: a circle if nothing is said.
    """

    columns = 144

    def __init__(self, points, section=None, creases=(), neck=0.0):
        self.points, self.neck = np.asarray(points, float), neck  # neck: a straight edge above the last point
        self.section = section or (lambda u, r, z: (r * np.cos(u), r * np.sin(u)))
        self.fit, self.top = curve(self.points, creases)

    def rz(self, v):
        """Radius and height. Both ends go on a little, so that the shell can be trimmed flat."""
        v = np.asarray(v, float)
        p, low, high = self.fit(np.clip(v, 0, self.top)), np.minimum(v, 0), np.maximum(v - self.top, 0)
        slope = (self.fit(np.array(0.01)) - self.fit(np.array(0.0))) / 0.01
        return p[..., 0] + low * slope[0], p[..., 1] + low * slope[1] + high

    def xyz(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        r, z = self.rz(v)
        return np.stack([*self.section(u, r, z), z], -1)

    @property
    def height(self):
        return self.points[-1, 1] + self.neck

    def rim(self):
        """Outline of the upper edge, seen square to it."""
        return self.xyz(np.arange(self.columns) * TAU / self.columns, self.top + self.neck)[:, :2]

    def trim(self, m):
        return m.trim_by_plane([0, 0, -1], -self.height)


class Bent(Skin):
    """Circles strung on a curved spine: (x, height, radius, tilt in degrees) of each. The mouth is trimmed square to it."""

    def xyz(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        x, z, r, tilt = self.at(v)
        return np.stack([x + r * np.cos(u) * np.cos(tilt), r * np.sin(u), z + r * np.cos(u) * np.sin(tilt)], -1)

    def at(self, v):
        v = np.asarray(v, float)
        p, low, high = self.fit(np.clip(v, 0, self.top)), np.minimum(v, 0), np.maximum(v - self.top, 0)
        slope = (self.fit(np.array(0.01)) - self.fit(np.array(0.0))) / 0.01
        tilt = np.radians(p[..., 3])
        return p[..., 0] + low * slope[0] - high * np.sin(tilt), p[..., 1] + low * slope[1] + high * np.cos(tilt), p[..., 2] + low * slope[2], tilt

    def mouth(self):
        """Middle and direction of the opening."""
        x, z, _, tilt = self.at(self.top + self.neck)
        return np.array([x, 0, z]), np.array([-np.sin(tilt), 0, np.cos(tilt)])

    @property
    def height(self):
        return float(self.xyz(np.linspace(0, TAU, 90), self.top + self.neck)[:, 2].max())

    def rim(self):
        u = np.arange(self.columns) * TAU / self.columns
        return self.at(self.top + self.neck)[2] * np.stack([np.cos(u), np.sin(u)], -1)

    def trim(self, m):
        p, n = self.mouth()
        return m.trim_by_plane((-n).tolist(), float(-n @ p))


def curve(points, creases=()):
    """(function of the way along it, length) of a smooth curve through points, measured along the first two columns."""
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points[:, :2], axis=0), axis=1))]
    cuts = [0, *creases, len(t) - 1]
    runs = [CubicSpline(t[a:b + 1], points[a:b + 1], bc_type="natural") for a, b in zip(cuts, cuts[1:])]

    def at(s):
        s = np.asarray(s, float)
        out = runs[0](s)
        for a, run in zip(cuts[1:], runs[1:]):
            out = np.where((s > t[a])[..., None], run(s), out)
        return out

    return at, t[-1]


def level(skin, u, v, d=1e-3):
    """Outward direction in the plane of the layer, and how far the wall leans out over the bed, in degrees."""
    n = np.cross(skin.xyz(u + d, v) - skin.xyz(u - d, v), skin.xyz(u, v + d) - skin.xyz(u, v - d))
    flat = np.maximum(np.hypot(n[..., 0], n[..., 1]), 1e-12)
    return np.stack([n[..., 0] / flat, n[..., 1] / flat, np.zeros_like(flat)], -1), np.degrees(np.arctan2(-n[..., 2], flat))


def evenly(skin, pitch, first=3.0, last=3.0):
    """Places for ribs about `pitch` apart along the wall, beginning and ending this far from its edges."""
    way = skin.top - first - last
    return np.linspace(first, skin.top - last, max(2, round(way / pitch) + 1))


def _rows(skin, u, ribs, v0, v1):
    """Places v (rows, columns) that follow the edges of every rib, and the strength of the ribs there, 0 to 1."""
    n, at, on, before = len(u), [np.full((1, len(u)), v0)], [np.zeros((1, len(u)))], np.full(len(u), v0)

    def go(to, steps, strength=0.0):
        nonlocal before
        at.append(before + (to - before) * (np.arange(1, steps + 1) / steps)[:, None])
        on.append(np.full((steps, n), strength))
        before = np.broadcast_to(to, (n,)).astype(float)

    for v in ribs:
        lean = level(skin, u, np.full(n, float(v)))[1]
        half = np.maximum(RIB_TOP, 0.36 / np.cos(np.radians(lean))) / 2
        start = v - half - 0.36 * np.clip(1 + lean / 30, 0.3, 1)  # it grows out of the wall, so nothing hangs
        if (start - before).min() < 0.05:
            raise ValueError(f"the rib at {v:.1f} mm runs into the one below")
        go(start, max(2, int(np.ceil((start - before).max() / 0.6))))
        go(v - half, 1, 1.0)
        go(v + half, 1, 1.0)
        go(v + half + 0.1, 1)
    go(np.full(n, v1), max(8, int(np.ceil((v1 - before).max() / 0.4))))
    return np.vstack(at), np.vstack(on)


def shell(skin, ribs=(), seams=(), wall=WALL, flange=True, locks=NOTCHES):
    """The shade as it prints: standing on its flange. `seams` are angles in degrees, and so are `locks`, the notches in the
    flange. `locks=False` leaves them out, and `flange=False` the whole flange."""
    u = np.arange(skin.columns) * TAU / skin.columns
    rows, on = _rows(skin, u, ribs, -2.5, skin.top + skin.neck + 2.5)
    out, lean = level(skin, u, rows)
    at = skin.xyz(u, rows)
    # Under a belly a rib would hang in the air, so there it moves to the inside, where the wall carries it.
    outside, rib = np.clip(1 - (lean - 15) / 25, 0, 1), RIB * on
    inner = at - (wall + rib * (1 - outside))[..., None] * out
    m = above(tube(at + (rib * outside)[..., None] * out, inner), 0)
    if len(seams):
        room, less = filled(inner + 0.05 * out), filled(inner - SEAM * out)
        fins = union([box(0, 90, -SEAM_W / 2, SEAM_W / 2, 0, skin.top + 40).rotate([0, 0, float(a)]) for a in seams])
        m += above((room - less) ^ fins, 0.2)
    m = skin.trim(m)
    if flange:
        inside = filled(at - 0.45 * out)
        hole = FLANGE_R if locks else FREE_R
        m += (ring(hole, FLANGE_IN, 0, FLANGE) + ring(hole, 80, 0, FLOOR)) ^ inside
        if locks:
            m -= union([wedge(a, NOTCH, NOTCH_R, -1, FLANGE + 1) for a in locks])
    return tidy(m)


def core(skin, less=0.0):
    """Everything inside the skin, `less` mm smaller all round: to cut other parts to it."""
    u, v = np.arange(skin.columns) * TAU / skin.columns, np.linspace(-2.5, skin.top + skin.neck + 2.5, 240)[:, None]
    return skin.trim(above(filled(skin.xyz(u, v) - less * level(skin, u, v)[0]), 0))
