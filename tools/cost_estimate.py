"""Flame Guard cost estimate: one data table -> totals (USD + KRW) for both builds.

usage: python tools/cost_estimate.py            -> prints totals and writes docs/COST_ESTIMATE.md + docs/report/cost.json
Prices: US street prices checked 7 Dec 2026 (sources per line). 'est' = no listing found, planning estimate.
"""
import json
from pathlib import Path

RATE = 1343            # KRW per USD, FRED DEXKOUS 23 Nov 2026
RATE_SRC = 'US Federal Reserve (FRED series DEXKOUS), 23 Nov 2026'
VAT = 0.10
CHECKED = '7 Dec 2026'

CATS = ['Edge & core', 'Access switching', 'Wireless', 'Security', 'Servers',
        'Fire alarm devices', 'Cabling, power & installation', 'Licences & support']

# (category, item, A model, A qty, A unit, B model, B qty, B unit, source, note)
# B = the exact models in our Packet Tracer files; end-of-sale, so priced refurbished.
L = [
 ('Edge & core', 'Edge router', 'Catalyst 8300 C8300-1N1S-6T', 1, 6552, 'ISR4331/K9 (refurb.)', 1, 300,
  'Staples $6,551.89 · Cables&Kits $224, PartsChase $289', 'PT has no Catalyst 8300; firewall ACL + PAT run on it in B'),
 ('Edge & core', 'Core switch', 'Catalyst 9500 C9500-24Y4C-A (StackWise Virtual pair)', 2, 25048, 'WS-C3650-24PS-S (refurb.)', 1, 300,
  'CDW $25,047.99, Staples $25,082 · NetworkTigers $156, Cables&Kits $292', 'A: pair = no single core failure; B: one core as in the .pkt'),
 ('Access switching', 'User access switches', 'Catalyst 9300 C9300-48P-A', 4, 9055, 'Existing 2960 + 4 ceiling hubs (reused)', 6, 0,
  'Staples $9,055.47, CDWG $8,189–9,426 · already installed, no purchase', 'B reuses what is in the building today'),
 ('Access switching', '3F access switch', '(included above)', 0, 0, 'WS-C3650-24PS-S (refurb.)', 1, 300,
  'as core switch', '3F has no network today'),
 ('Access switching', 'Fire-zone switches (PoE)', 'Catalyst 9200L C9200L-24P-4G-E', 6, 1826, 'WS-C3650-24PS-S (refurb.)', 6, 300,
  'CDW $1,825.99, SHI $1,844 · NetworkTigers $156, Cables&Kits $292', 'one per zone: 1F N/S, 2F N/E/S, 3F'),
 ('Access switching', 'Ceiling-hub replacements', 'Catalyst 9200L C9200L-24P-4G-E', 4, 1826, '—', 0, 0,
  'CDW $1,825.99', 'A replaces the 4 old Umbrix hubs'),
 ('Access switching', 'Uplink optics 10G', 'Cisco SFP-10G-SR', 12, 550, '—', 0, 0,
  'CDW $548–568, Staples $552', 'A: 4 × 9300 uplinks + 2 SVL links, 2 ends each'),
 ('Access switching', 'Uplink optics 1G', 'Cisco GLC-SX-MMD', 20, 300, 'GLC-SX-MMD compatible', 26, 30,
  'est. genuine $250–450 · compatible $20–80 (CDW Proline $77, FS.com)', 'A: 10 × 9200L uplinks; B: 13 fibre runs'),
 ('Wireless', 'Wireless LAN controller', 'Catalyst 9800-L-C-K9', 1, 8036, 'AIR-CT3504-K9 (refurb.)', 1, 600,
  'CDW $8,035.99–8,670 · Cables&Kits $616, Netmode $394', ''),
 ('Wireless', 'Indoor APs, high density', 'CW9166I Wi-Fi 6E', 11, 1720, 'AIR-AP3802I-x-K9 (refurb.)', 14, 130,
  'CDW $1,719.99 · Cables&Kits $129, DirectMacro $83', 'A: lecture rooms, hall, playground; B: all 14 new indoor APs'),
 ('Wireless', 'Indoor APs, offices', 'CW9164I Wi-Fi 6E', 8, 1533, 'Existing 2F APs (reused)', 5, 0,
  'CDW $1,362–1,805, Zones $1,554 · already installed, no purchase', 'A replaces the 5 old APs too'),
 ('Wireless', 'Outdoor APs, roof garden', 'CW9163E Wi-Fi 6E', 2, 1884, 'AIR-AP1562E-x-K9 (refurb.) + antennas', 2, 750,
  'CDW $1,883.99 · NetworkTigers $490, Orange $545; antennas est. $200', ''),
 ('Security', 'Firewall', 'Secure Firewall 1120 FPR1120-NGFW-K9', 1, 4450, 'ACL W19-EDGE-FW on the router', 1, 0,
  'CDW $4,449.99, Staples $4,615, SHI $4,739 · configuration on the existing router', 'A blocks sites by name (URL filtering); B by IP only'),
 ('Servers', 'DHCP/DNS + fire alert server', 'Dell PowerEdge R260 (1U)', 2, 3899, 'Dell PowerEdge R260 (1U)', 2, 3899,
  'dell.com configured price $3,899', 'same in both builds; a UCS C220 M7 would be ~$9k each'),
 ('Fire alarm devices', 'Smoke detectors + bases', 'Notifier FSP-951 + B300-6', 66, 70, 'same as A', 66, 70,
  'FireAlarm.com $60.99 + $9.19', '2F 31, 1F 30, 3F 5'),
 ('Fire alarm devices', 'Horn/strobe sirens', 'System Sensor P2RL', 40, 62, 'same as A', 40, 62,
  'JMAC $61.55, Newegg $124.99', '2F 31, 1F 4, 3F 5'),
 ('Fire alarm devices', 'Outdoor flame detectors', 'Honeywell FSL100-UVIR class', 3, 3000, 'same as A', 3, 3000,
  'SupplyHouse $2,650–4,337', 'roof garden (artificial grass)'),
 ('Fire alarm devices', 'Monitor modules for flame detectors', 'Notifier FMM-1', 3, 70, 'same as A', 3, 70,
  'est. $60–80', ''),
 ('Fire alarm devices', 'Fire alarm control panel package', 'Notifier NFS2-640 + enclosure, batteries, annunciator', 1, 7000, 'same as A', 1, 7000,
  'FireAlarm.com $4,435 bare panel; rest est.', 'the panel stays the life-safety device'),
 ('Fire alarm devices', 'NAC power extender for 40 sirens', 'Notifier/System Sensor NAC extender', 1, 800, 'same as A', 1, 800,
  'est.', ''),
 ('Fire alarm devices', 'Panel-to-network gateway', 'BACnet/IP gateway (BACNET-GW-3 class)', 1, 3000, 'same as A', 1, 3000,
  'surplus listing $2,924; est.', 'sends panel events to the alert server on VLAN 40'),
 ('Cabling, power & installation', 'Cat6A drops (installed, tested)', 'Cat6A U/FTP drop', 130, 275, 'Cat6A U/FTP drop', 125, 275,
  '2026 cost guides $200–400 per drop', 'A: 21 APs + 109 fire devices; B: 16 new APs + 109'),
 ('Cabling, power & installation', 'Fibre uplink runs (installed, tested)', 'OM4 run + LC patching', 14, 600, 'OM4 run + LC patching', 13, 600,
  '2026 cost guides $300–800 per run', 'core to each access/fire switch'),
 ('Cabling, power & installation', 'UPS (230 V)', 'APC Smart-UPS SMT3000RMI2U', 2, 1900, 'APC Smart-UPS SMT3000RMI2U', 2, 1900,
  'Zones $1,819 (120 V model), Newegg $1,801–2,425', 'keeps the PoE fire switches up in a power cut'),
 ('Cabling, power & installation', 'Rack, patch panels, cable management', 'Tripp Lite SR42UB + panels', 1, 3000, 'same as A', 1, 3000,
  'CDW $1,375–1,558 rack; panels est. $500–1,000', ''),
 ('Cabling, power & installation', 'Installation & commissioning labour', '2 engineers × 10 days (h)', 160, 90, 'same as A (hours)', 160, 90,
  'KOSA 2025 engineer wage + overhead ≈ 120,000–135,000 KRW/h billed', ''),
 ('Licences & support', 'Catalyst 9500 DNA Advantage, 3 yr', 'C9500-DNA-L-A-3Y', 2, 5786, '—', 0, 0,
  'CDW $5,786', 'required with every Catalyst 9000 order'),
 ('Licences & support', 'Catalyst 9300 DNA Advantage, 3 yr', 'C9300-DNA-A-48-3Y', 4, 3050, '—', 0, 0,
  'CDW $3,050, Hummingbird $2,656', ''),
 ('Licences & support', 'Catalyst 9200L DNA Advantage, 3 yr', 'C9200L-DNA-A-24-3Y', 10, 1627, '—', 0, 0,
  'CDW $1,627, Zones $1,748', ''),
 ('Licences & support', 'AP DNA Advantage, 3 yr', 'AIR-DNA-A-3Y', 21, 388, '—', 0, 0,
  'CDW $388, Zones $442', ''),
 ('Licences & support', 'Firewall Threat + Malware + URL, 3 yr', 'L-FPR1120T-TMC-3Y', 1, 3290, '—', 0, 0,
  'CDW $3,290', ''),
 ('Licences & support', 'Hardware support (TAC + replacement)', 'Smart Net Total Care, 1 yr (~8 % of network HW)', 1, 13700, 'Spares (1 × 3650, 2 × 3802I) + 3rd-party maintenance, 1 yr', 1, 1360,
  'est., about 8 % of network hardware per year · est.; Cisco support for the 3650 ended 31 Oct 2026', 'B cannot buy Cisco support any more'),
]

COLS = ('cat', 'item', 'a_model', 'a_qty', 'a_unit', 'b_model', 'b_qty', 'b_unit', 'source', 'note')
rows = [dict(zip(COLS, r)) for r in L]
for r in rows:
    r['a_total'] = r['a_qty'] * r['a_unit']
    r['b_total'] = r['b_qty'] * r['b_unit']


def totals(key):
    by = {c: sum(r[key] for r in rows if r['cat'] == c) for c in CATS}
    sub = sum(by.values())
    return by, sub, round(sub * VAT), sub + round(sub * VAT)


A = totals('a_total'); B = totals('b_total')
usd = lambda v: '${:,.0f}'.format(v)
krw = lambda v: '₩{:,.0f}'.format(v * RATE)
krwm = lambda v: '₩{:,.1f}M'.format(v * RATE / 1e6)

out = {'rate': RATE, 'rate_src': RATE_SRC, 'checked': CHECKED, 'vat': VAT, 'cats': CATS, 'rows': rows,
       'A': {'by': A[0], 'sub': A[1], 'vat': A[2], 'total': A[3]},
       'B': {'by': B[0], 'sub': B[1], 'vat': B[2], 'total': B[3]}}

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    (root / 'docs/report').mkdir(parents=True, exist_ok=True)
    (root / 'docs/report/cost.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
    for name, t in (('A recommended', A), ('B packet tracer', B)):
        print(name)
        for c in CATS: print('   %-32s %10s %16s' % (c, usd(t[0][c]), krw(t[0][c])))
        print('   subtotal %s %s | VAT %s | total %s %s' % (usd(t[1]), krw(t[1]), usd(t[2]), usd(t[3]), krw(t[3])))
    # markdown
    md = ['# W19 cost estimate (Team Flame Guard)', '',
          'Generated by `tools/cost_estimate.py`. Prices: US street prices checked %s; 1 USD = %s KRW (%s); VAT 10 %% shown separately.' % (CHECKED, '{:,}'.format(RATE), RATE_SRC), '',
          '| | A) Recommended: current Cisco | B) Packet Tracer models (refurbished) |', '|---|---|---|']
    for c in CATS: md.append('| %s | %s · %s | %s · %s |' % (c, usd(A[0][c]), krwm(A[0][c]), usd(B[0][c]), krwm(B[0][c])))
    md += ['| **Subtotal (ex VAT)** | **%s · %s** | **%s · %s** |' % (usd(A[1]), krw(A[1]), usd(B[1]), krw(B[1])),
           '| VAT 10 %% | %s · %s | %s · %s |' % (usd(A[2]), krw(A[2]), usd(B[2]), krw(B[2])),
           '| **Total incl. VAT** | **%s · %s** | **%s · %s** |' % (usd(A[3]), krw(A[3]), usd(B[3]), krw(B[3])), '',
           '## Line items', '', '| Category | Item | A model | A qty × unit | A total | B model | B qty × unit | B total | Source |', '|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        md.append('| %s | %s | %s | %s × %s | %s | %s | %s × %s | %s | %s |' % (r['cat'], r['item'], r['a_model'], r['a_qty'], usd(r['a_unit']), usd(r['a_total']),
                                                                         r['b_model'], r['b_qty'], usd(r['b_unit']), usd(r['b_total']), r['source']))
    (root / 'docs/COST_ESTIMATE.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
