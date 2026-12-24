"""Small helpers over manifold3d: grids to closed solids, rings, boxes, extrusions."""
import numpy as np
from manifold3d import CrossSection, Error, JoinType, Manifold, Mesh64, OpType

SEG = 144


def solid(verts, tris):
    m = Manifold(Mesh64(np.asarray(verts, np.float64), np.asarray(tris, np.uint64)))
    if m.status() != Error.NoError:
        raise ValueError(f"mesh is not a closed solid: {m.status()}")
    return m


def _quads(a, b, c, d):
    return np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])


def tube(outer, inner):
    """Solid between two (rows, columns, 3) grids that close around the columns, rows running upwards."""
    n = outer.shape[1]
    if inner.shape[1] != n:
        raise ValueError("both grids need the same number of columns")
    out = np.arange(outer.shape[0] * n).reshape(-1, n)
    inn = np.arange(inner.shape[0] * n).reshape(-1, n) + out.size
    step = lambda g: np.roll(g, -1, axis=1)
    tris = [
        _quads(out[:-1], step(out)[:-1], step(out)[1:], out[1:]),
        _quads(inn[:-1], inn[1:], step(inn)[1:], step(inn)[:-1]),
        _quads(out[-1], np.roll(out[-1], -1), np.roll(inn[-1], -1), inn[-1]),
        _quads(inn[0], np.roll(inn[0], -1), np.roll(out[0], -1), out[0]),
    ]
    return solid(np.concatenate([outer.reshape(-1, 3), inner.reshape(-1, 3)]), np.concatenate(tris))


def filled(grid):
    """Solid enclosed by one (rows, columns, 3) grid, closed by fans at both ends."""
    n = grid.shape[1]
    g = np.arange(grid.shape[0] * n).reshape(-1, n)
    r = np.roll(g, -1, axis=1)
    lo, hi = g.size, g.size + 1
    verts = np.concatenate([grid.reshape(-1, 3), grid[0].mean(0)[None], grid[-1].mean(0)[None]])
    fans = [np.stack([np.full(n, lo), r[0], g[0]], -1), np.stack([np.full(n, hi), g[-1], r[-1]], -1)]
    return solid(verts, np.concatenate([_quads(g[:-1], r[:-1], r[1:], g[1:]), *fans]))


def union(parts):
    return Manifold.batch_boolean([p for p in parts if p is not None], OpType.Add)


def tidy(m, least=0.01):
    """Drop the flakes without volume that trimming can leave behind."""
    keep = [c for c in m.decompose() if c.volume() > least]
    return keep[0] if len(keep) == 1 else union(keep)


def revolve(points, seg=SEG):
    """Spin a closed (radius, height) polygon around the z axis."""
    p = np.asarray(points, float)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return CrossSection([p if area > 0 else p[::-1]]).revolve(seg)


def cylinder(r, z0, z1, r2=None, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r if r2 is None else r2, seg).translate([0, 0, z0])


def ring(r_in, r_out, z0, z1, seg=SEG):
    return cylinder(r_out, z0, z1, seg=seg) - cylinder(r_in, z0 - 1, z1 + 1, seg=seg)


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def flat(points):
    """Flat shape from one closed outline, or several (holes run the other way round)."""
    one = np.asarray(points[0]).ndim == 1
    return CrossSection([np.asarray(p, float) for p in ([points] if one else points)])


def rounded(w, d, r, seg=32):
    """Rectangle w by d around the middle, with round corners."""
    return CrossSection.square([w - 2 * r, d - 2 * r], True).offset(r, JoinType.Round, 2, 4 * seg)


def polygon(sides, across, turn=0.0, r=0.0, seg=32):
    """Regular polygon, `across` from flat to flat, with corners rounded by r. One side faces the front."""
    a = np.radians(turn - 90 + 180 / sides + 360 / sides * np.arange(sides))
    k = (across / 2 - r) / np.cos(np.pi / sides)
    cs = flat(np.stack([k * np.cos(a), k * np.sin(a)], -1))
    return cs.offset(r, JoinType.Round, 2, 4 * seg) if r else cs


def prism(cs, z0, z1):
    return cs.extrude(z1 - z0).translate([0, 0, z0])


def wedge(angle, width, r, z0, z1):
    """Slice of a round cake around `angle`, `width` degrees wide."""
    a = np.radians(np.linspace(angle - width / 2, angle + width / 2, max(3, int(width / 3))))
    return prism(flat(np.vstack([[0, 0], np.stack([r * np.cos(a), r * np.sin(a)], -1)])), z0, z1)


def around(m, n, turn=0.0):
    """n copies evenly around the z axis, joined."""
    return union([m.rotate([0, 0, turn + 360 / n * i]) for i in range(n)])


def above(m, z):
    return m.trim_by_plane([0, 0, 1], z)


def below(m, z):
    return m.trim_by_plane([0, 0, -1], -z)
