"""Draw the lamps I like and write rings.json for the shelves on the Lamps page.

    ../japanese-lanterns/.venv/bin/python draw.py               all of them
    ../japanese-lanterns/.venv/bin/python draw.py shops out.json   one group, to another file
"""
import importlib
import pathlib
import sys

import kit

HERE = pathlib.Path(__file__).parent
GROUPS = ["buildings", "lanterns", "artisans", "studios", "shops", "practical"]


def main(group=None, out=None):
    found = [g for g in ([group] if group else GROUPS) if (HERE / f"{g}.py").exists()]
    sketches = [make() for g in found for make in importlib.import_module(g).SKETCHES]
    kit.write(sketches, {}, out or HERE / "rings.json")


if __name__ == "__main__":
    main(*sys.argv[1:])
