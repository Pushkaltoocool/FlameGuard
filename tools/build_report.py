"""Build the Flame Guard final report: template + cost chapter -> HTML -> PDF (headless Chrome).

usage: python tools/build_report.py
"""
import html, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import cost_estimate as ce  # noqa: E402

R = ROOT / 'docs/report'
usd = lambda v: '${:,.0f}'.format(v)
krwm = lambda v: '₩{:,.1f}M'.format(v * ce.RATE / 1e6)
krw = lambda v: '₩{:,.0f}'.format(v * ce.RATE)
e = html.escape
A, B, CATS = ce.out['A'], ce.out['B'], ce.CATS
SHARED = ('Servers', 'Fire alarm devices', 'Cabling, power & installation')
shared_a = sum(A['by'][c] for c in SHARED)
net_a = A['sub'] - shared_a
net_b = B['sub'] - sum(B['by'][c] for c in SHARED)


def chart():
    W, lab, top, rh = 760, 190, 30, 34
    mx = max(max(A['by'].values()), max(B['by'].values()))
    sc = (W - lab - 120) / mx
    s = ['<svg viewBox="0 0 %d %d" width="100%%" xmlns="http://www.w3.org/2000/svg" font-family="Mont">' % (W, top + rh * len(CATS) + 12),
         '<rect width="100%" height="100%" fill="#fff"/>',
         '<rect x="%d" y="6" width="12" height="9" fill="#f0932b"/><text x="%d" y="14" font-size="9.5" font-weight="700" fill="#282028">A) Recommended – current Cisco</text>' % (lab, lab + 17),
         '<rect x="%d" y="6" width="12" height="9" fill="#8f878d"/><text x="%d" y="14" font-size="9.5" font-weight="700" fill="#282028">B) Packet Tracer models, refurbished</text>' % (lab + 230, lab + 247)]
    for i, c in enumerate(CATS):
        y = top + i * rh
        s.append('<text x="%d" y="%d" font-size="9.5" font-weight="600" fill="#2a2329" text-anchor="end">%s</text>' % (lab - 10, y + 16, e(c)))
        for j, (t, col) in enumerate(((A, '#f0932b'), (B, '#8f878d'))):
            v = t['by'][c]; w = max(v * sc, 1.5); yy = y + 3 + j * 13
            s.append('<rect x="%d" y="%d" width="%.1f" height="11" fill="%s"/>' % (lab, yy, w, col))
            s.append('<text x="%.1f" y="%d" font-size="8.5" font-weight="700" fill="#2a2329">%s</text>' % (lab + w + 5, yy + 9, usd(v)))
        s.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="#eee"/>' % (lab - 180, W, y + rh - 2, y + rh - 2))
    s.append('</svg>')
    return '\n'.join(s)


def cost_section():
    c = []
    c.append('''<section class="opener"><div class="grain"></div><div class="smoke"></div><div class="flames"></div>
  <div class="num">08</div>
  <div class="ttl"><h1 data-short="8 · Cost estimate">Cost estimate</h1>
  <div class="lead">Two complete builds, every price checked against a current listing, in US dollars and Korean won.</div>
  <ul class="inthis"><li><span>8.1</span>The two builds in plain words</li><li><span>8.2</span>Where the money goes</li><li><span>8.3</span>Itemised estimate</li><li><span>8.4</span>Assumptions and changes</li></ul></div>
</section>''')
    c.append('<section>')
    c.append('<h2><span class="n">8.1</span>The two builds in plain words</h2>')
    c.append('''<div class="two nobreak" style="margin:2mm 0 4mm">
  <div class="callout dark" style="margin:0"><span class="lbl">A) Recommended build – current Cisco, new</span>
  <div style="font-family:Slab;font-size:22pt;color:#ffcf3f;line-height:1.1">%s</div><div style="font-weight:700;margin-bottom:2mm">%s incl. 10 %% VAT</div>
  <p style="text-align:left">What we would actually buy: Catalyst 8300 edge, a Catalyst 9500 core pair, Catalyst 9300/9200L access, a 9800-L controller with 21 Wi-Fi 6E APs, a Secure Firewall 1120, three years of licences and support.</p></div>
  <div class="callout" style="margin:0"><span class="lbl">B) Packet Tracer build – the models we simulated</span>
  <div style="font-family:Slab;font-size:22pt;color:#282028;line-height:1.1">%s</div><div style="font-weight:700;margin-bottom:2mm">%s incl. 10 %% VAT</div>
  <p style="text-align:left">Exactly the devices in <code>W19-final.pkt</code> (ISR4331, 3650, WLC-3504, Aironet 3802I/1562E). They are end-of-sale, so they are priced refurbished, and existing hubs, switches and 5 APs are reused.</p></div>
</div>''' % (usd(A['total']), krw(A['total']), usd(B['total']), krw(B['total'])))
    c.append('''<div class="kpis">
  <div class="kpi"><div class="v">≈ %s</div><div class="k">shared by both builds: fire alarm, servers, cabling, power and labour</div></div>
  <div class="kpi"><div class="v">%s</div><div class="k">network hardware + licences in A (new, supported, Wi-Fi 6E)</div></div>
  <div class="kpi"><div class="v">%s</div><div class="k">network hardware + support in B (refurbished, unsupported)</div></div>
  <div class="kpi"><div class="v">%s</div><div class="k">exchange rate used (1 USD), %s</div></div>
</div>''' % ('$%dk' % round(shared_a / 1000), usd(net_a), usd(net_b), '₩{:,}'.format(ce.RATE), 'FRED, 23 Nov 2026'))
    c.append('''<p>The cost does not split the way people expect. About <b>%s</b> of either build has nothing to do with which Cisco models we pick. It is the fire alarm itself (detectors, sirens, a real fire panel and its network gateway), the two servers, %s cable drops, fibre, UPS power and installation labour. The difference between the builds is almost entirely <b>network hardware and licences</b>: about %s for new, supported Catalyst and Wi-Fi 6E equipment, against about %s for refurbished copies of the Packet Tracer models.</p>
<p>B looks cheap, but it cannot be bought as a serious option. Cisco support for the 3650 ended on 31 Oct 2026, the WLC-3504 follows on 31 Jan 2027, and the Aironet APs in 2027–2028. No security updates or hardware replacement would be available. B shows that our simulated design is sound and what it would cost in parts. <b>A is the build we recommend</b> for W19, because it has the same design with supported hardware, a redundant core, faster Wi-Fi and a firewall that filters by name.</p>''' % ('$%dk' % round(shared_a / 1000), 130, usd(net_a), usd(net_b)))
    c.append('<h2><span class="n">8.2</span>Where the money goes</h2>')
    c.append('<figure>%s<figcaption><b>Figure 8.1</b> Cost by category, excluding VAT. The fire alarm, servers and cabling/installation bars are almost identical in both builds; the network categories make the difference.</figcaption></figure>' % chart())
    c.append('<table><thead><tr><th>Category</th><th class="r">A) Recommended</th><th class="r">A in KRW</th><th class="r">B) Packet Tracer</th><th class="r">B in KRW</th></tr></thead><tbody>')
    for cat in CATS:
        c.append('<tr><td>%s</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td></tr>' % (e(cat), usd(A['by'][cat]), krwm(A['by'][cat]), usd(B['by'][cat]), krwm(B['by'][cat])))
    c.append('<tr class="sub"><td>Subtotal (ex VAT)</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td></tr>' % (usd(A['sub']), krwm(A['sub']), usd(B['sub']), krwm(B['sub'])))
    c.append('<tr><td>VAT 10 %%</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td></tr>' % (usd(A['vat']), krwm(A['vat']), usd(B['vat']), krwm(B['vat'])))
    c.append('<tr class="total"><td>Total incl. VAT</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td></tr></tbody></table>' % (usd(A['total']), krwm(A['total']), usd(B['total']), krwm(B['total'])))

    c.append('<h2 style="break-before:page"><span class="n">8.3</span>Itemised estimate</h2>')
    c.append('<p style="font-size:8.6pt">Unit prices are US street prices checked on %s; the source column names the listing used (several listings where they differ). Lines marked <i>est.</i> had no current listing and are planning estimates. "—" means the build does not need the item.</p>' % ce.CHECKED)
    for key, title in (('a', 'A) Recommended build – current Cisco, new'), ('b', 'B) Packet Tracer build – simulated models, refurbished')):
        T = A if key == 'a' else B
        c.append('<h3>%s</h3>' % title)
        c.append('<table style="font-size:7.3pt"><thead><tr><th style="width:21%%">Item</th><th style="width:30%%">Model</th><th class="r">Qty</th><th class="r">Unit</th><th class="r">Total</th><th style="width:25%%">Price source</th></tr></thead><tbody>')
        for cat in CATS:
            items = [r for r in ce.rows if r['cat'] == cat and r[key + '_qty']]
            c.append('<tr class="sub"><td colspan="4">%s</td><td class="r">%s</td><td class="r" style="color:#6d6469">%s</td></tr>' % (e(cat), usd(T['by'][cat]), krwm(T['by'][cat])))
            for r in items:
                src = r['source'].split(' · ')[0 if key == 'a' else -1]
                unit = usd(r[key + '_unit']) if r[key + '_unit'] else ('reused' if 'reused' in r[key + '_model'] else 'no cost')
                c.append('<tr><td>%s</td><td>%s</td><td class="r">%s</td><td class="r">%s</td><td class="r"><b>%s</b></td><td style="color:#6d6469">%s</td></tr>' % (
                    e(r['item']), e(r[key + '_model']), r[key + '_qty'], unit, usd(r[key + '_total']), e(src)))
        c.append('<tr class="total"><td colspan="4">Subtotal, excluding VAT</td><td class="r">%s</td><td class="r">%s</td></tr></tbody></table>' % (usd(T['sub']), krw(T['sub'])))
    c.append('<h2 style="break-before:page"><span class="n">8.4</span>Assumptions and changes</h2>')
    c.append('''<div class="two"><div><h3>Assumptions</h3><ul class="clean">
<li><b>Quantities</b> come from <code>w19-network.json</code>: 21 APs, 109 fire devices (66 smoke, 3 flame, 40 sirens), 6 fire-zone switches.</li>
<li><b>Exchange rate</b> 1 USD = %s KRW (%s). KRW figures move with the rate.</li>
<li><b>Prices</b> are US reseller prices; Korean distributor prices, import duty and shipping will differ. VAT (10 %%) is shown separately.</li>
<li><b>Labour</b> 2 engineers × 10 days at $90/h, about 121,000 KRW/h. This is in line with the KOSA engineer wage plus normal integrator overhead. Cabling labour is inside the per-drop price.</li>
<li><b>Closet</b> not accessible: existing closet cabling and power are assumed usable.</li>
<li><b>Not included:</b> the licensed fire-alarm contractor and fire-department inspection required in Korea, and building works.</li></ul></div>
<div><h3>What changed from the earlier estimate</h3><ul class="clean">
<li><b>Build B re-priced as refurbished.</b> It had been priced near list for end-of-sale parts: a 3650 at $5,976 instead of about $300, and a 3802I AP at $2,601 instead of about $130.</li>
<li><b>Licences corrected.</b> DNA Advantage priced per switch model (the 9500 and 9300 licences cost far more than the old $1,200 average); the firewall subscription uses an orderable SKU.</li>
<li><b>Fire devices re-checked:</b> detector + base $70 (was $107), siren $62 (was $125), flame detector $3,000 (was $2,500); monitor modules, a NAC power extender and a costed gateway added.</li>
<li><b>Servers:</b> Dell R260 in both builds instead of UCS C220 M7 (an alert/DHCP server does not need a $9k server).</li>
<li><b>Exchange rate</b> updated from 1,460 to %s KRW.</li>
<li><b>Old totals</b> (ex VAT): A $307,536, B $194,139 → <b>new</b> A %s, B %s.</li></ul></div></div>''' % ('{:,}'.format(ce.RATE), ce.RATE_SRC, '{:,}'.format(ce.RATE), usd(A['sub']), usd(B['sub'])))
    c.append('</section>')
    return '\n'.join(c)


if __name__ == '__main__':
    tpl = (R / 'report_template.html').read_text(encoding='utf-8')
    out = R / 'FlameGuard_Final_Report.html'
    doc = tpl.replace('<!--COST-->', cost_section())
    # wrap every chapter (opener band + its pages) in a named page so the band can start at the top edge
    parts = doc.split('<section class="opener">')
    doc = parts[0]
    for i, part in enumerate(parts[1:]):
        if i == len(parts) - 2:
            j = part.index('<!-- ================= REFERENCES')
            part = part[:j] + '</div>' + chr(10) + part[j:]
        else:
            part = part + '</div>' + chr(10)
        doc += '<div class="chap"><section class="opener">' + part
    out.write_text(doc, encoding='utf-8')
    pdf = R / 'FlameGuard_Final_Report.pdf'
    chrome = next(p for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                              r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe') if Path(p).exists())
    subprocess.run([chrome, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--allow-file-access-from-files',
                    '--print-to-pdf=' + str(pdf), out.as_uri()], check=True, capture_output=True, timeout=180)
    print('wrote', pdf, pdf.stat().st_size)
