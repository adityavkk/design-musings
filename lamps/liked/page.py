"""Writes the lamps of list.toml into ../index.html, one shelf for each group.

Run it after draw.py: how much room a shelf needs comes from the drawings.
    python page.py
"""
import html
import json
import pathlib
import re
import tomllib

HERE = pathlib.Path(__file__).parent
PAGE = HERE.parent / 'index.html'


def high(lamps, drawings):
    """How many units the tallest lamp of a shelf takes, seen a little from above."""
    best = 0
    for lamp in lamps:
        d = drawings[lamp['key']]
        wide = max(abs(complex(p[i], p[i + 1])) / 10 for _, _, *p in d['rings'] for i in range(0, len(p), 2))
        best = max(best, d['size'][2] * 0.966 + wide * 0.257 * 1.9 + 6)
    return round(best)


def shelf(group, drawings):
    lamps = group['lamp']
    four = ' four' if len(lamps) in (3, 4, 8) else ''
    unit = f"; --unit: {group['unit']}px" if 'unit' in group else ''
    yield f"    <h3>{html.escape(group['title'])}</h3>"
    if 'intro' in group:
        yield f"    <p>{group['intro']}</p>"
    yield f'    <ul class="shelf labels{four}" data-rings="liked/rings.json" style="--high: {high(lamps, drawings)}{unit}">'
    for lamp in lamps:
        maker = f"<p class=\"aside\">{html.escape(lamp['maker'], quote=False)}</p>" if 'maker' in lamp else ''
        yield (f"      <li><a data-key=\"{lamp['key']}\" href=\"{html.escape(lamp['url'])}\"><canvas aria-hidden=\"true\"></canvas>"
               f"<span class=\"name\">{html.escape(lamp['name'], quote=False)}</span></a><p>{html.escape(lamp['text'], quote=False)}</p>{maker}</li>")
    yield '    </ul>'


def main():
    drawings = {d['key']: d for d in json.loads((HERE / 'rings.json').read_text())}
    groups = tomllib.loads((HERE / 'list.toml').read_text())['group']
    text = '\n'.join(line for g in groups for line in shelf(g, drawings))
    page, n = re.subn(r'(?<=<!-- liked/page.py writes from here -->\n).*?(?=\n *<!-- to here -->)', lambda _: text, PAGE.read_text(), flags=re.S)
    if n != 1:
        raise SystemExit('The two comments that mark the list are missing in index.html.')
    PAGE.write_text(page)
    print(sum(len(g['lamp']) for g in groups), 'lamps on', len(groups), 'shelves')


if __name__ == '__main__':
    main()
