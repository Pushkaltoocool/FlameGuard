"""Render Flame Guard weekly reports (Firestore) to PDFs in the report maker's print layout.
usage: python tools/weekly_report_pdfs.py . docs/weekly-reports  (needs the Firebase admin key in the repo root, never committed)"""
import sys, re, json
from pathlib import Path
import firebase_admin
from firebase_admin import credentials, firestore
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white, black

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
pdfmetrics.registerFont(TTFont('MG', 'C:/Windows/Fonts/malgun.ttf'))
pdfmetrics.registerFont(TTFont('MGB', 'C:/Windows/Fonts/malgunbd.ttf'))
firebase_admin.initialize_app(credentials.Certificate(str(next(repo.glob('*firebase-adminsdk*.json')))))
docs = {d.id: d.to_dict() for d in firestore.client().collection('reports').stream()}

GH = 'github.com/Pushkaltoocool/FlameGuard'
NB = 'app.notion.com/p/40d1b981963c81f59d9bcbe5f6b45024'
K = 0.75                      # px -> pt (960x720 px page = 720x540 pt)
W, H = 960 * K, 720 * K


def parse(text):
    res = []
    for raw in str(text or '').split('\n'):
        t = raw.strip()
        if not t: res.append(('gap', '')); continue
        if t[0] == '!': res.append(('x', t[1:].strip()))
        elif t.startswith('--') or re.match(r'^\s+-', raw): res.append(('s', re.sub(r'^-+\s*', '', t)))
        elif t[0] in '-#': res.append(('h', re.sub(r'^[-#]+\s*', '', t)))
        elif t[0] == '.': res.append(('i', re.sub(r'^\.\s*', '', t)))
        else: res.append(('i', t))
    while res and res[0][0] == 'gap': res.pop(0)
    while res and res[-1][0] == 'gap': res.pop()
    return res


def wrap(text, font, size, width):
    words, lines, cur = text.split(' '), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if pdfmetrics.stringWidth(t, font, size) <= width or not cur: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur)
    return lines


def layout(lines, fs, width):
    """-> list of (font, size, indent_first, indent_rest, text, colour, dy) and total height."""
    rows, y, lh = [], 0, fs * 1.32
    prev = None
    for t, v in lines:
        if t == 'gap': y += fs * .55; prev = 'gap'; continue
        if t == 'h':
            f, s, ind, lab, col = 'MGB', fs * 1.13, 0, '-' + v, black
            if prev not in (None, 'gap'): y += fs * .55
        elif t == 'i': f, s, ind, lab, col = 'MG', fs, 26 * K - 11 * K, '. ' + v, black
        else: f, s, ind, lab, col = 'MG', fs, 44 * K - 11 * K, '- ' + v, (HexColor('#e00000') if t == 'x' else black)
        hang = 11 * K if t != 'h' else 0
        for j, ln in enumerate(wrap(lab, f, s, width - ind - (hang if True else 0))):
            rows.append((f, s, ind + (hang if j else 0), ln, col, y))
            y += s * 1.32
        prev = t
    return rows, y


def cell(c, x, y_top, w, h, lines):
    pad_x, pad_y = 13 * K, 10 * K
    fs = 11.5
    while True:
        rows, total = layout(lines, fs, w - 2 * pad_x)
        if total <= h - 2 * pad_y or fs <= 7.5: break
        fs -= 0.25
    c.setFillColor(HexColor('#c8c8c8')); c.rect(x, y_top - h, w, h, stroke=0, fill=1)
    for f, s, ind, ln, col, dy in rows:
        c.setFillColor(col); c.setFont(f, s)
        c.drawString(x + pad_x + ind, y_top - pad_y - dy - s, ln)
    return fs


def page(c, s, num=None, total=None):
    Y = lambda px: H - px * K
    c.setFillColor(HexColor('#c9d6e8')); c.rect(0, Y(40), W, 40 * K, stroke=0, fill=1)
    c.setFillColor(HexColor('#9fb3cf')); c.roundRect(19 * K - .75, Y(94) - .75, W - 38 * K + 1.5, 75 * K + 1.5, 12 * K, stroke=0, fill=1)
    c.setFillColor(white); c.roundRect(19 * K, Y(94), W - 38 * K, 75 * K, 12 * K, stroke=0, fill=1)
    c.setFillColor(HexColor('#345f91')); c.roundRect(22 * K, Y(91), W - 44 * K, 69 * K, 10 * K, stroke=0, fill=1)
    c.setFillColor(white); c.setFont('MG', 36 * K); c.drawString(43 * K, Y(68), 'Project Progress Weekly Report')
    # team line
    c.setFillColor(HexColor('#6b6b1f')); c.setFont('MG', 25 * K); c.drawString(40 * K, Y(140), '\u2713')
    team = s.get('team') or 'Team Flame Guard'
    sub = ' (Week %s%s)' % (s['week'], (' \u2013 ' + s['date']) if s.get('date') else '')
    x0 = 40 * K + pdfmetrics.stringWidth('\u2713', 'MG', 25 * K) + 12 * K
    c.setFillColor(black); c.drawString(x0, Y(140), team)
    tw = pdfmetrics.stringWidth(team, 'MG', 25 * K); c.setLineWidth(.8); c.line(x0, Y(143), x0 + tw, Y(143))
    c.drawString(x0 + tw, Y(140), sub)
    # grid
    gx, gy, gw, gh = 48 * K, 171, 876 * K, 516
    colw = (gw - 1 * K) / 2
    for i, label in enumerate(('Current Week Status', 'Next Week Plan')):
        x = gx + i * (colw + 1 * K)
        c.setFillColor(black); c.rect(x, Y(gy + 42), colw, 42 * K, stroke=0, fill=1)
        c.setFillColor(white); c.setFont('MGB', 22.5 * K)
        c.drawCentredString(x + colw / 2, Y(gy + 42) + (42 * K - 22.5 * K * .72) / 2, label)
    ch = (gh - 43) * K
    fl = cell(c, gx, Y(gy + 43), colw, ch, parse(s.get('left')))
    fr = cell(c, gx + colw + 1 * K, Y(gy + 43), colw, ch, parse(s.get('right')))
    # links
    c.setFillColor(HexColor('#0000e0')); c.setFont('MG', 15 * K)
    links = '\u203b GitHub: ' + GH + '   |   Notion: ' + NB
    c.drawString(48 * K, 9 * K + 2, links)
    c.linkURL('https://' + GH, (48 * K, 9 * K, 48 * K + 250, 9 * K + 12), relative=0)
    if num:
        c.setFillColor(HexColor('#a0522d')); c.setFont('MGB', 13 * K); c.drawRightString(W - 22 * K, 9 * K + 2, '%d/%d' % (num, total))
    return fl, fr


weeks = list(range(9, 16))
states = []
for w in weeks:
    d = docs.get('week-%d' % w, {})
    states.append({'week': w, 'team': d.get('team') or 'Team Flame Guard', 'date': d.get('date', ''), 'left': d.get('left', ''), 'right': d.get('right', ''), 'milestone': d.get('milestone', '')})
report = {}
for s in states:
    p = out / ('Weekly_Report_Flame_Guard_Week%d.pdf' % s['week'])
    c = canvas.Canvas(str(p), pagesize=(W, H)); c.setTitle('Team Flame Guard – Week %d' % s['week'])
    report[s['week']] = page(c, s); c.showPage(); c.save()
p = out / 'Weekly_Reports_Flame_Guard_Week9-15.pdf'
c = canvas.Canvas(str(p), pagesize=(W, H)); c.setTitle('Team Flame Guard – Weekly Reports Week 9–15')
for i, s in enumerate(states):
    page(c, s, i + 1, len(states)); c.showPage()
c.save()
print(json.dumps(report))
