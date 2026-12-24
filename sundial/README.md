# A sundial for one place

A 3D-printable pocket sundial calculated for a single latitude, needing no compass. Turn it in the sun until the pin's shadow points at today's date, and read the hour from the ring at its tip.

The page at [adityavkk.github.io/design-musings/sundial](https://adityavkk.github.io/design-musings/sundial/) draws the dial for your town, simulates the shadow across the day and year, and generates print files in your browser.

## Print files

`3d-models/` holds folders for Oslo, London, New York, Kyoto, Mumbai, Singapore, São Paulo and Sydney. Only latitude matters, so any town within about two degrees of yours will work. For other latitudes, generate the files on the page.

| File | Colour | What it is |
| --- | --- | --- |
| `plate.stl` | white | The plate, 88 mm across and 4 mm thick, about 33 g. |
| `lines.stl` | black | The rings, dates and numbers, 0.4 mm thick, sitting on top of the plate. |
| `pin.stl` | black | The pin, 5 to 9 mm tall. Use a brim, as its foot is only 2.4 mm wide. |
| `one-colour.stl` | both | Plate and lines in one piece for a single-nozzle printer. Swap to black after layer 20, at 4.0 mm. |

Print in PLA with a 0.4 mm nozzle, no supports, and every layer at 0.2 mm including the first. Units are millimetres. Nobody has printed one yet.

## How it works

The angle around the pin marks the date, and the distance from the pin is the length of the shadow. Because the sun's height in the sky depends on date, hour and latitude, each hour traces a closed ring around the pin specific to one latitude.

The dial uses old Japanese seasonal hours, splitting dawn to dusk into six equal parts that stretch in summer and shrink in winter. The first ring is one hour from noon, the broad ring is two, and the thin rings mark halves and quarters. For about an hour around noon the shadow's tip falls inside the black centre. Letters on the rim mark the months, and 72 ticks mark the five-day seasons of the old almanacs.

## The code

| File | What it does |
| --- | --- |
| `dial.js` | Sun, shadow, dial drawing and solid geometry. Needs no browser. |
| `letters.js`, `solid.js` | Dial lettering and converting outlines into solids. |
| `sky.js` | Sun position for a place and time. |
| `draw.js`, `page.js`, `now.js` | The sundial page and the live mini dial on the front page. |
| `places.js`, `seasons.json` | Town list and names of the 72 seasons. |
| `build.mjs` | Writes the print files, 3D viewer data and drawings. |
| `check.py` | Checks the print files: closed meshes, flat on the bed, line and gap widths, ring positions. |

```
node build.mjs             write all files again
node build.mjs --check     try every half degree of latitude, write nothing
uv run --script check.py   measure the files
```
