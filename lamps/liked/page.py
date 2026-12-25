"""Writes the lamps of list.toml into ../index.html, one shelf for each group, and into README.md with a text for each.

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
# How many of a group's lamps stand in a row on a wide, a middling and a narrow screen, so that every row is full.
ROWS = {3: (3, 3, 3), 4: (4, 4, 2), 6: (6, 3, 3), 8: (4, 4, 2), 12: (6, 4, 3)}


def high(lamps, drawings):
    """How many units the tallest lamp of a shelf takes, seen a little from above."""
    best = 0
    for lamp in lamps:
        d = drawings[lamp['key']]
        wide = max(abs(complex(p[i], p[i + 1])) / 10 for _, _, *p in d['rings'] for i in range(0, len(p), 2))
        best = max(best, d['size'][2] * 0.966 + wide * 0.257 * 1.9 + 6)
    return round(best)


def broad(lamps, drawings):
    """How many units the broadest lamp of a shelf takes, whichever way it turns. The factor is the one in shelf.js."""
    best = 0
    for lamp in lamps:
        d = drawings[lamp['key']]
        rings = [abs(complex(p[i], p[i + 1])) for _, _, *p in d['rings'] for i in range(0, len(p), 2)]
        lines = [abs(complex(p[i], p[i + 1])) + round_ for _, round_, *p in d.get('lines', []) for i in range(0, len(p), 3)]
        best = max(best, *rings, *lines)
    return round(2.12 * best / 10, 1)


def shelf(group, drawings):
    unit = f"; --most: {group['unit']}px" if 'unit' in group else ''
    wide, middling, narrow = ROWS[len(group['lamp'])]
    by = ' <span>by <a href="{1}">{0}</a></span>'.format(*group['by']) if 'by' in group else ''
    yield f"    <h3>{html.escape(group['title'])}{by}</h3>"
    yield f'    <ul class="shelf labels" data-rings="liked/rings.json" style="--wide: {wide}; --middling: {middling}; --narrow: {narrow}; --high: {high(group["lamp"], drawings)}; --broad: {broad(group["lamp"], drawings)}{unit}">'
    for lamp in group['lamp']:
        maker = f"<p>{html.escape(lamp['maker'], quote=False)}</p>" if 'maker' in lamp else ''
        yield (f"      <li><a data-key=\"{lamp['key']}\" href=\"{html.escape(lamp['url'])}\"><canvas aria-hidden=\"true\"></canvas>"
               f"<span class=\"name\">{html.escape(lamp['name'], quote=False)}</span></a>{maker}</li>")
    yield '    </ul>'


def readme(groups):
    yield '# Lamps I like\n\nThey are drawn from their makers’ photos. See them at [adityavkk.github.io/design-musings/lamps](https://adityavkk.github.io/design-musings/lamps/#like).'
    for group in groups:
        yield f"\n## {group['title']}\n"
        if 'by' in group:
            yield 'By [{0}]({1}). {2}\n'.format(*group['by'])
        for lamp in group['lamp']:
            who = ', '.join(lamp[k] for k in ('maker', 'place') if k in lamp)
            shown = f" The drawing shows {lamp['shown']}." if 'shown' in lamp else ''
            yield f"- [{lamp['name'].replace(chr(0xAD), '')}]({lamp['url']}){', ' + who if who else ''}. {lamp['text']}{shown}"


def main():
    drawings = {d['key']: d for d in json.loads((HERE / 'rings.json').read_text())}
    groups = tomllib.loads((HERE / 'list.toml').read_text())['group']
    text = '\n'.join(line for g in groups for line in shelf(g, drawings))
    page, n = re.subn(r'(?<=<!-- liked/page.py writes from here -->\n).*?(?=\n *<!-- to here -->)', lambda _: text, PAGE.read_text(), flags=re.S)
    if n != 1:
        raise SystemExit('The two comments that mark the list are missing in index.html.')
    PAGE.write_text(page)
    (HERE / 'README.md').write_text('\n'.join(readme(groups)) + '\n')
    print(sum(len(g['lamp']) for g in groups), 'lamps on', len(groups), 'shelves')


if __name__ == '__main__':
    main()
