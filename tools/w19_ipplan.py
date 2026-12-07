"""Generate the W19 IP plan and every Packet Tracer config for the FINAL upgraded network and its demo files.

    python tools/w19_ipplan.py                          # adds the final design to w19-network.json, writes
                                                        # pt_config["final" + demos], "ip_plan" and docs/IP_PLAN.md
    FG_SKIP_3D=1 python tools/w19_sync.py build final   # then build each file (close Packet Tracer first)
    FG_SKIP_3D=1 python tools/w19_sync.py build demo-fire      (also demo-wifi, demo-security)

Files (variants in w19-network.json):
    final          W19-final.pkt          the consolidated upgraded network (everything below in one file)
    demo-fire      W19-demo-fire.pkt      fire IoT only, scenarios S1-S5 (replaces the retired W19-fire-demo.pkt)
    demo-wifi      W19-demo-wifi.pkt      WLC + every AP + wireless laptops/phones on 1F/2F/3F
    demo-security  W19-demo-security.pkt  PCs + core + edge firewall + simulated Internet (portal works, tiktok.com blocked)
    draft / as-is  unchanged: the older draft configs in the JSON (pt_config["draft"]) are kept as they were.

Everything is derived from the devices and links in w19-network.json, so adding a device + link and re-running keeps
the plan whole.
"""
import ipaddress
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import w19_sync as sync  # noqa: E402
import w19_web as web    # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NET = ROOT / 'w19-network.json'
DOC = ROOT / 'docs' / 'IP_PLAN.md'

SITE = '10.19.0.0/16'
TRANSIT = {'R1-CORE': ('10.19.255.0/30', '10.19.255.1', '10.19.255.2'),
           'R1-ISP': ('172.16.19.0/30', '172.16.19.2', '172.16.19.1')}   # campus/ISP hand-off (closet not surveyed)
DHCP_SRV, IOT_SRV, WLC_IP = '10.19.60.10', '10.19.60.20', '10.19.99.5'
IOT_USER, IOT_PASS = 'flameguard', 'flameguard'
NATIVE = 999
INET_NET, INET_GW = '203.0.113.0/24', '203.0.113.1'                  # simulated Internet (documentation range)
INET = {'PUBLIC-DNS': '203.0.113.53', 'WEB-PORTAL': '203.0.113.10', 'WEB-GOOGLE': '203.0.113.20', 'WEB-TIKTOK': '203.0.113.30'}
TIKTOK = INET['WEB-TIKTOK']
PUBLIC_NAMES = [('www.flameguard.w19', INET['WEB-PORTAL']), ('flameguard.w19', INET['WEB-PORTAL']),
                ('portal.w19.local', INET['WEB-PORTAL']), ('www.google.com', INET['WEB-GOOGLE']),
                ('google.com', INET['WEB-GOOGLE']), ('tiktok.com', TIKTOK), ('www.tiktok.com', TIKTOK)]

# Wi-Fi: WPA2-PSK (AES) on every SSID. Students get one SSID everywhere; the AP group of each floor maps it to that
# floor's student VLAN (1F -> 32, 2F -> 34, 3F -> 36; 38 is the spare pool for events/overflow).
PSK = {'W19-STAFF': 'FlameGuard-Staff-2026', 'W19-STUDENT': 'W19-Student-2026'}
WLC_IFACES = [('staff', 30), ('student-1f', 32), ('student-2f', 34), ('student-3f', 36), ('student-spare', 38)]
WLANS = [(1, 'W19-STAFF', 'W19-STAFF', 'staff', 30), (2, 'W19-STUDENT-1F', 'W19-STUDENT', 'student-1f', 32),
         (3, 'W19-STUDENT-2F', 'W19-STUDENT', 'student-2f', 34), (4, 'W19-STUDENT-3F', 'W19-STUDENT', 'student-3f', 36)]
WLC_ADMIN = ('admin', 'FlameGuard2026')

MGMT = {'W19-CORE': '10.19.99.1', 'W19-WLC': WLC_IP,
        '1F-ACC': '10.19.99.11', '2F-ACC': '10.19.99.12', '3F-ACC': '10.19.99.13',
        '1F-HUB-1': '10.19.99.21', '1F-HUB-2': '10.19.99.22', '02F_HUB_A': '10.19.99.23', '02F_HUB_B': '10.19.99.24',
        '1F-FIRE-N': '10.19.99.41', '1F-FIRE-S': '10.19.99.42', '2F-FIRE-N': '10.19.99.43', '2F-FIRE-E': '10.19.99.44',
        '2F-FIRE-S': '10.19.99.45', '3F-FIRE': '10.19.99.46'}
SERVERS = {'W19-SRV (DHCP/DNS)': DHCP_SRV, 'FIRE-IOT-SRV': IOT_SRV}
# PC groups: research labs / lecture rooms -> VLAN 20, staff offices -> VLAN 10
PC_VLAN = lambda name: 20 if re.search(r'PC (1\d\d|201|215|216|217)\b', name) else 10
FIRE_SOURCE = 'FIRE 221 (smoke source)'
OLD_CAR = 'C:/Program Files/Cisco Packet Tracer 9.0.1/saves/04 IoT/Solution Examples/smoke_detector.pkt'
LAPTOP_TPL = 'C:/Program Files/Cisco Packet Tracer 9.0.1/saves/01 Networking/Wireless/Wireless LAN/802_11a_b_g_n.pkt'
PHONE_TPL = 'C:/Program Files/Cisco Packet Tracer 9.0.1/saves/01 Networking/Wireless/5G/5G.pkt'
# Detectors report to the server only when Alarm changes (not on every 1 % smoke step): with ~100 detectors the
# per-second level reports flooded Packet Tracer and the rules fired late or never.
DETECTOR_PATCH = [
    ['\tlevel = newLevel;\n\tif (level > ALARM_LEVEL)\n\t\tsetState(1);\n\telse\n\t\tsetState(0);\n\t\n\tsendReport();',
     '\tlevel = newLevel;\n\tvar ns = level > ALARM_LEVEL ? 1 : 0;   // Flame Guard: report on alarm change only\n\tif (ns !== state)\n\t\tsetState(ns);'],
    ['    level = newLevel\n    if level > ALARM_LEVEL:\n        setState(1)\n    else:\n        setState(0)\n\n    sendReport()',
     '    level = newLevel\n    ns = 1 if level > ALARM_LEVEL else 0   # Flame Guard: report on alarm change only\n    if ns != state:\n        setState(ns)'],
    # while in alarm, repeat the report every 5 s so a lost packet cannot leave a siren silent
    ['\t\tsetLevel(Environment.get(ENVIRONMENT_NAME));\n\n\tdelay(1000);\n}',
     '\t\tsetLevel(Environment.get(ENVIRONMENT_NAME));\n\tif (state === 1 && ++fgBeat % 5 === 0)   // Flame Guard: alarm heartbeat\n\t\tsendReport();\n\n\tdelay(1000);\n}\nvar fgBeat = 0;'],
    # the server only acts when Alarm goes 0 -> 1, so the heartbeat re-sends that edge: a lost packet or a siren that
    # registered late gets switched on within 5 s
    ['\tif (state === 1 && ++fgBeat % 5 === 0)   // Flame Guard: alarm heartbeat\n\t\tsendReport();',
     '\tif (state === 1 && ++fgBeat % 5 === 0) {   // Flame Guard: alarm heartbeat, re-sends the 0 to 1 edge\n\t\tIoEClient.reportStates("0," + level);\n\t\tIoEClient.reportStates("1," + level);\n\t}'],
    # the two reports in one tick were merged by the server, so send the 0 and the 1 one second apart
    ['\tif (state === 1 && ++fgBeat % 5 === 0) {   // Flame Guard: alarm heartbeat, re-sends the 0 to 1 edge\n\t\tIoEClient.reportStates("0," + level);\n\t\tIoEClient.reportStates("1," + level);\n\t}',
     '\tif (state === 1) {   // Flame Guard: alarm heartbeat, re-sends the 0 to 1 edge every 5 s\n\t\tfgBeat++;\n\t\tif (fgBeat % 5 === 0)\n\t\t\tIoEClient.reportStates("0," + level);\n\t\telse if (fgBeat % 5 === 1)\n\t\t\tIoEClient.reportStates("1," + level);\n\t}']]
FIRE_PATCH = [['var SMOKE_RATE = 3/3600;', 'var SMOKE_RATE = 1.5;   // Flame Guard: fire, 1.5 % smoke per second'],
              ['var TEMPERATURE_RATE = 1/3600;', 'var TEMPERATURE_RATE = 0.5;   // Flame Guard: +0.5 C per second'],
              ['var volumeRatio = VOLUME_AT_RATE / Environment.getVolume();', 'var volumeRatio = 1;'],
              ['SMOKE_RATE = 3./3600', 'SMOKE_RATE = 1.5'], ['TEMPERATURE_RATE = 1./3600', 'TEMPERATURE_RATE = 0.5'],
              ['volumeRatio = VOLUME_AT_RATE / Environment.getVolume()', 'volumeRatio = 1.']]

# ------------------------------------------------------------------ the final design: devices added on top of the draft
FINAL_ONLY = ['final']
FIRE_FILES = ['final', 'demo-fire']
WIFI_FILES = ['final', 'demo-wifi']
SEC_FILES = ['final', 'demo-security']

# Fire scenarios. Packet Tracer keeps ONE smoke value per physical container (= per floor), so a fire source raises smoke
# on its whole floor: S1, S2 and S5 (all on 2F) trip every 2F detector; S3 only 1F, S4 only 3F.
SCENARIOS = [
    ('S1', FIRE_SOURCE, 2, 41.84, 51.54, (1950, 420), 'Office 221, 2F south, at night',
     'Professor alone in 221 at night: room siren + every 2F siren + general alarm on 1F/3F'),
    ('S2', 'FIRE S2 Conference (smoke source)', 2, 48.5, 41.0, (1950, 1180), 'Conference Room (2F east) next to the east stairwell',
     'All 2F zones sound, incl. Siren 220 (Dean) and Siren TA (TA office); general alarm on 1F/3F'),
    ('S3', 'FIRE S3 Start-up Hall (smoke source)', 1, 5.0, 27.0, (1950, 1700), 'Start-up Hall (1F), daytime',
     '1F detectors trip, 1F sirens sound; the hall is open to 2F so the server also sounds the 2F north/west sirens'),
    ('S4', 'FIRE S4 Roof garden (smoke source)', 3, 35.0, 47.0, (1950, 1420), 'Roof garden (3F, artificial grass)',
     'Outdoor flame/heat detectors trip, all 3F sirens (roof + playground + studio) sound'),
    ('S5', 'FIRE S5 Office 207 (smoke source)', 2, 29.0, 10.0, (1950, 800), 'Office 207 - fire destroys the 2F-FIRE-N zone switch',
     'Presenter cuts 2F-FIRE-N (shutdown Gi1/0/12 on W19-CORE); E and S zone detectors still trigger the general alarm: '
     'every siren outside the dead zone sounds'),
]
# new fire devices: (name, kind, floor, x, z, zone, switch, port, logical, template, notes)
NEW_FIRE = [
    ('Smoke TA', 'smoke', 2, 47.5, 31.0, 'E', '2F-FIRE-E', 'GigabitEthernet1/0/13', (1838, 1180), 'Smoke 221',
     'Networked smoke detector in the TA / International Administrative Center office (19 staff PCs).'),
    ('Siren TA', 'siren', 2, 51.0, 31.0, 'E', '2F-FIRE-E', 'GigabitEthernet1/0/14', (1850, 1275), 'Siren 221',
     'Networked siren in the TA / International Administrative Center office (alerted in S2).'),
    ('Siren 1F North', 'siren', 1, 28.0, 9.3, '1N', '1F-FIRE-N', 'GigabitEthernet1/0/15', (1322, 1840), 'Siren 221',
     '1F north corridor siren (rooms 101-103).'),
    ('Siren 1F East', 'siren', 1, 41.5, 27.0, '1N', '1F-FIRE-N', 'GigabitEthernet1/0/16', (1408, 1840), 'Siren 221',
     '1F east corridor siren by the east stairs (rooms 104-108).'),
    ('Siren 1F Hall', 'siren', 1, 6.5, 32.0, '1S', '1F-FIRE-S', 'GigabitEthernet1/0/17', (1494, 1840), 'Siren 221',
     'Start-up Hall siren (hall, 112, storage).'),
    ('Siren 1F South', 'siren', 1, 28.0, 44.5, '1S', '1F-FIRE-S', 'GigabitEthernet1/0/18', (1580, 1840), 'Siren 221',
     '1F south corridor siren (rooms 109-111).'),
]
SIREN_1F_FOR = {'101': 'North', '102': 'North', '103': 'North', '104': 'East', '105': 'East', '106': 'East', '107': 'East',
                '108': 'East', '109': 'South', '110': 'South', '111': 'South', '112C': 'Hall', '112R': 'Hall',
                'Storage': 'Hall', 'Hall': 'Hall'}
# two detectors per zone, far apart, raise the general alarm (zone redundancy: any surviving zone can raise it)
ZONE_REPS = {'N': ['Smoke 202', 'Smoke 213'], 'E': ['Smoke 214', 'Smoke Conf'], 'S': ['Smoke 221', 'Smoke 232'],
             '1N': ['Smoke 1F 101 #1', 'Smoke 1F 107 #1'], '1S': ['Smoke 1F 109 #1', 'Smoke 1F 112C #1'],
             'R': ['Flame Roof W', 'Smoke 3F Playground C']}
HALL_DETECTORS = ['Smoke 1F Hall #1', 'Smoke 1F Hall #2']

# Wi-Fi: planned APs (name, floor, x, z, switch, port, logical). The 3 existing 1F APs and the 2 existing 2F APs whose
# position was never recorded are left out of the final file: the planned APs below take their place.
NEW_APS = [
    ('AP 1F 101', 1, 7.8, 4.0, '1F-HUB-1', 'FastEthernet0/3', (25, 820)),
    ('AP 1F 102', 1, 29.0, 4.0, '1F-HUB-1', 'FastEthernet0/4', (100, 820)),
    ('AP 1F 104', 1, 49.5, 10.0, '1F-HUB-1', 'FastEthernet0/5', (175, 820)),
    ('AP 1F 108', 1, 49.5, 40.0, '1F-HUB-2', 'FastEthernet0/2', (250, 820)),
    ('AP 1F 111', 1, 31.0, 50.0, '1F-HUB-2', 'FastEthernet0/3', (325, 820)),
    ('AP 1F 112', 1, 5.0, 45.0, '1F-HUB-2', 'FastEthernet0/4', (400, 820)),
    ('AP 1F Hall', 1, 6.5, 24.0, '1F-HUB-2', 'FastEthernet0/5', (475, 820)),
    ('AP 2F East (218)', 2, 49.5, 23.0, '02F_HUB_B', 'FastEthernet0/4', (580, 730)),
    ('AP 2F West (201)', 2, 6.0, 10.5, '02F_HUB_B', 'FastEthernet0/5', (655, 730)),
    # 3D heatmap: offices 206/207 still ~-67 dBm with the APs above -> one more AP mid-way along the north corridor
    ('AP 2F North-Mid', 2, 31.0, 6.3, '02F_HUB_B', 'FastEthernet0/6', (730, 730)),
]
UNPLACED_APS = ['1F AP (IMG_0275)', '1F AP (IMG_0282)', '1F AP (IMG_0285)', 'WSU_W19_2F_4008 (loc?)', 'WSU_W19_2F_2C00 (loc?)']
# wireless clients: (name, model, floor, x, z, ssid, files, logical, why)
CLIENTS = [
    ('Laptop 1F Hall (staff)', 'Laptop-PT', 1, 6.5, 30.0, 'W19-STAFF', WIFI_FILES, (25, 905), 'Start-up Hall'),
    ('Phone 1F 110 (student)', 'SMARTPHONE-PT', 1, 38.0, 50.0, 'W19-STUDENT', WIFI_FILES, (115, 905), 'room 110'),
    ('Laptop 2F TA office (staff)', 'Laptop-PT', 2, 50.5, 35.0, 'W19-STAFF', WIFI_FILES, (205, 905),
     'TA office: 19 m from the nearest AP before the upgrade (weak spot)'),
    ('Phone 2F lobby (student)', 'SMARTPHONE-PT', 2, 14.0, 8.0, 'W19-STUDENT', WIFI_FILES, (295, 905), '2F north lobby'),
    ('Laptop 3F Playground (student)', 'Laptop-PT', 3, 20.0, 6.0, 'W19-STUDENT', WIFI_FILES, (385, 905), '3F had no Wi-Fi at all'),
    ('Phone 3F Roof garden (student)', 'SMARTPHONE-PT', 3, 40.0, 50.0, 'W19-STUDENT', WIFI_FILES, (475, 905), 'outdoor roof garden'),
    ('Laptop 1F 101 (student)', 'Laptop-PT', 1, 3.0, 3.0, 'W19-STUDENT', ['demo-wifi'], (565, 905), 'far corner of 101'),
    ('Phone 2F 218 (staff)', 'SMARTPHONE-PT', 2, 50.0, 23.5, 'W19-STAFF', ['demo-wifi'], (655, 905),
     '218 / east stairs: 20 m from the nearest AP before the upgrade (weakest 2F spot)'),
    ('Laptop 3F Studio (staff)', 'Laptop-PT', 3, 5.0, 48.0, 'W19-STAFF', ['demo-wifi'], (745, 905), 'Sol Venture studio'),
]
# simulated Internet beyond W19-R1 (lives in the wiring closet container: that is where the campus/ISP hand-off is)
INTERNET = [
    ('ISP-GW', 'isp-router', 'ISR4331', 'W19-R1', (60, 5), (900, 15),
     'Simulated campus/ISP gateway (stands in for the WSU campus network + Internet). 172.16.19.1 to W19-R1, 203.0.113.1 to the servers.'),
    ('INET-SW', 'isp-switch', '2960-24TT', '1F-ACC', (40, 5), (720, 15), 'Switch of the simulated Internet segment 203.0.113.0/24.'),
    ('PUBLIC-DNS', 'inet-server', 'Server-PT', 'W19-SRV (DHCP/DNS)', (20, 5), (600, 15), 'Public DNS 203.0.113.53 (www.flameguard.w19, google.com, tiktok.com).'),
    ('WEB-PORTAL', 'inet-server', 'Server-PT', 'W19-SRV (DHCP/DNS)', (20, 30), (490, 15), 'Team Flame Guard portal www.flameguard.w19 (203.0.113.10).'),
    ('WEB-GOOGLE', 'inet-server', 'Server-PT', 'W19-SRV (DHCP/DNS)', (40, 30), (380, 15), 'Simulated www.google.com (203.0.113.20) - allowed.'),
    ('WEB-TIKTOK', 'inet-server', 'Server-PT', 'W19-SRV (DHCP/DNS)', (60, 30), (270, 15), 'Simulated tiktok.com (203.0.113.30) - blocked by W19-R1 ACL W19-EDGE-FW.'),
]
INTERNET_LINKS = [('W19-R1', 'GigabitEthernet0/0/0', 'ISP-GW', 'GigabitEthernet0/0/0', 'eCrossOver'),
                  ('ISP-GW', 'GigabitEthernet0/0/1', 'INET-SW', 'GigabitEthernet0/1', 'eStraightThrough'),
                  ('INET-SW', 'FastEthernet0/1', 'PUBLIC-DNS', 'FastEthernet0', 'eStraightThrough'),
                  ('INET-SW', 'FastEthernet0/2', 'WEB-PORTAL', 'FastEthernet0', 'eStraightThrough'),
                  ('INET-SW', 'FastEthernet0/3', 'WEB-GOOGLE', 'FastEthernet0', 'eStraightThrough'),
                  ('INET-SW', 'FastEthernet0/4', 'WEB-TIKTOK', 'FastEthernet0', 'eStraightThrough')]
SECURITY_PCS = ['PC 202-213 (24)', 'PC 201 WAVE (24)', 'PC 220 Dean']


def net_of(vlans, vid):
    v = next(x for x in vlans if x['id'] == vid)
    return ipaddress.ip_network(v['subnet']) if v.get('subnet') else None


def fire_ip(name, seq):
    """2F: Smoke 2xx -> .1xx, Siren 2xx -> .2xx (Conference Room uses the free number 19, TA office 40).
    1F detectors .11-.40, 1F sirens .61-.64, 3F .41-.60."""
    m = re.match(r'(Smoke|Siren) (2\d\d|Conf|TA)$', name)
    if m:
        room = {'Conf': 19, 'TA': 40}.get(m.group(2)) or int(m.group(2)) - 200
        return '10.19.40.%d' % ((100 if m.group(1) == 'Smoke' else 200) + room)
    return '10.19.40.%d' % seq


def ensure_device(net, spec):
    """Add a device, or refresh an existing one (its position is kept: it may have been moved in the 3D editor)."""
    have = next((d for d in net['devices'] if d['name'] == spec['name']), None)
    if have is None:
        net['devices'].append(spec)
        return spec
    for k, v in spec.items():
        if k in ('x', 'z', 'floor') and have.get(k) is not None:
            continue
        have[k] = v
    return have


def ensure_link(net, a, ap, b, bp, cable, only):
    key = lambda l: tuple(sorted([(l['a'], l['a_port']), (l['b'], l['b_port'])]))
    new = {'a': a, 'a_port': ap, 'b': b, 'b_port': bp, 'cable': cable, 'only': only}
    for l in net['links']:
        if key(l) == key(new):
            l.update(new)
            return
    net['links'].append(new)


def add_final_design(net):
    net['status_values'].setdefault('simulated', 'lab-only: simulated Internet servers and demo Wi-Fi clients')
    for l in net['links']:                                       # upgrade-only cabling (e.g. the 1F detectors) is in every new file
        if l.get('only') == 'draft':
            l['only'] = ['draft', 'final', 'demo-fire', 'demo-wifi', 'demo-security']
    for sid, name, floor, x, z, lg, title, result in SCENARIOS:
        if name == FIRE_SOURCE:
            d = next(d for d in net['devices'] if d['name'] == FIRE_SOURCE)
            d['only'] = ['draft'] + FIRE_FILES
            d['logical_by_file'] = {f: list(lg) for f in FIRE_FILES}
            d['scenario'] = sid
            continue
        ensure_device(net, {'name': name, 'kind': 'firesource', 'pt_model': 'Old Car', 'status': 'simulated', 'floor': floor,
                            'x': x, 'z': z, 'only': FIRE_FILES, 'pt_template': 'IoT1', 'pt_template_file': OLD_CAR,
                            'logical': list(lg), 'scenario': sid,
                            'notes': 'Fire scenario %s: %s. Packet Tracer has no fire object, so a Things > Old Car stands in as the '
                                     'smoke source (script: +1.5 %% smoke and +0.5 C per second). Alt+click it to start the fire.' % (sid, title)})
    for name, kind, floor, x, z, zone, sw, port, lg, tpl, notes in NEW_FIRE:
        ensure_device(net, {'name': name, 'kind': kind, 'pt_model': 'Smoke Detector' if kind == 'smoke' else 'Siren',
                            'status': 'proposed', 'floor': floor, 'x': x, 'z': z, 'zone': zone, 'vlan': 40, 'logical': list(lg),
                            'pt_template': tpl, 'only': FIRE_FILES, 'notes': notes})
        ensure_link(net, sw, port, name, 'FastEthernet0', 'eStraightThrough', FIRE_FILES)
    for name, floor, x, z, sw, port, lg in NEW_APS:
        ensure_device(net, {'name': name, 'kind': 'ap', 'pt_model': 'LAP-PT', 'status': 'proposed', 'floor': floor, 'x': x, 'z': z,
                            'logical': list(lg), 'pt_template': 'WSU_W19_2F_4280', 'only': WIFI_FILES,
                            'notes': 'Planned AP (final design): fills a Wi-Fi gap found in the coverage check; joins W19-WLC.'})
        ensure_link(net, sw, port, name, 'GigabitEthernet0', 'eStraightThrough', WIFI_FILES)
    for name, model, floor, x, z, ssid, files, lg, why in CLIENTS:
        ensure_device(net, {'name': name, 'kind': 'wifi-client', 'pt_model': model, 'status': 'simulated', 'floor': floor,
                            'x': x, 'z': z, 'logical': list(lg), 'only': files, 'ssid': ssid,
                            'pt_template': 'Laptop0' if model == 'Laptop-PT' else 'Smartphone0',
                            'pt_template_file': LAPTOP_TPL if model == 'Laptop-PT' else PHONE_TPL,
                            'notes': 'Wireless demo client on %s (%s). %s.' % (ssid, 'WPA2-PSK', why)})
    for name, kind, model, tpl, px, lg, notes in INTERNET:
        ensure_device(net, {'name': name, 'kind': kind, 'pt_model': model, 'status': 'simulated', 'where': 'closet',
                            'pt_parent': 'Main Wiring Closet', 'pt_px': list(px), 'logical': list(lg), 'pt_template': tpl,
                            'only': SEC_FILES, 'notes': notes})
    for a, ap, b, bp, cable in INTERNET_LINKS:
        ensure_link(net, a, ap, b, bp, cable, SEC_FILES)


def define_variants(net):
    v = net['variants']
    v.pop('fire-demo', None)                                    # retired: replaced by demo-fire (W19-demo-fire.pkt)
    net.get('pt_notes', {}).pop('fire-demo', None)
    for d in net['devices']:
        (d.get('pt_config') or {}).pop('fire-demo', None)
        if isinstance(d.get('only'), list) and 'fire-demo' in d['only']:
            d['only'] = [x for x in d['only'] if x != 'fire-demo']
    v['final'] = {
        'pt_file': 'W19-final.pkt', 'template_file': 'W19-network-layout.pkt',
        'exclude': UNPLACED_APS + ['WSU Campus Network'],
        'about': 'FINAL consolidated upgraded network: core/distribution/access, WLC with WPA2 SSIDs on 1F/2F/3F, fire IoT on '
                 'VLAN 40 (scenarios S1-S5), edge firewall + simulated Internet (portal, google.com allowed, tiktok.com blocked).'}
    sources = [s[1] for s in SCENARIOS]
    v['demo-fire'] = {
        'pt_file': 'W19-demo-fire.pkt', 'template_file': 'W19-network-layout.pkt', 'zones': ['1N', '1S', 'N', 'E', 'S', 'R'],
        'names': ['W19-CORE', 'FIRE-IOT-SRV', 'Power Distribution Device0'] + sources,
        'about': 'Fast fire demo: core, alert server, all six fire zones (1F, 2F, 3F) and the five fire sources S1-S5. '
                 'Replaces W19-fire-demo.pkt (S1 only).'}
    final_aps = [d['name'] for d in net['devices'] if d['kind'] == 'ap' and sync.in_variant(d, 'final', v['final'])]
    clients = [c[0] for c in CLIENTS]
    v['demo-wifi'] = {
        'pt_file': 'W19-demo-wifi.pkt', 'template_file': 'W19-network-layout.pkt', 'zones': [],
        'names': ['W19-CORE', 'W19-WLC', 'W19-SRV (DHCP/DNS)', '1F-HUB-1', '1F-HUB-2', '02F_HUB_A', '02F_HUB_B', '3F-ACC',
                  'Power Distribution Device0'] + final_aps + clients,
        'about': 'Wi-Fi demo: W19-WLC + all %d APs (1F/2F/3F) + %d wireless laptops/phones on W19-STAFF / W19-STUDENT (WPA2).'
                 % (len(final_aps), len(clients))}
    v['demo-security'] = {
        'pt_file': 'W19-demo-security.pkt', 'template_file': 'W19-network-layout.pkt', 'zones': [],
        'names': ['W19-R1', 'W19-CORE', 'W19-SRV (DHCP/DNS)', '2F-ACC', 'Power Distribution Device0'] + SECURITY_PCS + [i[0] for i in INTERNET],
        'about': 'Security demo: wired PCs + core + W19-R1 edge firewall (ACL W19-EDGE-FW, NAT) + simulated Internet. '
                 'Browse www.flameguard.w19 (works) and tiktok.com (blocked, times out).'}
    return v


def coverage(building, aps_by_floor):
    """Per floor: room area (1 m grid), APs, m2 per AP, share of room area farther than 15 m from any AP, worst spot."""
    out = {}
    for f in (1, 2, 3):
        cells = []
        for r in building['rooms']:
            if r['f'] != f or r['k'] == 'void':
                continue
            x = r['x'] + 0.5
            while x < r['x'] + r['w']:
                z = r['z'] + 0.5
                while z < r['z'] + r['d']:
                    cells.append((x, z, r['n']))
                    z += 1
                x += 1
        aps = aps_by_floor.get(f, [])
        far, worst = 0, (0, '')
        for x, z, n in cells:
            dmin = min((((x - a[0]) ** 2 + (z - a[1]) ** 2) ** .5 for a in aps), default=999)
            far += dmin > 15
            if dmin > worst[0]:
                worst = (dmin, n)
        out[f] = {'aps': len(aps), 'area': len(cells), 'per_ap': round(len(cells) / max(len(aps), 1)),
                  'far_pct': round(100. * far / max(len(cells), 1), 1), 'worst_m': round(worst[0], 1), 'worst_room': worst[1]}
    return out


def main():
    net = json.loads(NET.read_text(encoding='utf8'))
    add_final_design(net)
    variants = define_variants(net)
    vlans = net['vlans']
    _, devs_final, links = sync.variant_view(net, 'final')
    devs = {d['name']: d for d in net['devices']}
    final = devs_final
    nbrs = {}
    for l in links:
        nbrs.setdefault(l['a'], []).append((l['a_port'], l['b'], l['b_port']))
        nbrs.setdefault(l['b'], []).append((l['b_port'], l['a'], l['a_port']))

    # ---------------- addressing
    plan = {'site': SITE, 'transit': [], 'mgmt': [], 'servers': [], 'fire': [], 'dhcp_pools': [], 'svis': [], 'aps': [],
            'wifi': {}, 'internet': {}, 'rules': [], 'coverage': {}}
    for k, (sub, a, b) in TRANSIT.items():
        plan['transit'].append({'link': k, 'subnet': sub, 'a': a, 'b': b})
    for v in vlans:
        n = net_of(vlans, v['id'])
        if n:
            plan['svis'].append({'vlan': v['id'], 'name': v['name'], 'subnet': str(n), 'gateway': str(n.network_address + 1),
                                 'mask': str(n.netmask), 'hosts': n.num_addresses - 2, 'use': v['use']})
    seq1, seq1s, seq3 = 11, 61, 41
    fire_ips = {}
    for d in final:
        if d['kind'] in ('smoke', 'siren', 'heat') and d.get('vlan') == 40:
            if d['floor'] == 1 and d['kind'] == 'siren':
                ip, seq1s = fire_ip(d['name'], seq1s), seq1s + 1
            elif d['floor'] == 1:
                ip, seq1 = fire_ip(d['name'], seq1), seq1 + 1
            elif d['floor'] == 3:
                ip, seq3 = fire_ip(d['name'], seq3), seq3 + 1
            else:
                ip = fire_ip(d['name'], 0)
            fire_ips[d['name']] = ip
    assert len(set(fire_ips.values())) == len(fire_ips), 'duplicate fire IP'
    assert seq1 <= 41 and seq3 <= 61 and seq1s <= 100, 'fire IP ranges overlap'

    vl = {v['id']: v for v in vlans}
    all_vlans = [(v['id'], v['name']) for v in vlans]
    wifi_vlans = [30, 32, 34, 36, 38]

    def trunk(port, desc, l2=True, native=NATIVE, allowed=None, extra=()):
        out = ['interface ' + port, ' description ' + desc]
        if l2:
            out.append(' switchport trunk encapsulation dot1q')
        out.append(' switchport trunk native vlan %d' % native)
        if allowed:
            out.append(' switchport trunk allowed vlan ' + ','.join(str(x) for x in allowed))
        return out + [' switchport mode trunk'] + list(extra) + ['!']

    def access(port, desc, vid, portfast=True):
        out = ['interface ' + port, ' description ' + desc, ' switchport mode access', ' switchport access vlan %d' % vid]
        if portfast:
            out.append(' spanning-tree portfast')
        return out + ['!']

    def head(host):
        return ['!', 'version 16.3.2', 'no service timestamps log datetime msec', 'no service timestamps debug datetime msec',
                'no service password-encryption', '!', 'hostname ' + host, '!', 'enable secret flameguard', '!',
                'spanning-tree mode rapid-pvst', '!']

    def rhead(host):
        return ['!', 'version 15.4', 'no service timestamps log datetime msec', 'no service timestamps debug datetime msec',
                'no service password-encryption', '!', 'hostname ' + host, '!', 'enable secret flameguard', '!', 'ip cef',
                'no ipv6 cef', '!']

    tail = ['!', 'line con 0', '!', 'line aux 0', '!', 'line vty 0 4', ' login', '!', 'end']

    def port_role(dev, port, other):
        k = devs[other]['kind']
        if k in ('core', 'hub', 'access', 'fire-switch', 'wlc'):
            return 'trunk'
        if k in ('smoke', 'siren', 'heat'):
            return 40
        if k == 'ap':
            return 99
        if k == 'server':
            return 60
        if k == 'pc':
            return PC_VLAN(other)
        return None

    ap_names = sorted(d['name'] for d in final if d['kind'] == 'ap')
    ap_floor = {n: devs[n]['floor'] for n in ap_names}
    sirens = {f: [d['name'] for d in final if d['kind'] == 'siren' and d.get('floor') == f and d['name'] in fire_ips] for f in (1, 2, 3)}
    all_sirens = sirens[1] + sirens[2] + sirens[3]
    cfgs = {}
    for d in final:
        nm, k = d['name'], d['kind']
        cfg = None
        host = sync.hostname(nm)
        if k == 'router':
            r_core, r_isp = TRANSIT['R1-CORE'], TRANSIT['R1-ISP']
            ios = rhead(host) + [
                'interface GigabitEthernet0/0/0', ' description to ISP-GW (campus / Internet hand-off)',
                ' ip address %s 255.255.255.252' % r_isp[1], ' ip nat outside', ' duplex auto', ' speed auto', '!',
                'interface GigabitEthernet0/0/1', ' description to W19-CORE (routed /30) - EDGE FIREWALL applied here',
                ' ip address %s 255.255.255.252' % r_core[1], ' ip access-group W19-EDGE-FW in', ' ip nat inside',
                ' no ip unreachables', ' duplex auto', ' speed auto', '!',
                'interface GigabitEthernet0/0/2', ' no ip address', ' shutdown', '!',
                'ip nat inside source list 1 interface GigabitEthernet0/0/0 overload',
                'ip classless', 'ip route 0.0.0.0 0.0.0.0 %s' % r_isp[2], 'ip route 10.19.0.0 255.255.0.0 %s' % r_core[2], '!',
                'access-list 1 remark W19 addresses are translated (PAT) to 172.16.19.2 towards the campus/ISP',
                'access-list 1 permit 10.19.0.0 0.0.255.255', '!',
                'ip access-list extended W19-EDGE-FW',
                ' remark Team Flame Guard edge firewall: inbound on Gi0/0/1 (all W19 VLANs to the Internet)',
                ' remark Acceptable-use policy: tiktok.com (%s) is blocked for every W19 VLAN' % TIKTOK,
                ' deny tcp 10.19.0.0 0.0.255.255 host %s eq www' % TIKTOK,
                ' deny tcp 10.19.0.0 0.0.255.255 host %s eq 443' % TIKTOK,
                ' deny ip 10.19.0.0 0.0.255.255 host %s' % TIKTOK,
                ' remark The life-safety VLAN 40 never talks to the Internet',
                ' deny ip 10.19.40.0 0.0.0.255 any',
                ' permit ip any any', '!'] + tail
            cfg = {'ios': ios}
        elif k == 'isp-router':
            ios = rhead(host) + [
                'interface GigabitEthernet0/0/0', ' description to W19-R1 (W19 building)',
                ' ip address %s 255.255.255.252' % TRANSIT['R1-ISP'][2], ' duplex auto', ' speed auto', '!',
                'interface GigabitEthernet0/0/1', ' description simulated Internet: DNS + web servers %s' % INET_NET,
                ' ip address %s 255.255.255.0' % INET_GW, ' duplex auto', ' speed auto', '!',
                'interface GigabitEthernet0/0/2', ' no ip address', ' shutdown', '!', 'ip classless',
                # not needed while W19-R1 does NAT; kept so the lab still works if NAT is switched off for troubleshooting
                'ip route 10.19.0.0 255.255.0.0 %s' % TRANSIT['R1-ISP'][1], '!'] + tail
            cfg = {'ios': ios}
        elif k == 'isp-switch':
            cfg = {'ios': head(host) + ['interface Vlan1', ' no ip address', ' shutdown', '!'] + tail}
        elif k == 'core':
            ios = head(host) + ['ip routing', '!']
            for p, o, op in sorted(nbrs.get(nm, []), key=lambda t: [int(x) for x in re.findall(r'\d+', t[0])]):
                ok = devs[o]['kind']
                if ok == 'router':
                    ios += ['interface ' + p, ' description to %s (routed /30)' % o, ' no switchport',
                            ' ip address %s 255.255.255.252' % TRANSIT['R1-CORE'][2], '!']
                elif ok == 'wlc':
                    # WLC management untagged in VLAN 99 (native), Wi-Fi client VLANs tagged (central switching)
                    ios += trunk(p, 'trunk to %s (native 99 = WLC management, tagged Wi-Fi VLANs)' % o, native=99,
                                 allowed=wifi_vlans + [99])
                elif ok == 'fire-switch':
                    ios += trunk(p, 'trunk to %s (fire zone switch: VLAN 40 + mgmt only)' % o, allowed=[40, 99],
                                 extra=[' service-policy input FIRE-PRIORITY'])
                elif port_role(nm, p, o) == 'trunk':
                    ios += trunk(p, 'trunk to ' + o)
                else:
                    ios += access(p, 'to ' + o, port_role(nm, p, o))
            for v in plan['svis']:
                ios += ['interface Vlan%d' % v['vlan'], ' description %s' % v['name'], ' ip address %s %s' % (v['gateway'], v['mask'])]
                if v['vlan'] not in (60,):
                    ios.append(' ip helper-address ' + DHCP_SRV)
                if v['vlan'] == 40:
                    ios += [' ip access-group FIRE-IN in', ' ip access-group FIRE-OUT out']
                ios.append('!')
            ios += ['ip classless', 'ip route 0.0.0.0 0.0.0.0 %s' % TRANSIT['R1-CORE'][1], '!',
                    'ip access-list extended FIRE-IN',
                    ' remark VLAN 40 fire devices may only talk to the fire alert server',
                    ' permit ip 10.19.40.0 0.0.0.255 host %s' % IOT_SRV,
                    ' permit udp any any eq bootps',
                    ' deny ip any any',
                    'ip access-list extended FIRE-OUT',
                    ' remark only the alert server and management may reach the fire devices',
                    ' permit ip host %s 10.19.40.0 0.0.0.255' % IOT_SRV,
                    ' permit ip 10.19.99.0 0.0.0.255 10.19.40.0 0.0.0.255',
                    ' deny ip any any',
                    'ip access-list extended FIRE-QOS',
                    ' remark fire alarm traffic: VLAN 40 devices <-> alert server',
                    ' permit ip 10.19.40.0 0.0.0.255 host %s' % IOT_SRV,
                    ' permit ip host %s 10.19.40.0 0.0.0.255' % IOT_SRV, '!',
                    # QoS: mark fire alarm traffic EF (highest priority) as it enters the core from the zone switches
                    'class-map match-any FIRE-ALARM', ' match access-group name FIRE-QOS', '!',
                    'policy-map FIRE-PRIORITY', ' class FIRE-ALARM', '  set dscp ef', '!'] + tail
            cfg = {'ios': ios, 'vlans': all_vlans}
        elif k in ('hub', 'access', 'fire-switch'):
            l2_encap = d['pt_model'].startswith('3560')
            ios = head(host)
            ports = sorted(nbrs.get(nm, []), key=lambda t: (t[0][:3], [int(x) for x in re.findall(r'\d+', t[0])]))
            sw_vlans = {99}
            for p, o, op in ports:
                role = port_role(nm, p, o)
                if role == 'trunk':
                    ios += trunk(p, 'uplink to ' + o, l2_encap)
                elif devs[o]['kind'] == 'ap':
                    # PT lightweight APs put client frames on the wire tagged with the WLAN's VLAN, so the AP port
                    # is a trunk: native 99 = AP management/CAPWAP (untagged), Wi-Fi client VLANs tagged
                    sw_vlans.update(wifi_vlans)
                    ios += trunk(p, o + ' (AP: native 99 = mgmt, tagged Wi-Fi VLANs)', l2_encap, native=99,
                                 allowed=wifi_vlans + [99])
                elif role:
                    sw_vlans.add(role)
                    ios += access(p, o, role)
            ios += ['interface Vlan1', ' no ip address', ' shutdown', '!',
                    'interface Vlan99', ' description MGMT', ' ip address %s 255.255.255.0' % MGMT[nm], '!',
                    'ip default-gateway 10.19.99.1', '!'] + tail
            cfg = {'ios': ios, 'vlans': [(v, vl[v]['name']) for v in sorted(sw_vlans | {NATIVE})]}
        elif k == 'wlc':
            groups = [{'name': 'default-group', 'wlans': ['W19-STAFF', 'W19-STUDENT-2F'], 'description': 'APs not yet assigned'}]
            for f in (1, 2, 3):
                groups.append({'name': 'W19-%dF' % f, 'description': '%dF access points' % f,
                               'wlans': ['W19-STAFF', 'W19-STUDENT-%dF' % f], 'aps': [a for a in ap_names if ap_floor[a] == f]})
            ifaces = []
            for name, vid in WLC_IFACES:
                n = net_of(vlans, vid)
                ifaces.append({'name': name, 'vlan': vid, 'ip': str(n.network_address + 2), 'mask': str(n.netmask),
                               'gw': str(n.network_address + 1)})
            cfg = {'wlc': {'hostname': 'W19-WLC', 'mgmt': {'ip': WLC_IP, 'mask': '255.255.255.0', 'gw': '10.19.99.1'},
                           'interfaces': ifaces, 'admin': list(WLC_ADMIN), 'ap_groups': groups,
                           'dhcp_server': DHCP_SRV,
                           'wlans': [{'id': i, 'name': n, 'ssid': s, 'psk': PSK[s], 'interface': ifc, 'vlan': v}
                                     for i, n, s, ifc, v in WLANS]}}
            plan['wifi'] = {'wlc': WLC_IP, 'interfaces': ifaces, 'wlans': cfg['wlc']['wlans'], 'groups': groups}
        elif k == 'ap':
            sw = nbrs.get(nm, [(None, None, None)])[0]
            per_floor = [a for a in ap_names if ap_floor[a] == d['floor']]
            ch = (1, 6, 11)[sorted(per_floor, key=lambda a: (devs[a]['x'], devs[a]['z'])).index(nm) % 3]
            cfg = {'ap': {'wlc': WLC_IP, 'channel': ch}}
            plan['aps'].append({'name': nm, 'floor': d['floor'], 'x': d.get('x'), 'z': d.get('z'), 'switch': sw[1], 'port': sw[2],
                                'channel': ch, 'group': 'W19-%dF' % d['floor'], 'status': d['status']})
        elif k == 'wifi-client':
            cfg = {'wifi': {'ssid': d['ssid'], 'psk': PSK[d['ssid']]}}
            if d['pt_model'] == 'Laptop-PT':
                cfg['laptop_card'] = True
        elif k == 'server':
            ip = SERVERS[nm]
            cfg = {'ip': {'ip': ip, 'mask': '255.255.255.0', 'gw': '10.19.60.1', 'dns': DHCP_SRV}}
            if nm.startswith('W19-SRV'):
                pools = []
                for v in plan['svis']:
                    if v['vlan'] in (40, 60):
                        continue                       # servers and fire devices are static
                    n = ipaddress.ip_network(v['subnet'])
                    start = n.network_address + (100 if v['vlan'] == 99 else 11)
                    pools.append({'name': 'V%d-%s' % (v['vlan'], v['name']), 'network': str(n.network_address), 'mask': v['mask'],
                                  'gw': v['gateway'], 'dns': DHCP_SRV, 'start': str(start),
                                  'max': int(n.broadcast_address) - int(start), 'wlc': WLC_IP if v['vlan'] == 99 else '0.0.0.0'})
                cfg['dhcp_pools'] = pools
                # Packet Tracer's DNS server cannot forward, so the internal DNS also carries the public names it needs
                cfg['dns_records'] = [('fire-iot.w19.local', IOT_SRV), ('dhcp.w19.local', DHCP_SRV), ('wlc.w19.local', WLC_IP)] + PUBLIC_NAMES
                plan['dhcp_pools'] = pools
            else:
                cfg['iot_server'] = {'user': IOT_USER, 'password': IOT_PASS, 'register': sorted(fire_ips), 'rules': fire_rules(final, fire_ips, sirens, all_sirens)}
                plan['rules'] = cfg['iot_server']['rules']
            plan['servers'].append({'name': nm, 'ip': ip, 'vlan': 60})
        elif k == 'inet-server':
            ip = INET[nm]
            cfg = {'ip': {'ip': ip, 'mask': '255.255.255.0', 'gw': INET_GW, 'dns': INET['PUBLIC-DNS']},
                   'services': {'dhcp': False, 'dns': nm == 'PUBLIC-DNS', 'http': nm != 'PUBLIC-DNS', 'https': nm != 'PUBLIC-DNS'}}
            if nm == 'PUBLIC-DNS':
                cfg['dns_records'] = PUBLIC_NAMES
            elif nm == 'WEB-PORTAL':
                cfg['http_files'] = web.portal_pages(portal_info(net, final, fire_ips, ap_names))
            elif nm == 'WEB-GOOGLE':
                cfg['http_files'] = web.google_pages()
            else:
                cfg['http_files'] = web.tiktok_pages()
            plan['internet'][nm] = ip
        elif k in ('smoke', 'siren', 'heat') and nm in fire_ips:
            cfg = {'ip': {'ip': fire_ips[nm], 'mask': '255.255.255.0', 'gw': '10.19.40.1', 'dns': ''},
                   'iot_client': {'server': IOT_SRV, 'user': IOT_USER, 'password': IOT_PASS}}
            if d['pt_model'] == 'Smoke Detector':
                cfg['script_patch'] = DETECTOR_PATCH
            plan['fire'].append({'name': nm, 'ip': fire_ips[nm], 'floor': d['floor'], 'zone': d.get('zone'),
                                 'switch': nbrs[nm][0][1], 'port': nbrs[nm][0][2]})
        elif k == 'pc':
            cfg = {'dhcp': True}
        elif k == 'firesource':
            cfg = {'script_patch': FIRE_PATCH}
        if nm in MGMT and nm not in ('W19-CORE',):
            plan['mgmt'].append({'name': nm, 'ip': MGMT[nm], 'model': d['pt_model']})
        if cfg:
            cfgs[nm] = cfg

    # one set of configs, used by the final file and by every demo file (each file only contains its own devices)
    files = ['final', 'demo-fire', 'demo-wifi', 'demo-security']
    for d in net['devices']:                                     # demo-only Wi-Fi clients are not in the final file
        if d['kind'] == 'wifi-client' and d['name'] not in cfgs:
            cfgs[d['name']] = {'wifi': {'ssid': d['ssid'], 'psk': PSK[d['ssid']]}}
            if d['pt_model'] == 'Laptop-PT':
                cfgs[d['name']]['laptop_card'] = True
    for d in net['devices']:
        pc = d.get('pt_config') or {}
        for f in files:
            pc.pop(f, None)
        if d['name'] in cfgs:
            for f in files:
                if sync.in_variant(d, f, variants[f]):
                    pc[f] = cfgs[d['name']]
        if pc:
            d['pt_config'] = pc
        else:
            d.pop('pt_config', None)

    html, layout, building = sync.load_3d()                      # read only (another tool may be editing index.html)
    by_floor = {}
    for a in plan['aps']:
        if a['x'] is not None:
            by_floor.setdefault(a['floor'], []).append((a['x'], a['z']))
    plan['coverage'] = coverage(building, by_floor)
    before = {}
    for d in net['devices']:
        if d['kind'] == 'ap' and d.get('only') != 'as-is' and d['status'] != 'proposed' and d.get('x') is not None:
            before.setdefault(d['floor'], []).append((d['x'], d['z']))
    plan['coverage_before'] = coverage(building, before)
    plan['internet'] = {'net': INET_NET, 'gw': INET_GW, 'hosts': INET, 'names': PUBLIC_NAMES}
    net['ip_plan'] = plan
    write_notes(net)
    NET.write_text(json.dumps(net, indent=1, ensure_ascii=False) + '\n', encoding='utf8')
    write_doc(plan, vlans, net)
    print('IP plan (final): %d VLAN subnets, %d mgmt IPs, %d fire devices, %d DHCP pools, %d IoT rules, %d APs, %d WLANs'
          % (len(plan['svis']), len(plan['mgmt']), len(plan['fire']), len(plan['dhcp_pools']), len(plan['rules']),
             len(plan['aps']), len(plan['wifi']['wlans'])))
    for f, c in plan['coverage'].items():
        print('  %dF Wi-Fi: %d APs, %d m2/AP, %.1f %% of room area > 15 m from an AP, worst %.1f m (%s)'
              % (f, c['aps'], c['per_ap'], c['far_pct'], c['worst_m'], c['worst_room']))


def fire_rules(final, fire_ips, sirens, all_sirens):
    """Zone-redundant IoT rules on FIRE-IOT-SRV (each rule: one detector's Alarm = 1 -> turn sirens On).
    1. ROOM     every detector -> the siren of its own room (2F offices, Dean, Conference, TA; 3F playground/studio),
                1F detectors -> their area siren, detectors without one (3F lobby, roof) -> every siren on their floor.
    2. GENERAL  two detectors per 2F zone -> every siren in the building. Any surviving zone can raise it, so losing one
                zone switch (S5) never silences the others.
    3. FLOOR    two detectors per 1F zone / the 3F zone -> every siren on that floor.
    4. HALL     the Start-up Hall is open to 2F: its detectors also sound the 2F north (202-213) sirens."""
    dets = [d for d in final if d['kind'] in ('smoke', 'heat') and d['name'] in fire_ips]
    zone_of = {d['name']: d.get('zone') for d in final}
    rules = []
    on = lambda names: [[s, 'On', '1'] for s in names]
    for d in dets:
        nm, f = d['name'], d['floor']
        tag = nm.split(' ', 1)[1]
        if f == 1:
            room = re.match(r'Smoke 1F (\S+)', nm).group(1)
            rules.append({'name': 'ROOM %s' % tag, 'if': [nm, 'Alarm', '1'], 'then': on(['Siren 1F ' + SIREN_1F_FOR[room]])})
        else:
            own = 'Siren ' + tag
            rules.append({'name': 'ROOM %s' % tag, 'if': [nm, 'Alarm', '1'], 'then': on([own] if own in sirens[f] else sirens[f])})
    for zone, reps in ZONE_REPS.items():
        for r in reps:
            if r not in fire_ips:
                continue
            f = next(d['floor'] for d in dets if d['name'] == r)
            if f == 2:
                rules.append({'name': 'GENERAL via %s (zone %s)' % (r, zone), 'if': [r, 'Alarm', '1'], 'then': on(all_sirens)})
            else:
                rules.append({'name': 'FLOOR %dF via %s (zone %s)' % (f, r, zone), 'if': [r, 'Alarm', '1'], 'then': on(sirens[f])})
    north = [s for s in sirens[2] if zone_of.get(s) == 'N']
    for h in HALL_DETECTORS:
        if h in fire_ips:
            rules.append({'name': 'HALL open to 2F via %s' % h, 'if': [h, 'Alarm', '1'], 'then': on(sirens[1] + north)})
    return rules


def portal_info(net, final, fire_ips, ap_names):
    zones = []
    sw = {'1N': '1F-FIRE-N', '1S': '1F-FIRE-S', 'N': '2F-FIRE-N', 'E': '2F-FIRE-E', 'S': '2F-FIRE-S', 'R': '3F-FIRE'}
    label = {'1N': '1F north/east (101-107)', '1S': '1F south/west, Start-up Hall', 'N': '2F north offices 202-213',
             'E': '2F east 214-217, Dean 220, Conference, TA', 'S': '2F south offices 221-232', 'R': '3F playground, studio, roof garden'}
    for z in ('N', 'E', 'S', '1N', '1S', 'R'):
        ds = [d for d in final if d.get('zone') == z and d['name'] in fire_ips]
        zones.append(('%s' % z, label[z], sw[z], sum(d['kind'] in ('smoke', 'heat') for d in ds), sum(d['kind'] == 'siren' for d in ds)))
    vls = [(v['id'], v['name'], v['subnet'] or '-', v['use']) for v in net['vlans'] if v['id'] != NATIVE]
    return {'zones': zones, 'vlans': vls, 'team': ['Pushkal', 'Emon', 'Sadat', 'Islam', 'Hassan'],
            'ssids': [('W19-STAFF', '30', 'Professors and staff'), ('W19-STUDENT', '32 / 34 / 36 (per floor)', 'Students and visitors')],
            'scenarios': [(s[0], s[6], 'Fire source "%s" on %dF' % (s[1], s[2]), s[7]) for s in SCENARIOS],
            'counts': {'detectors': sum(d['kind'] in ('smoke', 'heat') for d in final if d['name'] in fire_ips),
                       'sirens': sum(d['kind'] == 'siren' for d in final if d['name'] in fire_ips), 'aps': len(ap_names)}}


def write_notes(net):
    closet = ('Still to verify on site:\n- AP + hub model numbers, which hub feeds which AP\n- wall ports per room, 3F layout\n'
              "- existing fire devices in each professor's office\nNetwork closet: NO ACCESS (confirmed) - router, core, WLC, servers\n"
              'and closet switches stay assumed, sized from the Cisco design guide.')
    title = 'Team Flame Guard - W19 Endicott network'
    common = '\n'.join([
        'Addressing: 10.19.0.0/16, one VLAN per role, gateways = SVIs on W19-CORE (docs/IP_PLAN.md).',
        'VLAN 10 Faculty, 20 Labs, 30 Staff Wi-Fi, 32-38 Student Wi-Fi, 40 Fire IoT, 50 Security, 60 Servers, 99 Mgmt, 999 native.'])
    t_final = '\n'.join([
        title + ', FINAL upgraded network (Week 15, Dec 2026)', common,
        'Wi-Fi: W19-WLC 10.19.99.5, SSIDs W19-STAFF (VLAN 30) and W19-STUDENT (VLAN 32/34/36 by floor), WPA2-PSK - see docs/DEMO_GUIDE.md.',
        'Fire: FIRE-IOT-SRV 10.19.60.20 (user flameguard); room + floor + zone-redundant general-alarm rules. Scenarios S1-S5:',
        'Physical view, open the floor, Alt+click the "FIRE Sx" car (wait ~1 min after opening first).',
        'Internet: W19-R1 NAT + edge firewall ACL W19-EDGE-FW (tiktok.com blocked). Portal: http://www.flameguard.w19',
        'Grey = network closet: no access for students (confirmed), so its devices are ASSUMED from the Cisco design guide.'])
    t_fire = '\n'.join([
        title + ', FIRE DEMO (fire IoT only: core, alert server, 6 fire zones, scenarios S1-S5)',
        'Wait ~1 min after opening. Physical view > WSU Campus > W19 Endicott > 1F / 2F / 3F, Alt+click a red "FIRE Sx" car.',
        'S1 2F office 221 | S2 2F Conference | S3 1F Start-up Hall | S4 3F roof garden | S5 2F office 207 + dead 2F-FIRE-N switch.',
        'S5: first on W19-CORE: conf t / interface Gi1/0/12 / shutdown (or delete the cable to 2F-FIRE-N).',
        'Packet Tracer keeps ONE smoke value per floor, so a fire trips every detector on its floor. Reset: reopen without saving.',
        'Fire devices: VLAN 40 static, FIRE-IOT-SRV 10.19.60.20 (user flameguard). Full steps: docs/DEMO_GUIDE.md.'])
    t_wifi = '\n'.join([
        title + ', Wi-Fi DEMO (W19-WLC + every AP on 1F/2F/3F + wireless clients)',
        'SSIDs (WPA2-PSK/AES): W19-STAFF = %s (VLAN 30); W19-STUDENT = %s (VLAN 32 1F / 34 2F / 36 3F).' % (PSK['W19-STAFF'], PSK['W19-STUDENT']),
        'Wait ~2 min after opening (APs get DHCP, join the WLC, then clients associate and get DHCP from W19-SRV).',
        'Click a laptop/phone > Desktop > PC Wireless: signal strength; Desktop > IP Configuration: 10.19.3x.x address.',
        'Physical view shows each AP\'s coverage circle. WLC login (Config tab / GUI): admin / %s.' % WLC_ADMIN[1]])
    t_sec = '\n'.join([
        title + ', SECURITY DEMO (edge firewall + simulated Internet)',
        'PC 202-213 > Desktop > Web Browser: http://www.flameguard.w19 (portal, works) | http://www.google.com (works) | http://tiktok.com (blocked: Request Timeout).',
        'Block = W19-R1, ACL W19-EDGE-FW inbound on Gi0/0/1 (deny 10.19.0.0/16 -> 203.0.113.30). Check: W19-R1 CLI "show access-lists".',
        'DNS: W19-SRV 10.19.60.10 (via DHCP) resolves all names, so the block is the firewall, not DNS (Command Prompt: nslookup tiktok.com).'])
    notes = net.setdefault('pt_notes', {})
    wifi_note = {'1F - ceiling hubs': '1F Wi-Fi - hubs 1F-HUB-1 / 1F-HUB-2 + 7 planned APs (AP group W19-1F)',
                 '2F Wi-Fi': '2F Wi-Fi - hubs 02F_HUB_B (north) and 02F_HUB_A (south): 5 existing APs + AP 2F East / West (AP group W19-2F)'}
    notes['final'] = {title: t_final, 'Still to verify on site:': closet, **wifi_note,
                      'Network closet / campus uplink': 'Network closet / campus uplink - NO ACCESS (assumed devices) + simulated Internet (ISP-GW and servers, top left)',
                      "2F professors' offices": 'Fire devices on VLAN 40 (1F, 2F, 3F) - fire sources S1-S5 = red cars on the right'}
    notes['demo-fire'] = {title: t_fire, 'Still to verify on site:': None, '1F - ceiling hubs': None, '2F Wi-Fi': None,
                          '2F wired PCs': None, 'Network closet / campus uplink': 'Network closet (assumed): W19-CORE + FIRE-IOT-SRV',
                          "2F professors' offices": 'Fire devices on VLAN 40 (1F, 2F, 3F) - fire sources S1-S5 = red cars on the right'}
    notes['demo-wifi'] = {title: t_wifi, 'Still to verify on site:': None, '2F wired PCs': None, "2F professors' offices": None,
                          'Network closet / campus uplink': 'Network closet (assumed): W19-CORE, W19-WLC, W19-SRV (DHCP)', **wifi_note}
    notes['demo-security'] = {title: t_sec, 'Still to verify on site:': None, '1F - ceiling hubs': None, '2F Wi-Fi': None,
                              "2F professors' offices": None,
                              'Network closet / campus uplink': 'Network closet: W19-R1 (edge firewall + NAT), W19-CORE, W19-SRV + simulated Internet (top left)'}


def write_doc(plan, vlans, net):
    L = ['# W19 IP addressing plan (Team Flame Guard)', '',
         'Generated by `tools/w19_ipplan.py` from `w19-network.json` for the **final** upgraded network (`W19-final.pkt`) and the '
         'three demo files. Site block **%s**; one /24 per role, Wi-Fi student pools /23. Demo steps: [DEMO_GUIDE.md](DEMO_GUIDE.md).' % plan['site'], '',
         '## 1. VLANs and subnets (gateways are SVIs on W19-CORE)', '',
         '| VLAN | Name | Subnet | Gateway | Usable hosts | DHCP | Used for |', '|---|---|---|---|---|---|---|']
    pools = {p['name'].split('-')[0][1:]: p for p in plan['dhcp_pools']}
    for v in plan['svis']:
        p = pools.get(str(v['vlan']))
        dh = 'static'
        if p:
            n = ipaddress.ip_network(v['subnet'])
            dh = '%s – %s' % (p['start'], n.broadcast_address - 1)
        L.append('| %d | %s | %s | %s | %d | %s | %s |' % (v['vlan'], v['name'], v['subnet'], v['gateway'], v['hosts'], dh, v['use']))
    L += ['| 999 | NATIVE | – | – | – | – | Native VLAN on every trunk (unused, no IP); the WLC trunk uses native 99 |', '',
          '## 2. Point-to-point links', '', '| Link | Subnet | Side A | Side B |', '|---|---|---|---|',
          '| W19-R1 ↔ W19-CORE | %s | W19-R1 %s | W19-CORE %s |' % TRANSIT['R1-CORE'],
          '| W19-R1 ↔ ISP-GW (campus/ISP hand-off) | %s | W19-R1 %s (NAT outside) | ISP-GW %s |' % TRANSIT['R1-ISP'],
          '', '## 3. Servers', '', '| Server | IP | Role |', '|---|---|---|',
          '| W19-SRV | %s | DHCP for every client VLAN (via ip helper on W19-CORE), DNS: `*.w19.local` plus copies of the public names '
          '(Packet Tracer DNS cannot forward) |' % DHCP_SRV,
          '| FIRE-IOT-SRV | %s | IoT registration server + %d fire rules; the only host VLAN 40 may reach |' % (IOT_SRV, len(plan['rules']))]
    for n, ip in plan['internet']['hosts'].items():
        L.append('| %s (simulated Internet) | %s | %s |' % (n, ip, {'PUBLIC-DNS': 'Public DNS (A records below)',
                                                                      'WEB-PORTAL': 'Team Flame Guard portal, http://www.flameguard.w19 (6 pages + logo)',
                                                                      'WEB-GOOGLE': 'Simulated www.google.com (allowed)',
                                                                      'WEB-TIKTOK': 'Simulated tiktok.com (**blocked** by the edge firewall)'}[n]))
    L += ['', 'DNS names (on W19-SRV and PUBLIC-DNS): ' + ', '.join('`%s` → %s' % x for x in plan['internet']['names']) + '.', '',
          '## 4. Network management (VLAN 99)', '', '| Device | Model (Packet Tracer) | IP |', '|---|---|---|',
          '| W19-CORE | 3650-24PS | 10.19.99.1 (gateway) |']
    for m in plan['mgmt']:
        L.append('| %s | %s | %s |' % (m['name'], m['model'], m['ip']))
    L += ['| Access points (%d) | LAP-PT | DHCP 10.19.99.100+, join WLC %s (option 43 + primary controller) |' % (len(plan['aps']), WLC_IP), '',
          '## 5. Wi-Fi (W19-WLC, WPA2-PSK / AES on every SSID)', '',
          '| WLAN ID | Profile | SSID | Password (PSK) | WLC interface | VLAN |', '|---|---|---|---|---|---|']
    for w in plan['wifi']['wlans']:
        L.append('| %d | %s | %s | `%s` | %s | %d |' % (w['id'], w['name'], w['ssid'], w['psk'], w['interface'], w['vlan']))
    L += ['', 'Students see one SSID, `W19-STUDENT`, everywhere; the AP group of each floor maps it to that floor\'s student VLAN '
          '(1F → 32, 2F → 34, 3F → 36, VLAN 38 = spare pool). Fire devices are wired only: life safety never depends on Wi-Fi, '
          'so there is no fire/IoT SSID.', '',
          '| WLC interface | VLAN | IP | Gateway |', '|---|---|---|---|',
          '| management (untagged, native VLAN 99 on the core trunk) | 99 | %s | 10.19.99.1 |' % WLC_IP]
    for i in plan['wifi']['interfaces']:
        L.append('| %s | %d | %s/%s | %s |' % (i['name'], i['vlan'], i['ip'], i['mask'], i['gw']))
    L += ['', '| AP group | WLANs | APs |', '|---|---|---|']
    for g in plan['wifi']['groups']:
        L.append('| %s | %s | %s |' % (g['name'], ', '.join(g['wlans']), ', '.join(g.get('aps', [])) or '(none - fallback)'))
    L += ['', '### Access points', '', '| AP | Floor | Position (m) | Switch | Port | Channel | Status |', '|---|---|---|---|---|---|---|']
    for a in sorted(plan['aps'], key=lambda a: (a['floor'], a['name'])):
        L.append('| %s | %dF | %s | %s | %s | %d | %s |' % (a['name'], a['floor'], '(%.1f, %.1f)' % (a['x'], a['z']) if a['x'] is not None else '–',
                                                       a['switch'], a['port'], a['channel'], a['status']))
    L += ['', '### Coverage check (room area on a 1 m grid; "far" = more than 15 m from the nearest AP)', '',
          '| Floor | APs before | far before | APs final | m² per AP | far final | worst spot final |', '|---|---|---|---|---|---|---|']
    for f in (1, 2, 3):
        b, c = plan['coverage_before'][f], plan['coverage'][f]
        L.append('| %dF | %d | %s %% | %d | %d | %s %% | %.1f m (%s) |' % (f, b['aps'], b['far_pct'] if b['aps'] else '100', c['aps'],
                                                                     c['per_ap'], c['far_pct'], c['worst_m'], c['worst_room']))
    L += ['', '"Before" counts the existing APs (1F: the 3 existing APs at their on-site positions (outside 102, by the south-west stairs, south corridor); '
          '3F: none exist). The final design replaces the 3 existing 1F APs and the 2 unmapped 2F APs with planned APs, so every '
          'floor ends up at a similar density (~200-260 m² of rooms per AP).', '',
          '## 6. Fire devices (VLAN 40, static)', '',
          'Rule of thumb on 2F: **Smoke 2xx = 10.19.40.1xx, Siren 2xx = 10.19.40.2xx** (Conference Room uses the free number 19, '
          'TA office 40). 1F detectors 10.19.40.11–.40, 1F sirens .61–.64, 3F devices 10.19.40.41+. Gateway 10.19.40.1. '
          'Every device registers to FIRE-IOT-SRV.', '',
          '| Device | IP | Floor | Zone | Switch | Port |', '|---|---|---|---|---|---|']
    for f in sorted(plan['fire'], key=lambda x: ipaddress.ip_address(x['ip'])):
        L.append('| %s | %s | %dF | %s | %s | %s |' % (f['name'], f['ip'], f['floor'], f['zone'], f['switch'], f['port']))
    kinds = {}
    for r in plan['rules']:
        kinds.setdefault(r['name'].split(' ')[0], []).append(r)
    L += ['', '## 7. Fire alert rules on FIRE-IOT-SRV (%d rules)' % len(plan['rules']), '',
          '| Rule type | Count | Trigger → action |', '|---|---|---|',
          '| ROOM | %d | a detector → the siren in its own room (1F: its area siren; 3F lobby/roof: every 3F siren) |' % len(kinds.get('ROOM', [])),
          '| GENERAL | %d | two detectors in each 2F zone (N: 202, 213; E: 214, Conf; S: 221, 232) → **every siren in the building** |' % len(kinds.get('GENERAL', [])),
          '| FLOOR | %d | two detectors in each 1F zone and in the 3F zone → every siren on that floor |' % len(kinds.get('FLOOR', [])),
          '| HALL | %d | Start-up Hall detectors → 1F sirens + 2F north sirens (the hall is open to 2F) |' % len(kinds.get('HALL', [])), '',
          'Zone redundancy: every zone has its own switch, and every 2F zone can raise the general alarm on its own. If the fire destroys '
          'one zone switch or its uplink (scenario S5, 2F-FIRE-N), the rules triggered by the other zones still sound every siren outside '
          'the dead zone.', '',
          '## 8. Security', '',
          '- **Edge firewall (W19-R1)**: extended ACL `W19-EDGE-FW`, applied **inbound on GigabitEthernet0/0/1** (the link from W19-CORE). '
          'It denies any 10.19.0.0/16 source to tiktok.com (%s: tcp 80, tcp 443, then all IP) and VLAN 40 to anywhere, and permits the rest. '
          '`no ip unreachables` on Gi0/0/1 makes a blocked page time out instead of failing fast.' % TIKTOK,
          '- **NAT**: W19-R1 translates 10.19.0.0/16 (access-list 1) to its outside address 172.16.19.2 (PAT on Gi0/0/0).',
          '- `FIRE-IN` (in on Vlan40): fire devices may only reach %s; everything else is dropped.' % IOT_SRV,
          '- `FIRE-OUT` (out on Vlan40): only the alert server and the management VLAN can reach the fire devices.',
          '- Trunks use native VLAN 999; the core trunks to the six fire switches allow only VLANs 40 and 99; the WLC trunk allows 30-38 and 99 (native 99).',
          '- **QoS**: on W19-CORE, `class-map FIRE-ALARM` (ACL FIRE-QOS: VLAN 40 ↔ alert server) is marked DSCP EF by `policy-map FIRE-PRIORITY`, '
          'applied inbound on the six fire-switch trunks. Packet Tracer accepts only part of the Catalyst QoS command set; check with '
          '`show policy-map` / `show running-config` on W19-CORE in your Packet Tracer version.', '']
    DOC.parent.mkdir(exist_ok=True)
    DOC.write_text('\n'.join(L), encoding='utf8')


if __name__ == '__main__':
    main()
