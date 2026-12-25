"""Write the pages index.html, studies/index.html and credits/index.html, and a README.md for each, from the texts and
from the files that build.py made.

    uv run page.py

The pages say little: a gallery, and one lamp at a time. The stories, the print notes and the long form of every step are
in the README files. Sizes, hours and file names come from the files, so the pages cannot disagree with them.
"""
import json
import pathlib
import re
import tomllib
from html import escape

from designs import ORDER, TWELVE, home

HERE = pathlib.Path(__file__).parent
SITE = "https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/"
REPO = "https://github.com/adityavkk/design-musings/blob/main/lamps/japanese-lanterns/"
COUNT = ("No One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen "
         "Seventeen Eighteen Nineteen Twenty Twenty-one Twenty-two Twenty-three Twenty-four").split()


def lamps(keys):
    """Every lamp that has both a text and files, in order. `sliced` comes from lampkit/slicer.py."""
    for key in keys:
        text, web = HERE / "texts" / f"{key}.toml", home(key) / "web" / f"{key}.json"
        if text.exists() and web.exists():
            sliced = json.loads((home(key) / "3d-models" / "sliced.json").read_text())[key]
            yield {**tomllib.loads(text.read_text()), **json.loads(web.read_text()), "sliced": sliced}


def listed(items):
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def tongues(text):
    """Mark Japanese words, so that they are read out in Japanese."""
    return re.sub("[\u3040-\u30ff\u4e00-\u9fff]+", r'<span lang="ja">\g<0></span>', text)


def glued(html):
    """Keep a number and its unit on one line."""
    return re.sub(r"(?<=\d) (?=(?:mm|cm|g|MB)\b)", "&nbsp;", html)


# ---- the pages ----

def shell(title, description, folder, share, body, back="", scripts=("lights",), hidden=".bench, .shelf canvas"):
    """A page in `folder` around its `body`. `back` is a link that belongs into the head of the page."""
    root = "../../" + ("../" if folder else "")
    source = "\n".join(f'<script type="module" src="{root}assets/js/{s}.js"></script>' for s in scripts)
    return glued(f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}, design musings</title>
<meta name="description" content="{escape(description)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{SITE}{folder}">
<meta property="og:image" content="{SITE}img/{share}">
<meta property="og:image:alt" content="Small printed lamps standing together in the dark, all of them lit.">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#fafafa">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/piazzolla-roman.woff2" as="font" type="font/woff2" crossorigin>
<script>try {{ const t = localStorage.theme; if (t === 'dark' || t === 'light') document.documentElement.dataset.theme = t }} catch {{}}</script>
<link rel="stylesheet" href="{root}assets/site.css">
<noscript><style>{hidden} {{ display: none }}</style></noscript>
</head>
<body>
<header class="masthead">
  <a class="name" href="https://adityavkk.github.io/">Aditya</a>
  <a class="here" href="{root}">Design musings</a>
  <a class="here" href="{root}lamps/">Lamps</a>{back}
  <button class="lights word" type="button" hidden>Lights off</button>
</header>
{body}
<footer class="colophon">
  <a href="{REPO}{folder}README.md">GitHub</a>
</footer>
{source}
</body>
</html>
""")


def words(lamp):
    """What the buttons under a lamp do: the light, its best trick, and the two that every lamp can do."""
    n = lamp.get("trick", 0)
    slow = f' data-seconds="{lamp["seconds"][n]}"' if "seconds" in lamp else ""
    out = ['<button class="word" type="button" data-do="light" data-word="Light it" aria-pressed="false">Light it</button>']
    for pull, more, word in ((f"move {n}", slow, escape(lamp["moves"][n]["title"])), ("apart", "", "Take it apart"), ("print", "", "Watch it print")):
        out.append(f'<button class="word" type="button" data-pull="{pull}"{more} data-word="{word}" aria-pressed="false">{word}</button>')
    return "\n        ".join(out)


def files(lamp):
    """Links to the beds of a lamp, each with the settings that differ from the ones for all lamps."""
    folder = f"3d-models/{lamp['key']}"
    for colour in ("white", "black"):
        found = sorted((home(lamp["key"]) / folder).glob(f"bed-{colour}*.stl"))
        wants = ["100% infill"] if colour in lamp.get("full_infill", ()) else []
        wants += [f"{lamp['brim'][colour]} mm brim"] if colour in lamp.get("brim", {}) else []
        for f in found:
            name = f.stem.removeprefix("bed-").replace("-", " ")
            yield f'<a href="{folder}/{f.name}" download="{lamp["key"]}-{f.stem.removeprefix("bed-")}.stl">{name}</a>' + (f" ({', '.join(wants)})".replace(" ", "&nbsp;") if wants else "")
    if (home(lamp["key"]) / folder / "fit-test.stl").exists():
        yield f'<a href="{folder}/fit-test.stl" download="{lamp["key"]}-fit-test.stl">fit test</a>'


def section(lamp, after, folder):
    steps = "\n".join(f"          <li>{s}</li>" for s in lamp["brief"])
    hard = ", difficult" if lamp["sliced"]["warnings"] else ""
    turn = "".join(f' data-{k}="{lamp[k]}"' for k in ("turn", "pitch") if k in lamp)
    notes = f"{REPO}{folder}README.md#{lamp['name'].lower().replace(' ', '-')}"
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
      <input class="thread" type="range" min="0" max="1000" value="0">
      <p class="caption small"></p>
    </div>
    <div class="about">
      <p class="num">{lamp['size'][2]:.0f} mm tall, {lamp['sliced']['hours']:.0f} hours to print{hard}</p>
      <p class="num">Print files: {', '.join(files(lamp))}</p>
      <details>
        <summary class="word">Put it together</summary>
        <ol>
{steps}
        </ol>
      </details>
      <p><a href="{notes}">Print notes</a></p>
      <p class="next"><a href="#{after['key']}">Next: {after['name']}</a></p>
    </div>
  </section>"""


def in_a_row(n, *choices):
    """How many of n lamps to put in one row of the shelf, so that the last row has the fewest gaps."""
    return min(choices, key=lambda c: -n % c)


def page(all_, t, title):
    shelf = "\n".join(
        f'      <li><a data-key="{x["key"]}" data-turn="{x.get("turn", 24)}" href="#{x["key"]}"><canvas aria-hidden="true"></canvas>'
        f'<span class="name">{x["name"]}</span></a></li>' for x in all_)
    rows = f"--wide: {in_a_row(len(all_), 8, 9, 7, 6)}; --middling: {in_a_row(len(all_), 6, 5, 4)}"
    pieces = "\n".join(section(x, all_[(i + 1) % len(all_)], t["folder"]) for i, x in enumerate(all_))
    body = f"""<main class="lanterns">
  <section class="gallery" id="all">
    <h1 class="title wide">{title}</h1>
    <ul class="shelf row wide" data-rings="rings.json" style="{rows}">
{shelf}
    </ul>
    <div class="frame">
      <p id="print">{t['print'].strip()}</p>
      <p class="aside" id="credits">{t['credits']} <a href="{'../' if t['folder'] else ''}credits/">Credits</a></p>
    </div>
  </section>
{pieces}
</main>"""
    return shell(title, f"{title} to print, with 3D models and print files.", t["folder"], t["share"], body,
                 back=f'\n  <a class="here back" href="#all">{title}</a>', scripts=("lights", "shelf", "bench"))


def credits_page(t):
    def row(name, url, by, also):
        more = "".join(f', <a href="{u}">{n}</a>' for n, u, _ in also)
        return f'      <li><a href="{url}">{tongues(name)}</a>{more} <span>{tongues(by)}</span></li>'
    groups = "\n".join(
        f'    <h2>{g["title"]}</h2>\n    <ul class="names">\n'
        + "\n".join(row(name, url, by, g.get("also", {}).get(name, ())) for name, url, by, _, _ in g["rows"]) + "\n    </ul>" for g in t["group"])
    body = f"""<main class="frame">
    <h1 class="title">Credits</h1>
{groups}
</main>"""
    return shell("Credits", "The lamps, objects and pictures behind these lanterns, and who made them.", "credits/", "share-lit.jpg", body)


# ---- the README files ----

def marked(html):
    """The links of a text, as Markdown."""
    return re.sub(r'<a href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", html)


def readme(all_, template, folder):
    site = SITE + folder
    rows = "\n".join(
        f"| [{x['name']}]({site}#{x['key']}) {x['japanese']} | {x['line']} | {x['size'][2]:.0f} mm "
        f"| {x['sliced']['white']:.0f} g | {x['sliced']['black']:.0f} g | {x['sliced']['hours']:.0f} hours |" for x in all_)
    each = "\n\n".join(
        f"### {x['name']}\n\n{marked(x['story']).strip()}\n\nFiles: [`3d-models/{x['key']}`](3d-models/{x['key']}). {marked(' '.join(x['print'].split()))}\n\n"
        + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(x["steps"])) for x in all_)
    hard = listed([x["name"] for x in all_ if x["sliced"]["warnings"]] or ["none of them"])
    return (HERE / "texts" / template).read_text().format(site=site, rows=rows, each=each, count=COUNT[len(all_)], hard=hard).strip() + "\n"


def credits_readme(t):
    yield f"# Credits\n\n{t['intro'].strip()}"
    for g in t["group"]:
        yield f"\n## {g['title']}\n\n{g['text']}\n"
        for name, url, by, where, text in g["rows"]:
            yield f"- [{name}]({url}). {by}, {where}. {text}"
            yield from (f"  - [{n}]({u}). {why}" for n, u, why in g.get("also", {}).get(name, ()))
        if "picture" in g:
            src, url, alt = g["picture"]
            yield f'\n<a href="{url}"><img src="{src}" width="300" alt="{alt}"></a>'


def main():
    texts = tomllib.loads((HERE / "texts" / "pages.toml").read_text())
    for keys, own in ((ORDER, "more"), (TWELVE, "twelve")):
        made, t = list(lamps(keys)), texts | texts[own]
        folder = HERE / t["folder"]
        (folder / "index.html").write_text(page(made, t, t["title"].format(count=COUNT[len(made)])))
        (folder / "README.md").write_text(readme(made, t["readme"], t["folder"]))
        print(f"{(folder / 'index.html').relative_to(HERE)} and its README.md: {', '.join(x['name'] for x in made)}")
    names, folder = tomllib.loads((HERE / "texts" / "credits.toml").read_text()), HERE / "credits"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(credits_page(names))
    (folder / "README.md").write_text("\n".join(credits_readme(names)) + "\n")
    print("credits/index.html and its README.md:", sum(len(g["rows"]) for g in names["group"]), "names")


if __name__ == "__main__":
    main()
