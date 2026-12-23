> **Closing out the project? Start with `HANDOFF.md`** (state, remaining work, delegation, runbooks).

# TVI Project — Status Review & Next Steps

Review date: 2026-12-23. Reviewed `main` @ `7dfecfe` plus the two open branches.
Author: C. Re-run this review when new commits land.

---

## 1. What has landed

| Track | Owner | Where | Content | State |
|---|---|---|---|---|
| **B2** | ThoaiHao / HafoRiu | `main` (`e4e8744`, `7ca42bb`, `7dfecfe`) | 7 configs: cores, edge, Hanoi, Da Nang, 2 ISPs. OSPF areas 0/1/2, VRRP, dual-ISP eBGP, GRE-over-IPsec (Tu1/Tu2), iBGP 65000 over tunnels, NAT/PAT, static NAT for ZTNA, edge ACLs | In `main`; latest design |
| **A2** | Ventus_v2 | branch `feat/hq-acc-configs-and-evidence` (`f336bf8`, `086f73a`, `1c32d9a`) | 5 access-switch configs (VLANs, trunks, LACP, MSTP, port-security, DHCP snooping, DAI, SSH ACL) + 8 evidence PNGs + `evidence_guide_shots_1_to_8.md` | **Not merged**; 3 ahead, 1 behind `main` |
| **B1** | DungBeu78 | branch `feature/evpn-vxlan-qos` (`fc19074`) | 4 vEOS DC configs, `EVPN_VXLAN_QoS/` (README, topology.json, `check_configs.py`, `QOS_WAN_CANDIDATE.txt`) | **Not merged**; 1 ahead, 2 behind `main`; unverified in lab |
| **C** | you | `main` (`ac1d52f`, `fca4bda` + this commit) | repo layout, automation + tests, ZTNA files, Report Ch.1 + Ch.5 drafts | In `main` |
| **A1** | — | **not in repo** | IP plan (`TVI IP Plan.xlsx`) and topology diagrams referenced by others; no artifacts, no branch | **MISSING** |

I dry-ran both merges in a scratch clone: **both apply cleanly, no conflicts**
(EVPN branch first, then A2's, 55 files). I also ran B1's static checker:
`python3 EVPN_VXLAN_QoS/check_configs.py` → PASS (static only).

---

## 2. Blocking findings

### P0-1 — The committed configs are not what the live lab is running
Evidence (A2's Shots 7–8) shows a different address plan than `Configurations/` on `main`:

| Thing | Committed config (main) | Live lab (evidence) |
|---|---|---|
| Edge WAN / IPsec peer | `198.51.100.1` / HN `198.51.100.5` / DN `198.51.100.9` | `203.0.113.3` / `203.0.113.10` / `203.0.113.18` |
| iBGP over tunnel | `10.255.1.2`, `10.255.1.6` | `10.255.0.130`, `10.255.0.134` |
| Edge BGP | no `bgp redistribute-internal` | guide says it was added live |

Any report that cites the config values will contradict the screenshots — the
exact "report claims ≠ lab" mismatch the rubric penalises. **Fix: re-export
full, sanitised `show running-config` from the live lab and make that the single
source of truth.** Everything else in this review assumes the live plan
(`203.0.113.x` WAN) is canonical.

### P0-2 — Config exports are partial
- `HCMC-CORE-SW01/02.cfg` contain **L3 only** — no `Ethernet1–6`, no `Port-channel10/11/12`,
  no MSTP — yet the live lab has Po10/11/12 and MSTP (Shot 2). Submission requires
  full startup-configs.
- **No management interface** on `HCMC-EDGE-RTR01` (no Vlan99 SVI; Loopback0 `10.10.255.5`)
  or on any `HCMC-DC-*` node (candidate configs have no mgmt address at all) — automation
  cannot reach them as currently configured.
- Sanitising is fine (placeholders for secrets), but the structure must be the real running config.

### P0-3 — A1 deliverables absent
Ch.2 (Architecture, 15%) needs Fig 2.1–2.3; Ch.3 (IP schema, 15%) needs Tables 3.1–3.3.
Nothing from A1 is committed. Files referenced as `TVI IP Plan.xlsx` are not in the repo.
**Without these C cannot write 30% of the report.**

### P0-4 — Evidence coverage and quality
- Captured so far (8 PNGs, bundled style): E4.1, E4.2, E4.3, E4.5, E4.7, E4.8, E5.3
  + topology shot + SSH/SRV shots. **Still missing: E4.4, E4.6, E4.9, E4.10, E5.1, E5.2,
  E5.4, E5.5, E5.6–5.8, E6.1–6.6.**
- Shots 7–8 were taken with **Da Nang powered off** (`Tunnel2 IN-NEG`, iBGP Idle). Must be
  re-shot with all nodes up; do not submit a dead session as the only evidence.
- Shot 2 caveats unresolved: `Vl60` shows **Master on CORE-SW01** although design gives
  SW02 priority 110; `Vl90` is absent from `show ip interface brief` — likely the
  inter-core transit SVI is down, i.e. no SW01↔SW02 OSPF adjacency. Check
  `show vlan 90`, trunk allow-lists and `show ip ospf neighbor` between the cores.
- Images are 460–680 px wide (terminal text small on a printed page; still readable
  zoomed — prefer a larger terminal font / crop on re-shoots).

---

## 3. Gaps that are not blockers but will cost marks

| # | Finding | Where | Owner |
|---|---|---|---|
| G1 | **No IP SLA / tracking / PBR anywhere.** "SD-WAN" is currently dual-ISP eBGP with local-preference 200/100 only — failover happens only when the ISP-A BGP session dies. Decide: document it as BGP active/standby (honest, already works) **or** add IP SLA + PBR and measure. | edge config | B2 |
| G2 | **QoS is a proposal, not applied.** `QOS_WAN_CANDIDATE.txt` is commented out; no shaper means no queue builds on a fast link, so counters prove nothing. Integrate on edge (B2), add parent shaper, measure jitter with/without. E5.5. | edge | B1 + B2 |
| G3 | **EVPN is unverified candidate config.** README itself says not tested. Build standalone: OSPF → BGP EVPN → VXLAN ping. Also both campus handoff links (CORE-SW01 & SW02) terminate on **LEAF01** → single point of failure for the DC border. Move the SW02 link to LEAF02 or document as a limitation. | DC branch | B1 |
| G4 | **Hardening contradiction:** access switches have `ip http server` / `ip http secure-server` enabled (and `no service password-encryption`). §5.2 claims HTTP is disabled — either remove it from configs or change the report. | access configs | A2 |
| G5 | **Automation inventory was stale** (provisional IPs). Fixed in this commit for the 11 devices confirmed by configs; edge and 4 DC nodes are marked **PROPOSED** (Loopback0) and need confirmation. | `Automation/inventory.yaml`, `hosts.ini` | C + A2/B1 |
| G6 | **ZTNA docs assumed a public NIC**; actual design is DMZ VLAN 70 (`10.10.70.2/28`) + edge static NAT `203.0.113.5`. Also R&D subnet is `10.20.16.0/21`, not `10.20.20.0/21`. Fixed in this commit (`ztna/`). | `ztna/`, `TASKS.md` | C |
| G7 | **`PLAN.md` / `TASKS.md` VLAN register is stale** — actual plan adds VLAN 60 HQ_STAFF (`10.10.16.0/21`), 70 DMZ (`10.10.70.0/28`), 90 core transit (`10.255.0.17/30`), 100 DC (`10.10.100.0/24`), 999 blackhole; R&D is `10.20.16.0/21`, Logistics `10.30.28.0/22`, IoT `10.30.128.0/18`. Align once A1's plan lands. | docs | C |
| G8 | **Only Ch.1 and Ch.5 have drafts.** Ch.2/3 (A1), Ch.4 (B2), Ch.6 (C) not started. Ch.4 is 20% of the report and no one has written a line. | `Report/REPORT.md` | A1/B2/C |
| G9 | Automation `STANDARD_VLANS` pushes 10/20/30/99 to *every* device; live access switches only carry their local VLANs. Harmless (extra VLANs) but decide whether to make it site-aware from `inventory.yaml`. | `auto_provision.py` | C |

---

## 4. Next steps — in order

### Step 0 — this week, unblock everything
| Who | Action | Done when |
|---|---|---|
| **C** | Merge the two branches to `main` (verified conflict-free) — EVPN first, then A2's | `git log` on main has both; CI-less repo check = files present |
| **A2 + B2** | Freeze lab state; export **full** `show running-config` for all 16 devices (sanitised), commit replacing current partial files; confirm the live IP plan | Configs match running config; `show vlan`, `show port-ch` etc. present |
| **A1** | Commit IP plan (md/csv/xlsx) + export Fig 2.1, 2.2, 2.3 to `Report/figures/` | C can write Ch.2/Ch.3 from repo alone |
| **A2** | Resolve Vl60 master / Vl90-down; check core↔core OSPF adjacency; remove `ip http server` from access switches | `show vrrp`, `show ip ospf neighbor` captures clean |
| **A2** | Give C the green light to run automation: confirm SSH from SRV01 to all 14 (incl. edge + DC via loopbacks) | `python auto_provision.py --dry-run` reaches all 14 |

### Step 1 — B work still to prove (parallel with step 0)
| Who | Action | Evidence |
|---|---|---|
| **B1** | Stand up 4-node vEOS fabric. OSPF underlay → BGP EVPN sessions → VXLAN host ping → campus handoff. Fix LEAF01 single-homing if possible | E4.10, Fig 4.1 |
| **B1 → B2** | Integrate QoS on edge: class-maps, LLQ, **parent shaper** so a queue forms; before/after jitter with controlled voice + bulk | E5.5 |
| **B2** | Decide G1 (BGP failover vs IP SLA+PBR) and prove it: kill ISP-A, show re-route | E4.9, E6.5 |
| **B2** | Re-capture with **all nodes up**: OSPF neighbours incl. core↔core, iBGP both sites, Tunnel2 UP, route tables, branch DHCP relay lease, eBGP summary | E4.4, E4.5, E4.6, E4.7, E4.8, E6.1, E6.2 |
| **B2** | Failovers: core link down, VRRP master down, IPsec tunnel down | E6.3, E6.4, E6.6 |

### Step 2 — C after step 0
| Order | Action | Evidence |
|---|---|---|
| 1 | `auto_provision.py` against live lab: dry-run → real run → second run (no changes) → kill one device → log timeout | E5.6–5.8 |
| 2 | ZTNA on gateway: `setup_ztna.sh`, client configs to REMOTE-WORKER01, `verify.sh` | E5.4 |
| 3 | ACL evidence with B2: guest→corp block + hit counters | E5.1, E5.2 |
| 4 | Write Ch.6 (test matrix, connectivity matrix, failover results) from captured evidence | Tab 6.1, 6.2 |
| 5 | Integrate: Ch.2/3 from A1, Ch.4 from B2, update Ch.5 QoS from B1; adapt INDEX to bundled-shot naming | full report |
| 6 | Final PDF: TOC, page numbers, redacted configs, zip package | submission |

---

## 5. Decisions I need from you

1. **Canonical addressing = the live lab (203.0.113.x WAN, 10.255.0.x tunnels)?** I have assumed
   yes throughout. If not, the lab has to be re-addressed to match the files.
2. **SD-WAN scope (G1):** accept eBGP local-preference as the failover mechanism and document
   it honestly, or spend time on IP SLA + PBR? Recommend: document what exists; add PBR only if
   B2 has slack.
3. **Evidence format:** keep A2's 8-shot bundled style (fast, already done) and adapt
   `INDEX.md` to it, or re-shoot one slot per file? Recommend: keep bundled, add
   `Shot9+` for the missing slots, re-shoot 7–8 with Da Nang up.

---

## 6. What I changed in this commit (C)

- `ztna/` — aligned with real design: DMZ VLAN 70 gateway (10.10.70.2/28), static NAT
  203.0.113.5, single NIC, R&D subnet corrected to `10.20.16.0/21` (`roles.conf`, `verify.sh`,
  `setup_ztna.sh`; `WAN_IF` removed).
- `Automation/inventory.yaml` + `hosts.ini` — real management IPs for 11 confirmed devices;
  edge and DC marked PROPOSED.
- `Automation/SSH_BASELINE.md` — mgmt table replaced with actual addresses.
- `TASKS.md` — T2.8 ZTNA paragraph aligned with the real design.
- `Report/evidence/INDEX.md` — mapping of the 8 bundled captures to slots + status.

---

## 7. Update — A1 design pack received (Dec 23)

A1's plan (`TVI_IP_Plan.xlsx`, `TVI_topology_diagrams.drawio`) is now committed
under `Report/design/` and is the **canonical design**. The live lab's iBGP
(`10.255.0.130/.134`) and IKEv2 endpoints (`203.0.113.3/.10/.18`) match it, so
B2's committed configs on `main` are the side to re-export.

### Aligned in this update (C)

- `Automation/inventory.yaml`, `hosts.ini`, `SSH_BASELINE.md` — management addresses per
  A1's device sheet: routing devices on **Loopback0** (`10.10.255.1/.2/.5/.6-.9`,
  `10.20.255.12`, `10.30.255.15`), access switches on **VLAN 99** (`.103/.104`, `.113/.114`,
  `.116`), SRV01 `.10`, ZTNA-GW `10.10.70.11`.
- `ztna/` — WireGuard client subnet is now A1's `10.10.200.0/24` (peers `.2/.3/.4`), tunnel
  gateway `10.10.200.1`; public endpoint `203.0.113.2:51820`, gateway DMZ address
  `10.10.70.11/28`. **Still depends on B2 changing the edge static NAT** from the old
  `10.10.70.2 <-> 203.0.113.5` to `10.10.70.11 <-> 203.0.113.2` (see `ztna/README.md`).
- `Report/REPORT.md` — Ch.2 and Ch.3 drafted from A1's plan (Tables 3.1, 3.1b, 3.2, 3.3).

### Still open from A1 (so the report can be final)

| Item | Needed |
|---|---|
| Export figures | `Report/figures/fig2_1_logical.png`, `fig2_2_physical.png`, `fig2_3_flows.png` (2×) |
| Plan 2030 IoT row | Forecast (25,000 @ ×2.5?) + expansion claim `10.30.64.0/18` → `10.30.64.0/17` |
| DHCP pool ranges | HQ_STAFF, GUEST, RND, LOGISTICS, IOT blank; EXEC starts `.11` but live leases start `.100` — fix convention |
| Master IPv4 table | Add VLAN 90 (`10.255.0.16/30`) and 999 (blackhole) rows |
| IPv6 | Add a `/64` for the WireGuard segment; state host interface-ID rule (SLAAC vs DHCPv6) |
| Inventory | Add REMOTE-WORKER01 (lab node 19); mark L2-switch/host loopbacks as not configured |
| Deltas to confirm | Tu3 Hanoi↔DaNang tunnel is in plan/Fig 2.1 but built nowhere — build or remove; ZTNA/PAT addresses; access switch loopbacks are not configured |

**Also added (same session, no dependency on the lab):** `Report/REPORT.md` Ch.6 draft
(test method, Table 6.1 18-test matrix, Table 6.2 connectivity matrix, routing verification,
5 failover scenarios with injection commands); Appendix A (devices, L3 links, L2 links, from
A1's plan); `Report/demo_run_sheet.md` (15-minute segment plan, pre-flight, fallbacks, Q&A).
Saved under `Report/design/` — A1's xlsx and drawio (originals copied, not moved).

**Tooling added (no lab, no report edits):** `README.md` at repo root; `tools/package.sh`
(builds `dist/TVI_Project_GroupXX.zip`, secret-gates, warns on empty backups/log);
`tools/audit_configs.py` (offline audit vs A1's plan — currently 20 FAIL / 26 WARN, which
is A2/B2's re-export checklist); `Automation/tests/test_pipeline.py` (mocked Netmiko device:
first run sends only missing lines, second run sends nothing, dry-run, Arista banner, rename,
dead-node skip). Also fixed a real bug the test exposed: a VLAN name rename was counted as
"no change" and never applied. TASKS.md T2.2–T2.7 synced to A1's plan.

---

## 8. A1 pack — closed (Dec 23)

A1's production is complete. Figures exported to `Report/figures/`; the xlsx errata are
closed in `Report/design/TVI_IP_Plan.xlsx` (DHCP pools `.100` start; VLAN 90/999 rows;
IPv6 WireGuard `/64` + SLAAC note; `REMOTE-WORKER01` row 19; 2030 IoT row → `10.30.64.0/17`;
transit links 19 used); Ch.2/Ch.3 converted and reconciled in `Report/REPORT.md`.
Remaining A1-related items: Tu3 confirmation (being built by B2 — keep it in the figures),
B2's edge alignment to the plan, and an A1 read-through of Ch.2/Ch.3.
