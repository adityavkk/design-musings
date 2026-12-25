"""Collect the outlines of a project's objects in one small file for the line drawings.

    python3 tools/rings.py lamps/japanese-lanterns
    python3 tools/rings.py <folder with web/*.json> <file to write>
"""
import json
import pathlib
import sys


def main(folder, out=None):
    folder = pathlib.Path(folder)
    objects = []
    for f in sorted((folder / "web").glob("*.json")):
        d = json.loads(f.read_text())
        objects.append({
            "key": d["key"], "name": d["name"], "japanese": d["japanese"], "size": d["size"], "flame": d["flame"],
            # one row per outline: height, 1 for black or 0 for white, then x and y in tenths of a millimetre
            "rings": [[r["z"], int(r["colour"] == "black"), *p] for r in d["rings"] for p in r["paths"]],
            **({"lines": d["lines"]} if d.get("lines") else {}),  # thin parts
        })
    out = pathlib.Path(out) if out else folder / "rings.json"
    out.write_text(json.dumps(objects, separators=(",", ":"), ensure_ascii=False))
    print(f"{out}: {len(objects)} objects, {out.stat().st_size / 1000:.0f} kB")


if __name__ == "__main__":
    main(*sys.argv[1:])
