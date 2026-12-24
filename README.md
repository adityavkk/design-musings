# Design musings

Small objects I design for a 3D printer, plus lamps I like. Mostly lamps so far.

The live site is at [adityavkk.github.io/design-musings](https://adityavkk.github.io/design-musings/). You can light the lamps, inspect the 3D models, take them apart, step through their print layers, or switch off the lights for the whole site.

![Small printed lamps standing together in the dark, all of them lit](lamps/japanese-lanterns/img/family-lit.webp)

This is a computer picture made from the print files. Nobody has printed the lamps yet.

## What is here

| Folder | What it holds |
| --- | --- |
| [`lamps/`](lamps) | Lamps I design and lamps I like. |
| [`lamps/japanese-lanterns/`](lamps/japanese-lanterns) | Small 3D-printable lanterns in the style of paper lamps. The print files live in [`3d-models/`](lamps/japanese-lanterns/3d-models), alongside the script that generates them. |
| [`lamps/japanese-lanterns/studies/`](lamps/japanese-lanterns/studies) | Twelve paper lanterns, the set I started with, drawn again. Models, steps and print files. |
| [`sundial/`](sundial) | A pocket sundial calculated for one latitude, with print files for eight cities and the script that makes one for yours. |
| [`assets/`](assets) | Styles, fonts and drawing code for the site. |
| [`tools/`](tools) | Small scripts that prepare the drawings and take the computer pictures. |
| [`docs/`](docs) | [How the object files are structured](docs/object-files.md). |

## How the site works

GitHub Pages serves this repository straight as static files, with no build step. To view it locally, run `python3 -m http.server` in this folder and open the address it prints.

Instead of static images, the site slices each object into print layers and draws their outlines. Looked at from above they show the stacked contours, and from the side you see the lamp. On the lantern pages, the viewer renders the actual print files layer by layer on the graphics card.

The lines around the lit lamps are calculated contours of equal brightness on the table. A single lamp produces circles, and where two lamps overlap their contours merge.

## Type

The site is set in [Piazzolla](https://github.com/huertatipografica/piazzolla) (SIL Open Font License) and [Go Mono](https://go.dev/blog/go-fonts) (BSD licence). Their licences are in [`assets/fonts`](assets/fonts).
