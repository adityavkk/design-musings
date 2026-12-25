"""Black parts of the paper lanterns: the foot that holds the light and locks the shade, legs, and flat wires for handles.

The shade of lampkit/paper.py has a flange with three notches. It drops over the three tabs here, and a sixth of a turn
locks it. `seat` is the height the flange rests on.
"""
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType

from . import light
from .paper import FLANGE, FLANGE_R, RIB, WALL, curve
from .solids import box, cylinder, flat, prism, revolve, ring, union, wedge

RIM = light.POCKET + light.WALL
TALL = 3.6  # how far the holder stands up through the flange
TABS = 90, 210, 330
TAB_R, TAB = 23.0, 24.0  # degrees
PLAY = 0.5  # between a tab and the flange: rounding to layers eats up to 0.3 of it
FLOOR = 1.6
GLUE = 0.2  # gap per side of a glued joint
MOUTH = 0.3  # holes open this much wider on the bed, where the first layers spread
EASY = 0.4  # how much the edges of flat parts are eased

LEG = 3.2  # legs print lying down, this thick
TENON = 5.0  # width of the end that goes into the foot
TENON_GAP = 0.3


def lock(seat, tabs=TABS):
    """Holder and tabs, which stand at these angles. The underside of a tab leans 45 degrees, so it prints without support."""
    holder = ring(light.POCKET, RIM, seat - 0.5, seat + TALL)
    if not tabs:
        return holder
    under = lambda r: seat + FLANGE + PLAY + r - FLANGE_R
    tab = revolve([(RIM - 0.3, under(RIM - 0.3)), (TAB_R, under(TAB_R)), (TAB_R, seat + TALL), (RIM - 0.3, seat + TALL)])
    return holder + (tab ^ union([wedge(a, TAB, 40, seat, seat + TALL + 1) for a in tabs]))


def solid_foot(outline, tabs=TABS):
    """A round foot from its (radius, height) outline, lowest point first. The last point is the seat. The light sits low in it."""
    seat = outline[-1][1]
    body = revolve([(0, outline[0][1]), *outline, (0, seat)])
    return body - cylinder(light.POCKET, outline[0][1] + FLOOR, seat + 1) - cylinder(light.SWITCH, -1, seat + 1) + lock(seat, tabs)


def plate(r, thick=3.0, slots=(), slot_r=20.8, tabs=TABS):
    """Thin round foot with slots for glued legs at these angles. The light stands on top of it, at `thick`."""
    w, t = TENON / 2 + TENON_GAP, LEG / 2 + GLUE
    m = cylinder(r, 0, thick) - cylinder(min(light.SWITCH, slot_r - w - 1.2), -1, thick + 1) + lock(thick, tabs)
    slot = opening(slot_r - w, slot_r + w, t, thick)
    return m - union([slot.rotate([0, 0, a]) for a in slots]) if slots else m


def groove(skin, deep=1.4):
    """Cutter for the underside of a cap that prints lying on it: the upper edge of a shade goes in and is glued. The roof of
    the groove closes over two layers, so there is nothing to bridge."""
    edge = flat(skin.rim())
    side = lambda more: edge.offset(GLUE + more, JoinType.Round, 2, 64) - edge.offset(-WALL - RIB - GLUE - more, JoinType.Round, 2, 64)
    return prism(side(0), -1, deep) + prism(side(MOUTH), -1, 0.4) + prism(side(-0.3), 0, deep + 0.2) + prism(side(-0.6), 0, deep + 0.4)


def turned(points, creases=()):
    """A part as from a lathe: a smooth outline through (radius, height) points, lowest first, sharp only at those
    numbered in `creases`. Both ends are closed flat."""
    at, long = curve(np.asarray(points, float), creases)
    p = at(np.linspace(0, long, max(24, int(long / 0.8))))
    return revolve([(0, p[0, 1]), *p, (0, p[-1, 1])])


def opening(x0, x1, half, top):
    """Cutter for a slot through the bed side of a part, a little wider at its mouth."""
    mouth = [(x, y, z) for z, g in ((-0.01, MOUTH), (0.5, 0)) for x in (x0 - g, x1 + g) for y in (-half - g, half + g)]
    return box(x0, x1, -half, half, -1, top) + Manifold.hull_points(mouth)


def lying(cs, thick, ease=EASY):
    """A flat part as it prints, lying down. Its upper edge is eased and its first layer is narrower, because that one
    spreads. So legs and handles go into their slots without shaving."""
    a, b = cs.offset(-ease / 2, JoinType.Miter), cs.offset(-ease, JoinType.Miter)
    return union([cs.extrude(thick - 0.65).translate([0, 0, 0.25]), a.extrude(thick - 0.2), b.extrude(thick)])


def wire(path, width):
    """Flat outline of a bent wire along (x, y) points. `width` is one number or one per point."""
    w = np.broadcast_to(np.asarray(width, float), (len(path),))
    dots = [CrossSection.circle(d / 2, 24).translate([float(x), float(y)]) for (x, y), d in zip(path, w)]
    return CrossSection.batch_boolean([CrossSection.batch_hull([a, b]) for a, b in zip(dots, dots[1:])], OpType.Add)


def leg(path, width, slot_r=20.8, under=0.0, thick=3.0):
    """A leg in its own plane, as it prints: x points outwards, y up. `path` runs from the floor to the underside of the
    foot, which is at height `under`. A tenon on top goes into the slot of a plate this `thick`."""
    a, b, top = slot_r - TENON / 2, slot_r + TENON / 2, under + thick - 0.2
    tenon = flat([(a, under - 0.5), (b, under - 0.5), (b, top - 0.6), (b - 0.6, top), (a + 0.6, top), (a, top - 0.6)])
    body = wire(path, width) ^ flat([(-200, 0), (200, 0), (200, under), (-200, under)])
    return lying(body + tenon, LEG)


def upright(m, thick, turn=0.0):
    """A lying part (x, y) in its place on the lamp, standing in the plane through the axis at this angle: y becomes the height."""
    return m.rotate([90, 0, 0]).translate([0, thick / 2, 0]).rotate([0, 0, turn])
