# Design musings

Small objects, and the ideas they start from. Lamps first.

**Explore them at [adityavkk.github.io/design-musings](https://adityavkk.github.io/design-musings/).** Point at a lamp to light it, open one to turn it, take it apart and watch it print, or turn off the lights of the whole site.

## What is here

| Folder | What it holds |
| --- | --- |
| [`lamps/`](lamps) | Lamps I design, and lamps I like. |
| [`lamps/japanese-lanterns/`](lamps/japanese-lanterns) | Small paper-like lanterns for a 3D printer. The print files are in its [`3d-models/`](lamps/japanese-lanterns/3d-models) folder, next to the program that draws them. |
| [`assets/`](assets) | Styles, type and drawing code of the site. |
| [`tools/`](tools) | Small scripts that prepare the drawings. |
| [`docs/`](docs) | [How the object files are built up](docs/object-files.md). |

## How the site works

The repository is the site. There is no build step: GitHub Pages serves the files as they are. To look at it on your own computer, run `python3 -m http.server` in this folder and open the address it prints.

The drawings are not pictures. Every object is cut into its print layers, and the page draws the outlines of those layers. From above they look like the growth rings of a cell, from the side like the lamp. The viewer on the lantern pages engraves the real print files, line by line, on the graphics card.

The lines around the lit lamps are real light: each one joins the spots on the table that get equally much of it. One lamp alone makes circles. Where the light of two lamps meets, their lines run together.

## Type

The site is set in [Piazzolla](https://github.com/huertatipografica/piazzolla) (SIL Open Font License) and [Go Mono](https://go.dev/blog/go-fonts) (BSD licence). Their licences are in [`assets/fonts`](assets/fonts).
