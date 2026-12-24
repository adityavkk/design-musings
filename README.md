# Design musings

Small objects, drawn by programs, printed and lit.

**Explore them at [adityavkk.github.io/design-musings](https://adityavkk.github.io/design-musings/).** Point at a cell to stand a lamp up, press a lamp to switch its light, or turn the lights of the whole site off.

## What is here

| Folder | What it holds |
| --- | --- |
| [`3d-models/`](3d-models) | Things to print. |
| [`3d-models/december-lanterns`](3d-models/december-lanterns) | Twelve little lanterns, drawn closely after Annie Tang's December Advent set. |
| `assets/` | Styles, type and drawing code of the site. |
| `tools/` | Small scripts that prepare the drawings. |

New paper lamps with their print files are on the way.

## How the site works

The repository is the site. There is no build step: GitHub Pages serves the files as they are. To look at it on your own computer, run `python3 -m http.server` in this folder and open the address it prints.

The line drawings are not pictures. Every object is cut into its print layers, and the page draws the outlines of those layers. From above they look like the growth rings of a cell, from the side like the lamp.

The lines around the lit lamps on the cover are real light: each one joins the spots on the table that get equally much of it. One lamp alone makes circles. Where the light of two lamps meets, their lines run together.

## Type

The site is set in [Piazzolla](https://github.com/huertatipografica/piazzolla) (SIL Open Font License) and [Go Mono](https://go.dev/blog/go-fonts) (BSD licence). Their licences are in [`assets/fonts`](assets/fonts).
