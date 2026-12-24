# Japanese lanterns

{count} small lamps for a 3D printer, lit by a battery tea light. Each starts from something Japanese, like a bedside lamp, a river boat or a weather doll, and each has a part that moves. You can turn them, take them apart and look at their layers at [adityavkk.github.io/design-musings/lamps/japanese-lanterns]({site}).

Inspired by Japanese paper lanterns, Isamu Noguchi's Akari lamps, and the other makers in the [credits]({site}#credits). They grew out of [twelve studies](studies).

| Lamp | What it does | Height | White | Black |
| --- | --- | --- | --- | --- |
{rows}

## Print them

- White and black PLA, 0.4 mm nozzle, 0.2 mm layers, 0.42 mm line width. No supports, no brim unless your bed needs one.
- The STL files are in [`3d-models/`](3d-models), one folder per lamp. The files that start with `bed` pack all parts of a lamp onto as few beds as possible, white and black apart, and each part is also saved on its own, the right way up for printing. Units are millimetres.
- Glowing walls are 0.84 mm (two lines). Check in your slicer that they slice as two lines with nothing between them. Slow outer walls, about 30 mm/s, glow more evenly.
- Use a battery tea light up to 39 mm wide. Never use a candle, as PLA softens around 55 °C and can burn. Pick one with a screw-down battery door and keep it away from small children, since swallowed button batteries are dangerous.
- Nobody has printed these yet. The build script checks every layer for overhangs, thin walls, clearances and balance, though real printers can still catch issues software misses, so start with one lamp.

## Lamp by lamp

{each}

## Change them

Each lamp is a short Python file in [`designs/`](designs) with its dimensions at the top, paired with a text file in [`texts/`](texts). You will need [uv](https://docs.astral.sh/uv/).

```
uv run build.py                 draw all lamps, check them and write their files
uv run build.py ariake          only this one
uv run build.py --check         look for problems, write nothing
uv run python -m lampkit.preview ariake ariake.png    a quick picture from six sides
uv run pytest -n auto           all checks
uv run page.py                  write index.html and this README again
```

`lampkit/` holds what the lamps share: shapes, the room a tea light needs, the checks and the file formats. The files in `web/` are described in [docs/object-files.md](../../docs/object-files.md).
