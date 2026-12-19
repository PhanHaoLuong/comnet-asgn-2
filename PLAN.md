# TVI Project — Work Split & Locked Decisions

Course: Computer Networking & Network Administration — Assignment 2
Scenario: TechViet Innovations (TVI) — HCMC HQ / Hanoi R&D / Da Nang Logistics

---

## 1. Locked decisions (do not relitigate mid-project)

| # | Decision | Reason |
|---|----------|--------|
| 1 | **EVE-NG Community 6.2 ISO, bare metal** on the 32 GB machine, second partition | 63 nodes/lab. EOL since June 2026 but irrelevant for a 6-week offline lab. Free v7 "Freemium" is capped at **7 nodes** — it cannot hold this topology. |
| 2 | **Single lab host.** 19 nodes. | Cross-host links break EVPN MTU, flap OSPF/BGP, and double the image maintenance. |
| 3 | **HQ core = 2× Arista vEOS switches** (SVI + VRRP + LACP + OSPF ABR). Access = vIOS-L2, edge = vIOS. | vIOS-L2 has no OSPF/BGP, and routing-on-a-stick leaves the standby gateway unreachable whenever STP blocks its uplink. vEOS gives real SVIs. |
| 4 | **DC fabric = 4× Arista vEOS** (2 spine + 2 leaf, EVPN-VXLAN), isolated pod off HQ core. | vIOS/vIOS-L2 cannot do VXLAN. Isolating the pod keeps it off the critical path. |
| 5 | **SD-WAN = dual ISP + IPsec overlay + IP SLA tracking + PBR.** | Cisco vManage/vBond is not simulatable at this scale. |
| 6 | **ZTNA = design chapter + WireGuard gateway proof-of-principle.** | No SASE cloud in a lab. |
| 7 | **Cut from the lab:** WLC/CAPWAP, real SASE, real 10/40 Gbps. Design paragraphs only. | Zero rubric weight; expensive in RAM and time. |
| 8 | **IPv6:** full hierarchical plan; OSPFv3 + BGP dual-stack on core and transit links; IPv4 for host services. | Rubric criterion 3 asks for IPv6 alongside IPv4 — not for IPv6-only hosts. |

### RAM budget (why this fits in 32 GB)

| Role | Qty | Each | Subtotal |
|---|---|---|---|
| vEOS spine/leaf (EVPN) | 4 | 2 GB | 8 GB |
| vEOS HQ core (SVI, VRRP) | 2 | 2 GB | 4 GB |
| vIOS site edge | 3 | 512 MB | 1.5 GB |
| vIOS ISP | 2 | 256 MB | 0.5 GB |
| vIOS-L2 access | 5 | 1 GB | 5 GB |
| Linux services (DHCP/DNS + Netmiko) | 1 | 1 GB | 1 GB |
| ZTNA gateway (Linux) | 1 | 512 MB | 0.5 GB |
| REMOTE-WORKER01 (ZTNA test client) | 1 | 512 MB | 0.5 GB |
| **Total** | **19** | | **≈21 GB** (+~2 GB overhead) |

Hard rules: **vEOS at 2 GB, never 4.** One Linux node serves DHCP/DNS *and* runs the automation script — do not import the `networktocode/network-automation` container.

---

## 2. Device inventory (seed for the diagrams and IP plan)

| Site | Device | Role | Image |
|---|---|---|---|
| HCMC | HCMC-CORE-SW01 / 02 | L3 core: SVI, VRRP pair, LACP, OSPF ABR | vEOS |
| HCMC | HCMC-EDGE-RTR01 | WAN edge, eBGP, NAT, ACL | vIOS |
| HCMC | HCMC-ACC-SW01 / 02 | Access, VLANs, STP, port-security | vIOS-L2 |
| HCMC | HCMC-DC-SPINE01 / 02 | EVPN spine | vEOS |
| HCMC | HCMC-DC-LEAF01 / 02 | EVPN leaf / VTEP | vEOS |
| HCMC | HCMC-SRV01 | DHCP, DNS, Netmiko control node | Ubuntu |
| HCMC | HCMC-ZTNA-GW01 | WireGuard remote-access gateway | Ubuntu |
| Hanoi | HANOI-RND-RTR01 | Branch edge, IPsec, DHCP relay | vIOS |
| Hanoi | HANOI-RND-SW01 / 02 | Access | vIOS-L2 |
| Da Nang | DANANG-LOG-RTR01 | Branch edge, IPsec, DHCP relay | vIOS |
| Da Nang | DANANG-LOG-SW01 | Access (IoT + scanners) | vIOS-L2 |
| Transit | ISP-A-RTR01 / ISP-B-RTR01 | Dual-ISP underlay | vIOS |
| Internet | REMOTE-WORKER01 | ZTNA remote-worker test client (public /29) | Ubuntu |

### VLAN register (single source of truth)

| VLAN | Name | Purpose |
|---|---|---|
| 10 | EXEC_FINANCE | Executives & finance, HQ only |
| 20 | RND_ENGINEERING | Hanoi R&D, AI labs |
| 30 | LOGISTICS_OPS | Warehouse, scanners |
| 40 | GUEST | Internet-only, isolated |
| 50 | IOT | AGVs, sensors, 10k+ endpoints |
| 99 | MANAGEMENT | Out-of-band, automation, SSH |
| 999 | BLACKHOLE | Unused ports, shutdown |

### Naming convention

`<SITE>-<FUNCTION>-<TYPE><NN>` — e.g. `HCMC-CORE-SW01`, `HANOI-RND-SW02`.
Site: `HCMC` | `HANOI` | `DANANG` | `ISP-A` | `ISP-B`.
Never invent a second convention; the spec's plagiarism check looks for exactly this.

---

## 3. Teams and ownership

| Code | Track | Owns (build) | Owns (report) |
|---|---|---|---|
| **A1** | Foundation | IPv4 VLSM + IPv6 plan, logical + physical diagrams | Ch.2, Ch.3 |
| **A2** | Foundation | L2: VLAN/trunk, LACP, MSTP roots, port-security, DHCP snooping/DAI, DHCP relay | L2 slice of Ch.4 |
| **B1** | Transport | vEOS EVPN-VXLAN fabric, DSCP marking + queuing | QoS half of Ch.5 |
| **B2** | Transport | Core SVI/VRRP, OSPFv3, eBGP to both ISPs, IPsec overlay, NAT/PAT, edge ACLs, IP SLA/PBR | Ch.4 |
| **C (you)** | Assurance | Python automation + Ansible appendix, test/failover harness, evidence log, PDF, demo script | Ch.1, security+automation half of Ch.5, Ch.6, Ch.7 |

**Lab custodian: A2**, because they own the 32 GB machine. This is a duty, not a track:
partition and install, image import, snapshots before every major change, disk space,
uptime, and executing the live demo. **One backup person holds the root password.
Nobody else touches the disk layout.**

**B1 does not need the lab host.** A 4-node vEOS fabric is 8 GB and runs standalone on any
16 GB laptop. B1 authors the fabric locally and hands the config + images to the custodian
for import into the shared lab.

**Rule: one owner per artifact.** A reviewer is named, not a co-author — otherwise nobody finishes anything.

---

## 4. Working rules

1. **Git is the source of truth, not the running lab.** The lab host is disposable.
   Commit: `Configurations/<site>/<hostname>.cfg`, `Automation/`, `Report/`.
2. **Evidence discipline.** Every claim in the report needs a capture, filed as
   `Report/evidence/E<chapter>.<n>_<what>_<device>.png`, e.g. `E4.7_bgp_summary_HCMC-EDGE-RTR01.png`.
   No capture = no claim. C rejects unproven sentences at assembly.
3. **Lab slicing.** 16 GB laptops may run *one site* locally (Hanoi ≈ 2.5 GB) for config authoring.
   Nothing counts until it is merged into the shared 19-node lab by **week 5**.
4. **Do not paste the spec's starter code.** It is not idempotent, has no pre/post
   `show ip interface brief`, and identical code hashes across groups trigger review.
   Rewrite it; C owns the final version.
5. **Report prose gets rewritten in your own voice.** The draft is a scaffold.
   Ch.7 explicitly penalises unedited AI prose.
6. **Two people in the shared lab at once, maximum** (EVE's concurrent-admin limit).
   A2 publishes lab slots weekly. Two people may work *different devices* simultaneously
   (access switches vs. routers); nobody works the same node at the same time.
7. **Snapshot before every change that touches more than one device.** The custodian owns
   this. It is the difference between a 2-minute rollback and a lost weekend in week 6.

---

## 5. Six-week plan

| Wk | A1 (you) | A2 | B1 | B2 | C |
|---|---|---|---|---|---|
| 1 | Diagrams + IP schema **(blocks everyone)** | Lab host, EVE install, SSH baseline | Source vEOS images, fabric standalone | Site router baseline, ISP peering prep | Repo, naming, evidence template, control node |
| 2 | Finalise schema, publish to team | VLANs, LACP, MSTP, DHCP relay | Fabric joins core | Core SVIs, VRRP, OSPF at all 3 sites | Automation v1 against live devices |
| 3 | Rework diagrams to match reality | L2 hardening pass | EVPN validation, MAC/ARP over overlay | OSPF convergence, summarisation | Evidence pass 1 |
| 4 | Ch.2 + Ch.3 prose | Fix list | QoS marking + queuing | eBGP, IPsec, NAT, ACLs | Failover tests, Ch.6 data |
| 5 | Diagrams frozen | Audit sign-off | QoS verification | IP SLA + PBR failover | Automation final + Ansible appendix |
| 6 | — | — | — | — | **PDF assembly, demo rehearsal** |

Critical path: **A1 → A2 → OSPF (B2) → BGP/IPsec (B2)**. EVPN (B1) runs in parallel *because* it is not on it.

---

## 6. Definition of done, per track

- **A1** — every interface on every device can be numbered from your sheet; no overlaps; IPv6 plan shown at the same granularity. *Test:* B2 configures two routers from the sheet alone and nothing conflicts.
- **A2** — ping works across VLANs; pull one core link and the gateway survives without dropping >3 pings. *Test:* failover capture filed.
- **B1** — VXLAN tunnel up, MAC learned over overlay, EF marked and queued. *Test:* `show vxlan address-table` + QoS counters captured.
- **B2** — Hanoi↔Da Nang reachable via HQ **and** via direct path; internet works through PAT; pull ISP-A and traffic re-routes in <10 s. *Test:* two captures.
- **C** — `auto_provision.py` runs clean **twice** (second run changes nothing), backups timestamped in `/backups/`, errors logged to `automation.log`; PDF has TOC and page numbers; demo rehearsed to 15 min.

---

## 7. Immediate next actions

| Who | This week |
|---|---|
| A2 | Shrink the Windows partition, install **EVE-NG 6.2 ISO** to the free space, verify 19 nodes boot. **This is the only true blocker.** |
| A1 | Confirm device inventory above, then build the IP schema from the `/30` transit links outward. |
| B1 | Download vEOS 4.29/4.30 qcow2, build a 4-node fabric **standalone** on any 16 GB machine. |
| B2 | Read `TASKS.md` T2.5–T2.6; prepare router baselines and the OSPF/IPsec config plan. |
| C (you) | Baseline committed (`Automation/`, `Configurations/`, `Report/evidence/INDEX.md`). Once the first node boots: verify SSH from SRV01, run `--dry-run`, then the real run, capture E5.6. |
