"""Convert docs/report/FlameGuard_Final_Report.html into Notion-flavoured markdown.

usage: python tools/report_to_notion.py > report_notion.md
Images point at the public GitHub copies in docs/report/assets/img (push first).
"""
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup, Comment, NavigableString, Tag

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'docs' / 'report' / 'FlameGuard_Final_Report.html'
RAW = 'https://raw.githubusercontent.com/Pushkaltoocool/FlameGuard/main/docs/report/'
SVG_PNG = ['assets/img/fig-4-1-topology.png', 'assets/img/fig-5-1-alarm-path.png',
           'assets/img/fig-8-1-cost-by-category.png']


def esc(t):
    return re.sub(r'\s+', ' ', t)


def inline(el):
    """Inline markdown for an element's children."""
    out = []
    for c in el.children:
        if isinstance(c, NavigableString):
            out.append(esc(str(c)))
        elif c.name in ('b', 'strong'):
            t = inline(c).strip()
            out.append(f'**{t}**' if t else '')
        elif c.name in ('i', 'em'):
            t = inline(c).strip()
            out.append(f'*{t}*' if t else '')
        elif c.name == 'code':
            out.append(f'`{c.get_text()}`')
        elif c.name == 'a':
            out.append(f'[{inline(c).strip()}]({c.get("href")})')
        elif c.name == 'br':
            out.append('<br>')
        elif c.name == 'span' and 'n' in (c.get('class') or []):
            out.append(c.get_text() + ' ')
        else:
            out.append(inline(c))
    return ''.join(out)


def cell(el):
    return inline(el).strip().replace('|', '\\|') or ' '


def table(t):
    rows = []
    for tr in t.find_all('tr'):
        r = []
        for c in tr.find_all(['th', 'td']):
            r.append(cell(c))
            r += [' '] * (int(c.get('colspan', 1)) - 1)
        rows.append(r)
    if not rows:
        return ''
    n = max(len(r) for r in rows)
    rows = [r + [' '] * (n - len(r)) for r in rows]
    head = t.find('thead') is not None
    lines = [f'<table header-row="{"true" if head else "false"}">']
    for r in rows:
        lines.append('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>')
    lines.append('</table>')
    return '\n'.join(lines)


svg_i = 0


def block(el, out):
    global svg_i
    if isinstance(el, Comment):
        return
    if isinstance(el, NavigableString):
        if el.strip():
            out.append(esc(str(el)).strip())
        return
    if not isinstance(el, Tag):
        return
    cls = el.get('class') or []
    n = el.name
    if n in ('h1',):
        out.append('# ' + inline(el).strip())
    elif n == 'h2':
        out.append('## ' + inline(el).strip())
    elif n in ('h3', 'h4'):
        out.append('### ' + inline(el).strip())
    elif n == 'p':
        t = inline(el).strip()
        if t:
            out.append(t)
    elif n in ('ul', 'ol'):
        items = []
        for i, li in enumerate(el.find_all('li', recursive=False), 1):
            mark = f'{i}.' if n == 'ol' else '-'
            items.append(f'{mark} {inline(li).strip()}')
        out.append('\n'.join(items))
    elif n == 'table':
        out.append(table(el))
    elif n == 'figure':
        cap = el.find('figcaption')
        captxt = inline(cap).strip() if cap else ''
        for img in el.find_all('img'):
            out.append(f'![{img.get("alt") or ""}]({RAW + img["src"]})')
        if el.find('svg') is not None:
            out.append(f'![]({RAW + SVG_PNG[svg_i]})')
            svg_i += 1
        for sub in el.find_all('table'):
            out.append(table(sub))
        if captxt:
            out.append(f'*{captxt}*')
    elif 'kpis' in cls:
        rows = [(cell(k.select_one('.v')), cell(k.select_one('.k'))) for k in el.select('.kpi')]
        lines = ['<table header-row="false">']
        lines += [f'<tr><td>**{v}**</td><td>{k}</td></tr>' for v, k in rows]
        lines.append('</table>')
        out.append('\n'.join(lines))
    elif 'callout' in cls:
        lbl = el.select_one('.lbl')
        icon = '🔥' if 'dark' in cls else '💡'
        inner = []
        if lbl:
            inner.append(f'**{lbl.get_text().strip()}**')
            lbl.extract()
        sub = []
        for c in el.children:
            block(c, sub)
        inner += sub
        body = '\n'.join('\t' + x.replace('\n', '\n\t') for x in inner)
        out.append(f'<callout icon="{icon}" color="orange_bg">\n{body}\n</callout>')
    elif n == 'section' and 'opener' in cls:
        num = el.select_one('.num').get_text().strip()
        h1 = el.find('h1').get_text().strip()
        lead = el.select_one('.lead')
        out.append('---')
        out.append(f'# {int(num)} · {h1}')
        if lead:
            out.append(f'> {lead.get_text().strip()}')
    elif n in ('svg', 'style', 'script') or 'grain' in cls or 'smoke' in cls or 'flames' in cls:
        return
    else:
        for c in el.children:
            block(c, out)


def main():
    s = BeautifulSoup(SRC.read_text(encoding='utf8'), 'html.parser')
    body = s.body
    body.find('section', class_='cover').decompose()
    toc = body.select_one('.toc')
    if toc:
        # drop the Contents heading and list; Notion gets its own TOC
        prev = toc.find_previous_sibling('h2')
        if prev and 'Contents' in prev.get_text():
            prev.decompose()
        toc.decompose()
    for h in body.find_all('h2'):
        if h.get_text().strip() == 'Contents':
            h.decompose()
    out = []
    block(body, out)
    md = '\n\n'.join(x for x in out if x.strip())
    sys.stdout.write(md + '\n')


if __name__ == '__main__':
    main()
