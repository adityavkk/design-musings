"""Would it print, fit and stand? Everything is measured layer by layer, the way a printer sees it."""
import numpy as np
from manifold3d import CrossSection, JoinType, OpType

from . import light
from .solids import union

LAYER = 0.2
LINE = 0.42  # width of one printed line
REACH = 0.3  # how far a layer may stick out past the one below, for a printer with weak cooling (56 degrees)
BED = (227.0, 148.0, 150.0)


def layers(m, step=LAYER):
    top = m.bounding_box()[5]
    return [(round(float(z), 2), m.slice(float(z))) for z in np.arange(step / 2, top, step)]


def _round(cs, d):
    return cs.offset(d, JoinType.Round, 2, 16)


def hanging(m, reach=REACH, bridge=0.0):
    """[(height, mm2)] of plastic with nothing below it, leaving out gaps no wider than `bridge`."""
    out, under = [], None
    for z, here in layers(m):
        if under is not None:
            free = here - _round(under, reach)
            if bridge and not free.is_empty():
                free = _round(free, -bridge / 2)
            if free.area() > 0.05:
                out.append((z, round(free.area(), 2)))
        under = here
    return out


def thin(m, least=2 * LINE - 0.06, step=0.6):
    """[(height, mm2)] of walls thinner than two printed lines. Crumbs under 0.1 mm2 are only the corners of an outline."""
    out = []
    for z, here in layers(m, step):
        gone = here - _round(_round(here, -least / 2), least / 2 + 0.03)
        if (a := sum(c.area() for c in gone.decompose() if c.area() > 0.1)) > 0.6:
            out.append((z, round(a, 2)))
    return out


def part_problems(p):
    """Everything wrong with one part as it lies on the bed. An empty list is a pass."""
    m, bad = p.solid, []
    b = m.bounding_box()
    if (n := len(m.decompose())) != 1:
        bad.append(f"{n} loose pieces instead of one")
    if abs(b[2]) > 1e-3:
        bad.append(f"starts at z = {b[2]:.3f}, not on the bed")
    w, d, h = b[3] - b[0], b[4] - b[1], b[5] - b[2]
    if max(w, d) > BED[0] - 6 or min(w, d) > BED[1] - 6 or h > BED[2] - 4:
        bad.append(f"{w:.0f} x {d:.0f} x {h:.0f} mm does not fit the bed")
    if (a := m.slice(0.1).area()) < 25:
        bad.append(f"only {a:.0f} mm2 touch the bed")
    if hang := hanging(m, bridge=getattr(p, "bridge", 0.0)):
        z, a = max(hang, key=lambda t: t[1])
        bad.append(f"{len(hang)} layers hang in the air, worst {a} mm2 at z = {z}")
    if slim := thin(m):
        z, a = max(slim, key=lambda t: t[1])
        bad.append(f"walls under two lines on {len(slim)} levels, worst {a} mm2 at z = {z}")
    return [f"{p.name}: {t}" for t in bad]


def clashes(lamp, least=0.5):
    """Pairs of placed parts that share more than `least` mm3."""
    all_ = [(p.name, i, m) for p in lamp.parts for i, m in enumerate(p.placed())]
    out = []
    for i, (a, ia, ma) in enumerate(all_):
        for b, ib, mb in all_[i + 1:]:
            if (v := (ma ^ mb).volume()) > least:
                out.append(f"{a} {ia + 1} and {b} {ib + 1} overlap by {v:.1f} mm3")
    return out


def move_problems(lamp):
    """Moving parts must run free all the way, past the parts that stay and past each other."""
    out = []
    for v in lamp.moves:
        def shared(amount):
            all_ = [m.transform(v.at(amount, p.name)[:3]) if p.name in v.parts else m for p in lamp.parts for m in p.placed()]
            return sum(m.volume() for m in all_) - union(all_).volume()
        rest = shared(0.0)
        for amount in (0.03, 0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9, 1.0):
            if (hit := shared(amount) - rest) > 0.5:
                out.append(f"'{v.title}' jams at {amount:.0%}: {hit:.1f} mm3 of overlap")
                break
    return out


def light_problems(lamp):
    """Nothing may stand in the room the light needs."""
    room = light.body(-light.FLAME).transform(np.c_[light.frame(lamp.stem), lamp.flame])
    return [f"{p.name} is {v:.1f} mm3 inside the room of the light"
            for p in lamp.parts for m in p.placed() if (v := (m ^ room).volume()) > 0.5]


def tilt(lamp, light_grams=14.0):
    """How far the finished lamp can lean before it falls over, in degrees (with its light in place)."""
    weight, moment = light_grams, light_grams * (np.asarray(lamp.flame, float) - light.frame(lamp.stem)[:, 2] * (light.FLAME - 9))
    for m in lamp.solids():
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
        vol = np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6
        g = vol.sum() * 1.24e-3
        weight, moment = weight + g, moment + g * (vol[:, None] * v.sum(1) / 4).sum(0) / vol.sum()
    c = moment / weight
    lo = lamp.bounds()[2]
    foot = CrossSection.batch_boolean([m.slice(lo + 0.1) for m in lamp.solids()], OpType.Add).hull().to_polygons()[0]
    a, b = foot, np.roll(foot, -1, axis=0)
    e = b - a
    out = ((c[0] - a[:, 0]) * e[:, 1] - (c[1] - a[:, 1]) * e[:, 0]) / np.maximum(np.hypot(*e.T), 1e-9)
    return float(np.degrees(np.arctan2(-out.max(), c[2] - lo)))


def problems(lamp, lean=14.0):
    bad = [t for p in lamp.parts for t in part_problems(p)] + clashes(lamp) + move_problems(lamp) + light_problems(lamp)
    if (t := tilt(lamp)) < lean:
        bad.append(f"falls over at {t:.0f} degrees; {lean:.0f} is the least")
    if abs(lamp.bounds()[2]) > 0.02:
        bad.append(f"stands at z = {lamp.bounds()[2]:.2f} instead of 0")
    return bad
