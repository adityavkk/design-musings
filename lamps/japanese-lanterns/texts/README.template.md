# Japanese lanterns

{count} small lamps for a 3D printer. Each one starts with something Japanese, and does one thing you would not expect. Turn them, light them, take them apart and watch them print at [adityavkk.github.io/design-musings/lamps/japanese-lanterns]({site}).

They are inspired by Japanese paper lamps, by Annie Tang's [December Advent lanterns](https://tangentobjects.com/products/3d-print-files-december-advent) and by other makers of small lanterns. They began with [twelve studies](studies) drawn closely after Annie Tang's set.

| Lamp | What it does | Height | White | Black |
| --- | --- | --- | --- | --- |
{rows}

## Print them

- White and black PLA, 0.4 mm nozzle, 0.2 mm layers, line width 0.42 mm. No supports, no brim unless your bed needs one.
- The files are in [`3d-models/`](3d-models), one folder per lamp. `bed-white.stl` and `bed-black.stl` hold everything for one lamp. Every part is also there on its own, lying the right way up. Units are millimetres.
- The walls that glow are 0.84 mm, two printed lines. Check in your slicer that they come out as two lines with nothing between them. Slow outer walls, about 30 mm/s, glow more evenly.
- The light is a battery tea light, up to 39 mm wide. Never use a candle: PLA goes soft at about 55 °C and can burn. Take one whose battery door closes with a screw, and keep it away from small children, because a button battery is dangerous when it is swallowed.
- Nobody has printed them yet. The program checks every layer for overhangs, thin walls, clearances and balance, but a real printer may still disagree. Start with one lamp.

## Lamp by lamp

{each}

## Change them

Each lamp is one short Python file in [`designs/`](designs) with its sizes at the top, and one text file in [`texts/`](texts). You need [uv](https://docs.astral.sh/uv/).

```
uv run build.py                 draw all lamps, check them and write their files
uv run build.py ariake          only this one
uv run build.py --check         look for problems, write nothing
uv run python -m lampkit.preview ariake ariake.png    a quick picture from six sides
uv run pytest -n auto           all checks
uv run page.py                  write index.html and this README again
```

`lampkit/` holds what the lamps share: shapes, the room a tea light needs, the checks and the file formats. The files in `web/` are described in [docs/object-files.md](../../docs/object-files.md).
