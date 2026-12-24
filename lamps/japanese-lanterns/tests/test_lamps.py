"""Every lamp must print without supports, go together, hold its light and stay on its feet."""
import json
import pathlib

import pytest

from lampkit import beds, check, export
from designs import ORDER, load

HERE = pathlib.Path(__file__).parents[1]
MADE = {}


def lamp(key):
    return MADE.setdefault(key, load(key))


@pytest.mark.parametrize("key", ORDER)
def test_prints_fits_and_stands(key):
    assert check.problems(lamp(key)) == []


@pytest.mark.parametrize("key", ORDER)
def test_each_colour_fits_the_bed(key):
    for colour in ("white", "black"):
        for plate in beds.lay([p for p in lamp(key).parts if p.colour == colour]):
            x0, y0, z0, x1, y1, z1 = plate.bounding_box()
            assert x1 - x0 <= check.BED[0] and y1 - y0 <= check.BED[1] and z1 <= check.BED[2] and abs(z0) < 1e-3


@pytest.mark.parametrize("key", ORDER)
def test_the_files_are_the_ones_the_program_draws(key):
    one = lamp(key)
    info, blob = export.web(one)
    assert json.loads((HERE / "web" / f"{key}.json").read_text()) == json.loads(json.dumps(info))
    assert (HERE / "web" / f"{key}.bin").read_bytes() == blob
    for p in one.parts:
        assert (HERE / "3d-models" / key / f"{p.name}.stl").read_bytes() == export.stl(p.solid, f"{key} {p.name}, millimetres")
