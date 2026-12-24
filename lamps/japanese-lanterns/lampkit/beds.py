"""Lay all parts of one colour out on as few beds as possible."""
from .check import BED
from .solids import union

GAP = 5.0
EDGE = 5.0


def lay(parts):
    """[solid, ...]: every copy of the parts, row by row, one solid per bed."""
    todo = []
    for p in parts:
        for _ in range(p.count):
            m = p.solid
            b = m.bounding_box()
            if b[4] - b[1] > b[3] - b[0]:
                m = m.rotate([0, 0, 90])
                b = m.bounding_box()
            todo.append((b[4] - b[1], b[3] - b[0], m.translate([-b[0], -b[1], 0])))
    todo.sort(key=lambda t: (-t[0], -t[1]))
    w, d = BED[0] - 2 * EDGE, BED[1] - 2 * EDGE
    beds, rows = [], []
    for dy, dx, m in todo:
        if dx > w or dy > d:
            raise ValueError(f"a part of {dx:.0f} x {dy:.0f} mm does not fit the bed")
        for row in rows:
            if dy <= row["d"] + 1e-6 and row["x"] + dx <= w:
                break
        else:
            bed = next((i for i, b in enumerate(beds) if b["y"] + dy <= d), None)
            if bed is None:
                beds.append({"y": 0.0, "items": []})
                bed = len(beds) - 1
            row = {"bed": bed, "x": 0.0, "y": beds[bed]["y"], "d": dy}
            beds[bed]["y"] += dy + GAP
            rows.append(row)
        beds[row["bed"]]["items"].append(m.translate([row["x"], row["y"], 0]))
        row["x"] += dx + GAP
    out = []
    for b in beds:
        m = union(b["items"])
        q = m.bounding_box()
        out.append(m.translate([-(q[0] + q[3]) / 2, -(q[1] + q[4]) / 2, 0]))
    return out
