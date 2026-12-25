# A sundial for one place

A pocket sundial to print, calculated for one latitude. It needs no compass. You turn it in the sun until the shadow of its pin points at today's date, and the ring at the tip of the shadow is the hour.

The page at [adityavkk.github.io/design-musings/sundial](https://adityavkk.github.io/design-musings/sundial/) draws the dial for your town, lets a day or a year pass over it, and makes the print files in your browser.

![The dial for New York in low sun, with the shadow of its pin pointing at late April](img/share.jpg)

This is a computer picture. It is made from the print files, with the sun where it stands on a morning in late April.

## How to read it

Set the dial on a level surface in the sun. Letters around the rim mark the months, dots mark the first of each month, and the ticks are five days apart. Turn the dial until the shadow of the pin points at today's date. The ring where the tip of the shadow disappears into the black line is the hour.

The black centre is noon. The first ring is one old hour from noon, and the broad ring is two. The other thin rings mark halves and quarters. The same ring counts before noon in the morning and after noon in the afternoon.

For about an hour on either side of noon the tip of the shadow falls inside the black centre, so the dial works best in the morning and in the late afternoon.

You don't need a compass, because the angle around the pin is the date and the distance from the pin is the length of the shadow. How high the sun stands depends on the date, the hour and the latitude, so each hour has a ring that fits only one latitude. Far from the equator the outer rings are open on the winter side, because the sun is too low at that hour and the shadow would run off the plate. In the far north the winter sun is too low for every ring.

## Print files

`3d-models/` holds folders for Oslo, London, New York, Kyoto, Mumbai, Singapore, São Paulo and Sydney. Only the latitude counts, so a town within about two degrees of yours will do. At two degrees the broad ring is about 5 minutes out, and the first ring 15 to 40 minutes in midwinter. For other latitudes, get the files from the page or from `node build.mjs`, see below.

| File | Colour | What it is |
| --- | --- | --- |
| `plate.stl` | white | The plate, 88 mm across and 4 mm thick, about 33 g. |
| `lines.stl` | black | The rings, dates and letters, 0.4 mm thick, on top of the plate. |
| `pin.stl` | black | The pin, 5 to 9 mm tall. |
| `one-colour.stl` | both | Plate and lines in one piece, for a printer with one nozzle. |

- Print in PLA with a 0.4 mm nozzle and no supports. Set every layer to 0.2 mm, the first one too, because the height of the pin is counted in layers.
- On a printer with two nozzles, load the plate and the lines together as one object. On a printer with one nozzle, use the single piece and change to black after layer 20, at 4.0 mm.
- The pin stands on a foot of 2.4 mm, so give it a brim. Print two or three at once, because they cool better that way and are easy to lose.
- Push the pin into its hole with the foot first, and check that it stands straight. You can push it out again through the hole underneath. To carry the dial, press the pin into the groove on the underside.
- Keep the pins away from small children.

PrusaSlicer slices every file without a warning. It estimates an hour and a half and 18 g at 15% infill for a dial, or about 33 g for a solid one. The units are millimetres. Nobody has printed one yet.

## The old hours

The rings show the hours that Japan used before clocks with hours of equal length. The time from dawn to dusk was divided into six equal parts, so an hour was longer in summer than in winter. In New York one would last 165 minutes in June and 105 in December. Japan changed to hours of equal length on 1 January 1873.

Bells struck six at dawn, then five and four, nine at noon, then eight and seven, and six again at dusk. The black centre of the dial is nine. The first ring is four in the morning or eight in the afternoon, and the broad ring is five or seven.

Dawn and dusk follow the [Kansei calendar](https://eco.mtk.nao.ac.jp/koyomi/wiki/C7F6CCC02FCCEBCCC0A4C8C6FCCAEB.html) of 1798, which puts them where the sun is 7.36 degrees below the horizon. North of about 59 degrees the sun doesn't go down that far in midsummer, so from about 57 degrees on I count dusk a little earlier.

## The seventy-two seasons

Old almanacs divided the year into seventy-two seasons of about five days, each named after something that happens then. Every tick on the rim is the first day of one.

<details>
<summary>See all seventy-two</summary>

The dates are for Japan, and they move by a day at most. The names are from the calendar of 1755, as listed by the [National Astronomical Observatory of Japan](https://eco.mtk.nao.ac.jp/koyomi/wiki/B5A8C0E12FBCB7BDBDC6F3B8F5.html).

| Begins on | Season | Japanese name |
| --- | --- | --- |
| 4 February | East wind melts the ice | 東風解凍 |
| 9 February | Bush warblers sing sweetly | 黄鶯睍睆 |
| 14 February | Fish come up through the ice | 魚上氷 |
| 19 February | The earth grows damp and stirs | 土脉潤起 |
| 24 February | Haze begins to trail | 霞始靆 |
| 1 March | Grasses and trees put out buds | 草木萌動 |
| 6 March | Hidden insects open their doors | 蟄虫啓戸 |
| 11 March | Peach blossoms begin to smile | 桃始笑 |
| 16 March | Cabbage caterpillars turn into butterflies | 菜虫化蝶 |
| 21 March | Sparrows begin to nest | 雀始巣 |
| 26 March | Cherry blossoms begin to open | 桜始開 |
| 31 March | Thunder lets out its voice | 雷乃発声 |
| 5 April | Swallows arrive | 玄鳥至 |
| 10 April | Wild geese head north | 鴻雁北 |
| 15 April | Rainbows begin to appear | 虹始見 |
| 20 April | Reeds begin to sprout | 葭始生 |
| 25 April | Frost stops and seedlings come up | 霜止出苗 |
| 30 April | Tree peonies bloom | 牡丹華 |
| 6 May | Frogs begin to call | 蛙始鳴 |
| 11 May | Earthworms come out | 蚯蚓出 |
| 16 May | Bamboo shoots come up | 竹笋生 |
| 21 May | Silkworms wake and eat mulberry leaves | 蚕起食桑 |
| 26 May | Safflowers flourish | 紅花栄 |
| 1 June | Wheat reaches its autumn | 麦秋至 |
| 6 June | Praying mantises are born | 蟷螂生 |
| 11 June | Rotting grass turns into fireflies | 腐草為蛍 |
| 16 June | Plums grow yellow | 梅子黄 |
| 21 June | Self-heal withers away | 乃東枯 |
| 27 June | Irises flower | 菖蒲華 |
| 2 July | Crow-dipper comes up | 半夏生 |
| 7 July | Warm winds arrive | 温風至 |
| 12 July | Lotus flowers begin to open | 蓮始開 |
| 18 July | Hawks learn their skills | 鷹乃学習 |
| 23 July | Paulownia trees begin to form flowers | 桐始結花 |
| 28 July | The earth is damp, the heat sultry | 土潤溽暑 |
| 2 August | Heavy rain falls now and then | 大雨時行 |
| 8 August | Cool winds arrive | 涼風至 |
| 13 August | Evening cicadas call | 寒蝉鳴 |
| 18 August | Thick mist rises and sinks | 蒙霧升降 |
| 23 August | Cotton bolls open | 綿柎開 |
| 28 August | Heaven and earth begin to cool | 天地始粛 |
| 3 September | The grain ripens | 禾乃登 |
| 8 September | Dew on the grass is white | 草露白 |
| 13 September | Wagtails call | 鶺鴒鳴 |
| 18 September | Swallows depart | 玄鳥去 |
| 23 September | Thunder puts away its voice | 雷乃収声 |
| 28 September | Insects hide and close their doors | 蟄虫坏戸 |
| 3 October | Water begins to dry up | 水始涸 |
| 8 October | Wild geese come back | 鴻雁来 |
| 13 October | Chrysanthemums open | 菊花開 |
| 18 October | Crickets are at the door | 蟋蟀在戸 |
| 24 October | Frost begins to fall | 霜始降 |
| 29 October | Light showers fall now and then | 霎時施 |
| 3 November | Maple and ivy turn yellow | 楓蔦黄 |
| 8 November | Camellias begin to open | 山茶始開 |
| 13 November | The ground begins to freeze | 地始凍 |
| 17 November | The narcissus is fragrant | 金盞香 |
| 22 November | Rainbows hide and are not seen | 虹蔵不見 |
| 27 November | North wind sweeps the leaves away | 朔風払葉 |
| 2 December | Tachibana fruit begins to yellow | 橘始黄 |
| 7 December | The sky closes and winter comes | 閉塞成冬 |
| 12 December | Bears shut themselves in their dens | 熊蟄穴 |
| 17 December | Salmon gather in shoals | 鱖魚群 |
| 22 December | Self-heal comes up | 乃東生 |
| 27 December | Great deer shed their antlers | 麋角解 |
| 1 January | Under the snow, wheat comes up | 雪下出麦 |
| 6 January | Water dropwort flourishes | 芹乃栄 |
| 10 January | Water stirs in the frozen springs | 水泉動 |
| 15 January | Cock pheasants begin to call | 雉始雊 |
| 20 January | Butterbur comes into flower | 款冬華 |
| 25 January | Marsh water freezes thick and hard | 水沢腹堅 |
| 30 January | Hens begin to lay | 鶏始乳 |

</details>

## The paper sundials

A Japanese [travel guide of 1820](https://www.city.shinagawa.tokyo.jp/historyhp/event/homemuseum/1009728.html) has a sundial of paper that also worked without a compass. You folded up the paper strip for the month, held the page level and turned it towards the sun. The length of the shadow gave the hour, with the same marks for morning and afternoon. The museum in Shinagawa offers this dial as a paper kit. The German doctor Philipp Franz von Siebold, who travelled to Edo in 1826, [noticed such dials](https://archive.org/details/b29352411_0001/page/61/mode/1up) in the travel guides.

In the guides the months stand side by side as columns, and the lines of the hours run across them in steps. I bent the row of months into a circle around the pin, and the steps became rings.

## How accurate it is

The calculation is right to about a minute, and I checked it against two programs by astronomers. The print files were tested in simulated sunlight. A reading depends mostly on a level table and your eye.

In a simulation with the table one degree off level and the dial turned two degrees off, half of the readings in the morning and the late afternoon were within five minutes, and nineteen in twenty were within fifteen. Closer to noon the errors were ten to twenty minutes. In your hand the dial is two or three times less accurate, so set it down.

## The code

| File | What it does |
| --- | --- |
| `dial.js` | Sun, shadow, dial drawing and solid geometry. Needs no browser. |
| `letters.js`, `solid.js` | Dial lettering and converting outlines into solids. |
| `sky.js` | Sun position for a place and time. |
| `draw.js`, `page.js` | The sundial page. |
| `places.js` | The list of towns. |
| `build.mjs` | Writes the print files, 3D viewer data and drawings. |
| `check.py` | Checks the print files: closed meshes, flat on the bed, line and gap widths, ring positions. |

```
node build.mjs             write all files again
node build.mjs 20.7        write the print files for 20.7 degrees north into 3d-models/20.7; south is negative
node build.mjs --check     try every half degree of latitude, write nothing
uv run --script check.py   measure the files
```
