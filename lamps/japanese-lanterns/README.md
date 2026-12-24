# Japanese lanterns

Thirteen small lamps for a 3D printer, lit by a battery tea light. Each starts from something Japanese, like a bedside lamp, a river boat or a weather doll, and each has a part that moves. You can turn them, take them apart and look at their layers at [adityavkk.github.io/design-musings/lamps/japanese-lanterns](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/).

Inspired by Japanese paper lanterns, Isamu Noguchi's Akari lamps, and the other makers in the [credits](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#credits). They grew out of [twelve studies](studies).

| Lamp | What it does | Height | White | Black |
| --- | --- | --- | --- | --- |
| [Four Moons](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#ariake) 有明 | A white lamp in a black sleeve with four moons cut into it, one for each side. | 84 mm | 19 g | 28 g |
| [Ground Cherry](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#hozuki) 鬼灯 | A black husk reduced to its veins, with a glowing berry inside. | 107 mm | 6 g | 28 g |
| [Plum Year](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#bonbori) 雪洞 | A six-sided shade with a plum branch that changes season by season as you turn it. | 124 mm | 14 g | 26 g |
| [Snow Rabbit](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#usagi) 雪うさぎ | A snow rabbit on a black tray, with leaves for ears. One of them turns. | 69 mm | 16 g | 26 g |
| [Two Blinds](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#sudare) 簾 | Two crossed reed blinds over a white tube. A slight twist sends three pools of light climbing the sides. | 118 mm | 18 g | 38 g |
| [Fair Weather](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#teru) てるてる坊主 | A weather doll that only gets its eyes once the sun has come out. | 92 mm | 15 g | 5 g |
| [Snow Viewing](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#yukimi) 雪見 | A garden lantern with snow on its roof. The snow is the lampshade. | 73 mm | 35 g | 28 g |
| [Pocket Lantern](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#odawara) 小田原提灯 | A round black box, 47 mm high. Pull it apart and it is a lantern. | 125 mm | 22 g | 25 g |
| [Puffer](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#fugu) ふぐ提灯 | A puffer fish made from a round lantern, loose in its ring so that you can tilt it. | 75 mm | 29 g | 4 g |
| [Firefly Bell](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#hotaru) 蛍袋 | A white bellflower on a bent stem. Touch it and it nods. | 124 mm | 12 g | 20 g |
| [Evening Shower](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#kumo) 夕立 | A white cloud that stands on its own rain. | 109 mm | 14 g | 24 g |
| [Goldfish](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#kingyo) 金魚 | A plain white bowl. Switch the light on and goldfish swim round its wall. | 65 mm | 24 g | 14 g |
| [Evening Boat](https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/#yakata) 屋形船 | A pleasure boat with lit windows. It floats level in a bowl of water. | 59 mm | 8 g | 40 g |

## Print them

- White and black PLA, 0.4 mm nozzle, 0.2 mm layers, 0.42 mm line width. No supports, no brim unless your bed needs one.
- The STL files are in [`3d-models/`](3d-models), one folder per lamp. The files that start with `bed` pack all parts of a lamp onto as few beds as possible, white and black apart, and each part is also saved on its own, the right way up for printing. Units are millimetres.
- Glowing walls are 0.84 mm (two lines). Check in your slicer that they slice as two lines with nothing between them. Slow outer walls, about 30 mm/s, glow more evenly.
- Use a battery tea light up to 39 mm wide. Never use a candle, as PLA softens around 55 °C and can burn. Pick one with a screw-down battery door and keep it away from small children, since swallowed button batteries are dangerous.
- Nobody has printed these yet. The build script checks every layer for overhangs, thin walls, clearances and balance, though real printers can still catch issues software misses, so start with one lamp.

## Lamp by lamp

### Four Moons

Files: [`3d-models/ariake`](3d-models/ariake). Hide the seams of the paper box and cover in a corner. The paper box is the tallest part and takes longest to print. Nothing bridges and no slope goes past 45 degrees. The only tricky spot is the tips of the crescent, where a layer steps out by 0.5 mm and comes out slightly rounded.

1. Press the two halves of the cover together so the moons line up, with a drop of glue in each corner.
2. Set the light in the foot, with its switch over the hole underneath.
3. Hold the paper box with its corners over the four lugs, lower it over the light and give it an eighth of a turn.
4. Slide the cover over the paper box either way up, or set the lamp on top of it.

### Ground Cherry

Files: [`3d-models/hozuki`](3d-models/hozuki). The husk takes longest because one layer can have up to forty separate dots, so use dry filament and slow down near the thin tip. Its veins stay within about 50 degrees of vertical. Inside the berry, ten fins carry the flat crown across gaps up to 8 mm wide, meeting in an 11 mm star. Cool it well, as the hidden underside may come out rough. Put the berry’s seam at the back.

1. Stand the light in the foot, with its switch over the hole underneath.
2. Put the berry over the low ring around the light.
3. Lower the husk until its five notches seat on the five teeth around the foot. It fits in five positions.
4. Nothing needs glue. To lift the husk off, hold its tip between two fingers.

### Plum Year

Files: [`3d-models/bonbori`](3d-models/bonbori). The shade takes the longest. Put its seam on a corner and slow down the outer walls. The branch drawing is one or two lines thicker than the surrounding wall, so it reads as a faint watermark, softer than in the preview here. How sharp it looks depends on your white filament. Slopes top out around 45 degrees at the top of the post and beneath the drawing lines. The longest bridge is 10 mm, hidden under the stand’s foot, and the thin post needs at least ten seconds of cooling per layer.

1. Push the tray onto the six-sided pin of the stand, with a drop of glue.
2. Put a little glue in the groove of the rim and press it onto the wide edge of the shade.
3. Switch the light on and set it in the round cup of the tray.
4. Lower the shade over the light and turn it until it settles in line with the foot.

### Snow Rabbit

Files: [`3d-models/usagi`](3d-models/usagi). The snow body takes longest and prints open side down, seam at the tail. Give the nearly flat top plenty of cooling. Internal arches leaning 52 degrees carry it across bridges up to 5 mm, so expect a rough inside. The leaves print on their long inner edge to keep the stems strong. They hold by friction, so they may need light sanding or a wrap of tape.

1. Press the two berries into the round holes in the face, plug first.
2. Push the leaves into the two holes on top, without glue. The raised one goes on the rabbit’s left.
3. Switch the light on and stand it in the ring on the tray.
4. Lower the rabbit over the light until it sits around the low line on the tray. Lift it by its body later, because the ears come off.

### Two Blinds

Files: [`3d-models/sudare`](3d-models/sudare). Each layer of the blinds is about fifty separate dots, so they print slowly, and dry filament helps keep stringing out of the gaps. Hide the white tube’s seam behind one of the reeds. No slope goes past 45 degrees (at the edge of the foot), and the longest bridge is about 2 mm between reeds. The bottom tips of the outer blind hang free for 4 mm, so handle them gently.

1. Lower the tea light into the stand, with its switch over the hole in the foot.
2. Put the outer blind over the inner one. Its ring rests on top.
3. Slide the white tube down the middle and press it into the stand.
4. Carry the lamp by its foot. To get at the light, hold the foot, pull the roof up and turn the stand over.

### Fair Weather

Files: [`3d-models/teru`](3d-models/teru). The cloth prints standing on its hem and takes by far the longest, so tuck its seam into a fold at the back. The steepest visible overhang is about 52 degrees under the chin, with an 11 mm bridge hidden inside the top of the head. The cord ends are 2 mm rods printed at a slant, so handle them gently. The beads are small enough to swallow, so keep this lamp away from small children.

1. Press the loop into the slot on top of the head with a drop of glue.
2. Hold the cord in front of the neck, flex the ring open slightly and push it on until it closes at the back.
3. Press the two eye beads onto the ends of the cord for storage.
4. Set the light in the foot, with its switch over the hole, and lower the doll over it.
5. To hang the lamp, twist the foot an eighth of a turn so it catches inside the cloth.

### Snow Viewing

Files: [`3d-models/yukimi`](3d-models/yukimi). The snow is the slowest part. Put its seam on a corner at the back and cool the top well, because it bridges up to 11 mm between the walls inside. The steepest slope is 49 degrees from upright. The feet and the six posts of the roof are thin and come last, so give each of their layers time to cool. The posts are about 2 mm thick and 15 mm long. Be careful when you take the roof off the bed.

1. Stand the white ring of windows in the body, with its six small corners up.
2. Put a little glue on the feet and the inner sides of the six posts. Lower the roof over the ring until the posts stand on the corners of the body.
3. Switch the light on and lower it through the roof into the body. Through the hole underneath you reach its switch, and you can push the light out again.
4. Set the snow on the roof. It drops over the six corners of the ring and fits in six positions.

### Pocket Lantern

Files: [`3d-models/odawara`](3d-models/odawara). Put the seams of all the white rings in one line and file them flat, because the rings slide inside each other with very little room. The lid is the heaviest part, 11.5 g. No slope is steeper than 48 degrees from upright, and nothing has to be bridged. Whether the rings hold depends on your printer more than for any other lamp here. If all the gaps come out 0.1 mm too small, the open lantern is 6 mm shorter. If they come out much wider than planned, it sinks shut.

1. Stand the middle ring on its skirt. Drop an inner ring, an outer ring and a rim over it, with the narrow ends up and the flat face of the rim up.
2. Add the other three the other way round, the rim first.
3. Lift the middle ring from inside until it stops, and glue the collar into its end.
4. Glue the foot and the lid onto the two rims. Keep the glue away from the rings.
5. Stand the light in the base and screw the lantern onto it. If you want to carry it closed, tie a loop of elastic cord through the hole in the lid, because the box has no catch.

### Puffer

Files: [`3d-models/fugu`](3d-models/fugu). The fish body is the slowest part and prints upright on its 13 mm tail, so use a brim and slow down the outer walls. Place the seam on the side with the large opening, which ends up underneath. The steepest wall leans 55 degrees inside near the mouth, and an 8 mm bridge along the front edge of the opening may sag slightly.

1. Glue the mouth into its hole and the eyes into their rims, each with its small hole at the upper left. When the light is on, that hole is the spark in the eye.
2. Slide the black back piece into its groove, straight from behind, until its front tip goes under the paper.
3. Glue the tabs of the side fins into their slots, with the blades pointing back.
4. Lay the belly in the ring, flat side up and with its short straight edge to the front, and stand the light on it.
5. Lower the fish over the light until it settles.

### Firefly Bell

Files: [`3d-models/hotaru`](3d-models/hotaru). The bell is the slowest part. It stands 80 mm tall on a ring only 16 mm wide, so give it a brim, and put its seam on one of the five ribs. The steepest slope is 49 degrees from upright, at the shoulder. The tips of its lobes come last and are small, so let the printer slow down there. The longest bridge is 7 mm, out of sight inside the calyx.

1. Glue the calyx onto the bell. Its five-sided plug goes into the hole, and its points lie between the ribs.
2. Slide the ball of the stem into the keyhole of the calyx and let the bell sink until it hangs. The stem must come down between two lobes. If it does not, turn the bell round.
3. Set the light in the dish, with its switch over the hole.
4. Push the foot of the stem into the slot in the lip of the dish. To reach the light later, lift the whole flower out again.

### Evening Shower

Files: [`3d-models/kumo`](3d-models/kumo). The cloud is the slowest part. Put its seam in a fold at the back. Most of it leans less than 57 degrees from upright, but the left shoulders of the swellings reach about 60 to 65, so cool them well. The longest bridge is about 4 mm. The rain prints lying down, on strokes only 1.3 mm wide, so give it a brim. It is also the part to be careful with. It carries the cloud easily, but a fall can break a stroke.

1. Glue the upper edge of the rain into the slot under the belly.
2. Put a little glue into the four slots of the puddle and slide the long strokes in along their slant, until they stand on the bottom of the slots. Hold the rain upright until the glue has set.
3. Stand the light in the ring on the belly, with its switch over one of the two openings underneath.
4. Set the cloud on the belly.

### Goldfish

Files: [`3d-models/kingyo`](3d-models/kingyo). The rim is the slow part. It prints upside down, 54 mm tall, and its thin leaves need at least ten seconds a layer to cool. Let the seam of the bowl run straight up one side and call that side the back. The steepest slopes are about 52 degrees from upright, and nothing has to be bridged.

1. Stand the light in the ring on the floor of the bowl, with its switch over the hole.
2. Lower the rim onto the bowl, fish first. It needs no glue.
3. Hold the bowl with one hand, put a finger of the other on the lily pad and turn the rim clockwise, the way the fish are facing.

### Evening Boat

Files: [`3d-models/yakata`](3d-models/yakata). Print the hull upright as it floats, using three walls to keep water out and putting the seam at the stern. It is the slowest part, with slopes up to about 50 degrees and a bridge just over 10 mm hidden under the foredeck. The roof prints standing on its long edge, 55 mm tall on a 1.3 mm base, so give it a brim.

1. Float the empty hull in a bowl for an hour. If it lets water in, brush the inside with clear varnish and let it dry.
2. Stand the paper box and the four window walls on a table, wide band down. Glue the walls to the box, end walls first, with the side that lay on the print bed against the paper.
3. Put a little glue on the ledges at both ends of the opening in the deck, and lower the cabin in.
4. Switch the light on and set it on the floor of the hull, between the two low curved ribs.
5. Lay the roof on with its longer overhang towards the bow. Its four tabs drop into the corners of the cabin.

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
