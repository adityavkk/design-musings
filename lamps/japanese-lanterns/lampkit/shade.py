"""Does the light reach the paper? The preview judges a wall by its thickness alone, so a black part that stands
between the light and the paper goes unnoticed there. This follows the rays.

    uv run python -m lampkit.shade ariake
"""
import sys

import numpy as np

from .light import frame
from .solids import union

FLAME = [(0, 0, -4), (0, 0, 0), (0, 0, 4), (3, 0, 0), (-3, 0, 0), (0, 3, 0), (0, -3, 0)]  # a plastic flame, roughly


def samples(m, n, seed=1):
    """n points spread evenly over the surface, with the directions the surface faces there."""
    mesh = m.to_mesh()
    t = np.asarray(mesh.vert_properties, float)[:, :3][np.asarray(mesh.tri_verts)]
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    size = np.linalg.norm(normal, axis=1)
    rng = np.random.default_rng(seed)
    i = rng.choice(len(t), n, p=size / size.sum())
    a, b = rng.random((2, n))
    a, b = np.where(a + b > 1, [1 - a, 1 - b], [a, b])
    p = t[i, 0] + a[:, None] * (t[i, 1] - t[i, 0]) + b[:, None] * (t[i, 2] - t[i, 0])
    return p, normal[i] / size[i, None]


def shade(lamp, n=3000):
    """Points on the paper that shows from outside, and the share of the flame each of them sees past the black parts."""
    flame, tip = np.asarray(lamp.flame, float), FLAME @ frame(lamp.stem).T
    white, black = union(lamp.solids("white")), lamp.solids("black")
    p, normal = samples(white, n)
    out = ((p - flame) * normal).sum(1) > 0
    p, normal = p[out], normal[out]
    everything = union([white, *black])
    shows = np.array([not everything.ray_cast(q + 0.03 * v, q + 80 * v) for q, v in zip(p, normal)], bool)
    p, normal = p[shows], normal[shows]
    if not black:
        return p, np.ones(len(p))
    black = union(black)
    clear = np.array([[not black.ray_cast(flame + f, q - 0.03 * v) for f in tip] for q, v in zip(p, normal)], float)
    return p, clear.mean(1)


def report(lamp, n=3000):
    p, clear = shade(lamp, n)
    dark = clear < 0.2
    text = f"{lamp.name}: {dark.mean():.0%} of the paper that shows is in shadow, {(clear > 0.8).mean():.0%} sees the whole light"
    if dark.any():
        rows = np.arange(np.floor(p[:, 2].min() / 10) * 10, p[:, 2].max(), 10)
        share = [(z, dark[k].mean(), k.sum()) for z in rows if (k := (p[:, 2] >= z) & (p[:, 2] < z + 10)).sum() > 9]
        text += "\n" + "\n".join(f"  {z:3.0f} to {z + 10:3.0f} mm high: {s:4.0%} of {c} points" for z, s, c in share)
    return text


if __name__ == "__main__":
    from designs import load

    for key in sys.argv[1:]:
        print(report(load(key)))
