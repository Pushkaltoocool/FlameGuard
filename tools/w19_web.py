"""Web pages served inside the Packet Tracer files (called by tools/w19_ipplan.py).

Packet Tracer's web browser renders a small HTML subset only (Qt rich text): tables with bgcolor/width/cellpadding,
<font color/size/face>, <b>, <i>, <br>, <hr>, <center>, <a href>, <img src>, simple inline colours. No CSS layout, no
JavaScript, no forms. Every page below is built from those parts only: a dark, fire-red theme made of nested tables.
"""
import base64
import io

BG, PANEL, PANEL2, RED, ORANGE, AMBER, TEXT, MUTED, GREEN = (
    '#140606', '#220a08', '#2d0f0b', '#c8170d', '#ff5a1f', '#ffb347', '#f6ece8', '#c9a9a0', '#36d67a')
FONT = 'Arial'


def logo_jpg(width=560, height=150):
    """Banner: a stylised flame + 'TEAM FLAME GUARD', drawn with Pillow, returned as base64 JPEG."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    im = Image.new('RGB', (width, height), BG)
    d = ImageDraw.Draw(im)
    for i in range(height):                                    # dark red glow from the bottom
        t = i / height
        d.line([(0, i), (width, i)], fill=(int(20 + 40 * t ** 2), int(6 + 4 * t), 6))
    glow = Image.new('RGB', (width, height), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    cx, base = 78, height - 18
    for r, col in ((62, (120, 20, 6)), (48, (200, 40, 10)), (34, (255, 90, 31)), (20, (255, 179, 71)), (9, (255, 236, 170))):
        g.polygon([(cx - r * 0.8, base), (cx - r * 0.95, base - r * 0.9), (cx - r * 0.35, base - r * 1.6),
                   (cx - r * 0.1, base - r * 1.15), (cx + r * 0.15, base - r * 2.2), (cx + r * 0.55, base - r * 1.3),
                   (cx + r * 0.9, base - r * 0.8), (cx + r * 0.8, base)], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(2))
    im = Image.composite(glow, im, glow.convert('L').point(lambda v: 255 if v > 8 else 0))
    d = ImageDraw.Draw(im)
    try:
        big = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 44)
        small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 18)
    except OSError:
        big = small = ImageFont.load_default()
    d.text((160, 38), 'TEAM FLAME GUARD', fill=(246, 236, 232), font=big)
    d.text((162, 92), 'W19 Endicott  -  networked fire safety', fill=(255, 179, 71), font=small)
    d.line([(162, 122), (width - 24, 122)], fill=(200, 23, 13), width=3)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=88, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def _f(text, color=TEXT, size=None, bold=False):
    s = '<font face="%s" color="%s"%s>%s</font>' % (FONT, color, ' size="%s"' % size if size else '', text)
    return '<b>%s</b>' % s if bold else s


NAV = [('index.html', 'Home'), ('status.html', 'Fire system'), ('scenarios.html', 'Scenarios S1-S5'),
       ('network.html', 'Network'), ('wifi.html', 'Wi-Fi'), ('team.html', 'Team')]


def _page(title, active, body):
    nav = ''.join('<td bgcolor="%s" align="center"><a href="%s">%s</a></td>'
                  % (RED if href == active else PANEL2, href, _f(label, '#ffffff' if href == active else AMBER, bold=True))
                  for href, label in NAV)
    return '\n'.join([
        '<html><head><title>%s - Team Flame Guard</title></head>' % title,
        '<body bgcolor="%s" text="%s" link="%s" vlink="%s">' % (BG, TEXT, AMBER, AMBER),
        '<table width="100%%" cellpadding="0" cellspacing="0" bgcolor="%s">' % BG,
        '<tr><td bgcolor="%s" height="6"></td></tr>' % RED,
        '<tr><td bgcolor="%s" align="center"><img src="flameguard.jpg" width="560" height="150" alt="Team Flame Guard"></td></tr>' % BG,
        '<tr><td><table width="100%%" cellpadding="8" cellspacing="2" bgcolor="%s"><tr>%s</tr></table></td></tr>' % (BG, nav),
        '<tr><td><table width="100%%" cellpadding="14" cellspacing="0" bgcolor="%s"><tr><td>' % BG,
        body,
        '</td></tr></table></td></tr>',
        '<tr><td bgcolor="%s" align="center"><br>%s<br>%s<br><br></td></tr>' % (
            PANEL, _f('Team Flame Guard - Computer Networks PBL - WSU W19 Endicott Building (Start-up Hall)', MUTED, 2),
            _f('Served by WEB-PORTAL 203.0.113.10 (simulated Internet) - www.flameguard.w19', MUTED, 2)),
        '<tr><td bgcolor="%s" height="6"></td></tr>' % RED,
        '</table></body></html>'])


def _table(header, rows, widths=None):
    th = ''.join('<td bgcolor="%s"%s>%s</td>' % (RED, ' width="%s"' % widths[i] if widths else '', _f(h, '#ffffff', bold=True))
                 for i, h in enumerate(header))
    trs = []
    for i, r in enumerate(rows):
        bg = PANEL if i % 2 == 0 else PANEL2
        trs.append('<tr>%s</tr>' % ''.join('<td bgcolor="%s">%s</td>' % (bg, c if c.startswith('<') else _f(c)) for c in r))
    return '<table width="100%%" cellpadding="7" cellspacing="1" bgcolor="%s"><tr>%s</tr>%s</table>' % (BG, th, ''.join(trs))


def _h(text):
    return '<br>%s<br><table width="100%%" cellpadding="0" cellspacing="0"><tr><td bgcolor="%s" height="3"></td></tr></table><br>' % (
        _f(text, ORANGE, 5, True), RED)


def _ok(text='ARMED'):
    return _f('&#9679; ' + text, GREEN, bold=True)


def portal_pages(info):
    """info: zones [(zone, area, switch, detectors, sirens)], vlans [(id, name, subnet, use)], ssids [(ssid, vlan, who)],
    scenarios [(id, title, what, result)], team [names], counts {...}"""
    c = info['counts']
    tiles = ''.join(
        '<td bgcolor="%s" align="center" width="25%%"><br>%s<br>%s<br><br></td>' % (PANEL2, _f(str(v), AMBER, 6, True), _f(k, MUTED, 2))
        for k, v in (('networked detectors', c['detectors']), ('networked sirens', c['sirens']),
                     ('access points (1F/2F/3F)', c['aps']), ('fire zones', len(info['zones']))))
    home = ''.join([
        '<table width="100%%" cellpadding="16" cellspacing="0" bgcolor="%s"><tr><td>' % PANEL,
        _f('W19 FIRE-SAFETY NETWORK', ORANGE, 2, True), '<br>',
        _f('Save the professor\'s life when fires.', '#ffffff', 6, True), '<br><br>',
        _f('Every professor\'s office, the Dean\'s office, the Conference Room and the TA office in W19 has a networked smoke '
           'detector and siren on an isolated fire VLAN (40). Detectors report to the alert server FIRE-IOT-SRV within one second; '
           'its rules sound the room siren, the floor and - if two zones confirm - the whole building.', TEXT, 3),
        '</td></tr></table><br>',
        '<table width="100%%" cellpadding="0" cellspacing="6" bgcolor="%s"><tr>%s</tr></table>' % (BG, tiles),
        _h('Live system status (simulated board)'),
        _table(['Zone', 'Area', 'Zone switch', 'Detectors', 'Sirens', 'Status'],
               [[z, a, s, str(dn), str(sn), _ok()] for z, a, s, dn, sn in info['zones']]),
        '<br>', _table(['Service', 'Address', 'Status'], [
            ['Fire alert server FIRE-IOT-SRV', '10.19.60.20 (VLAN 60)', _ok('ONLINE')],
            ['DHCP / DNS W19-SRV', '10.19.60.10 (VLAN 60)', _ok('ONLINE')],
            ['Wireless controller W19-WLC', '10.19.99.5 (VLAN 99)', _ok('ONLINE')],
            ['Edge firewall W19-R1 (ACL W19-EDGE-FW)', '10.19.255.1 / 172.16.19.2', _ok('FILTERING')]]),
        _h('Quick links'),
        _table(['Page', 'What you find there'], [
            ['<a href="status.html">%s</a>' % _f('Fire system', AMBER, bold=True), 'Every zone, switch, detector and siren, and how the alert rules work'],
            ['<a href="scenarios.html">%s</a>' % _f('Scenarios S1-S5', AMBER, bold=True), 'The five fire drills we demonstrate in Packet Tracer'],
            ['<a href="network.html">%s</a>' % _f('Network', AMBER, bold=True), 'VLANs, addressing and the firewall rules'],
            ['<a href="wifi.html">%s</a>' % _f('Wi-Fi', AMBER, bold=True), 'Networks (SSIDs) on every floor'],
            ['<a href="team.html">%s</a>' % _f('Team', AMBER, bold=True), 'Who we are']]),
    ])
    status = ''.join([
        _h('Fire zones'),
        _table(['Zone', 'Area', 'Zone switch', 'Detectors', 'Sirens', 'Status'],
               [[z, a, s, str(dn), str(sn), _ok()] for z, a, s, dn, sn in info['zones']]),
        _h('How an alarm travels'),
        _table(['Step', 'What happens', 'Time'], [
            ['1', 'A detector\'s smoke level passes 40 % and it reports Alarm = 1 to FIRE-IOT-SRV (VLAN 40 to VLAN 60, ACL FIRE-IN)', '&lt; 1 s'],
            ['2', 'Room rule: the siren in the same room turns on', '&lt; 1 s'],
            ['3', 'Floor rule: the other sirens on that floor turn on', '&lt; 1 s'],
            ['4', 'General alarm: zone detectors on 2F sound every reachable siren in the building', '&lt; 1 s'],
            ['5', 'Heartbeat: while in alarm each detector repeats its report every 5 s, so a lost packet cannot leave a siren silent', 'every 5 s']]),
        _h('Zone redundancy'),
        _f('Each zone has its own switch. If a fire destroys one zone switch or its uplink (scenario S5), detectors in the other zones '
           'still reach the server and the general-alarm rules still sound every siren outside the damaged zone.', TEXT, 3),
    ])
    scen = _h('Fire scenarios demonstrated in Packet Tracer') + _table(
        ['#', 'Scenario', 'What we simulate', 'Expected result'], [[a, b, c_, d] for a, b, c_, d in info['scenarios']])
    network = ''.join([
        _h('VLANs and addressing (10.19.0.0/16)'),
        _table(['VLAN', 'Name', 'Subnet', 'Used for'], [[str(v), n, s, u] for v, n, s, u in info['vlans']]),
        _h('Firewall (W19-R1, ACL W19-EDGE-FW)'),
        _table(['Rule', 'Action'], [
            ['Any W19 address to tiktok.com (203.0.113.30)', _f('DENY', '#ff6b6b', bold=True)],
            ['Fire VLAN 40 to the Internet', _f('DENY', '#ff6b6b', bold=True)],
            ['Everything else (portal, google.com, ...)', _f('PERMIT', GREEN, bold=True)]]),
    ])
    wifi = ''.join([
        _h('Wi-Fi in W19 (WPA2, controller W19-WLC)'),
        _table(['Network (SSID)', 'VLAN', 'For'], [[s, v, w] for s, v, w in info['ssids']]),
        '<br>', _f('Both networks need a password (WPA2-PSK, AES). Ask the W19 office for it. The same networks are on '
                   '1F, 2F and 3F (including the roof garden), so you stay connected when you move between floors.', TEXT, 3),
    ])
    team = ''.join([
        _h('Team Flame Guard'),
        _table(['Member', 'Role'], [[n, 'Team member'] for n in info['team']]),
        '<br>', _f('Course: Computer Networks (PBL), Prof. Edward Youngil Kim. Project: "Save the Professor\'s Life When Fires".', MUTED, 3),
    ])
    return {'index.html': _page('Home', 'index.html', home), 'status.html': _page('Fire system', 'status.html', status),
            'scenarios.html': _page('Scenarios', 'scenarios.html', scen), 'network.html': _page('Network', 'network.html', network),
            'wifi.html': _page('Wi-Fi', 'wifi.html', wifi), 'team.html': _page('Team', 'team.html', team),
            'flameguard.jpg': logo_jpg()}


def google_pages():
    letters = ''.join('<font face="Arial" size="7" color="%s"><b>%s</b></font>' % (c, l) for l, c in
                      zip('Google', ('#4285f4', '#ea4335', '#fbbc05', '#4285f4', '#34a853', '#ea4335')))
    return {'index.html': '\n'.join([
        '<html><head><title>Google (simulated)</title></head><body bgcolor="#ffffff" text="#202124">',
        '<br><br><br><center>%s<br><br>' % letters,
        '<table width="60%" cellpadding="10" cellspacing="0" bgcolor="#dfe1e5"><tr><td bgcolor="#ffffff">'
        '<font face="Arial" color="#9aa0a6">Search Google or type a URL</font></td></tr></table><br>',
        '<font face="Arial" size="2" color="#5f6368">Simulated www.google.com on WEB-GOOGLE 203.0.113.20 (Packet Tracer lab).<br>'
        'Reachable from every W19 VLAN: the edge firewall permits it.</font></center></body></html>'])}


def tiktok_pages():
    return {'index.html': '\n'.join([
        '<html><head><title>TikTok (simulated)</title></head><body bgcolor="#000000" text="#ffffff">',
        '<br><br><center><font face="Arial" size="7" color="#25f4ee"><b>Tik</b></font>'
        '<font face="Arial" size="7" color="#fe2c55"><b>Tok</b></font><br><br>',
        '<font face="Arial" size="4">Simulated tiktok.com on WEB-TIKTOK 203.0.113.30 (Packet Tracer lab).</font><br><br>',
        '<font face="Arial" size="3" color="#fe2c55"><b>If you can read this from inside W19, the firewall is NOT blocking it.</b></font><br>',
        '<font face="Arial" size="2" color="#aaaaaa">From a W19 PC the request should time out: W19-R1 ACL W19-EDGE-FW denies 203.0.113.30.</font>',
        '</center></body></html>'])}
