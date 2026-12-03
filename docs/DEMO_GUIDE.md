# Packet Tracer demo guide (Team Flame Guard, W19)

Step-by-step instructions for the presenter. Every file is generated from `w19-network.json`; see section 7 to rebuild them.
Built for **Cisco Packet Tracer 9.0.1** (not yet run in Packet Tracer – see section 6). The exact addresses are in [IP_PLAN.md](IP_PLAN.md).

| File | What it shows | Size | Open, then wait |
|---|---|---|---|
| `W19-final.pkt` | **The final, consolidated upgraded network**: everything below in one file | 183 devices | 2–3 min |
| `W19-demo-fire.pkt` | Fire IoT only, scenarios S1–S5 | ~125 devices | ~1 min |
| `W19-demo-wifi.pkt` | WLC + all 21 APs + 9 wireless laptops/phones on 1F/2F/3F | ~40 devices | 2–3 min |
| `W19-demo-security.pkt` | PCs + core + edge firewall + simulated Internet (portal, google.com, tiktok.com) | ~17 devices | ~1 min |
| `W19-as-is.pkt` | Today's network (unchanged) | | |
| `W19-network-layout.pkt` | Older upgrade draft (kept as the template the other files are built from) | | |

`W19-fire-demo.pkt` (S1 only) is **retired**: `W19-demo-fire.pkt` replaces it. It is no longer generated and can be deleted.

General tips

- Close Packet Tracer before rebuilding any file. **Never save** a file after a demo: it would store the "fire" state (sirens on, smoke on the floor). To reset any demo, close it without saving and open it again.
- Packet Tracer needs time after opening: switches run spanning tree (~30 s), APs get an address and join the controller, PCs ask for DHCP. If something does not answer the first time, wait 10 s and try again: the first packet often only resolves ARP.
- Physical view: click **Physical** (top left, next to Logical) and open **WSU Campus > W19 Endicott > 1F / 2F / 3F**. **Alt + click** an IoT thing (the red "FIRE ..." cars) to switch it on or off.
- The **Fast Forward Time** button (bottom left, next to the clock) speeds up the waiting.

---

## 1. Wi-Fi networks and passwords

Every SSID needs a password (WPA2-PSK, AES). The same SSIDs exist on 1F, 2F and 3F (including the roof garden).

| SSID | Password | Who | VLAN / subnet |
|---|---|---|---|
| `W19-STAFF` | `FlameGuard-Staff-2026` | professors and staff | VLAN 30, 10.19.30.0/24 |
| `W19-STUDENT` | `W19-Student-2026` | students and visitors | 1F: VLAN 32 (10.19.32.0/23), 2F: VLAN 34, 3F: VLAN 36 (AP group per floor); VLAN 38 spare |

Controller: **W19-WLC** (WLC-3504), 10.19.99.5, login `admin` / `FlameGuard2026`. Fire devices are wired only: life safety never depends on Wi-Fi, so there is no fire/IoT SSID.

---

## 2. Fire demo (`W19-demo-fire.pkt`, or the same steps in `W19-final.pkt`)

What is in the file: W19-CORE, the alert server FIRE-IOT-SRV (10.19.60.20, user/password `flameguard`), the six fire-zone switches and all 109 fire devices on VLAN 40 (1F: 30 detectors + 4 sirens; 2F: a detector + siren in each of the 28 offices, the Dean's office 220, the Conference Room and the TA office; 3F: 3 outdoor flame/heat detectors + 5 sirens + 5 indoor detectors), plus five fire sources, one per scenario.

**How the fire works in Packet Tracer.** Packet Tracer has no fire object, so each fire source is a *Things > Old Car* whose script adds 1.5 % smoke and +0.5 °C per second. Packet Tracer keeps **one smoke value per floor** (per physical container), so a fire raises smoke on its whole floor: every detector on that floor trips when the floor reaches 40 % (about 25–30 s after you start the fire). Fires on 2F (S1, S2, S5) therefore trip every 2F detector; S3 only 1F; S4 only 3F. The difference between the scenarios comes from where the fire is and from the server rules (below).

**Alert rules on FIRE-IOT-SRV (83 rules).** ROOM: a detector turns on the siren in its own room. FLOOR: two detectors per 1F zone and in the 3F zone sound every siren on their floor. GENERAL: two detectors in each 2F zone (N: 202 and 213; E: 214 and Conference; S: 221 and 232) sound **every siren in the building**, so any surviving zone can raise the alarm. HALL: the Start-up Hall is open to 2F, so its detectors also sound the 2F north sirens (202–213). Detectors repeat their alarm every 5 s, so a lost packet cannot leave a siren silent.

**To show the rules and states live** (optional): click **FIRE-IOT-SRV > Desktop > Web Browser**, go to `http://10.19.60.20`, log in `flameguard` / `flameguard`. The device list shows every detector's Alarm state and every siren's On state; the Conditions page lists the rules.

Before each scenario: open the file fresh (no save), wait about **1 minute**, go to the Physical view.

### S1 – Office 221, 2F south, at night (baseline)
1. Physical > W19 Endicott > **2F**. The red car **FIRE 221 (smoke source)** is in office 221 (south-east corner).
2. **Alt + click** it.
3. After ~25–30 s every 2F detector shows alarm, **Siren 221** and every other 2F siren sound (red, siren sound), and through the GENERAL rules the 1F and 3F sirens sound too (open 1F / 3F to show).
4. Story: the professor working alone in 221 at night is warned at once by the siren in their own office, and the whole building is evacuated.

### S2 – Conference Room (2F east), next to the east stairwell
1. 2F, Alt + click **FIRE S2 Conference (smoke source)** (in the Conference Room, south-east).
2. After ~25–30 s: all three 2F zones sound. Point at **Siren 220** (Dean of ECIS) and **Siren TA** (TA / International Administrative Center office) – both alerted – and **Siren Conf**.
3. Story: the east stairwell next to the fire is the obvious escape route, so everybody on 2F must be told early to use the west / south-west stairs.

### S3 – Start-up Hall fire (1F, daytime)
1. Physical > **1F**, Alt + click **FIRE S3 Start-up Hall (smoke source)** (west side, in the hall).
2. After ~25–30 s all 1F detectors trip; **Siren 1F Hall / North / East / South** sound.
3. Now open **2F**: no 2F detector has tripped (no smoke there in Packet Tracer), yet the **2F north sirens 202–213 sound**. That is the HALL server rule: the hall is open to the 2F mezzanine and lobby, so smoke would reach the north offices first.
4. 3F stays quiet (the 1F floor rules only sound 1F; the hall rule adds 2F north).

### S4 – Roof garden fire (3F, outdoor)
1. Physical > **3F**, Alt + click **FIRE S4 Roof garden (smoke source)** (on the artificial grass, south side).
2. After ~25–30 s the outdoor **Flame Roof W / C / E** detectors (Packet Tracer's Smoke Detector stands in for a flame/heat detector) and the 3F indoor detectors trip; **Siren Roof entry, Siren Roof E, Siren 3F Playground W/E and Siren 3F Studio** sound.
3. 1F and 2F stay quiet: a roof fire is handled on 3F (the people on the roof garden and in the playground leave by the 3F stairs).

### S5 – Failure mode: fire in office 207 destroys the 2F-FIRE-N zone switch
1. Logical view: click **W19-CORE > CLI**, press Enter, then type:
   ```
   enable                      (password: flameguard)
   configure terminal
   interface GigabitEthernet1/0/12
   shutdown
   end
   ```
   (Gi1/0/12 is the uplink to **2F-FIRE-N**, the zone switch for offices 202–213.) The link turns red: the north zone is cut off, exactly as if the fire had burnt the switch or its cable. Alternative: pick the **Delete** tool (X) and click the cable between W19-CORE and 2F-FIRE-N.
2. Physical > 2F, Alt + click **FIRE S5 Office 207 (smoke source)** (north side, office 207).
3. After ~25–30 s: the north-zone detectors cannot reach the server and the north sirens cannot be reached (they are in the fire zone). But the east and south detectors raise the **GENERAL** alarm: **every siren outside the dead zone sounds** – 214–217, 220 Dean, Conference, TA, 221–232, all of 1F and 3F. Say: *"100 % of offices outside the fire zone are still alerted."*
4. Undo (optional): on W19-CORE `configure terminal`, `interface GigabitEthernet1/0/12`, `no shutdown`. Or just reopen the file.

Reset after any scenario: close the file **without saving** and open it again.

---

## 3. Wi-Fi demo (`W19-demo-wifi.pkt`)

What is in the file: W19-CORE, W19-WLC, W19-SRV (DHCP), the 1F/2F hubs, 3F-ACC, all 21 APs (1F: 7, 2F: 8, 3F: 6) and 9 wireless clients:

| Client | Floor / place | SSID | Why it is there |
|---|---|---|---|
| Laptop 1F Hall (staff) | 1F Start-up Hall | W19-STAFF | 1F had no recorded AP positions before |
| Laptop 1F 101 (student) | 1F, far corner of 101 | W19-STUDENT | corner of the biggest lecture room |
| Phone 1F 110 (student) | 1F room 110 | W19-STUDENT | south wing |
| Laptop 2F TA office (staff) | 2F TA office | W19-STAFF | 19 m from the nearest AP before the upgrade (weak spot) |
| Phone 2F 218 (staff) | 2F 218 / east stairs | W19-STAFF | 20 m from the nearest AP before (weakest 2F spot) |
| Phone 2F lobby (student) | 2F north lobby | W19-STUDENT | busy area |
| Laptop 3F Playground (student) | 3F Start-up Playground | W19-STUDENT | 3F had no Wi-Fi at all |
| Laptop 3F Studio (staff) | 3F Sol Venture studio | W19-STAFF | 3F |
| Phone 3F Roof garden (student) | 3F roof garden (outdoor) | W19-STUDENT | outdoor seating |

Steps

1. Open the file and wait **2–3 minutes** (use Fast Forward Time). The APs first get an address from W19-SRV (VLAN 99), join W19-WLC, then each client associates with WPA2 and asks for DHCP. In the Logical view the clients show a wireless link to an AP when they are connected.
2. Click **Laptop 2F TA office (staff) > Desktop > PC Wireless**: *Link Information* shows the SSID W19-STAFF, the AP, and the **signal strength**. Open the *Connect* tab to see both SSIDs with their signal and security (WPA2-Personal).
3. Same laptop **> Desktop > IP Configuration** (or Command Prompt, `ipconfig`): an address from 10.19.30.0/24, gateway 10.19.30.1, DNS 10.19.60.10 – handed out by W19-SRV through the core's DHCP relay.
4. Repeat on **Laptop 3F Playground** (student: 10.19.36.x on 3F), **Laptop 1F 101** (10.19.32.x on 1F) and a phone (phones: **Config > Wireless0** shows the SSID and WPA2-PSK; **Desktop > IP Configuration** shows the address).
5. Show that a password is required: on any laptop, **Config > Wireless0**, change the PSK pass phrase to something wrong. The laptop drops off the network and ends up with no address (169.254.x.x / 0.0.0.0). Put the right password back (table in section 1) and it reconnects.
6. Show coverage: Physical view, open a floor. Drag a laptop away from the APs (e.g. outside the building outline) and watch the signal in PC Wireless fall; drag it back next to an AP and it rises.
7. Optional: `ping 10.19.60.10` from a laptop's Command Prompt to show end-to-end connectivity through AP > WLC > core.

The same Wi-Fi works in `W19-final.pkt` (6 of the clients are in it).

### Wi-Fi "speed" in Packet Tracer – read this before the Q&A
Packet Tracer **does not measure throughput**: there is no speed test and no real Mbit/s. What you can honestly show in Packet Tracer:
- **Signal strength** in *PC Wireless* (percentage / bars) – compare a client at a former weak spot before and after (move it, or compare with `W19-as-is.pkt`).
- **Coverage** – the AP's range in the Physical view and the number of APs per floor (now 7 / 8 / 6 on 1F / 2F / 3F, about 200–260 m² of rooms per AP on every floor; see the coverage table in IP_PLAN.md).
- **Link bandwidth** – click a device, *Config* tab, interface: the uplinks are Gigabit, the APs are 802.11n.
- **Simulation mode** shows that packets take the expected path (client > AP > WLC > core > server), not how fast.

Real speed comparisons come from our **site survey speed tests** and the **3D model's Wi-Fi heatmap**, not from Packet Tracer. Say so if asked.

---

## 4. Security demo (`W19-demo-security.pkt`): portal works, TikTok is blocked

What is in the file: three wired PC groups (PC 202-213 and PC 220 Dean on VLAN 10, PC 201 WAVE on VLAN 20), 2F-ACC, W19-CORE, W19-SRV (DHCP + DNS), **W19-R1 (edge router: NAT + firewall)** and the simulated Internet: ISP-GW, INET-SW, PUBLIC-DNS (203.0.113.53), **WEB-PORTAL** (203.0.113.10, `www.flameguard.w19`), WEB-GOOGLE (203.0.113.20, `www.google.com`), WEB-TIKTOK (203.0.113.30, `tiktok.com`).

**Where the block is configured:** router **W19-R1**, extended ACL **`W19-EDGE-FW`**, applied **inbound on GigabitEthernet0/0/1** (the interface facing W19-CORE, so it filters every W19 VLAN on its way out):
```
ip access-list extended W19-EDGE-FW
 deny tcp 10.19.0.0 0.0.255.255 host 203.0.113.30 eq www
 deny tcp 10.19.0.0 0.0.255.255 host 203.0.113.30 eq 443
 deny ip 10.19.0.0 0.0.255.255 host 203.0.113.30
 deny ip 10.19.40.0 0.0.0.255 any          (fire VLAN never reaches the Internet)
 permit ip any any
interface GigabitEthernet0/0/1
 ip access-group W19-EDGE-FW in
 no ip unreachables                        (blocked pages time out instead of failing fast)
```
DNS still resolves `tiktok.com` – the block is the firewall, not DNS. (We used ACLs on the edge router because Packet Tracer ships no ASA 5506-X template we could generate cleanly; the same rules would go on an ASA or the Catalyst 8300 edge in reality.)

Steps

1. Open the file, wait **~1 minute** (PCs get DHCP).
2. Click **PC 202-213 (24) > Desktop > IP Configuration**: DHCP gives 10.19.10.x, gateway 10.19.10.1, DNS 10.19.60.10.
3. **Desktop > Web Browser**, URL `http://www.flameguard.w19` > Go. The Team Flame Guard portal opens (fire-red banner, live status table of the six fire zones). Click *Fire system*, *Scenarios S1-S5*, *Network*, *Wi-Fi*, *Team*. If the first try says *Request Timeout*, press Go again (first-packet ARP).
4. URL `http://www.google.com` > Go: the (simulated) Google page loads – allowed.
5. URL `http://tiktok.com` > Go: **Request Timeout** after a few seconds – blocked.
6. Proof it is the firewall and not DNS: **Desktop > Command Prompt**: `nslookup tiktok.com` answers 203.0.113.30; `ping 203.0.113.30` times out; `ping 203.0.113.20` (google) works.
7. Show the rule working: **W19-R1 > CLI**, `enable` (password `flameguard`), `show access-lists` – the *deny ... host 203.0.113.30* lines count matches. `show ip nat translations` shows the W19 addresses translated to 172.16.19.2.
8. Optional "before/after": on W19-R1 `configure terminal`, `interface GigabitEthernet0/0/1`, `no ip access-group W19-EDGE-FW in`. Reload `http://tiktok.com` on the PC: now the TikTok page opens and says *"the firewall is NOT blocking"*. Put it back: `ip access-group W19-EDGE-FW in`.

Repeat from **PC 201 WAVE** (VLAN 20) to show the block applies to every VLAN. In `W19-final.pkt` the Wi-Fi clients get the same result.

---

## 5. Final file (`W19-final.pkt`)

The consolidated upgraded network the professor asked for. All demos above also work here, but the file is big (183 devices, 109 fire devices with scripts), so it opens and reacts more slowly: wait 2–3 minutes after opening and use Fast Forward Time. Contents:
- **Core / distribution / access**: W19-R1 (edge: NAT + firewall) – W19-CORE (L3, SVIs for every VLAN, DHCP relay, fire ACLs, QoS) – 1F/2F/3F access switches and ceiling hubs.
- **Wi-Fi**: W19-WLC with W19-STAFF / W19-STUDENT (WPA2), 21 APs in three AP groups (W19-1F, W19-2F, W19-3F), 6 wireless clients.
- **Fire**: FIRE-IOT-SRV + six zone switches + 109 detectors/sirens + the five scenario fire sources (S1–S5).
- **Internet**: ISP-GW, PUBLIC-DNS, WEB-PORTAL, WEB-GOOGLE, WEB-TIKTOK.
- Fixed open items: the 3F links (3F-ACC's APs and every 3F fire device) were **down** because Packet Tracer measured the copper runs from the wiring closet to 3F at 113–148 m (> 100 m Ethernet limit: the floors were drawn far apart). The floors and the closet are now laid out so the longest copper run is ~84 m (`python tools/w19_sync.py cables`).
- The 3 existing 1F APs and 2 existing 2F APs whose position was never recorded are not in this file; planned APs at measured positions replace them (see IP_PLAN.md, section 5).

---

## 6. Things to check once in Packet Tracer before presenting

The files were generated and checked by decoding them (devices, links, configs, rules, cable lengths), but Packet Tracer itself could not be run by the generator. Please confirm once, in this order:
1. `W19-demo-security.pkt`: portal loads, google loads, tiktok times out.
2. `W19-demo-wifi.pkt`: after 2–3 minutes every client has a 10.19.3x.x address (if the APs never join, see below).
3. `W19-demo-fire.pkt`: S1 and S5.
4. `W19-final.pkt`: opens, 3F links are green, one Wi-Fi client gets an address, S1 works.

If something misbehaves:
- **Wireless client stuck on 169.254.x.x**: check *Config > Wireless0* shows WPA2-PSK and the password from section 1; on W19-WLC check the WLANs are enabled. If students all land in VLAN 32 on every floor, Packet Tracer is matching the SSID instead of the AP group – harmless (still DHCP), mention it.
- **Laptop shows no wireless card**: the laptops had their 802.11g card swapped for a Linksys-WPC300N (802.11n) by the generator. If Packet Tracer refuses it, power the laptop off (Physical tab), drag the WPC300N module into the slot, power on.
- **QoS lines missing on W19-CORE** (`show running-config | section policy`): Packet Tracer's 3650 accepts only part of the QoS command set. The design intent (fire traffic marked DSCP EF) is in IP_PLAN.md section 8.

---

## 7. Rebuilding the files

Close Packet Tracer first, then from the repository root:
```
python tools/w19_ipplan.py                                 # configs + docs/IP_PLAN.md from w19-network.json
FG_SKIP_3D=1 python tools/w19_sync.py build final          # W19-final.pkt
FG_SKIP_3D=1 python tools/w19_sync.py build demo-fire      # W19-demo-fire.pkt
FG_SKIP_3D=1 python tools/w19_sync.py build demo-wifi      # W19-demo-wifi.pkt
FG_SKIP_3D=1 python tools/w19_sync.py build demo-security  # W19-demo-security.pkt
python tools/w19_sync.py cables                            # longest copper run per file (must stay < 100 m)
```
`FG_SKIP_3D=1` stops the build from rewriting `index.html` (the 3D model) and `w19-layout.json`; leave it out only when nobody else is editing the 3D model. (PowerShell: `$env:FG_SKIP_3D=1; python tools/w19_sync.py build final`.)
