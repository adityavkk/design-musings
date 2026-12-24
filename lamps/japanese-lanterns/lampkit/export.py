"""Write a lamp as print files and as the light files its web page draws from. See docs/object-files.md."""
import json

import numpy as np
from manifold3d import CrossSection, JoinType, OpType

DENSITY = 1.24e-3  # g per mm3 of PLA
LAYER = 0.2
UNIT = 0.01  # mm per step of a stored position
CODE = {"white": 0, "black": 1, "pale": 2}  # in the line drawings; pale things never glow


def stl(m, title="lantern, millimetres"):
    """Binary STL."""
    mesh = m.to_mesh()
    corners = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    out = np.zeros(len(corners), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("pad", "<u2")])
    out["v"] = corners
    out["n"] = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    return title.encode().ljust(80, b" ") + np.uint32(len(corners)).tobytes() + out.tobytes()


def _light(m, tolerance, crease):
    """Vertices (12 bytes each: 3 int16 + pad, 3 int8 + pad) and triangles of a lightened copy."""
    mesh = m.simplify(tolerance).calculate_normals(crease).to_mesh()
    v, t = np.asarray(mesh.vert_properties), np.asarray(mesh.tri_verts)
    out = np.zeros(len(v), dtype=[("p", "<i2", 3), ("a", "<i2"), ("n", "i1", 3), ("b", "i1")])
    out["p"] = np.round(v[:, :3] / UNIT)
    out["n"] = np.round(np.clip(v[:, 3:6], -1, 1) * 127)
    return out, t


def outlines(cs, least=3.0):
    """Outer edges of a flat shape, without its holes and crumbs."""
    return [p for p in cs.to_polygons() if _area(p) > least]


def _area(p):
    x, y = np.asarray(p).T
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def rings(lamp, count=32, tolerance=0.12):
    """Outlines of the finished lamp at even heights, lowest first; at one height the outermost comes last."""
    lo, hi = lamp.bounds()[[2, 5]]
    solids = lamp.sketch.get("solids") or [(p.colour, m) for p in lamp.parts for m in p.placed()]
    out = []
    for z in np.linspace(lo + 0.3, hi - 0.3, count):
        found = []
        for colour in ("white", "pale", "black"):
            cuts = [s for c, m in solids if c == colour and not (s := m.slice(float(z))).is_empty()]
            if not cuts:
                continue
            flat = CrossSection.batch_boolean(cuts, OpType.Add).offset(0.2, JoinType.Miter).offset(-0.2, JoinType.Miter)  # closes the gaps of a press fit
            paths = outlines(flat.simplify(tolerance))
            if paths:
                found.append((max(_area(p) for p in paths), colour, paths))
        for _, colour, paths in sorted(found, key=lambda f: f[0]):
            out.append({"z": round(float(z - lo), 1), "colour": colour,
                        "paths": [np.round(np.asarray(p) * 10).astype(int).ravel().tolist() for p in paths]})
    return out


def lines(lamp, tolerance=0.2):
    """Thin parts of the finished lamp: 1 for black or 0 for white, radius (0 for a sheet), then x, y and z of each point, in tenths of a millimetre."""
    lo = lamp.bounds()[2]
    return [[CODE[colour], *np.round(np.r_[radius, _sparse(np.asarray(points, float) - [0, 0, lo], tolerance).ravel()] * 10).astype(int).tolist()]
            for colour, radius, points in lamp.sketch.get("lines", [])]


def _sparse(p, tolerance):
    """The points that a line needs to stay this close to all of them (Douglas and Peucker)."""
    along, off = p[-1] - p[0], p - p[0]
    along = along / max(np.linalg.norm(along), 1e-9)
    away = np.linalg.norm(off - np.outer(off @ along, along), axis=1)
    i = int(np.argmax(away))
    return np.r_[_sparse(p[:i + 1], tolerance), _sparse(p[i:], tolerance)[1:]] if away[i] > tolerance else p[[0, -1]]


def web(lamp, tolerance=0.03, crease=38):
    """(description, bytes): what the page needs to draw the lamp."""
    blob, parts = bytearray(), []
    for p in lamp.parts:
        v, t = _light(p.solid, tolerance, crease)
        index = "<u2" if len(v) < 65536 else "<u4"
        at = len(blob)
        blob += v.tobytes()
        tri = len(blob)
        blob += t.astype(index).tobytes()
        blob += b"\0" * (-len(blob) % 4)
        top = p.solid.bounding_box()[5]
        parts.append({
            "name": p.name, "title": p.title, "colour": p.colour, "note": p.note,
            "vertices": len(v), "triangles": len(t), "at": [at, tri], "index": 2 if index == "<u2" else 4,
            "places": [np.round(np.asarray(m, float).T.ravel(), 6).tolist() for m in p.places],
            "explode": [[round(float(c), 2) for c in e] for e in p.explodes()],
            "grams": round(p.solid.volume() * DENSITY, 1), "layers": int(round(top / LAYER)),
            **({"scatter": p.scatter} if p.scatter else {}),
        })
    b = lamp.bounds()
    info = {
        "key": lamp.key, "name": lamp.name, "japanese": lamp.japanese, "bin": f"{lamp.key}.bin",
        "size": [round(float(v), 1) for v in b[3:] - b[:3]], "bounds": [round(float(v), 2) for v in b],
        "flame": [round(float(v), 2) for v in lamp.flame],
        **({"stem": [round(float(v), 4) for v in lamp.stem]} if tuple(lamp.stem) != (0, 0, 1) else {}), "layer": LAYER, "parts": parts, "rings": rings(lamp), "lines": lines(lamp),
        "moves": [{"title": m.title, "parts": list(m.parts), "turn": m.turn, "shift": list(m.shift), "axis": list(m.axis),
                   "pivot": list(m.pivot), "share": list(m.share) or [1] * len(m.parts)} for m in lamp.moves],
    }
    return info, bytes(blob)


def write(lamp, folder):
    """3d-models/<lamp>/<part>.stl and web/<lamp>.json, .bin under folder."""
    prints, page = folder / "3d-models" / lamp.key, folder / "web"
    prints.mkdir(parents=True, exist_ok=True)
    page.mkdir(parents=True, exist_ok=True)
    for old in prints.glob("*.stl"):
        old.unlink()
    for p in lamp.parts:
        (prints / f"{p.name}.stl").write_bytes(stl(p.solid, f"{lamp.key} {p.name}, millimetres"))
    if lamp.trial:
        (prints / "fit-test.stl").write_bytes(stl(lamp.trial, f"{lamp.key} fit test, millimetres"))
    info, blob = web(lamp)
    (page / f"{lamp.key}.json").write_text(json.dumps(info, separators=(",", ":"), ensure_ascii=False))
    (page / f"{lamp.key}.bin").write_bytes(blob)
    return info
