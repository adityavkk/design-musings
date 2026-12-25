# The files the pages draw from

Every object on the site is drawn in the browser from two files that its program writes next to the print files.

```
<project>/3d-models/<object>/<part>.stl      print files, each part lying the right way up on the bed, in millimetres
<project>/3d-models/<object>/bed-white.stl   all white parts of one object on one bed (the same for black)
<project>/3d-models/<object>/fit-test.stl    for some objects, a small print that shows whether two parts fit
<project>/web/<object>.json, .bin            the same parts, lightened, for the page
<project>/rings.json                         outlines of all objects of the project, for the line drawings
```

`web/<object>.json` describes an object. Lengths are millimetres. The object stands on z = 0 with its front towards negative y.

| Key | Meaning |
| --- | --- |
| `size`, `bounds` | width, depth and height, and the box around the finished object |
| `flame` | where the light sits |
| `stem` | which way the tea light points, from its foot to its flame, if it doesn’t stand upright: `[0, -1, 0]` lies with the flame to the front |
| `layer` | height of one printed layer |
| `parts[]` | one entry per printed part, stored the way it lies on the print bed |
| `parts[].colour` | `white` or `black` |
| `parts[].at` | byte offsets of its vertices and of its triangles in the `.bin` file |
| `parts[].vertices`, `triangles`, `index` | how many there are, and the bytes per index (2 or 4) |
| `parts[].places` | one 4 x 4 matrix per copy, by columns: from the print bed to its place in the finished object |
| `parts[].scatter` | black parts up to this many millimetres in front of it throw no shadow on it, because the light comes in from all sides. Missing where shadows are sharp |
| `parts[].explode` | one vector per copy: how far it moves when the object is taken apart |
| `moves[]` | what the finished object can do. `parts` turn by `turn` degrees around `axis` through `pivot` and shift by `shift`. `share` says how much of the move each part makes |
| `rings[]` | outlines of the finished object at even heights, lowest first. `z` is the height, and `paths` holds x and y in tenths of a millimetre. At one height the outermost outline comes last |
| `lines[]` | thin parts such as reeds, bars and veins. Each is one row: 1 for black or 0 for white, its radius, then x, y and z of every point, all in tenths of a millimetre. With radius 0 the points are the edge of a thin sheet, such as a leaf |

A vertex takes 12 bytes: x, y and z as signed 16-bit steps of 0.01 mm, two empty bytes, then the normal as three signed bytes and one empty byte. Everything is little-endian.

`rings.json` is a list with `key`, `name`, `japanese`, `size`, `flame`, `rings` and, where there are any, `lines` for each object. Each ring is one row: its height, 1 for black, 0 for white or 2 for pale parts that never glow, then x and y in tenths of a millimetre. `tools/rings.py` collects it from the `web` files. `december.json` in the folder of the lamps is the same for the twelve lamps after Annie Tang, with `by` in place of `japanese`.
