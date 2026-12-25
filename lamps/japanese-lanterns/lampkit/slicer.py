"""Slice every print bed with PrusaSlicer, and keep what it says: hours, grams and warnings.

    uv run python -m lampkit.slicer              all lamps
    uv run python -m lampkit.slicer ariake       only this one

The numbers go to sliced.json next to the print files, and page.py puts them on the page. Beds are sliced with 15% infill
and a brim of 2 mm. A lamp's text can ask for more, by colour: full_infill = ["black"], brim = { white = 8 }.
If PrusaSlicer is not in the usual place, name its program in the variable PRUSA_SLICER.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor

from designs import ORDER, TWELVE, home

TEXTS = pathlib.Path(__file__).parent.parent / "texts"
PROGRAM = os.environ.get("PRUSA_SLICER", "/Applications/PrusaSlicer.app/Contents/MacOS/PrusaSlicer")

LINE = 0.42
WIDTHS = ("extrusion", "external_perimeter_extrusion", "perimeter_extrusion", "first_layer_extrusion", "infill_extrusion",
          "solid_infill_extrusion", "top_infill_extrusion")
SETTINGS = {  # white and black PLA, as the page advises; slow walls glow more evenly
    "bed_shape": "0x0,227x0,227x148,0x148", "max_print_height": 150, "nozzle_diameter": 0.4,
    "filament_diameter": 1.75, "filament_density": 1.24, "filament_type": "PLA", "temperature": 210,
    "layer_height": 0.2, "first_layer_height": 0.2, **{f"{w}_width": LINE for w in WIDTHS},
    "perimeters": 2, "perimeter_generator": "arachne", "top_solid_layers": 4, "bottom_solid_layers": 4,
    "fill_density": "15%", "fill_pattern": "gyroid", "skirts": 0,
    "external_perimeter_speed": 25, "small_perimeter_speed": 20, "perimeter_speed": 40, "infill_speed": 60,
    "solid_infill_speed": 50, "top_solid_infill_speed": 30, "bridge_speed": 25, "travel_speed": 120, "first_layer_speed": 20,
    "fan_always_on": 1, "slowdown_below_layer_time": 10,
}
FULL = {"fill_density": "100%", "fill_pattern": "rectilinear"}


def sliced(stl, full=False, brim=2):
    """(hours, grams, warnings) of one file."""
    settings = SETTINGS | {"brim_width": brim} | (FULL if full else {})
    options = [f"--{k.replace('_', '-')}={v}" for k, v in settings.items()]
    with tempfile.TemporaryDirectory() as folder:
        out = pathlib.Path(folder) / "out.gcode"
        for last in (False, False, True):
            try:
                said = subprocess.run([PROGRAM, *options, "--export-gcode", "--output", out, stl], capture_output=True, text=True, timeout=300)
                break
            except subprocess.TimeoutExpired:  # now and then it hangs while it starts
                if last:
                    raise
        if not out.exists():
            raise SystemExit(f"{stl.parent.name}/{stl.name} was not sliced:\n{said.stdout}{said.stderr}")
        text = out.read_text()
    took = re.search(r"estimated printing time \(normal mode\) = (.*)", text)[1]
    hours = sum(int(n) * {"d": 24, "h": 1, "m": 1 / 60, "s": 1 / 3600}[unit] for n, unit in re.findall(r"(\d+)([dhms])", took))
    grams = float(re.search(r"filament used \[g\] = ([\d.]+)", text)[1])
    issues = re.search(r"print stability issues:\s*\S+\.stl\s*(.*?)\s*Consider", said.stdout + said.stderr, re.S)
    return hours, grams, re.split(r"\s*,\s*", issues[1]) if issues else []


def slice_lamp(key):
    out = {"hours": 0.0, "white": 0.0, "black": 0.0, "warnings": {}}
    wants = tomllib.loads((TEXTS / f"{key}.toml").read_text())
    full, brim = wants.get("full_infill", []), wants.get("brim", {})
    for stl in sorted((home(key) / "3d-models" / key).glob("bed-*.stl")):
        colour = stl.name.split("-")[1].removesuffix(".stl")
        hours, grams, warnings = sliced(stl, colour in full, brim.get(colour, 2))
        out["hours"] += hours
        out[colour] += grams
        if warnings:
            out["warnings"][stl.stem] = warnings
    return key, {k: round(v, 2) if isinstance(v, float) else v for k, v in out.items()}


if __name__ == "__main__":
    fresh = {}
    with ThreadPoolExecutor(3) as pool:
        for key, found in pool.map(slice_lamp, sys.argv[1:] or ORDER + TWELVE):
            fresh.setdefault(home(key) / "3d-models" / "sliced.json", {})[key] = found
            warnings = "; ".join(f"{bed}: {', '.join(w).lower()}" for bed, w in found["warnings"].items())
            print(f"{key:10} {found['hours']:5.1f} hours, {found['white']:.0f} g white, {found['black']:.0f} g black. {warnings or 'No warnings.'}")
    for file, found in fresh.items():
        kept = json.loads(file.read_text()) if file.exists() else {}
        file.write_text(json.dumps(dict(sorted((kept | found).items())), indent=1) + "\n")
