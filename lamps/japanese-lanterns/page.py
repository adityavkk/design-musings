"""Write index.html and credits/index.html, and a README.md for each, from the texts and from the files that build.py made.

    uv run page.py

The pages say little: a web of all lamps, and one lamp at a time. The stories, the print notes and the long form of every
step are in the README files. Sizes, hours and file names come from the files, so the pages cannot disagree with them.
december.json holds the drawings of twelve lamps after Annie Tang, which have no files here because Tang sells them.
"""
import json
import pathlib
import re
import tomllib
from html import escape

from designs import ORDER

HERE = pathlib.Path(__file__).parent
SITE = "https://adityavkk.github.io/design-musings/lamps/japanese-lanterns/"
REPO = "https://github.com/adityavkk/design-musings/blob/main/lamps/japanese-lanterns/"
TITLE = "3D printable lamps"
TANG = "https://tangentobjects.com/products/3d-print-files-december-advent"


def lamps():
    """Every lamp that has both a text and files, in order. `sliced` comes from lampkit/slicer.py."""
    sliced = json.loads((HERE / "3d-models" / "sliced.json").read_text())
    for key in ORDER:
        text, web = HERE / "texts" / f"{key}.toml", HERE / "web" / f"{key}.json"
        if text.exists() and web.exists():
            yield {**tomllib.loads(text.read_text()), **json.loads(web.read_text()), "sliced": sliced[key]}


def copies():
    """The lamps after Annie Tang, in Tang's order."""
    return json.loads((HERE / "december.json").read_text())


def listed(items):
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def tongues(text):
    """Mark Japanese words, so that they are read out in Japanese."""
    return re.sub("[\u3040-\u30ff\u4e00-\u9fff]+", r'<span lang="ja">\g<0></span>', text)


def glued(html):
    """Keep a number and its unit on one line."""
    return re.sub(r"(?<=\d) (?=(?:mm|cm|g|MB)\b)", "&nbsp;", html)


# ---- the pages ----

def shell(title, description, body, folder="", back="", scripts=("lights",), hidden=".bench, .plate canvas { display: none } .cells { animation: none !important }"):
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
<meta property="og:image" content="{SITE}img/share-lit.jpg">
<meta property="og:image:alt" content="Small printed lamps standing together in the dark, all of them lit.">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#fafafa">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/piazzolla-roman.woff2" as="font" type="font/woff2" crossorigin>
<script>try {{ const t = localStorage.theme; if (t === 'dark' || t === 'light') document.documentElement.dataset.theme = t }} catch {{}}</script>
<link rel="stylesheet" href="{root}assets/site.css">
<noscript><style>{hidden}</style></noscript>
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
        found = sorted((HERE / folder).glob(f"bed-{colour}*.stl"))
        wants = ["100% infill"] if colour in lamp.get("full_infill", ()) else []
        wants += [f"{lamp['brim'][colour]} mm brim"] if colour in lamp.get("brim", {}) else []
        for f in found:
            name = f.stem.removeprefix("bed-").replace("-", " ")
            yield f'<a href="{folder}/{f.name}" download="{lamp["key"]}-{f.stem.removeprefix("bed-")}.stl">{name}</a>' + (f" ({', '.join(wants)})".replace(" ", "&nbsp;") if wants else "")
    if (HERE / folder / "fit-test.stl").exists():
        yield f'<a href="{folder}/fit-test.stl" download="{lamp["key"]}-fit-test.stl">fit test</a>'


def section(lamp, after):
    steps = "\n".join(f"          <li>{s}</li>" for s in lamp["brief"])
    hard = ", difficult" if lamp["sliced"]["warnings"] else ""
    turn = "".join(f' data-{k}="{lamp[k]}"' for k in ("turn", "pitch") if k in lamp)
    notes = f"{REPO}README.md#{lamp['name'].lower().replace(' ', '-')}"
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


def copy(lamp, own, after):
    """A lamp after Annie Tang: a drawing with a light, where to buy it, and the lamp of my own that came from it."""
    return f"""  <section class="piece wide" id="{lamp['key']}">
    <header>
      <h2>{lamp['name']} <span>{lamp['by']}</span></h2>
    </header>
    <div class="bench" role="group" aria-label="{lamp['name']}, {lamp['by']}" data-key="{lamp['key']}">
      <div class="slot"><canvas aria-hidden="true"></canvas></div>
      <div class="words">
        <button class="word" type="button" data-do="light" data-word="Light it" aria-pressed="false">Light it</button>
      </div>
    </div>
    <div class="about">
      <p class="num">{lamp['size'][2]:.0f} mm tall</p>
      <p>The print files are for sale at <a href="{TANG}">Tangent Objects</a>.</p>
      <p>My own <a href="#{own['key']}">{own['name']}</a> has print files here.</p>
      <p class="next"><a href="#{after['key']}">Next: {after['name']}</a></p>
    </div>
  </section>"""


def web(all_):
    """The gallery: assets/js/cover.js draws every lamp as a cell on a thread. Without the drawing these are the names in columns."""
    return "\n".join(
        f'        <a href="#{x["key"]}"><span class="tag"><b>{x["name"]}</b> '
        + (f'<span>{x["by"]}</span>' if "by" in x else f'<span lang="ja">{x["japanese"]}</span>') + "</span></a>" for x in all_)


def page(all_, after_tang, t):
    row, own = [*all_, *after_tang], {x["name"]: x for x in all_}
    pieces = "\n".join(
        copy(x, own[x["name"]], after) if "by" in x else section(x, after) for x, after in zip(row, [*row[1:], row[0]]))
    body = f"""<main class="lanterns">
  <section class="gallery" id="all">
    <h1 class="title wide">{TITLE}</h1>
    <div class="plate wide" data-rings="rings.json december.json">
      <canvas aria-hidden="true"></canvas>
      <nav class="cells" aria-label="{len(row)} lamps">
{web(row)}
      </nav>
    </div>
    <div class="frame">
      <p id="print">{t['print'].strip()}</p>
      <p class="aside" id="credits">{t['credits']} <a href="credits/">Credits</a></p>
    </div>
  </section>
{pieces}
</main>"""
    return shell(TITLE, f"{len(row)} small lamps for a 3D printer, with 3D models and print files for {len(all_)} of them.", body,
                 back=f'\n  <a class="here back" href="#all">{TITLE}</a>', scripts=("lights", "cover", "bench"))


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
    return shell("Credits", "The lamps, objects and pictures behind these lanterns, and who made them.", body, "credits/")


# ---- the README files ----

def marked(html):
    """The links of a text, as Markdown."""
    return re.sub(r'<a href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", html)


def readme(all_, after_tang):
    rows = "\n".join(
        f"| [{x['name']}]({SITE}#{x['key']}) {x['japanese']} | {x['line']} | {x['size'][2]:.0f} mm "
        f"| {x['sliced']['white']:.0f} g | {x['sliced']['black']:.0f} g | {x['sliced']['hours']:.0f} hours |" for x in all_)
    each = "\n\n".join(
        f"### {x['name']}\n\n{marked(x['story']).strip()}\n\nFiles: [`3d-models/{x['key']}`](3d-models/{x['key']}). {marked(' '.join(x['print'].split()))}\n\n"
        + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(x["steps"])) for x in all_)
    hard = listed([x["name"] for x in all_ if x["sliced"]["warnings"]] or ["none of them"])
    first = min((x for x in all_ if not x["sliced"]["warnings"]), key=lambda x: x["sliced"]["hours"])["name"]
    names = listed([f"[{x['name']}]({SITE}#{x['key']})" for x in after_tang])
    return (HERE / "texts" / "README.template.md").read_text().format(
        site=SITE, rows=rows, each=each, count=len(all_), hard=hard, first=first, tang=TANG, copies=names).strip() + "\n"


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
    made, after_tang = list(lamps()), copies()
    (HERE / "index.html").write_text(page(made, after_tang, tomllib.loads((HERE / "texts" / "page.toml").read_text())))
    (HERE / "README.md").write_text(readme(made, after_tang))
    print("index.html and its README.md:", len(made), "lamps and", len(after_tang), "after Annie Tang")
    names, folder = tomllib.loads((HERE / "texts" / "credits.toml").read_text()), HERE / "credits"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(credits_page(names))
    (folder / "README.md").write_text("\n".join(credits_readme(names)) + "\n")
    print("credits/index.html and its README.md:", sum(len(g["rows"]) for g in names["group"]), "names")


if __name__ == "__main__":
    main()
