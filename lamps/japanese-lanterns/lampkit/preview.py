"""A quick look at a lamp without any 3D program: day, lit, from above, taken apart, cut open.

    uv run python -m lampkit.preview ariake out.png
"""
import struct
import sys
import zlib

import numpy as np

SIZES = (3, 6, 12, 24, 48)


def raster(tri, w, h):
    """Nearest triangle per pixel. tri is (n, 3, 3): x and y in pixels, z the distance from the eye."""
    depth, which = np.full(w * h, np.inf), np.full(w * h, -1)
    lo, hi = np.floor(tri[..., :2].min(1)).astype(int), np.ceil(tri[..., :2].max(1)).astype(int)
    span = (hi - lo).max(1) + 1
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    live = (np.abs(det) > 1e-9) & (hi[:, 0] >= 0) & (hi[:, 1] >= 0) & (lo[:, 0] < w) & (lo[:, 1] < h)
    least = 0
    for size in (*SIZES, 10**9):
        ids = np.flatnonzero(live & (span > least) & (span <= size))
        least = size
        step = 1 if size > SIZES[-1] else max(1, 1_500_000 // size**2)
        for k in range(0, len(ids), step):
            i = ids[k:k + step]
            s = int(span[i].max())
            gy, gx = np.mgrid[0:s, 0:s]
            x, y = lo[i, 0, None] + gx.ravel(), lo[i, 1, None] + gy.ravel()
            px, py = x + 0.5 - a[i, 0, None], y + 0.5 - a[i, 1, None]
            u = (px * e2[i, 1, None] - py * e2[i, 0, None]) / det[i, None]
            v = (py * e1[i, 0, None] - px * e1[i, 1, None]) / det[i, None]
            ok = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (x >= 0) & (y >= 0) & (x < w) & (y < h)
            z = (a[i, 2, None] + u * e1[i, 2, None] + v * e2[i, 2, None])[ok]
            pix, src = (y * w + x)[ok], np.broadcast_to(i[:, None], ok.shape)[ok]
            order = np.lexsort((z, pix))
            pix, z, src = pix[order], z[order], src[order]
            first = np.r_[True, pix[1:] != pix[:-1]] if len(pix) else np.zeros(0, bool)
            pix, z, src = pix[first], z[first], src[first]
            near = z < depth[pix]
            depth[pix[near]], which[pix[near]] = z[near], src[near]
    return depth.reshape(h, w), which.reshape(h, w)


def _triangles(solids):
    out, owner = [], []
    for k, (m, _) in enumerate(solids):
        mesh = m.to_mesh()
        t = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
        out.append(t)
        owner.append(np.full(len(t), k))
    return np.concatenate(out).astype(float), np.concatenate(owner)


def view(solids, turn=25, pitch=14, size=(460, 560), centre=None, scale=None, lit=None):
    """Picture (h, w, 3) of [(solid, colour)]. `lit` is the place of the light: walls then glow by thickness."""
    w, h = (2 * s for s in size)
    t, owner = _triangles(solids)
    a, p = np.radians(turn), np.radians(pitch)
    right = np.array([np.cos(a), np.sin(a), 0])
    ahead = np.array([-np.sin(a) * np.cos(p), np.cos(a) * np.cos(p), -np.sin(p)])
    up = np.cross(right, ahead)
    lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    centre = (lo + hi) / 2 if centre is None else np.asarray(centre, float)
    scale = 2 * scale if scale else 0.88 * min(w / np.linalg.norm((hi - lo)[:2]), h / (np.linalg.norm((hi - lo)[:2]) * np.sin(p) + (hi - lo)[2] * np.cos(p)))
    q = t - centre
    s = np.stack([w / 2 + scale * q @ right, h / 2 - scale * q @ up, q @ ahead], -1)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    faces = n @ ahead < 0
    ids = np.flatnonzero(faces)
    front, hit = raster(s[ids], w, h)
    seen, hit = hit >= 0, ids[hit]
    white = np.array([c == "white" for _, c in solids])[owner[hit]]
    if lit is None:
        sun = np.array([-0.45, -0.62, 0.64])
        shade = 0.55 + 0.45 * np.clip(n[hit] @ sun, -0.4, 1)
        img = np.where(white[..., None], shade[..., None] * [0.97, 0.965, 0.95], (0.10 + 0.25 * np.clip(n[hit] @ sun, 0, 1))[..., None] * [0.9, 1, 0.95])
        img[~seen] = 0.98
    else:
        back, _ = raster(s[~faces], w, h)
        thick = np.clip(np.where(seen & np.isfinite(back), back, 1e3) - np.where(seen, front, 0), 0.2, 30)
        yy, xx = np.mgrid[0:h, 0:w]
        at = centre + ((xx + 0.5 - w / 2) / scale)[..., None] * right + ((h / 2 - yy - 0.5) / scale)[..., None] * up + np.where(np.isfinite(front), front, 0)[..., None] * ahead
        ray = at - np.asarray(lit, float)
        r = np.maximum(np.linalg.norm(ray, axis=-1), 4)
        cos = np.clip((ray * n[hit]).sum(-1) / r, 0.12, 1)
        glow = np.where(white, 2.6 * np.exp(-0.95 * thick) * (32 / r) ** 1.5 * (0.35 + 0.65 * cos), 0.0)
        img = np.clip(1 - np.exp(-glow[..., None] * [1.9, 1.0, 0.42]), 0, 1) + 0.03
        img[~seen] = [0.05, 0.075, 0.065]
    ids_ = np.where(seen, owner[hit], -1)
    z = np.where(seen, front, 1e4)
    edge = np.zeros((h, w), bool)
    for ax in (0, 1):
        edge |= (np.roll(ids_, 1, ax) != ids_) | (np.abs(np.roll(z, 1, ax) - z) > 3.0)
    img[edge] = img[edge] * 0.35 if lit is None else img[edge] * 0.8
    return img.reshape(size[1], 2, size[0], 2, 3).mean((1, 3))


def png(img, path):
    a = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, _ = a.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    head = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def sheet(lamp, path, size=(460, 560)):
    """Six pictures of one lamp: day, lit, front on, from above, taken apart, cut in half."""
    whole = [(m, p.colour) for p in lamp.parts for m in p.placed()]
    apart = [(m.translate(e), p.colour) for p in lamp.parts for m, e in zip(p.placed(), p.explodes())]
    half = [(m.trim_by_plane([0, 1, 0], 0.0), c) for m, c in whole]
    row1 = [view(whole, 28, 16, size), view(whole, 28, 16, size, lit=lamp.flame), view(whole, 0, 0, size)]
    row2 = [view(whole, 0, 89, size), view(apart, 28, 16, size), view([h for h in half if not h[0].is_empty()], 0, 6, size)]
    png(np.concatenate([np.concatenate(row1, 1), np.concatenate(row2, 1)], 0), path)


if __name__ == "__main__":
    from designs import load

    sheet(load(sys.argv[1]), sys.argv[2])
