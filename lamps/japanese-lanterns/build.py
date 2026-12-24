"""Draw the lamps, check them and write their files.

    uv run build.py                 all lamps
    uv run build.py ariake hozuki   only these
    uv run build.py --check         look for problems, write nothing
"""
import pathlib
import sys

from lampkit import beds, check, export
from designs import ORDER, load

HERE = pathlib.Path(__file__).parent


def main(args):
    failed = False
    for key in [a for a in args if not a.startswith("-")] or ORDER:
        lamp = load(key)
        bad = check.problems(lamp)
        failed |= bool(bad)
        w, d, h = lamp.bounds()[3:] - lamp.bounds()[:3]
        grams = {c: sum(m.volume() for m in lamp.solids(c)) * export.DENSITY for c in ("white", "black")}
        print(f"{lamp.name}: {w:.0f} x {d:.0f} x {h:.0f} mm, {grams['white']:.0f} g white, {grams['black']:.0f} g black, leans {check.tilt(lamp):.0f} degrees")
        for text in bad:
            print("  problem:", text)
        if "--check" in args:
            continue
        export.write(lamp, HERE)
        for colour in ("white", "black"):
            plates = beds.lay([p for p in lamp.parts if p.colour == colour])
            for i, plate in enumerate(plates):
                name = f"bed-{colour}{'' if len(plates) == 1 else f'-{i + 1}'}.stl"
                (HERE / "3d-models" / lamp.key / name).write_bytes(export.stl(plate, f"{lamp.key} {name[:-4]}, millimetres"))
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
