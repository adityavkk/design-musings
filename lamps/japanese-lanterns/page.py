"""Write the two pages, index.html and studies/index.html, and their README.md files from the texts and from the files
that build.py made.

    uv run page.py

Sizes, weights, hours, part names and file sizes come from the files, so the pages cannot disagree with them.
"""
import json
import pathlib
import re
import tomllib
from html import escape

from designs import ORDER, TWELVE, home

HERE = pathlib.Path(__file__).parent
SITE = "https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/"
REPO = "https://github.com/adityavkk/design-musings/tree/main/lamps/japanese-lanterns"
COUNT = ("No One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen "
         "Seventeen Eighteen Nineteen Twenty Twenty-one Twenty-two Twenty-three Twenty-four").split()


def lamps(keys):
    """Every lamp that has both a text and files, in order. `sliced` comes from lampkit/slicer.py."""
    for key in keys:
        text, web = HERE / "texts" / f"{key}.toml", home(key) / "web" / f"{key}.json"
        if text.exists() and web.exists():
            sliced = json.loads((home(key) / "3d-models" / "sliced.json").read_text())[key]
            yield {**tomllib.loads(text.read_text()), **json.loads(web.read_text()), "sliced": sliced}


def cost(lamp):
    """What it takes to print a lamp, in PrusaSlicer's estimate."""
    it = lamp["sliced"]
    return f"{it['white']:.0f} g", f"{it['black']:.0f} g", f"{it['hours']:.0f} hours"


def beds(lamp, colour):
    """[(file, what to call it, megabytes)] of the full beds of one colour."""
    found = sorted((home(lamp["key"]) / "3d-models" / lamp["key"]).glob(f"bed-{colour}*.stl"))
    names = [f"the {colour} bed" if len(found) == 1 else f"{colour} bed {i + 1}" for i in range(len(found))]
    return [(f"3d-models/{lamp['key']}/{f.name}", name, f.stat().st_size / 1e6) for f, name in zip(found, names)]


def listed(items):
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def hard(all_):
    """The lamps that PrusaSlicer warns about."""
    return listed([x["name"] for x in all_ if x["sliced"]["warnings"]] or ["none of them"])


def paragraphs(text, indent=4):
    return "\n".join(f"{' ' * indent}<p>{' '.join(p.split())}</p>" for p in text.strip().split("\n\n"))


def words(lamp):
    out = ['<button class="word" type="button" data-do="light" data-word="Light it" aria-pressed="false">Light it</button>']
    for i, m in enumerate(lamp["moves"]):
        slow = f' data-seconds="{lamp["seconds"][i]}"' if "seconds" in lamp else ""
        title = escape(m["title"])
        out.append(f'<button class="word" type="button" data-pull="move {i}"{slow} data-word="{title}" aria-pressed="false">{title}</button>')
    for pull, word in (("apart", "Take it apart"), ("print", "Watch it print")):
        out.append(f'<button class="word" type="button" data-pull="{pull}" data-word="{word}" aria-pressed="false">{word}</button>')
    return "\n        ".join(out)


def photo(name, label, caption, wide=" wide", up=""):
    """A group on one table, by day on a light page and lit on a dark one. The pictures are made by tools/picture.py."""
    shots = "".join(
        f'''
      <picture class="{when}">
        <source media="(width < 40em)" srcset="{up}img/{name}-tall-{when}.webp" width="1000" height="1100">
        <img src="{up}img/{name}-{when}.webp" width="2400" height="920" loading="lazy" alt="">
      </picture>''' for when in ("day", "lit"))
    return f"""  <figure class="photo{wide}">
    <div role="img" aria-label="{escape(label)}">{shots}
    </div>
    <figcaption>{caption} <button class="lights word" type="button" hidden>Lights off</button></figcaption>
  </figure>"""


def together(all_, picture):
    """Names of all lamps of a page in the order in which they stand in its group picture."""
    names, group = {x["key"]: x["name"] for x in all_}, json.loads((HERE / "img" / f"{picture}.json").read_text())["objects"]
    there = [pathlib.Path(x["web"]).stem for x in group]
    if sorted(there) != sorted(names):
        raise SystemExit(f"img/{picture}.json has other lamps on its table than the page: change it and take the pictures again")
    return f"On one table: {listed([names[k] for k in there])}."


def files(lamp):
    plates = [f'<a href="{path}" download>{name}</a> ({size:.1f} MB)' for c in ("white", "black") for path, name, size in beds(lamp, c)]
    parts = [f'<a href="3d-models/{lamp["key"]}/{p["name"]}.stl" download>{escape(p["title"].lower())}</a>'
             + (f" ({len(p['places'])} times)" if len(p["places"]) > 1 else "") for p in lamp["parts"]]
    return (f'<p>{COUNT[len(plates)]} files print the whole lamp: {listed(plates)}.</p>\n'
            f'        <p class="small">Or part by part: {listed(parts)}.</p>')


def section(lamp):
    w, d, h = (round(v) for v in lamp["size"])
    steps = "\n".join(f"          <li>{s}</li>" for s in lamp["steps"])
    white, black, hours = cost(lamp)
    pull = escape(lamp["moves"][0]["title"] if lamp["moves"] else "Take it apart")
    turn = "".join(f' data-{k}="{lamp[k]}"' for k in ("turn", "pitch") if k in lamp)
    return f"""  <section class="piece wide" id="{lamp['key']}">
    <header>
      <h2>{lamp['name']} <span lang="ja">{lamp['japanese']}</span></h2>
      <p class="line">{lamp['line']}</p>
    </header>
    <div class="bench" role="group" aria-label="{lamp['name']}" data-key="{lamp['key']}" data-src="web/{lamp['key']}.json"{turn}>
      <div class="slot"><canvas aria-hidden="true"></canvas></div>
      <div class="words">
        {words(lamp)}
      </div>
      <input class="thread" type="range" min="0" max="1000" value="0" aria-label="{pull}">
      <p class="caption small"></p>
    </div>
    <div class="about">
{paragraphs(lamp['story'], 6)}
      <p class="small num">{h} mm tall, {w if abs(w - d) < 3 else f'{w} by {d}'} mm wide. {white} of white, {black} of black and about {hours} of printing.</p>
      <details>
        <summary class="word">Put it together</summary>
        <ol>
{steps}
        </ol>
      </details>
      <details>
        <summary class="word">Print it yourself</summary>
{paragraphs(lamp['print'], 8)}
        {files(lamp)}
      </details>
    </div>
  </section>"""


def part(s):
    """A chapter below the lamps: text, perhaps a picture in the margin, perhaps links, perhaps more of these under small headings."""
    name = f' id="{s["id"]}"' if "id" in s else ""
    out = [f'    <h2{name}>{s["title"]}</h2>', paragraphs(s["text"])]
    if f := s.get("figure"):
        out.append(f'    <figure class="margin"><a href="{f["url"]}"><img src="{f["src"]}" width="{f["width"]}" height="{f["height"]}" loading="lazy" alt="{escape(f["alt"])}"></a><figcaption>{f["caption"]}</figcaption></figure>')
    if g := s.get("photo"):
        out.append(photo(g["name"], together(list(lamps(TWELVE)), g["name"]), g["caption"], wide=""))
    out += index(s)
    for x in s.get("more", ()):
        out += [f'    <h3>{x["title"]}</h3>', paragraphs(x["text"]), *index(x)]
    return "\n".join(out)


def glued(html):
    """Keep a number and its unit on one line."""
    return re.sub(r"(?<=\d) (?=(?:mm|cm|g|MB)\b)", "&nbsp;", html)


def tongues(text):
    """Mark Japanese words, so that they are read out in Japanese."""
    return re.sub("[\u3040-\u30ff\u4e00-\u9fff]+", r'<span lang="ja">\g<0></span>', text)


def index(s):
    """The links of a chapter: a `list` with room for a sentence each, and `names` for many at once."""
    if rows := s.get("list"):
        yield '    <ul class="liked">\n' + "\n".join(
            f'      <li><a href="{x["url"]}">{x["name"]}</a><p>{x["text"]}</p><p class="aside">{x["aside"]}</p></li>' for x in rows) + "\n    </ul>"
    if rows := s.get("names"):
        yield '    <ul class="names">\n' + "\n".join(
            f'      <li><a href="{url}">{tongues(name)}</a> <span>{tongues(who)}.</span> <p>{text}</p></li>' for name, url, who, text in rows) + "\n    </ul>"


def in_a_row(n, *choices):
    """How many of n lamps to put in one row of the shelf, so that the last row has the fewest gaps."""
    return min(choices, key=lambda c: -n % c)


def page(all_, t, up):
    """`t` holds the words of the page, `up` is the way from its folder to the one of the Japanese lanterns."""
    site, title, picture = SITE + t.get("folder", ""), t["title"], t["picture"]
    way = [(up + "../../", "Design musings"), (up + "../", "Lamps")] + ([(up, "Japanese lanterns")] if up else [])
    trail = "".join(f'\n  <a class="here" href="{to}">{name}</a>' for to, name in way)
    shelf = "\n".join(
        f'    <li><a data-key="{x["key"]}" data-turn="{x.get("turn", 24)}" href="#{x["key"]}"><canvas aria-hidden="true"></canvas>'
        f'<span class="name">{x["name"]}</span></a></li>' for x in all_)
    rows = f"--wide: {in_a_row(len(all_), 8, 9, 7, 6)}; --middling: {in_a_row(len(all_), 6, 5, 4)}"
    parts = "\n".join(part(s) for s in t["parts"])
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}, design musings</title>
<meta name="description" content="{escape(t['description'])}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{escape(t['description'])}">
<meta property="og:url" content="{site}">
<meta property="og:image" content="{SITE}img/{t['share']}">
<meta property="og:image:alt" content="Small printed lamps standing together in the dark, all of them lit.">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#fafafa">
<link rel="icon" href="{up}../../favicon.svg" type="image/svg+xml">
<link rel="preload" href="{up}../../assets/fonts/piazzolla-roman.woff2" as="font" type="font/woff2" crossorigin>
<script>try {{ const t = localStorage.theme; if (t === 'dark' || t === 'light') document.documentElement.dataset.theme = t }} catch {{}}</script>
<link rel="stylesheet" href="{up}../../assets/site.css">
<noscript><style>.bench, .shelf canvas, .needs-script {{ display: none }}</style></noscript>
</head>
<body>
<a class="skip" href="#{all_[0]['key']}">Skip to the lamps</a>
<header class="masthead">
  <a class="name" href="https://adityavkk.github.io/">Aditya</a>{trail}
  <button class="lights word" type="button" hidden>Lights off</button>
</header>
<main>
  <div class="frame top">
    <h1 class="title">{title}</h1>
    <p class="deck">{t['deck']}</p>
    <p class="aside">{t['aside']}</p>
  </div>
  <ul class="shelf row wide" data-rings="rings.json" style="{rows}">
{shelf}
  </ul>
{photo(picture, together(all_, picture), t['photo'], up=up)}
{chr(10).join(section(x) for x in all_)}
  <div class="frame">
{parts}
  </div>
</main>
<footer class="colophon">
  <p><a href="{up}../">All lamps</a></p>
  <a href="{REPO}{'/' + t['folder'].strip('/') if up else ''}">This folder on GitHub</a>
</footer>
<script type="module" src="{up}../../assets/js/lights.js"></script>
<script type="module" src="{up}../../assets/js/shelf.js"></script>
<script type="module" src="{up}../../assets/js/bench.js"></script>
</body>
</html>
"""


def readme(all_, template, folder):
    site = SITE + folder
    rows = "\n".join(
        f"| [{x['name']}]({site}#{x['key']}) {x['japanese']} | {x['line']} | {x['size'][2]:.0f} mm | {' | '.join(cost(x))} |"
        for x in all_)
    each = "\n\n".join(
        f"### {x['name']}\n\nFiles: [`3d-models/{x['key']}`](3d-models/{x['key']}). {' '.join(x['print'].split())}\n\n"
        + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(x["steps"])) for x in all_)
    return (HERE / "texts" / template).read_text().format(site=site, rows=rows, each=each, count=COUNT[len(all_)], hard=hard(all_)).strip() + "\n"


def write(keys, words, template, up=""):
    made = list(lamps(keys))
    text = (HERE / "texts" / words).read_text().replace("{count}", COUNT[len(made)]).replace("{number}", COUNT[len(made)].lower()).replace("{hard}", hard(made))
    t = tomllib.loads(text)
    folder = HERE / t.get("folder", "")
    (folder / "index.html").write_text(glued(page(made, t, up)))
    (folder / "README.md").write_text(readme(made, template, t.get("folder", "")))
    print(f"{(folder / 'index.html').relative_to(HERE)} and its README.md: {', '.join(x['name'] for x in made)}")


if __name__ == "__main__":
    write(ORDER, "page.toml", "README.template.md")
    write(TWELVE, "twelve.toml", "twelve.template.md", up="../")
