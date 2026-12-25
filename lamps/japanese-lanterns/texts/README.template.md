# 3D printable lamps

Here are {count} small lamps for a 3D printer, lit by a battery tea light. Each has a part that moves. The first twelve are plain paper lanterns, and the others start from something Japanese, like a bedside lamp, a river boat or a weather doll. You can turn them, take them apart and look at their layers at [adityavkk.github.io/design-musings/lamps/japanese-lanterns]({site}).

They draw on Japanese paper lanterns, Isamu Noguchi's Akari lamps and Annie Tang's printed lanterns. The first twelve began as copies of Tang's [December set]({tang}). Those files are for sale, so I drew every lantern again, with outlines, feet and handles of my own. The page shows [the copies](#after-annie-tang) too, and the [credits](credits) name many more makers.

![The first twelve on one table in the dark, lit](img/twelve-lit.webp)

![The others on one table in the dark, lit](img/family-lit.webp)

These are computer pictures. They are made from the print files by [`tools/picture.py`](../../tools/picture.py), which needs Blender.

| Lamp | What it does | Height | White | Black | Time |
| --- | --- | --- | --- | --- | --- |
{rows}

## Print them

- White and black PLA, 0.4 mm nozzle, 0.2 mm layers, 0.42 mm line width, a 2 mm brim and no supports. A few tall parts stand on very little and need a wider brim, and their notes say how wide.
- The STL files are in [`3d-models/`](3d-models), one folder per lamp. Files starting with `bed` pack a lamp's parts onto as few plates as possible, white and black separately, and each part is also saved on its own, the right way up for printing. Units are millimetres.
- Glowing walls are 0.84 mm (two lines). Use the Arachne wall generator, which widens the two lines slightly on leaning walls, whereas Classic fills the gap with a thin extra line that would probably show when lit. Slow outer walls, around 30 mm/s, glow more evenly.
- Use a battery tea light up to 39 mm wide and 42 mm tall, flame included. Never use a candle, as PLA softens around 55 °C and can burn. Pick one with a screw-down battery door and keep it away from small children, since swallowed button batteries are dangerous.
- Nobody has printed these yet. The build script checks every layer for overhangs, thin walls, clearances and balance, and PrusaSlicer slices every bed without repairs. Grams and hours in the table are its estimates, at 15% infill or at full infill where the notes for a lamp ask for it. It still warns about {hard}. Some of them have thin parts that break easily, others have tops that close in mid-air. It raises no warnings on the rest, and the quickest of those is the {first}, so start there.

## After Annie Tang

Twelve more lamps on the page are drawn from photos of Annie Tang's [December set]({tang}). The designs are Tang's, and my models follow them closely. Their print files are for sale at [Tangent Objects]({tang}), so mine aren't in this repository.

![The twelve copies on one table in the dark, lit](img/december-lit.webp)

They are {copies}. The picture is a computer picture, and nobody has printed the copies yet. `december.json` holds the outlines that the page draws, sliced at 32 heights per lamp.

## Lamp by lamp

{each}

## Change them

Each lamp is a short Python file in [`designs/`](designs) with its dimensions at the top, paired with a text file in [`texts/`](texts). The page shows the short steps (`brief`), and the long ones (`steps`) are here. You will need [uv](https://docs.astral.sh/uv/).

```
uv run build.py                 draw all lamps, check them and write their files
uv run build.py ariake          only this one
uv run build.py --check         look for problems, write nothing
uv run python -m lampkit.preview ariake ariake.png    a quick picture from six sides
uv run pytest -n auto           all checks
uv run python -m lampkit.slicer    slice every bed with PrusaSlicer, for the hours, grams and warnings
uv run python ../../tools/rings.py .    write the line drawings again
uv run page.py                  write the pages and their README files again
```

`lampkit/` holds what the lamps share: shapes, the room a tea light needs, the checks and the file formats. The files in `web/` are described in [docs/object-files.md](../../docs/object-files.md).
