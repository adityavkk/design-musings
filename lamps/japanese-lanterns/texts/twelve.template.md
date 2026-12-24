# Twelve paper lanterns

{count} small paper lanterns for a 3D printer, lit by a battery tea light. This is the set I started with, and these are the plainest lamps here, thin white shades over one light each. You can turn them, take them apart and look at their layers at [adityavkk.github.io/design-musings/lamps/japanese-lanterns/studies]({site}).

Inspired by Japanese paper lanterns, Isamu Noguchi's Akari lamps and Annie Tang's printed lanterns. My first twelve followed the shapes of Tang's [December set](https://tangentobjects.com/products/3d-print-files-december-advent). Those files are for sale, so I drew every lantern again, with outlines, feet and handles of my own. If you want the originals, buy them there. The [credits](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#credits) name many more makers, and the [Japanese lanterns](..) in the parent folder grew out of these.

![All twelve on one table in the dark, lit](../img/twelve-lit.webp)

This is a computer picture. It is made from the print files by [`tools/picture.py`](../../../tools/picture.py), which needs Blender.

| Lantern | What it does | Height | White | Black | Time |
| --- | --- | --- | --- | --- | --- |
{rows}

## Print them

Print them like [the others](../README.md#print-them): white and black PLA, 0.4 mm nozzle, 0.2 mm layers, a 2 mm brim and no supports. The STL files are in [`3d-models/`](3d-models), one folder per lantern. Use a battery tea light up to 39 mm wide and 42 mm tall, flame included, and never a candle, as PLA softens around 55 °C and can burn.

Nobody has printed these yet. PrusaSlicer slices every bed without repairs, and the grams and hours in the table are its estimates, at 15% infill or at full infill where the notes for a lantern ask for it. Its only warning is about the Pleated Dome, because the black hub hardly touches the bed while it prints. Leave that lantern for later and start with the Pebble, which takes a little over two hours.

## Lantern by lantern

{each}

## Change them

The Python files are in [`../designs/`](../designs) and the texts in [`../texts/`](../texts). `uv run build.py drum`, run from the parent folder, draws one of them again.
