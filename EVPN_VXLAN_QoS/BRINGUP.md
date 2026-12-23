# B1 bring-up runbook — EVPN-VXLAN fabric (staged, with accept gates)

Owner: **B1** (run it in the lab). Written by C so the lab session is mechanical:
paste, check gate, capture. No dependency on A1/A2/B2 for gates G1–G3; G4 needs
the shared lab's core link (already in the plan). Target: E4.10 + data for Fig 4.1.

The four candidate configs are `Configurations/HQ_Startup_Configs/HCMC-DC-*.cfg`
(SSH management + placeholder admin user added). Static check must pass first:

```bash
python3 EVPN_VXLAN_QoS/check_configs.py
```

## 0. Before you start

- **Standalone (recommended first run):** 4 × vEOS, ~2 GB each = 8 GB. Runs on
  any 16 GB laptop or on the 32 GB host with other nodes parked. Same images as
  the HQ cores.
- **Shared lab:** power up the four `HCMC-DC-*` nodes in the existing topology
  (wired already: spine↔leaf links, LEAF01 Et3/Et4 → CORE-SW01/02 Et8, Et5 as
  host access ports). Check free RAM first; snapshot before you start.
- **Version check** on one vEOS before loading anything:
  `show version` and `show features | grep -i -E "vxlan|evpn"` — record the
  version in `EVPN_VXLAN_QoS/README.md`.
- **Wiring (standalone):**
  | Link | A | B |
  |---|---|---|
  | S1 | SPINE01 Et1 | LEAF01 Et1 |
  | S2 | SPINE01 Et2 | LEAF02 Et1 |
  | S3 | SPINE02 Et1 | LEAF01 Et2 |
  | S4 | SPINE02 Et2 | LEAF02 Et2 |
  | campus (G4) | LEAF01 Et3 | CORE-SW01 Et8 |
  | campus (G4) | LEAF01 Et4 | CORE-SW02 Et8 |
  | hosts | LEAF01/02 Et5 | two test hosts (10.10.100.11 / .12, gw 10.10.100.1) |
- **Admin login** after pasting: user `admin`, the team secret (configs carry
  `<REDACTED-STRONG-SECRET>` — replace on the device only, never in git).
- Take a snapshot (`write memory` / EVE snapshot) before edits that fail.

## 1. Gate G1 — underlay (OSPF)

Paste the four configs. On each node:

| Check | Command | Pass when |
|---|---|---|
| Interfaces | `show ip interface brief` | Lo0 and the two/three Ethernet links are `up/up` |
| OSPF | `show ip ospf neighbor` | LEAF01/02 see both spines; each spine sees both leaves (Full) |
| Routes | `show ip route` | all four loopbacks `.6 .7 .8 .9` reachable via OSPF |
| Reachability | `ping 10.10.255.9 source 10.10.255.8` (LEAF01) | replies |

Should NOT pass until fixed: any link down (EVE port mapping), wrong area, `no switchport`
missing on routed ports.

Capture: `show ip ospf neighbor` + `show ip route` on LEAF01.

## 2. Gate G2 — EVPN control plane (BGP)

| Check | Command | Pass when |
|---|---|---|
| Sessions | `show bgp evpn summary` | each spine: 2 Established (to .8, .9); each leaf: 2 Established (to .6, .7) |
| Reflector | `show bgp evpn` (on a leaf) | routes originated on the other leaf are present, learned via the spine |
| Type-3 routes | `show bgp evpn route-type imet` | one IMET route per VTEP (10100) |

If a session is `Active`/`Idle`: loopback not reachable (go back to G1), or
`update-source Loopback0` missing. If Established but no routes are reflected:
the spine needs `neighbor <leaf> route-reflector-client` under `address-family evpn`.

Capture: `show bgp evpn summary` on LEAF01 and one `show bgp evpn` route view.

## 3. Gate G3 — VXLAN data plane

Hosts on the two Et5 access ports: A `10.10.100.11/24` gw `10.10.100.1`,
B `10.10.100.12/24` gw `10.10.100.1`.

| Check | Command | Pass when |
|---|---|---|
| VTEP | `show vxlan vtep` | LEAF01 sees remote VTEP `10.10.255.9`; LEAF02 sees `.8` |
| MAC table | `show mac address-table vlan 100` | local MAC on Et5; remote host MAC via `Vxlan1` |
| VXLAN table | `show vxlan address-table` | remote MAC/IP entry present |
| Host routes | `show bgp evpn route-type mac-ip` | both host MAC/IP routes (from both leaves) |
| Data plane | host A `ping 10.10.100.12` | succeeds |

**Static flood note:** the candidate configs contain `vxlan flood vtep <peer>`.
After EVPN converges check `show vxlan flood vtep`. If the peer appears both
statically and from EVPN Type-3 (duplicate replication) remove the line
`vxlan flood vtep …` from the leaf config and re-test. Keep whichever makes
`show vxlan flood vtep` show exactly one remote VTEP.

Capture for **E4.10**: `show vxlan vtep`, `show vxlan address-table`,
`show mac address-table vlan 100`, `show bgp evpn summary`, and the host ping.
Suggested filenames:
`E4.10_vxlan_vtep_LEAF01.png`, `E4.10_vxlan_mac_table_LEAF01.png`,
`E4.10_bgp_evpn_summary_LEAF01.png`, `E4.10_host_ping.png`.

## 4. Gate G4 — campus handoff

With the shared lab up (CORE-SW01/02 Et8 already configured 10.255.0.9/30 and
10.255.0.13/30, OSPF area 0 — no core change needed):

| Check | Command | Pass when |
|---|---|---|
| Adjacency | `show ip ospf neighbor` on LEAF01 | Full with CORE-SW01 (10.255.0.9) and CORE-SW02 (10.255.0.13) |
| DC prefix | on a core: `show ip route 10.10.100.0/24` | learned via OSPF (10.255.0.10 or .14) |
| Data plane | from SRV01: `ping 10.10.100.11` (DC host) | replies |

Capture: OSPF neighbours on LEAF01 + the DC ping from SRV01.

**Limitation to state in the report (Ch.6):** both campus links land on
LEAF01 → the data-centre handoff is single-homed at the border leaf. A second
border (LEAF02 Et3/Et4) would be the fix; do not claim border redundancy.

## 5. Gate G5 — fabric resilience (optional, strong evidence)

| Failure | How | Expected | Evidence |
|---|---|---|---|
| One spine–leaf link | `interface Ethernet1` → `shutdown` on LEAF01 | OSPF re-routes over the other spine; ping recovers | capture pair |
| One spine | `shutdown` on SPINE01 (or link pairs) | EVPN sessions re-establish via SPINE02; ping recovers | capture pair |

Measure lost packets / seconds with a continuous ping (1/s), as in Ch.6. This is
bonus evidence for the failover chapter — keep it labelled separately from the
required HQ core-link failover.

## 6. Gate G6 — record and hand over

- Update `EVPN_VXLAN_QoS/README.md` status line: candidate → verified, with image
  version + date; keep the limitations.
- Commit configs as loaded (`Configurations/HQ_Startup_Configs/HCMC-DC-*.cfg`).
- Put the screenshots in `Report/evidence/` (C updates `INDEX.md`).
- Tell C: data for Fig 4.1 (VNI/VTEP/anycast), any deviation from this runbook.

## Troubleshooting

| Symptom | Likely cause | Look at / fix |
|---|---|---|
| No OSPF neighbour | wrong Et mapping, `no switchport` missing, area absent | `show ip interface brief`, `show ospf interface` |
| BGP `Active`/`Idle` | loopback not in OSPF, update-source missing | ping peer Lo0; `show bgp evpn summary` |
| Established, no routes | RR client missing, neighbour not activated for EVPN, wrong RT | spine `route-reflector-client`; leaf `route-target both 65001:10100` |
| MAC not learned | `redistribute learned` missing, VLAN 100 absent/inactive, wrong VNI | `show vlan 100`, `show vxlan address-table` |
| VTEP up, no host ping | anycast MAC differs between leaves, flood list duplicate/empty, MTU, host gateway wrong | `ip virtual-router mac-address` identical (02:00:00:00:01:00); `show vxlan flood vtep`; underlay MTU 1600; host `ip` shows 10.10.100.0/24 gw .1 |
| CLI rejects a line | image syntax | `show running-config` after paste; rollback to snapshot |

## What B1 must NOT touch

- `HCMC-CORE-SW01/02` L2/L3 config (A2/B2 re-export in progress; campus side already
  has Et8 + OSPF).
- Anything in `Report/` — give captures to C.
- QoS on the edge — see `QOS_PLAN.md` (B2 applies).
