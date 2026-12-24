# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "manifold3d>=3"]
# ///
"""Measures the print files: closed and the right way out, flat on the bed, as thick as promised, lines and gaps wide
enough, lines and plate touching without overlap, no supports needed, and the rings where the shadow ends.

    uv run --script check.py             the files in 3d-models
    uv run --script check.py <folder>    other files, in folders named after their latitude
"""
import pathlib
import re
import sys

import numpy as np
from manifold3d import CrossSection, Error, JoinType, Manifold, Mesh, OpType

HERE = pathlib.Path(__file__).parent
THICK, RELIEF, LEDGE, GROOVE, LAYER = 4.0, 0.4, 0.8, 3.0, 0.2
TILT, DUSK, TIP = 23.4365, 7 + 21 / 60 + 40 / 3600, 0.8
WIDTH = {1: 0.84, 1.5: 0.84, 1.75: 0.84, 2: 1.68, 2.25: 0.84}  # of the ring of an hour


def load(path):
    """An STL file as a solid. None if an edge is not shared by exactly two triangles that agree on what is outside."""
    raw = path.read_bytes()
    corners = np.frombuffer(raw, [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("pad", "<u2")], -1, 84)["v"].reshape(-1, 3)
    assert len(corners) == 3 * int.from_bytes(raw[80:84], "little"), "the count in the header is wrong"
    points, index = np.unique(corners, axis=0, return_inverse=True)
    t = index.reshape(-1, 3)
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]).astype(np.int64)
    one, other = edges @ [len(points), 1], edges @ [1, len(points)]
    closed = len(np.unique(one)) == len(one) and np.array_equal(np.sort(one), np.sort(other))
    solid = Manifold(Mesh(points.astype(np.float32), t.astype(np.uint32))) if closed else None
    return solid if closed and solid.status() == Error.NoError and solid.volume() > 0 else None


def grown(flat, by):
    return flat.offset(by, JoinType.Round, 2, 64)


def left_over(flat, width):
    """Largest patch, in mm2, that a round pen of this width cannot reach without crossing the edge."""
    rest = flat - grown(grown(flat, -width / 2), width / 2 + 0.005)
    return max((p.area() for p in rest.decompose()), default=0)


def is_line(flat, width):
    return not grown(flat, 0.02 - width / 2).is_empty() and grown(flat, -0.02 - width / 2).is_empty()


def across(flat):
    """The longest way across a flat shape."""
    p = np.concatenate(flat.to_polygons())
    return np.sqrt(((p[:, None] - p[None]) ** 2).sum(-1).max())


def hanging(solid):
    """Every layer of the print that reaches out by more than its own height: how high it lies and how wide the bridge is."""
    out, below = {}, solid.slice(LAYER / 2)
    for z in np.arange(1.5 * LAYER, solid.bounding_box()[5], LAYER):
        now = solid.slice(z)
        free = now - grown(below, LAYER + 0.02)
        if free.area() > 0.01:
            out[round(z - LAYER / 2, 1)] = max(w for w in np.arange(0, 20, 0.2) if not grown(free, -w / 2).is_empty())
        below = now
    return out


def shadow(latitude, day, hour, height):
    """The sums once more, independent of dial.js: from the pin to the end of its shadow."""
    f, low = np.radians(latitude), -np.radians(min(DUSK, 0.8 * (90 - TILT - abs(latitude))))
    d = np.arcsin(np.sin(np.radians(TILT)) * np.sin(np.radians(day)))
    dusk = np.arccos((np.sin(low) - np.sin(f) * np.sin(d)) / (np.cos(f) * np.cos(d)))
    up = np.arcsin(np.sin(f) * np.sin(d) + np.cos(f) * np.cos(d) * np.cos(dusk * hour / 3))
    return np.where(up > 0.01, height / np.tan(up) + TIP, 1e3)


def black(flat, points):
    """Which points lie in a flat shape."""
    odd = np.zeros(len(points), bool)
    for line in flat.to_polygons():
        a, b = line[:, None], np.roll(line, -1, 0)[:, None]
        x, y = points.T
        with np.errstate(divide="ignore", invalid="ignore"):
            hit = ((a[..., 1] > y) != (b[..., 1] > y)) & (x < (b[..., 0] - a[..., 0]) * (y - a[..., 1]) / (b[..., 1] - a[..., 1]) + a[..., 0])
        odd ^= hit.sum(0) % 2 == 1
    return odd


# Every test below yields what it looked at: whether it is right, and what to say if it is not.

def heights(plate, lines, one, pin):
    """Flat on the bed or on the plate, as thick and as large as promised, and one on top of the other."""
    top = pin.bounding_box()[5]
    for name, solid, low, high in (("plate", plate, 0, THICK), ("lines", lines, THICK, THICK + RELIEF), ("one-colour", one, 0, THICK + RELIEF), ("pin", pin, 0, top)):
        b = solid.bounding_box()
        yield abs(b[2] - low) < 1e-5 and abs(b[5] - high) < 1e-5, f"{name}.stl reaches from {b[2]:.3f} to {b[5]:.3f} mm"
    b = plate.bounding_box()
    yield abs(b[3] - b[0] - 88) < 1e-3, f"the plate is {b[3] - b[0]:.2f} mm from flat to flat"
    height = top - THICK + LEDGE
    yield 4.5 <= height <= 10 and abs(height / LAYER - round(height / LAYER)) < 1e-4, f"the pin is {height:.3f} mm high"
    yield (lines ^ plate).volume() < 1e-3, "lines and plate overlap"
    yield (lines.slice(THICK + 0.1) - plate.slice(THICK - 1e-4)).area() < 1e-3, "lines reach beyond the plate"
    both = plate + lines
    yield (both - one).volume() + (one - both).volume() < 1e-2, "one-colour.stl is not the sum of plate and lines"


def widths(flat, shapes, core):
    """72 ticks, 12 dots, the rings, and 12 letters for the months, none too narrow, too short or too close."""
    thin, strong = ([s for s in shapes if is_line(s, w)] for w in (0.84, 1.68))
    letters = [s for s in shapes if s is not core and s not in thin and s not in strong]
    yield len(thin) >= 72 and len(strong) >= 12, f"{len(thin)} thin and {len(strong)} strong lines"
    yield len(letters) == 12 and max(map(across, letters)) < 6.3, f"{len(letters)} letters"
    patch = left_over(flat, 0.83)  # the sharpest corner, at the foot of the A, leaves 0.068
    yield patch < 0.07, f"a black patch of {patch:.3f} mm2 is narrower than two printed lines"
    yield min(map(across, shapes)) > 1.199, f"something black is only {min(map(across, shapes)):.2f} mm long"
    yield len(grown(flat, 0.4).decompose()) == len(shapes), "two black shapes are closer than 0.8 mm"


def supports(*solids):
    """Nothing hangs in the air but the ceilings of the letters and of the keyhole, short bridges."""
    for solid in solids:
        for z, wide in hanging(solid).items():
            yield z in (0.6, GROOVE) and wide <= 6.4, f"{wide:.1f} mm hang in the air at a height of {z}"


def fit(plate, one, pin, at, hole):
    """The pin in its hole, on its ledge, and in the keyhole."""
    room = hole - np.hypot(*pin.slice(1).to_polygons()[0].T).max()
    yield 0.05 <= room <= 0.08 and (pin.translate((*at, LEDGE)) ^ one).volume() < 1e-3, f"{room:.3f} mm around the pin"
    yield (pin.slice(0.1) ^ plate.slice(LEDGE - 0.01).translate(-at)).area() > 1, "nothing carries the pin"
    lying = pin.rotate((0, 90, 0)).translate((-pin.bounding_box()[5] / 2, 17, GROOVE - 1.4))
    held = (lying ^ plate).volume()  # by the two bumps, and by nothing else
    yield 0.01 < held < 0.4 and lying.bounding_box()[2] > 0, f"{held:.2f} mm3 of the pin are in the way in its keyhole"


def rings(shapes, core, at, latitude, height, found):
    """The rings lie where the shadow ends halfway up the lines, on every second day of the year, to 0.04 mm."""
    lying = CrossSection.batch_boolean([s for s in shapes if s is not core and across(s) > 15], OpType.Add)
    days = np.arange(0, 360, 2)
    for hour, width in WIDTH.items():
        before, ends, after = (at + shadow(latitude, d, hour, height - RELIEF / 2)[:, None] * np.stack([np.cos(np.radians(d)), -np.sin(np.radians(d))], 1)
                               for d in (days - 0.1, days, days + 0.1))
        way = (after - before) / np.linalg.norm(after - before, axis=1, keepdims=True) @ [[0, 1], [-1, 0]]
        there, a, b, c, d = (black(lying, ends + way * by) for by in (0, 0.04 - width / 2, width / 2 - 0.04, -0.04 - width / 2, 0.04 + width / 2))
        amid = there & np.roll(there, 1) & np.roll(there, -1)  # an open ring has round ends
        yield there.any() or hour > 2, f"there is no ring of hour {hour}"
        yield np.all((a & b & ~c & ~d)[amid]), f"the ring of hour {hour} is not where the shadow ends"
        if there.any():
            found.append(f"{hour}{'' if there.all() else f' ({there.mean():.0%})'}")


def check(folder, latitude):
    names, found = ("plate", "lines", "one-colour", "pin"), []
    solids = [load(folder / f"{name}.stl") for name in names]
    wrong = [f"{name}.stl is not closed, or some of its triangles face the wrong way" for name, s in zip(names, solids) if s is None]
    if not wrong:
        plate, lines, one, pin = solids
        flat = lines.slice(THICK + RELIEF / 2)
        shapes, height = flat.decompose(), pin.bounding_box()[5] - THICK + LEDGE
        at, hole = next((line.mean(0), r.max()) for line in plate.slice(2).to_polygons() if np.ptp(r := np.hypot(*(line - line.mean(0)).T)) < 0.01)
        core = next((s for s in shapes if any(np.allclose(line.mean(0), at, atol=0.01) for line in s.to_polygons()[1:])), None)
        tests = (heights(*solids), widths(flat, shapes, core), supports(plate, one, pin), fit(plate, one, pin, at, hole), rings(shapes, core, at, latitude, height, found))
        wrong = [text for test in tests for ok, text in test if not ok] + ["the holes in plate and lines are not in line"] * (core is None)
    print(f"{'BAD' if wrong else 'ok '} {folder.name:10} {latitude:6.2f}", end="")
    if None not in solids:
        print(f"  pin {height:.1f} mm at {at[1]:5.2f}  rings {', '.join(found)}  {len(shapes)} black shapes  "
              f"{plate.volume() * 1.24e-3:.0f} g white, {(lines.volume() + pin.volume()) * 1.24e-3:.1f} g black", end="")
    print("".join(f"\n      {text}" for text in wrong))
    return not wrong


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "3d-models"
    known = dict(re.findall(r"'([a-z-]+)': (-?[\d.]+)", (HERE / "build.mjs").read_text()))
    good = [check(f, float(known.get(f.name, f.name))) for f in sorted(p for p in folder.iterdir() if p.is_dir())]
    print(f"{sum(good)} of {len(good)} dials are as promised")
    sys.exit(not all(good))
