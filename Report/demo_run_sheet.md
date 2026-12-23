# TVI live demo — 15-minute run sheet

Owner: C. Brief requires a **15-minute live demonstration** proving: end-to-end
connectivity, failover (shut a core link), and executing the automation script.
Convergence must be under 3 minutes; ours targets under 10 seconds.

## Roles

| Who | Minutes | Owns |
|---|---|---|
| **A1** | 0:00–1:30 | Architecture overview |
| **C** | 1:30–3:00, 10:00–11:30, 13:30–15:00 | Reachability, automation, limitations, timer, fallback folder |
| **B2** | 3:00–4:30, 7:30–10:00 | Routing / IPsec state, VRRP + ISP failovers |
| **A2** | 6:00–7:30 | Core-link failover |
| **B1** | 4:30–6:00, 11:30–12:30 | EVPN/VXLAN, QoS |

Rotate the shared screen deliberately — only one terminal/window at a time, large font
(≥ 16 pt), full width.

## Pre-flight — T-30 min, on the lab host

1. All nodes powered (19). **Especially the four DC nodes and DaNang** — earlier captures
   had them off and the demo must not show dead sessions.
2. Every console in privileged mode (`enable` on Cisco; EOS is already `#`).
3. Run these and confirm before the audience arrives:
   - `HCMC-EDGE-RTR01`: `show ip bgp summary` — 4 sessions Established
     (`198.51.100.2`, `192.0.2.2`, and the two tunnel iBGP peers).
   - `HCMC-EDGE-RTR01`: `show crypto ikev2 sa` — 2 tunnels READY.
   - `HCMC-CORE-SW01`: `show vrrp brief` — master for VLAN 10/40/99; on CORE-SW02 —
     master for VLAN 60.
   - `HCMC-CORE-SW01`: `show ip ospf neighbor` — all Full, including `Vlan90`.
   - HCMC-SRV01: `ping -c 2 10.20.16.100`, `10.30.28.100`, `10.30.128.100` — replies.
   - HCMC-SRV01: `python auto_provision.py --dry-run` — 14 devices, all
     `no changes needed` (that is the state you want to enter with).
4. For the automation demo, pre-stage **one** switch with a deliberately missing VLAN
   (e.g. on `HCMC-ACC-SW02`: `no vlan 40`) so the first run visibly creates something.
5. Open a second terminal on SRV01 running a continuous ping (e.g. `ping 10.20.16.100`)
   — you will use its loss count and timestamps to talk about convergence.
6. Put a wall clock / timer next to the screen.
7. **Fallback tab**: have `Report/evidence/` open in a file browser with the already
   captured screenshots. If a lab node misbehaves at T-30, do not debug live — show the
   capture, say why, move on.

## Run of show

| Time | Segment | Who | Commands / actions | What we say |
|---|---|---|---|---|
| 0:00–1:30 | Architecture | A1 | EVE topology + `Fig 2.1` | Three sites, 19 nodes. HQ: two Arista core switches (VRRP), two access switches, edge router with two ISPs, EVPN-VXLAN pod. Branches: one router, one/two switches. One Ubuntu node `10.10.99.10` automates and serves DHCP/DNS. |
| 1:30–3:00 | Reachability | C | On SRV01: `ping -c 3 10.20.16.100` (Hanoi); `ping -c 3 10.30.28.100` (Da Nang); `ping -c 3 10.30.128.100` (IoT); one `traceroute` HQ→Hanoi shows tunnel hop. On a branch VPCS: `ping 8.8.8.8` and `traceroute 8.8.8.8` — leaves via its local ISP, no HQ hop. | "All three sites reach each other over IPsec; branch internet egress is local, not backhauled to HCMC." |
| 3:00–4:30 | Routing / encryption | B2 | On EDGE: `show ip ospf neighbor`, `show ip bgp summary`, `show crypto ikev2 sa`; `show bgp ipv4 unicast 10.20.0.0/16`. | "OSPF inside and over the tunnels, dual-ISP eBGP with ISP-A preferred, both IPsec tunnels up, iBGP carrying the site summaries." |
| 4:30–6:00 | EVPN-VXLAN | B1 | On LEAF01: `show bgp evpn summary`, `show vxlan vtep`, `show vxlan address-table`; ping between DC hosts on the two leaves. | "VLAN 100 is VNI 10100; the MAC on the other leaf is learned over BGP EVPN; hosts are on a routed underlay." If not verified, show E4.10 and say so. |
| 6:00–7:30 | **Failover 1 — core link** (required) | A2 | CORE-SW01: `show port-channel dense`; then `conf t` → `interface Ethernet1` → `shutdown` → bundle still up; ping stays alive. Optional stronger: `interface Port-Channel10` → `shutdown` → `show ip ospf neighbor` shows Vlan90 gone → `show ip route ospf` shows the path through the edge → ping keeps going. `no shutdown` to restore. | "LACP drops one member with no loss. Removing the whole inter-core bundle kills the direct OSPF path; traffic reconverges through the edge in X seconds — target was under 10 s, the brief allows 3 minutes." |
| 7:30–8:30 | Failover 2 — VRRP master | B2 | On CORE-SW01: `interface Vlan10` → `shutdown`; on CORE-SW02: `show vrrp brief` shows Master for VLAN 10; ping from a VLAN 10 host resumes; `no shutdown` → SW01 preempts back. | "The standby core took over the gateway in about 3 seconds — that is the VRRP master-down interval, not a manual step." |
| 8:30–10:00 | Failover 3 — ISP-A | B2 | VPCS/HQ: `traceroute 8.8.8.8`; EDGE: `interface GigabitEthernet0/0` → `shutdown`; `show ip bgp summary` shows ISP-A down; `show ip route 8.8.8.8` now via `192.0.2.2`; traceroute again shows ISP-B. Restore. | "The eBGP session drops the moment the interface goes down; the backup ISP was already installed at lower preference, so the switch is immediate." |
| 10:00–11:30 | **Automation** (required) | C | On SRV01: `python auto_provision.py --only HCMC-ACC-SW02 --verbose` (creates the pre-deleted VLAN; show log lines and backup files); then full run `python auto_provision.py` → all "no changes needed"; `ls backups/ | tail`, `tail logs/automation.log`. | "It reads before it writes: per device, it parses `show vlan` and the running config, computes only the missing lines, pushes them, saves and logs. Run it again — nothing to do. That's idempotency, and the log proves it." |
| 11:30–12:30 | QoS | B1 | `show policy-map interface GigabitEthernet0/0` counters while the voice/bulk test is running; quote measured jitter/loss with and without. | "EF is in the priority queue, capped at 30%; the bulk class only gets what is left. Without QoS the voice stream degrades." Skip if not measured — do not show counters without load. |
| 12:30–13:30 | ZTNA | C | From REMOTE-WORKER01: `sudo ./verify.sh` → 8 PASS / 0 FAIL; `sudo wg show` on the gateway. | "Identity is a key pair per role; the gateway allows each role only to its own subnets — exec cannot reach R&D, the contractor gets DNS only. A proof of principle, not a SASE product." Skip with capture if not ready. |
| 13:30–14:30 | Limitations | C or A1 | No commands — speak to the audience. | Honest list: lab vs production throughput, wireless/WLC not built, single DC border leaf, single service host, BGP-based SD-WAN (no IP SLA/PBR), ZTNA proof of principle only, IPv6 dual-stack on routing but IPv4 services. |
| 14:30–15:00 | Questions | All | — | See Q&A. |

## Fallback matrix

| If this is not ready | Do this instead |
|---|---|
| EVPN not verified | Present the E4.10 capture and say "candidate configuration, lab verification in progress" |
| QoS not applied | Skip the segment. Never show policy counters without a congested link |
| ZTNA not running | Show the E5.4 capture; otherwise name it as design + roadmap |
| Tu3 / tunnel failover not built | Do not run F5. Say so under limitations |
| A node dies mid-demo | Say it, show the earlier capture, continue. Do not debug in front of the audience |
| Automation first run already says "no changes" | That is the point — show run 2, and the backups/log proving run 1. The pre-staged missing VLAN is the way to show a change happening live |

## Likely questions — one-line answers

- **Why two vendors?** vIOS-L2 cannot route/OSPF/BGP or do VXLAN; vEOS gives SVIs, VRRP and EVPN. MSTP is used so both vendors share one spanning-tree region.
- **Why VRRP, not HSRP?** HSRP is Cisco-proprietary and the core is Arista; the brief allows VRRP.
- **Why GRE inside IPsec and also iBGP?** OSPF over the tunnel gives an IGP path; iBGP carries the site summary prefixes, matching the "OSPF underlay, BGP overlay" requirement.
- **Where is the SD-WAN product?** There isn't one — this is dual-ISP eBGP with local preference plus an IPsec overlay; a real SD-WAN controller is not emulatable at this scale, and the report says so.
- **What makes the script idempotent?** Read-before-write: parse `show vlan` + running-config, build only the missing set; empty set sends nothing.
- **Why does only one leaf connect to campus?** That is the plan (LEAF01 border). It is a single point of failure and is listed as a limitation.
- **How does this reach 10,000 users by 2030?** A `/16` per site; the growth table shows the supernet expansion for each VLAN inside it.
- **What happens to DHCP if the WAN fails?** Existing leases keep working; relays retry over the tunnel when it returns.
