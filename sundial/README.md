# A sundial for one place

A pocket sundial for a 3D printer, calculated for one latitude. You turn it in the sun until the shadow of the pin points at today's date, and the ring at the end of the shadow is the hour. It needs no compass.

The page at [adityavkk.github.io/design-musings/sundial](https://adityavkk.github.io/design-musings/sundial/) draws the dial for your town, lets the sun go round it, and makes the print files in your browser.

## Print files

`3d-models/` has a folder for Oslo, London, New York, Kyoto, Mumbai, Singapore, São Paulo and Sydney. Only the latitude counts, so one of them will do if you live within about two degrees of it. For any other place, get the files from the page.

| File | Colour | What it is |
| --- | --- | --- |
| `plate.stl` | white | The plate, 88 mm from side to side and 4 mm thick. About 33 g. |
| `lines.stl` | black | The rings, dates and numbers, 0.4 mm thick. They sit on top of the plate. |
| `pin.stl` | black | The pin, 5 to 9 mm tall. Print it with a brim, its foot is only 2.4 mm wide. |
| `one-colour.stl` | both | Plate and lines in one piece, for a printer with one nozzle. Change to black after layer 20, at 4.0 mm. |

PLA, a 0.4 mm nozzle, no supports, and every layer 0.2 mm high, the first one too. Units are millimetres. Nobody has printed one yet.

## How it works

The direction around the pin is the time of year, and the distance from the pin is the length of the shadow. The higher the sun, the shorter the shadow, and how high it stands depends on the date, the hour and the latitude. So every hour becomes a closed line around the pin, and every latitude gets its own set.

The hours are those of old Japan, six from dawn to dusk, so they are longer in summer than in winter. The first ring is one of these hours from noon, the broad one is two, and the others are halves and quarters. For about an hour on either side of noon the end of the shadow hides in the black middle. The letters on the rim are the months, and the 72 ticks are the small seasons of the old almanacs, five days each.

## The code

| File | What it does |
| --- | --- |
| `dial.js` | The sun, the shadow, the drawing of the dial and its solid parts. Nothing in it needs a browser. |
| `letters.js`, `solid.js` | The letters on the dial, and the step from outlines to solids. |
| `sky.js` | Where the sun stands over a place at a given time. |
| `draw.js`, `page.js`, `now.js` | The page, and the small live dial on the front page of the site. |
| `places.js`, `seasons.json` | The towns, and the names of the 72 seasons. |
| `build.mjs` | Writes the print files, the files of the 3D view and the drawing. |
| `check.py` | Measures the print files: closed, flat on the bed, lines and gaps wide enough, rings in the right place. |

```
node build.mjs             write all files again
node build.mjs --check     try every half degree of latitude, write nothing
uv run --script check.py   measure the files
```
