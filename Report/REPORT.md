# TVI Enterprise Network — Technical Explanation Report

**Project:** Large Enterprise Network Design and Implementation
**Client:** TechViet Innovations (TVI)
**Author:** Group __ — [names]
**Version:** 0.1 (scaffold — replace all `>` guidance blocks before submission)

> **How to use this file.** Each section has a purpose line, the arguments it must make,
> and evidence slots. Do not add sections; the seven chapters map 1:1 to the rubric.
> Target length **20–25 pages including diagrams, excluding appendix**. Anyone adding
> more than the stated length is subtracting from Criterion 7.

---

## Table of Contents

1. Executive Summary
2. Architecture & Topology
3. IP Addressing Schema (IPv4/IPv6)
4. Core Infrastructure & Technology Rationale
5. Security, QoS & Automation Strategy
6. Testing, Verification & Failover
7. Conclusion
Appendix A — Device Inventory and Interface Map
Appendix B — Configuration Excerpts
Appendix C — Automation Code

---

# 1. Executive Summary

> **DRAFT v1 (C).** Rewrite in your own words before submission — Criterion 7 penalises unedited AI prose. Fill every `[MEASURED: ...]` after the verification pass.

TechViet Innovations runs three sites whose networks have stopped serving them. HCMC Headquarters (2,000+ users) carries executive, finance and data-centre operations, where confidentiality and uptime matter most. Hanoi (1,500 engineers) generates heavy east–west AI training traffic and consumes data-centre services hosted in HCMC. Da Nang (500+ staff, 10,000 IoT endpoints) depends on consistent, immediate response from warehouse automation and inventory scanners. On top of that, a growing hybrid workforce needs to reach internal applications from anywhere — without first being trusted with the whole network.

The current flat, hub-and-spoke design fails all four requirements at once. Every site shares one broadcast domain, so a loop or a chatty device degrades an entire building. Branch cloud traffic is backhauled to HCMC, which adds latency to the applications engineers and warehouse systems rely on. A single perimeter means one compromised device has a path to everything, and manual CLI configuration makes every change slow and prone to drift.

The design addresses each failure at the layer where it originates:

- **Redundancy at every layer.** Paired core gateways (VRRP), bundled links (LACP), loop-free switching (MSTP) and multi-area OSPF remove single points of failure and keep Da Nang's frequent IoT churn confined to its own routing area, away from the HQ backbone.
- **Spine-and-leaf data-centre fabric.** An EVPN-VXLAN overlay gives predictable east–west paths and lets capacity be added one switch at a time without redesign.
- **Dual-ISP SD-WAN edge.** Branches send cloud traffic directly to the internet instead of through HCMC, and health-tracked policy moves traffic to the secondary ISP automatically when the primary path fails.
- **Layered security.** Zone-based policy separates corporate, IoT, guest, management and data-centre traffic; Layer 2 controls stop spoofing and rogue devices; remote access is proven with an identity-first, per-role design (a ZTNA proof of principle) instead of a "connect and you are inside" VPN.
- **Automation.** An idempotent Python script provisions VLANs and baseline configuration, captures every device's configuration before and after, and logs every outcome. A second run changes nothing.

The design was implemented in a 19-node EVE-NG lab across the three sites and tested against a full connectivity and failover matrix. The headline targets are 99.99% availability, 4,000 users and 10,000 IoT endpoints today, and 10,000+ users by 2030; the lab proves the mechanisms, while production throughput, wireless (CAPWAP) and a production SASE deployment are documented as design decisions and roadmap rather than lab results.

---

# 2. Architecture & Topology

> **v1.1 — converted from A1's design pack (`Report/design/`) with the three figures exported to `Report/figures/`.** The team still rewrites this in its own words before submission (Criterion 7).

### 2.1 Design principles

The topology follows four rules, applied at every site:

1. **A collapsed core at HQ, a single routed edge at each branch.** HQ has no separate distribution layer: the access switches are Layer 2 only and dual-home to the two core switches, which own every Layer 3 gateway. Hanoi and Da Nang use router-on-a-stick — a single branch router terminates the WAN and carries one sub-interface per VLAN.
2. **Every Layer 2 domain has two paths and every Layer 3 next hop has two candidates.** Two core switches run VRRP for the HQ gateways and are joined by an LACP bundle; every access switch has an LACP bundle to both cores; the HQ edge connects to both cores; the data-centre pod has two spines; each site has two ISP sessions; an IPsec overlay backs up the provider path between sites.
3. **The Layer 2 / Layer 3 boundary is explicit.** Access switches only switch. The core switches are the first Layer 3 device at HQ (SVIs, VRRP, OSPF). The data-centre pod is routed (OSPF underlay) with an EVPN-VXLAN overlay. At the branches, the router's sub-interfaces are the Layer 3 boundary. This keeps spanning tree small and predictable, and confines broadcast domains to a single access closet plus its two core links.
4. **Trust zones drive the topology.** Corporate user VLANs (10, 20, 30, 60), Guest (40), IoT (50), Management (99), the data-centre VNI (10100), the DMZ segment (`10.10.70.0/28`) and the internet edge are each distinct Layer 2/3 segments, so policy can be enforced between them.

A single addressing hierarchy mirrors the topology: one `/16` per site, `/30` links from one shared transit pool, `/32` loopbacks per device, and a device ID that is the last octet of its loopback and management address.

### 2.2 Logical topology

The network has three TVI sites plus two provider routers that simulate the internet:

| Site | Devices | Role |
|---|---|---|
| HQ (HCMC) | `HCMC-CORE-SW01/02` (Arista vEOS) | Layer 3 core, SVIs, VRRP, OSPF area 0, ABR |
| | `HCMC-ACC-SW01/02` (Cisco vIOS-L2) | Access: VLANs, MSTP, port-security, DHCP snooping, DAI |
| | `HCMC-EDGE-RTR01` (vIOS) | WAN edge: eBGP ×2, IPsec, NAT/PAT, ACLs |
| | `HCMC-DC-SPINE01/02`, `HCMC-DC-LEAF01/02` (vEOS) | EVPN-VXLAN pod: OSPF underlay, iBGP EVPN AS 65001, VNI 10100 |
| | `HCMC-SRV01` | DHCP, DNS, NTP, automation controller (`10.10.99.10`) |
| | `HCMC-ZTNA-GW01` | WireGuard ZTNA gateway, DMZ `10.10.70.11` |
| Hanoi (R&D) | `HANOI-RND-RTR01` (vIOS), `HANOI-RND-SW01/02` (vIOS-L2) | Branch edge (area 1), access for VLAN 20 |
| Da Nang (Logistics) | `DANANG-LOG-RTR01` (vIOS), `DANANG-LOG-SW01` (vIOS-L2) | Branch edge (area 2), access for VLAN 30 and IoT VLAN 50 |
| Transit | `ISP-A-RTR01` (AS 65100), `ISP-B-RTR01` (AS 65200) | Simulated providers; one shared link and a link to each site |
| Test | `REMOTE-WORKER01` | Remote worker on an ISP segment for the ZTNA proof of principle |

Routing domains: **OSPF** (OSPFv2 + OSPFv3, areas 0/1/2) is the IGP inside and between TVI sites over the routed links and IPsec tunnels; **eBGP** (AS 65000 ↔ 65100/65200) exchanges only the public prefixes and a default route; **iBGP 65000** runs over the IPsec tunnels — `Tu1` HQ↔Hanoi and `Tu2` HQ↔Da Nang, plus `Tu3` Hanoi↔Da Nang (`10.255.0.136/30`, iBGP only) so one branch reaches the other without HQ, and HQ traffic can fall back through the other branch if a tunnel fails; the data-centre **EVPN** overlay uses its own AS 65001.

![Figure 2.1 — Logical topology](figures/fig2_1_logical.png)

*Figure 2.1 — Logical topology: all three sites, link subnets, VLANs, AS boundaries, trust zones, legend and routing summary (page 1 of `Report/design/TVI_topology_diagrams.drawio`).*

### 2.3 Physical / site topology

- **HQ** — rack 1: `HCMC-EDGE-RTR01` with two WAN handoffs, two links to the core and the DMZ link; rack 2: the two core switches, joined by an LACP bundle (Po10) and connected to both access switches through a fibre riser; racks 3–4: the isolated data-centre pod (two spines, two leaves), connected to the campus through the border leaf `HCMC-DC-LEAF01`; closets A and B: `HCMC-ACC-SW01/02`; `HCMC-SRV01` on `HCMC-ACC-SW01` port Gi1/0.
- **Hanoi** — one rack: `HANOI-RND-RTR01`, `HANOI-RND-SW01` (uplink) and `HANOI-RND-SW02` (linked to SW01 by an LACP bundle on Po1).
- **Da Nang** — one rack: `DANANG-LOG-RTR01` and `DANANG-LOG-SW01`.
- **Cabling** — access links are copper 1G; inter-switch and core links are fibre (10G/40G design target). The EVE-NG lab proves link roles and redundancy, not throughput; the wireless layer (Wi-Fi 6 APs, WLC/CAPWAP) is a design item only.

![Figure 2.2 — Physical and site topology](figures/fig2_2_physical.png)

*Figure 2.2 — Physical and site topology: HQ racks and closets, the isolated data-centre pod, branch racks, and the fibre/copper/WAN legends (page 2 of the drawio source).*

**Known limitation:** both campus-to-DC links terminate on `HCMC-DC-LEAF01` (to `CORE-SW01` Et8 and `CORE-SW02` Et8), so the data-centre handoff is single-homed at the border leaf. Inside the pod, spines and leaves are fully redundant; the border remains one device.

### 2.4 Traffic flows

Three flows justify the design; each is annotated in Figure 2.3.

1. **Branch to SaaS, without HQ backhaul.** Da Nang staff (VLAN 30) go from `DANANG-LOG-SW01` to `DANANG-LOG-RTR01` (gateway `10.30.28.1`) and leave through the local ISP link after PAT (public `203.0.113.17`); if ISP-A fails, ISP-B is the backup. HCMC is not in the path, so latency to cloud applications does not depend on the HQ backbone.
2. **Hanoi AI lab to the HCMC private cloud.** VLAN 20 traffic from the R&D servers reaches the Hanoi router and crosses the internet inside the IPsec tunnel to `HCMC-EDGE-RTR01`. It then follows OSPF through the core to `HCMC-DC-LEAF01`, which encapsulates it in VXLAN (VNI 10100, VLAN 100) towards the destination leaf and `10.10.100.0/24`. Routing information is exchanged by OSPF inside each site and by iBGP over the tunnel (Hanoi advertises `10.20.0.0/16`, HQ advertises `10.10.0.0/16`).
3. **Automation and management.** Only `HCMC-SRV01` (`10.10.99.10`, VLAN 99) may open SSH sessions to devices. It reaches switches on their VLAN 99 addresses and routers/cores/spines/leaves on their Loopback0 addresses — routed over OSPF and, for branches, inside the IPsec tunnels. Access lists on the management plane limit SSH to this source.

![Figure 2.3 — Traffic flows](figures/fig2_3_flows.png)

*Figure 2.3 — The three annotated flows: branch→SaaS without HQ backhaul, Hanoi R&D→HCMC private cloud over IPsec and VXLAN, and automation→management (page 3 of the drawio source).*

### 2.5 Demarcation, autonomous systems and vendor boundaries

- **Demarcation.** The ISP handoff is `HCMC-EDGE-RTR01` ↔ `ISP-A/B` for HQ, and `HANOI-RND-RTR01` / `DANANG-LOG-RTR01` ↔ each ISP for the branches. Provider routers are outside TVI's administrative control (simulated by `ISP-A-RTR01` AS 65100 and `ISP-B-RTR01` AS 65200); everything inside the handoff is TVI's.
- **Public space.** Each site advertises its own `/29`: HQ `203.0.113.0/29` (`.1` PAT, `.2` ZTNA static NAT, `.3` IPsec endpoint), Hanoi `203.0.113.8/29` (`.9`, `.10`), Da Nang `203.0.113.16/29` (`.17`, `.18`). The two ISPs exchange one transit link (`198.51.100.252/30`).
- **Vendors.** Cisco vIOS / vIOS-L2 are used for campus access, branch routers and the WAN edge (the Layer 2 feature set the spec names, plus IOS routing); Arista vEOS is used for the HQ core and the data-centre pod because it provides real SVIs with VRRP and EVPN-VXLAN, which vIOS-L2 cannot do. This mixed-vendor split is deliberate and is explained in Chapter 4 (and in the report's rationale for MSTP, which interoperates across both).

### 2.6 Device roles at a glance

| Device | Layer / role | Key addresses |
|---|---|---|
| HCMC-CORE-SW01/02 | L3 core, VRRP, OSPF ABR | Lo0 `10.10.255.1` / `.2`; VRRP VIP `.1` per VLAN |
| HCMC-ACC-SW01/02 | L2 access, MSTP, L2 security | Mgmt `10.10.99.103` / `.104` |
| HCMC-EDGE-RTR01 | WAN edge | Lo0 `10.10.255.5`; WAN `198.51.100.1`, `192.0.2.1`; DMZ `10.10.70.1` |
| HCMC-DC-SPINE01/02 | EVPN RR, OSPF underlay | Lo0 `10.10.255.6` / `.7` |
| HCMC-DC-LEAF01/02 | VTEP, anycast gateway | Lo0 `10.10.255.8` / `.9`; anycast `10.10.100.1` |
| HANOI-RND-RTR01 | Branch edge, area 1 | Lo0 `10.20.255.12`; gateways `10.20.16.1`, `10.20.99.1` |
| DANANG-LOG-RTR01 | Branch edge, area 2 | Lo0 `10.30.255.15`; gateways `10.30.28.1`, `10.30.128.1`, `10.30.99.1` |
| HCMC-SRV01 / ZTNA-GW01 | Services | `10.10.99.10` / `10.10.70.11` |

---

# 3. IP Addressing Schema (IPv4/IPv6)

> **v1.1 — converted from A1's `Report/design/TVI_IP_Plan.xlsx` and reconciled** (DHCP pools, 2030 IoT row, IPv6 host convention, VLAN 90/999, `REMOTE-WORKER01`). The team still rewrites this in its own words.

### 3.1 Allocation strategy

Addressing is hierarchical and sized by arithmetic, not by habit:

- **One `/16` per site** — HQ `10.10.0.0/16`, Hanoi `10.20.0.0/16`, Da Nang `10.30.0.0/16` — so every site is summarised by a single route. Branch prefixes are advertised to HQ by iBGP (`10.20.0.0/16`, `10.30.0.0/16`), and the data-centre `/24` is carried inside HQ's block.
- **Point-to-point links and tunnels** come from one shared pool, `10.255.0.0/24`, cut into `/30`s: 64 available, 19 used (5 HQ core/transit, 4 DC underlay, 7 WAN, 3 tunnel subnets). On a shared link the lower device number takes the lower address.
- **Loopbacks** are `/32`s from a per-site `/24` (`10.10.255.0/24`, `10.20.255.0/24`, `10.30.255.0/24`), numbered by device ID — the same number as the last octet of the device's management address.
- **Management addresses** are `10.<site>.99.0/24`; Layer 2 switches are managed on their VLAN 99 SVI (loopback not usable, they do not route), routing devices on Loopback0.
- **A single `/30`-style transit convention** (`.1`/`.2` or lower/higher) and **gateway `.1`** in every user subnet (VRRP VIP at HQ, the router at branches).
- **Remote workers** get `10.10.200.0/24`, carved inside HQ's `/16` for the WireGuard tunnel only.
- **Public space:** one `/29` per site, from which PAT, the ZTNA static NAT and the IPsec endpoint are taken.

### 3.2 Master IPv4 plan

**Table 3.1 — IPv4 VLAN and segment plan.** Ranges and host counts are usable addresses (network and broadcast excluded).

| Site | Segment (VLAN) | Subnet | Usable range | Hosts | Now | Gateway | Why this size |
|---|---|---|---|---|---|---|---|
| HQ | EXEC_FINANCE (10) | 10.10.10.0/23 | 10.10.10.1 – 10.10.11.254 | 510 | 400 | 10.10.10.1 — VRRP, CORE-SW01 master | /24 = 254 < 400, so /23 |
| HQ | HQ_STAFF (60) | 10.10.16.0/21 | 10.10.16.1 – 10.10.23.254 | 2,046 | 1,600 | 10.10.16.1 — VRRP, CORE-SW02 master | 2,000 HQ users − 400 exec = 1,600; /22 = 1,022, so /21 |
| HQ | GUEST (40) | 10.10.40.0/23 | 10.10.40.1 – 10.10.41.254 | 510 | variable | 10.10.40.1 — VRRP, CORE-SW01 master | visitor spikes; 510 covers visitors + staff devices |
| HQ | MANAGEMENT (99) | 10.10.99.0/24 | 10.10.99.1 – 10.10.99.254 | 254 | static | 10.10.99.1 — VRRP | switches + SRV01 only, no DHCP |
| HQ | DC_SERVERS (100, VNI 10100) | 10.10.100.0/24 | 10.10.100.1 – 10.10.100.254 | 254 | static | 10.10.100.1 — anycast gateway on both leaves | servers are static; overlay VLAN |
| HQ | DMZ_ZTNA (routed, EDGE Gi0/4) | 10.10.70.0/28 | 10.10.70.1 – 10.10.70.14 | 14 | 1 | 10.10.70.1 — HCMC-EDGE-RTR01 | only the ZTNA gateway; /28 leaves 14 for more DMZ hosts |
| Hanoi | RND_ENGINEERING (20) | 10.20.16.0/21 | 10.20.16.1 – 10.20.23.254 | 2,046 | 1,500 | 10.20.16.1 — HANOI-RND-RTR01 | 1,500 engineers; /22 = 1,022, so /21 |
| Hanoi | MANAGEMENT (99) | 10.20.99.0/24 | 10.20.99.1 – 10.20.99.254 | 254 | static | 10.20.99.1 — HANOI-RND-RTR01 | branch switch management |
| Da Nang | LOGISTICS_OPS (30) | 10.30.28.0/22 | 10.30.28.1 – 10.30.31.254 | 1,022 | 500 | 10.30.28.1 — DANANG-LOG-RTR01 | 500 staff; /23 = 510 is effectively full, so /22 |
| Da Nang | IOT (50) | 10.30.128.0/18 | 10.30.128.1 – 10.30.191.254 | 16,382 | 10,000 | 10.30.128.1 — DANANG-LOG-RTR01 | 10,000 endpoints; /19 = 8,190, so /18 |
| Da Nang | MANAGEMENT (99) | 10.30.99.0/24 | 10.30.99.1 – 10.30.99.254 | 254 | static | 10.30.99.1 — DANANG-LOG-RTR01 | branch switch management |

Two more VLANs are deliberately **outside** this table because they have no user subnet of their own: **VLAN 90 — CORE_OSPF_TRANSIT**, the inter-core SVI (`10.255.0.16/30`, running over LACP bundle Po10), and **VLAN 999 — BLACKHOLE** (no IP; unused ports are parked here and shut down).

**Table 3.1b — Shared pools and public space.**

| Pool | Block | Use |
|---|---|---|
| HQ / Hanoi / Da Nang | 10.10.0.0/16 · 10.20.0.0/16 · 10.30.0.0/16 | all internal addressing at each site |
| Transit | 10.255.0.0/24 | `/30` per point-to-point link or tunnel (19 of 64 used) |
| Loopbacks | 10.10.255.0/24 · 10.20.255.0/24 · 10.30.255.0/24 | `/32` per device, last octet = device ID |
| Remote workers | 10.10.200.0/24 | WireGuard clients only (`exec` .2, `rnd` .3, `contractor` .4) |
| HQ public | 203.0.113.0/29 | `.1` PAT, `.2` ZTNA static NAT, `.3` IPsec endpoint |
| Hanoi public | 203.0.113.8/29 | `.9` PAT, `.10` IPsec endpoint |
| Da Nang public | 203.0.113.16/29 | `.17` PAT, `.18` IPsec endpoint |
| ISP-A / ISP-B link space | 198.51.100.0/24 · 192.0.2.0/24 | provider-side transit links only |

> **Reconciliation note (C):** the edge/PAT/ZTNA public addresses above are A1's plan; the currently committed `HCMC-EDGE-RTR01` config still shows PAT via `Gi0/0` and ZTNA at `10.10.70.2` ↔ `203.0.113.5`. B2 is aligning the live config to this table (see `STATUS.md`).

### 3.3 Growth and waste analysis (2030 target)

The requirement is to grow from 4,000 users to 10,000+ by 2030 — a factor of **2.5**. At that factor, every user VLAN outgrows its current subnet; the question is whether the `/16` per site holds the expansion. It does, and every expansion is a contiguous supernet of the subnet already in use, so no re-addressing of live hosts is needed.

**Table 3.3 — 2030 headroom and expansion plan.**

| VLAN | Current subnet | Hosts | Today | 2030 need (×2.5) | Today's subnet enough? | Expansion block | Hosts after |
|---|---|---|---|---|---|---|---|
| EXEC_FINANCE | 10.10.10.0/23 | 510 | 400 | 1,000 | No | 10.10.8.0/22 | 1,022 |
| HQ_STAFF | 10.10.16.0/21 | 2,046 | 1,600 | 4,000 | No | 10.10.16.0/20 | 4,094 |
| RND_ENGINEERING | 10.20.16.0/21 | 2,046 | 1,500 | 3,750 | No | 10.20.16.0/20 | 4,094 |
| LOGISTICS_OPS | 10.30.28.0/22 | 1,022 | 500 | 1,250 | No | 10.30.24.0/21 | 2,046 |
| IOT | 10.30.128.0/18 | 16,382 | 10,000 | 25,000 (same ×2.5) | No | + 10.30.64.0/18 → 10.30.64.0/17 | 32,766 |

- **Growth factor applied to IoT:** the original plan left this row open; applying the same 2.5× as users gives 25,000 devices, which exceeds 16,382. Joining the adjacent free `/18` below (`10.30.64.0/18`) to the current `10.30.128.0/18` yields `10.30.64.0/17` = 32,766 hosts, covering 25,000 with 7,766 spare. This is an explicit assumption (same growth factor as users) — state it as such when the report is polished.
- **Spare capacity per site after expansion:** HQ still has 10.10.0.0/16 − (10.10.8/22 + 10.10.16/20 + 10.10.40/23 + 10.10.70/28 + 10.10.99/24 + 10.10.100/24 + 10.10.255/24 + 10.10.200/24) free; Hanoi and Da Nang each keep the majority of their `/16`. No site needs a second block.
- **Deliberate over-allocation:** IoT is given 16,382 addresses for 10,000 devices (61% used). That waste is the point — it buys a growth step without renumbering, and Da Nang's IoT fleet is the least predictable part of the estate.
- **Small pools are not waste:** /28 for DMZ (14 hosts) and /24 for management (254) are sized to the actual device count, not rounded up.

### 3.4 IPv6 hierarchical design

Every site receives a `/48` from the documentation prefix `2001:db8::/32` (a production deployment would use a provider-assigned `/48`). Each segment then receives a `/64` — the smallest prefix that permits stateless autoconfiguration and keeps the address plan readable — while point-to-point links and tunnels are numbered with `/127`s and loopbacks with `/128`s.

**Table 3.2 — IPv6 plan.** Gateway is the `::1` address of each segment.

| Site | /48 | Segment | /64 prefix | Gateway |
|---|---|---|---|---|
| HQ | 2001:db8:10::/48 | EXEC_FINANCE (10) | 2001:db8:10:10::/64 | 2001:db8:10:10::1 |
| HQ | | HQ_STAFF (60) | 2001:db8:10:60::/64 | 2001:db8:10:60::1 |
| HQ | | GUEST (40) | 2001:db8:10:40::/64 | 2001:db8:10:40::1 |
| HQ | | MANAGEMENT (99) | 2001:db8:10:99::/64 | 2001:db8:10:99::1 |
| HQ | | DC_SERVERS (100) | 2001:db8:10:100::/64 | 2001:db8:10:100::1 |
| HQ | | DMZ_ZTNA | 2001:db8:10:70::/64 | 2001:db8:10:70::1 |
| HQ | | Remote workers | 2001:db8:10:200::/64 | 2001:db8:10:200::1 |
| Hanoi | 2001:db8:20::/48 | RND_ENGINEERING (20) | 2001:db8:20:20::/64 | 2001:db8:20:20::1 |
| Hanoi | | MANAGEMENT (99) | 2001:db8:20:99::/64 | 2001:db8:20:99::1 |
| Da Nang | 2001:db8:30::/48 | LOGISTICS_OPS (30) | 2001:db8:30:30::/64 | 2001:db8:30:30::1 |
| Da Nang | | IOT (50) | 2001:db8:30:50::/64 | 2001:db8:30:50::1 |
| Da Nang | | MANAGEMENT (99) | 2001:db8:30:99::/64 | 2001:db8:30:99::1 |
| Shared | 2001:db8:255::/48 | Point-to-point links, tunnels | 2001:db8:255::/64 sliced into `/127`s (one per link number) | — |
| Shared | 2001:db8:255::/48 | Loopbacks | `2001:db8:<site>:255::<n>/128` | — |

- **Interface identifiers:** infrastructure addresses are static and low (`::1` gateway, `::2`/`::3` on the two core switches, matching the IPv4 pattern); user VLANs use SLAAC (EUI-64), which needs no DHCPv6 server, with DNS learned from RDNSS or DHCPv6.
- **Routing:** OSPFv3 runs in the same areas as OSPFv2 (area 0 at HQ, 1 at Hanoi, 2 at Da Nang); loopbacks are `/128`s as in the IPv4 plan. Dual-stack is configured on all routed links and gateways; the ISP sessions carry IPv6 on `/127` links.
- **Waste:** a `/64` holding a handful of hosts looks wasteful but is the standard unit of IPv6 allocation; the `/48` leaves 65,536 `/64`s per site for future VLANs.

### 3.5 Address management

- **Gateway convention.** Every user VLAN gateway is `.1`: a VRRP virtual address on the two HQ cores (`10.10.10.1`, `10.10.16.1`, `10.10.40.1`, `10.10.99.1`), the branch router on sub-interfaces at Hanoi and Da Nang, and an anycast address on both data-centre leaves (`10.10.100.1`). The real core addresses are `.2` and `.3`.
- **VRRP mastership.** `HCMC-CORE-SW01` is master (priority 110) for VLANs 10, 40 and 99; `HCMC-CORE-SW02` is master for VLAN 60. `[Verify: live capture shows VLAN 60 elected on SW01 — see STATUS.md]`
- **Static reservations.** All infrastructure is static: loopbacks, `/30` and `/127` links, the data-centre servers, DMZ, management, and the VRRP/anycast gateways. DHCP is never used for management or DC.
- **Centralised DHCP.** One server, `HCMC-SRV01` at `10.10.99.10`, serves every VLAN at every site. HQ SVIs point at it directly (`ip helper-address 10.10.99.10`); the branch routers relay the same helper address across the IPsec tunnels, and leases are seen at Hanoi and Da Nang (`10.20.16.100`, `10.30.28.100`, `10.30.128.100`).
- **DHCP pools.** Every user VLAN draws from `.100` to the last usable address; `.1–.99` is reserved for the gateway, VRRP real addresses and static infrastructure. This is the convention the running DHCP server uses (branch leases start at `.100`). Management, data-centre and DMZ hosts are static and never use DHCP.

| VLAN | Pool (`ip helper-address 10.10.99.10`) |
|---|---|
| EXEC_FINANCE (10, /23) | 10.10.10.100 – 10.10.11.254 |
| HQ_STAFF (60, /21) | 10.10.16.100 – 10.10.23.254 |
| GUEST (40, /23) | 10.10.40.100 – 10.10.41.254 |
| RND_ENGINEERING (20, /21) | 10.20.16.100 – 10.20.23.254 |
| LOGISTICS_OPS (30, /22) | 10.30.28.100 – 10.30.31.254 |
| IOT (50, /18) | 10.30.128.100 – 10.30.191.254 |
- **Management reachability.** Routers, cores, edge and data-centre switches are reached on Loopback0 (`10.10.255.1/.2/.5`, `.6`–`.9`, `10.20.255.12`, `10.30.255.15`); Layer 2 access switches on VLAN 99 (`.103/.104`, `.113/.114`, `.116`). The same convention is used by `Automation/inventory.yaml`.

---

# 4. Core Infrastructure & Technology Rationale

**Weight 20% · Owner: B2 (A2 writes 4.2, B1 writes 4.5) · Target: 6 pages**

> **Purpose:** the highest-weighted chapter. Every protocol must be justified against TVI's
> *numbers*, not against a textbook. "We used OSPF because it is standard" scores 60%.
> "We used multi-area OSPF so the Da Nang IoT churn of 2,000 daily DHCP leases never
> triggers an SPF run in the HQ backbone" scores 90%.

### 4.1 Layer 2 Design

- VLAN strategy and the reason for each VLAN boundary.
- Trunk/access port policy; native VLAN moved off 1; unused ports → 999 + shutdown.
- LACP: which links, why active mode, expected aggregate throughput.
- RSTP/MSTP: root bridge placement, and what happens on a single link failure (convergence time).

> **[EVIDENCE 4.1]** `show spanning-tree root` on both HQ access switches.
> **[EVIDENCE 4.2]** `show etherchannel summary` showing `SU` on all bundled ports.

### 4.2 First-Hop Redundancy & IP Services

- Why VRRP and not HSRP (the core is Arista; HSRP is Cisco-proprietary); priority and
  preemption, why 110 on primary.
- Centralised DHCP at HQ + relay at branches; why one DHCP server beats per-site.
- DNS resolution path.

> **[EVIDENCE 4.3]** `show vrrp` on both HQ core switches.
> **[EVIDENCE 4.4]** Branch client receiving an address via relay.

### 4.3 Underlay Routing (OSPFv3)

TVI runs a **dual-stack multi-area OSPF underlay** (OSPFv2 for IPv4, OSPFv3 for IPv6) rather than a single flat Area 0. At TVI's scale—over 2,000 HQ users, 1,500+ Hanoi R&D engineers, and 500 Da Nang staff alongside 10,000 IoT devices—a single area would flood every link-state update (LSA) across all three cities. Any link flap or interface churn in a branch warehouse would force the HQ backbone and data centre border to run a full SPF recalculation, risking unnecessary latency spikes for latency-sensitive warehouse and voice traffic.

**Area boundaries and ABR summarisation.** Routing is segmented along site boundaries:

| Area | Site / Scope | Participating Devices | Summary Advertised to Area 0 |
|---|---|---|---|
| **Area 0 (Backbone)** | HCMC HQ Campus, Edge & DC Border | `HCMC-CORE-SW01/02`, `HCMC-EDGE-RTR01`, `HCMC-DC-LEAF01` (handoff) | — |
| **Area 1** | Hanoi R&D (1,500+ users) | `HANOI-RND-RTR01` (over `Tu1` GRE/IPsec) | `10.20.0.0/16` · `2001:db8:20::/48` |
| **Area 2** | Da Nang Logistics (500+ staff, 10,000 IoT) | `DANANG-LOG-RTR01` (over `Tu2` GRE/IPsec) | `10.30.0.0/16` · `2001:db8:30::/48` |

`HCMC-EDGE-RTR01` acts as the **Area Border Router (ABR)** between Area 0 and the two branch areas over the encrypted GRE/IPsec tunnels (`Tu1`/`Tu2`, §4.4). It applies `area 1 range` and `area 2 range` summaries for both IPv4 and IPv6 so that Da Nang's IoT churn (~2,000 daily DHCP leases and sensor flaps) never triggers a full SPF run in Area 0, and HQ's routing table holds **one summary prefix per branch** rather than individual VLAN prefixes. Every transit link uses `network point-to-point` over `/30` (IPv4) and `/127` (IPv6) addressing to skip DR/BDR election delays and speed up convergence.

**Deterministic path preference (metric manipulation).** Relying on default OSPF reference bandwidth produces equal-cost paths across virtual `vEOS`/`vIOS` links, splitting traffic unpredictably between the primary and backup core switches. Explicit dual-stack OSPF costs enforce a clean primary-first hierarchy:

- **Primary path (cost `10`):** Inter-core transit (`Vlan90`), `HCMC-CORE-SW01` `Ethernet7`/`Ethernet8`, and `HCMC-EDGE-RTR01` `GigabitEthernet0/2` (toward `SW01`).
- **Backup path (cost `100`):** `HCMC-CORE-SW02` `Ethernet7`/`Ethernet8` and `HCMC-EDGE-RTR01` `GigabitEthernet0/3` (toward `SW02`).

In normal operation, traffic between the HQ edge, campus core, and data centre border traverses `HCMC-CORE-SW01` (cost `10`). If a primary link or `SW01` fails, OSPF converges onto the `SW02` backup path (cost `100`) without manual intervention.

**Passive interfaces (`passive-interface default`).** All devices configure `passive-interface default` for both OSPFv2 and OSPFv3 and explicitly enable `no passive-interface` only on transit links (`Vlan90`, `Ethernet7`, `Ethernet8` on HQ cores; `Gi0/2`, `Gi0/3` on `HCMC-EDGE-RTR01`; and `Tu1`/`Tu2` for branch tunnels). User, Guest, IoT, and Management SVIs (`VLAN 10/20/30/40/50/60/99`) plus `Loopback0` remain advertised as stubs without sending Hello packets. This achieves two concrete goals:

1. **Security:** A rogue router or compromised device on Da Nang's 10,000-device IoT VLAN or HQ's Guest VLAN cannot form an OSPF adjacency or inject false routes.
2. **Stability & overhead:** Eliminating Hello traffic and DR/BDR elections on high-churn user and IoT subnets cuts control-plane noise and keeps router CPU free for forwarding.

> **[EVIDENCE 4.5]** `show ip ospf neighbor` full adjacency at all three sites.
> **[EVIDENCE 4.6]** `show ip route ospf` showing the expected next-hop preference.

### 4.4 Overlay Routing (BGP) and WAN Edge

TVI's legacy hub-and-spoke WAN forced branch traffic through HCMC HQ on a single path, adding unnecessary latency for Hanoi's AI/cloud engineers and leaving Da Nang's logistics hub exposed to a single ISP outage. The redesigned WAN separates **internet underlay peering (eBGP)** from **private inter-site connectivity (IPsec + iBGP)** and adds automated path failover.

**Dual-ISP eBGP peering.** Each site edge router belongs to TVI Autonomous System **`65000`** and peers directly with two independent providers—`ISP-A-RTR01` (**AS `65100`**) and `ISP-B-RTR01` (**AS `65200`**)—to enable direct local internet breakout without backhauling SaaS traffic through HQ:

- **HQ (`HCMC-EDGE-RTR01`)** advertises its public block `203.0.113.0/29` (anchored to `Null0` for stability); **Hanoi** advertises `203.0.113.8/29`; **Da Nang** advertises `203.0.113.16/29`.
- Inbound prefix-list filtering restricts each site to advertising only its own `/29`, preventing accidental transit routing between `ISP-A` and `ISP-B`.
- **Primary egress selection:** `HCMC-EDGE-RTR01` sets **`local-preference 200`** on routes learned from `ISP-A` and **`100`** on routes from `ISP-B`, ensuring all outbound traffic deterministically leaves via `ISP-A` while both links are healthy.

**IPsec IKEv2 overlay and iBGP (`AS 65000`).** Rather than leasing expensive private MPLS circuits across three cities, TVI builds encrypted **IKEv2 IPsec tunnels** (AES-256 encryption, SHA-256 integrity, documented PSK placeholder) directly over commodity dual-ISP broadband:

- `Tu1` (`10.255.0.128/30`): **HQ ↔ Hanoi** (east–west R&D access to HCMC private cloud).
- `Tu2` (`10.255.0.132/30`): **HQ ↔ Da Nang** (logistics & centralised DHCP/NTP/management).
- `Tu3` (`10.255.0.136/30`): **Hanoi ↔ Da Nang** (direct branch-to-branch path avoiding HQ hairpinning).

Inside the overlay, **iBGP (`AS 65000`)** exchanges site summaries with **`next-hop-self`** so branch routers resolve remote prefixes cleanly to the tunnel endpoints. Combined with NAT/PAT overload (using each site's public `/29` and a static NAT entry mapping `HCMC-ZTNA-GW01` `10.10.70.11` to `203.0.113.2`), internal RFC 1918 addresses stay completely hidden from the ISP underlay.

**Branch summarisation and 2030 scale.** Advertising one summary prefix per site (`10.10.0.0/16` HQ, `10.20.0.0/16` Hanoi, `10.30.0.0/16` Da Nang) keeps the WAN routing table flat at **3 internal prefixes** instead of dozens of per-VLAN routes. As TVI grows from 4,000 users today to 10,000+ users by 2030 (and splits or expands subnets such as `10.20.16.0/20` or `10.30.24.0/21`), no branch-wide BGP table expansion or HQ peering redesign is required.

**SD-WAN failover (IP SLA + Policy-Based Routing).** Standard eBGP reacts quickly to a hard link-down, but misses "brownout" failures where the ISP interface stays `up/up` while upstream routing fails. `HCMC-EDGE-RTR01` closes this gap with an **IP SLA ICMP probe** targeting `8.8.8.8` over `ISP-A`, coupled to a **track object** and a **PBR `route-map`**:

- When the probe succeeds, normal routing forwards traffic to `ISP-A` (`local-preference 200`).
- When the probe fails, the PBR `route-map` withdraws the `ISP-A` next-hop and shifts traffic immediately to `ISP-B`.
- **Order of operations (design constraint):** Cisco IOS evaluates **PBR before NAT**. The `route-map` is intentionally applied on the **LAN-facing interfaces** (pre-NAT) rather than the WAN interface; otherwise source addresses are already translated before PBR inspects them, breaking failover and return symmetry.

> **[EVIDENCE 4.7]** `show ip bgp summary` — both sessions Established.
> **[EVIDENCE 4.8]** `show crypto ipsec sa` — tunnel UP, counters incrementing.
> **[EVIDENCE 4.9]** PBR failover: traceroute before and after `shutdown` on ISP-A.

### 4.5 Data Centre Fabric (EVPN-VXLAN)

- Spine-leaf rationale: predictable east–west latency, no STP in the fabric.
- Why VXLAN over a routed underlay, and what the VTEP does on encapsulation.
- How the fabric connects to the campus core (border leaf vs. separate handoff).
- Honest scope note: fabric size in the lab vs. production.

> **[EVIDENCE 4.10]** `show vxlan vtep` / `show vxlan address-table` with a learned MAC.

### 4.6 Convergence Summary

Table 4.1 consolidates the failure detection mechanisms, measured lab recovery times, and user impact across all redundancy layers. Final timings are populated from the failover captures in Chapter 6 (`E6.3–E6.6`).

| Failure Scenario | Detection Mechanism | Reconvergence Time | User Impact | Evidence |
|---|---|---|---|---|
| **HQ core LACP member link down** | LACP link-loss signalling | `[MEASURED: < 1 s]` | Zero packet loss; traffic hashes across surviving bundle member | `E6.3` |
| **VRRP master switch down (`SW01`, VLAN 10)** | VRRP advertisement timeout (default `1 s` adv / `3.57 s` down) | **~3.6 s** (measured in lab; auto-preempt back when `SW01` restores) | Brief gateway pause (~1–3 pings dropped); automatic failback via `preempt` | `E6.4` |
| **HQ primary OSPF path down (`Et7`/`Gi0/2`)** | Interface down / OSPF Dead timer | `[MEASURED: s]` | Traffic shifts from `SW01` (cost `10`) to `SW02` (cost `100`) | `E4.6` |
| **Primary ISP down (`ISP-A`, `Gi0/0`)** | IP SLA ICMP probe (`8.8.8.8`) + track (`delay down 2 s`) + PBR | **3.2 s** (`09:06:50.749` BGP down → `09:06:53.971` Track 1 Down) | Outbound traffic shifts cleanly from `198.51.100.2` (`ISP-A`) to `192.0.2.2` (`ISP-B`) | `E4.9` / `E6.5` |
| **Direct IPsec tunnel down (`Hanoi↔DaNang`, `Tu3`)** | Interface/OSPF down (fast) + iBGP hold timer | **~2 s** OSPF drop (`10:23:12` → `10:23:14`); ~175 s iBGP hold expiry (`10:26:07`) | Branch-to-branch traffic falls back from 1-hop (`10.255.0.138`) to 2-hop via HQ | `E6.6` |

---

# 5. Security, QoS & Automation Strategy

> **DRAFT v1 (C; QoS subsection to be confirmed by B1).** Rewrite in your own words. Every control is stated as **intent → mechanism → proof**, and every `[MEASURED: ...]` placeholder is filled from the evidence capture named beside it.

### 5.1 Segmentation and micro-segmentation

**Intent.** A compromised endpoint must not become a compromised network. TVI separates traffic into five trust zones and enforces one policy between them, regardless of which physical path a packet takes.

| Zone | Contains | May initiate to | Must never reach |
|---|---|---|---|
| Corporate | VLAN 10/20/30 (Exec, R&D, Logistics) | Internet, DC applications, DNS/NTP | Guest, IoT |
| Data Centre | VLAN 100, VNI 10100 | Corporate, DNS | Guest, IoT |
| IoT | VLAN 50 | Logistics application servers, DNS/NTP | Corporate, Management, Internet |
| Guest | VLAN 40 | Internet only | Any internal RFC 1918 address |
| Management | VLAN 99 | All devices (only from SRV01 and the ZTNA gateway) | Guest, IoT |

**Mechanism.** The table is not documentation of a wish — it is implemented twice:

- At the edge, a stateful zone policy (zone-based firewall) returns established sessions and permits only the new flows in the table above; everything else is dropped and logged.
- Inside each site, ACLs on the core SVIs enforce the same boundaries for traffic that stays local (guest → corporate, IoT → corporate, IoT → management).
- The data centre is a separate VNI (10100) and a separate subnet boundary, so a campus host reaches DC servers only along the permitted application path.
- Remote users are held to the same intent per identity rather than per port (§5.3).

Micro-segmentation in a campus/data-centre network therefore starts with VLAN/VNI separation and the zone policy — not with a single perimeter firewall. A guest device that is compromised can reach the internet; it cannot reach a finance server, a warehouse PLC, or the switch management VLAN.

> **[EVIDENCE 5.1]** Zone policy applied, plus a blocked ping from guest → corporate.
> **[EVIDENCE 5.2]** `show ip access-list` with hit counters incrementing.

### 5.2 Layer 2 hardening

The zone model assumes a device is on the VLAN it appears to be on. Without Layer 2 protection that assumption fails: a rogue DHCP server, a spoofed ARP reply or a second device on a user port can move a host into the wrong trust position.

| Control | Where applied | What it prevents |
|---|---|---|
| Port-security: max 1 MAC, sticky, violation `restrict` | User access ports | MAC flooding, rogue device behind a wall port |
| DHCP snooping: trust only uplinks, rate-limit user ports | Access switches | Rogue DHCP server, lease exhaustion |
| Dynamic ARP Inspection: validate source MAC + IP, trust uplinks | Access switches | ARP poisoning / man-in-the-middle |
| BPDU Guard + PortFast | User access ports | STP topology hijack; fast workstation boot |
| Blackhole VLAN 999 + `shutdown` | All unused ports | Accidental activation, VLAN hopping |
| Native VLAN not 1; explicit trunk allow-lists | All trunks | VLAN hopping, VLAN leakage |
| SSHv2 only; Telnet/HTTP disabled; SNMPv3 only (or disabled) | Management plane | Credential capture, cleartext monitoring |

Two choices are deliberate. `restrict` (not `shutdown`) is used for port-security so a single offending device does not take down a working user port without a clear log entry; the violation count and syslog message identify the port. And DAI is only reliable because DHCP snooping is already building the binding table — the two are deployed together, not independently.

> **[EVIDENCE 5.3]** Port-security violation on a test port, and the recovery.

### 5.3 Remote access: ZTNA proof of principle

**Why the perimeter VPN does not fit TVI.** A classic remote-access VPN authenticates the user once and then places their device at the edge of the internal network — from there, the entire corporate address space is reachable. That is exactly the "trusted inside" assumption that breaks down with a hybrid workforce and third-party contractors. ZTNA reverses it: access is granted per identity to specific resources, and nothing else is reachable.

**What was built (proof of principle).** HCMC-ZTNA-GW01 (Ubuntu) runs a WireGuard gateway with one key pair per role. Each role is a separate peer, bound to a single tunnel address; the gateway's forwarding rules allow that peer to reach only the destinations its role permits, and drop everything else.

| Role | Tunnel IP | May reach | Blocked |
|---|---|---|---|
| `exec` | 10.250.0.2 | `10.10.10.0/23` (EXEC_FINANCE), DNS | Hanoi R&D, other corporate VLANs |
| `rnd` | 10.250.0.3 | `10.20.20.0/21` (RND_ENGINEERING), DNS | HQ finance, other corporate VLANs |
| `contractor` | 10.250.0.4 | DNS only | Both corporate subnets |

**How identity becomes policy.**

1. **Identity is the key.** No shared PSK and no "inside/outside" trust; the peer is the user's key pair.
2. **Address binding.** Each `[Peer]` in the gateway configuration has `AllowedIPs = <tunnel_ip>/32`, so WireGuard's cryptokey routing accepts packets only from that peer's tunnel address.
3. **Least privilege at the gateway.** Server-side `iptables` FORWARD rules allow each tunnel IP only to its role's destinations, followed by `-i wg0 -j DROP`. This is the enforcement point; editing a client configuration cannot widen access.
4. **No Layer 2 exposure.** The client is routed through a separate `/24` (10.250.0.0/24) into the network, not bridged into a corporate VLAN, so it never sees corporate ARP or broadcast traffic.
5. **Inside translation.** Tunnel traffic is masqueraded to the gateway's management address (`10.10.99.11`) on the internal NIC, so no return route for the tunnel subnet has to be added to OSPF or the branch routers.

The test client, REMOTE-WORKER01, sits on the simulated internet segment (public /29) beside the ISP-A router, so the connection traverses a real routed path rather than a loopback. `verify.sh` brings up each role in turn and checks one permitted and one forbidden destination; the result is a single PASS/FAIL table for the report.

> **[EVIDENCE 5.4]** `verify.sh` output: all roles pass, including the two blocked pings; `wg show` handshake on the gateway.

**Limitations and production path.** This is not a SASE deployment and the report does not claim it is. The lab has no identity provider or MFA, no device-posture check, a single gateway, no per-application tunnel and no central access log. Production SASE/ZTNA would add SSO/MFA through an identity provider, device posture and continuous verification, per-application access rather than subnet access, and CASB/DLP at the cloud edge. The value of the lab exercise is that the enforcement model — identity-bound keys, default deny, least privilege — is demonstrated end to end rather than described.

### 5.4 QoS

The requirement is that voice is prioritised over every other class on the WAN. That only works if marking happens **once, as close to the source as possible** and is trusted from there.

**Classification at the trust boundary.** Access ports mark or trust DSCP according to the class of the device; uplinks carry the marking unchanged and re-mark any untrusted packet to default. Marking at the WAN edge instead would be too late: by then the voice packet shares a queue with bulk data.

| Class | DSCP marking | Traffic | Treatment |
|---|---|---|---|
| Voice | EF (46) | RTP, voice calls | Priority queue (LLQ) |
| Video | AF41 (34) | Conferencing | Guaranteed bandwidth |
| Signalling | CS3 (24) | Call control | Guaranteed bandwidth |
| Network management | CS2 (16) | SSH, SNMP, NTP | Guaranteed bandwidth |
| Bulk | AF11 (10) | Backups, update downloads | Remaining bandwidth |
| Default | 0 | Everything else | Remaining bandwidth |

**Queuing on the WAN interface.** Voice is placed in a priority queue (LLQ) capped at 30% of link bandwidth so it can never starve the other classes; the remaining classes share the rest by weight. The trigger is TVI's own traffic: Da Nang's scanners and AGVs tolerate no queueing delay, and WAN saturation is precisely when a plain FIFO queue hurts them most.

**Proof.** CLI evidence: class counters incrementing under load, with the voice class showing no drops. Behavioural proof: a bulk transfer saturates the WAN link while a simulated voice flow is measured before and after; jitter and loss should be effectively unchanged with QoS enabled and visibly worse without it.

> **[EVIDENCE 5.5]** `show policy-map interface` counters under load, plus measured voice jitter/loss before and after QoS is enabled: `[MEASURED: jitter, loss, load rate]`.

**Scope note.** The access switch image has limited QoS support; where classification cannot be done at the access port, marking moves to the edge router and the limitation is stated rather than hidden.

### 5.5 Automation (Infrastructure as Code)

**Why.** Fourteen network devices configured by hand means configuration drift, slow VLAN rollouts, and no proof of what changed. The automation replaces the manual loop with a repeatable, logged workflow and is itself graded on execution (50%), error handling and idempotency (30%) and code quality and security (20%).

**Flow.** The script (`Automation/auto_provision.py`) reads an external inventory and runs one fixed pipeline per device:

```
inventory.yaml ─► SSH connect ─► capture pre-state ─► compute diff ─► apply only missing
                                                                    └► save start-up config
                                        ─► capture post-state ─► log + summary
```

**What each stage does.**

| Stage | Action | Output |
|---|---|---|
| Inventory | Load `inventory.yaml`: hostname, management IP, Netmiko driver (`cisco_ios` / `arista_eos`), port | 14 TVI devices |
| Connect | SSH with credentials from environment variables or `getpass`; enable mode only on Cisco devices | Session |
| Capture | `show running-config` and `show ip interface brief` before any change | `backups/<host>_<UTC>_backup.cfg`, `..._ipbrief_before.txt` |
| Compute diff | Parse `show vlan brief` (IOS) / `show vlan` (EOS); compare the four standard VLANs; test each baseline marker in the running config | Missing VLANs and missing baseline lines only |
| Apply | `send_config_set` with the diff, then `save_config()`; if the diff is empty, nothing is sent | Config change (or explicit "no changes needed") |
| Verify | `show ip interface brief` and `show running-config` again | `..._ipbrief_after.txt`, `..._post.cfg` |
| Log | Rotating UTC log of every action, warning, error and summary | `logs/automation.log` |

**Idempotency is a design property, not a hope.** The script reads the device *before* writing and builds its command list from what is missing. The standard set is VLAN 10 `EXEC_FINANCE`, 20 `RND_ENGINEERING`, 30 `LOGISTICS_OPS`, 99 `MANAGEMENT`; the baseline is NTP (`10.10.99.10`), syslog (`10.10.99.10`) and an MOTD banner, written in the platform's own syntax (the EOS banner is multi-line). On a device that already complies the command list is empty, the script logs `no changes needed`, and the running-config hash is unchanged. The first and second runs side by side are the proof.

**Error handling.** Exceptions are caught per device and never stop the run.

| Failure | Detected by | Behaviour | Operator sees |
|---|---|---|---|
| Device unreachable | `NetmikoTimeoutException` | Log `ERROR`, continue to next device | Fail list at end, exit code 1 |
| Bad credentials | `NetmikoAuthenticationException` | Log `ERROR`, continue | Fail list at end, exit code 1 |
| Unexpected error | `Exception` | Log traceback, continue | Full traceback in the log |
| VLAN name differs | Name comparison | Rename to the standard and log `WARNING` | Warning line with old → new name |
| Device already compliant | Empty diff | No config command sent | `no changes needed` |

**Security.** Credentials are never read from a file in the repository: the username comes from `TVI_USER`, the password from `TVI_PASSWORD` or an interactive `getpass` prompt, and the enable secret from `TVI_ENABLE_SECRET` or the same password. No secret is written to the log or the backups. The inventory is external to the code, so adding a device is a data change, not a code change.

**Testing without a lab.** The parsing and idempotency logic is covered by eight unit tests (`tests/test_auto_provision.py`) run with Python's standard library: Cisco vs. Arista `show vlan` parsing, "only missing VLANs are created", "a second run produces no commands", VLAN rename detection, and the baseline no-op case.

**Ansible appendix.** The same job is expressed declaratively in `deploy_baseline.yml` with `hosts.ini` grouped as `cisco_devices` and `arista_devices`. It uses the vendor modules (`cisco.ios.ios_vlans`, `arista.eos.eos_vlans`, `ios_config` / `eos_config` with `save_when: modified`), which are idempotent by design, and reads credentials at run time (`--ask-pass --ask-become-pass` or an encrypted vault). Python is the primary deliverable because it gives explicit control over diffing, per-device error handling and log output; Ansible is included as the declarative equivalent for teams already running configuration management.

> **[EVIDENCE 5.6]** First run (changes applied) vs. second run (no changes) — this pair *is* the idempotency proof.
> **[EVIDENCE 5.7]** `automation.log` showing a successful run and a deliberately unreachable device.
> **[EVIDENCE 5.8]** `backups/` listing with timestamped files, before and after captures.

---

# 6. Testing, Verification & Failover

> **DRAFT v1 (C).** The method, matrices and procedures are written. Every `[observed]` cell is filled from a capture named beside it — a test with no capture is not a pass, and a failed test stays in the table.

### 6.1 Test method

Tests run in five stages, from cheapest to most disruptive:

1. **Protocol state** — interfaces, LAGs, STP, VRRP, OSPF, BGP, IPsec, EVPN.
2. **Reachability** — the connectivity matrix (§6.3) with ping and traceroute from named source ports.
3. **Fault injection** — shut a link, a gateway, an ISP or a tunnel; measure what users see.
4. **Policy** — deliberately attempt the flows the zones are supposed to deny.
5. **Automation** — normal run, second run, and a run with one dead device.

Rules applied throughout: the expected result is written down before the test; every test
names its source device and interface; the final capture is taken with **all lab nodes powered**
(an earlier shot had Da Nang off, which makes Tunnel2 and its iBGP session look dead — not a
valid result); failures are logged and re-run, never deleted.

**Measuring failover.** A continuous ping (1 packet per second) runs from a host on the
affected VLAN to a destination across the failure point. We record the number of lost
packets and the time until replies resume. The lab target is under 10 seconds; the assignment
ceiling is 3 minutes.

### 6.2 Test matrix

**Table 6.1 — Test plan, expected results and evidence.**

| ID | Objective | Command or action | Expected | Evidence | Result |
|---|---|---|---|---|---|
| T01 | MSTP root placement | `show spanning-tree mst configuration` + `show spanning-tree root` on both cores and ACC-SW01 | SW01 root for instance 1 (VLAN 10/40/60?/90/99), SW02 root for instance 2 (VLAN 50/60/100) as designed | E4.1 | [observed] |
| T02 | LACP bundles | `show port-channel dense` (EOS) / `show etherchannel summary` (IOS) | Po10, Po11, Po12 `U` with all members bundled | E4.2 | [observed] |
| T03 | VRRP mastership | `show vrrp brief` on CORE-SW01/02 | SW01 master for VLAN 10/40/99, SW02 master for VLAN 60 | E4.3 | [observed] |
| T04 | Branch DHCP relay | renew a branch client; `show ip dhcp snooping binding`; lease file on SRV01 | leases in VLAN 20, 30, 50 issued by 10.10.99.10 through `ip helper-address` | E4.4 | [observed] |
| T05 | OSPF adjacencies | `show ip ospf neighbor` on both cores, edge and branch routers | Full: core↔core over Vlan90, edge↔both cores, edge↔Hanoi (Tu1), edge↔DaNang (Tu2) | E4.5 | [observed] |
| T06 | Preferred path | `show ip route ospf` on CORE-SW01 | primary path cost 10; backup path through edge present at higher cost | E4.6 | [observed] |
| T07 | Dual-ISP eBGP | `show ip bgp summary` on edge and branch routers | both ISP sessions Established; best path via ISP-A (local-pref 200) | E4.7 | [observed] |
| T08 | IPsec overlay | `show crypto ikev2 sa`, `show crypto ipsec sa`, `show bgp summary` | IKEv2 READY and IPsec ACTIVE for Tu1 and Tu2; encaps/decaps counters increase; iBGP Established | E4.8 | [observed] |
| T09 | EVPN-VXLAN data plane | `show bgp evpn summary`; `show vxlan vtep`; `show vxlan address-table`; ping host A→B across leaves | 4 EVPN sessions Established; remote VTEP and MAC present; ping succeeds | E4.10 | [observed] |
| T10 | Zone policy | ping guest→corporate; ping guest→8.8.8.8; `show ip access-list` | guest→corporate fails, guest→internet works, deny counters increment | E5.1, E5.2 | [observed] |
| T11 | Layer 2 hardening | connect a second MAC on a test port; `show port-security`, `show ip dhcp snooping`, `show ip arp inspection` | restrict violation logged, port still up; snooping/DAI active on user VLANs; 0 drops in normal state | E5.3 | [observed] |
| T12 | ZTNA least privilege | `verify.sh` on REMOTE-WORKER01; `wg show` | 8 PASS / 0 FAIL; handshake and transfer counters per role | E5.4 | [observed] |
| T13 | QoS | voice-like UDP stream + bulk load; `show policy-map interface` | EF in priority queue; voice loss/jitter unchanged against the no-QoS run; bulk shares remaining bandwidth | E5.5 | [observed] |
| T14 | Automation — clean run | `python auto_provision.py` | 14/14 devices succeed; missing VLANs/baseline applied; timestamped backups; exit 0 | E5.6, E5.8 | [observed] |
| T15 | Automation — second run | same command again | every device logs `no changes needed`; no config commands sent; exit 0 | E5.6 | [observed] |
| T16 | Automation — error path | run with one device unreachable (off, or wrong address) | `ERROR` logged for that device, other devices still processed, summary `1 failed`, exit 1 | E5.7 | [observed] |
| T17 | Management hardening | `show ip ssh`; SSH from a non-permitted subnet; `show running-config` | SSHv2 only; Telnet and HTTP off; non-permitted SSH rejected and logged | Shot5/Shot6 | [observed] |
| T18 | End-to-end reachability | ping/traceroute over the full matrix (§6.3) | every "allow" cell ✓, every "deny" cell unreachable | E6.1, E6.2 | [observed] |

### 6.3 Connectivity matrix

**Table 6.2 — Expected reachability from source zone to destination.** `✓` = allowed, `✗` = blocked, `✓*` = only the IoT application servers (a defined subset of VLAN 30), `—` = not applicable. Derived from the zone model in §5.1; every cell is exercised in T18 and a cell that does not match the policy is a defect to fix before the report is final.

| Source ↓ / Dest → | EXEC 10 | STAFF 60 | GUEST 40 | DC 100 | RND 20 | LOG 30 | IOT 50 | Internet | DNS/NTP | Mgmt |
|---|---|---|---|---|---|---|---|---|---|---|
| **EXEC 10** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **STAFF 60** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **GUEST 40** | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ |
| **DC 100** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **RND 20 (Hanoi)** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **LOG 30 (Da Nang)** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **IOT 50 (Da Nang)** | ✗ | ✗ | ✗ | ✗ | ✗ | ✓* | ✓ | ✗ | ✓ | ✗ |
| **Internet** | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ |
| **Management (SRV01 only)** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | ✓ | ✓ |
| **ZTNA `exec`** | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ |
| **ZTNA `rnd`** | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ |
| **ZTNA `contractor`** | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ |

Notes: "Internet" inbound reaches only the site's public `/29` and the allowed edge services (IPsec, GRE, BGP, WireGuard, ICMP); all RFC 1918 inbound is denied at ACL_WAN_IN. Guest DNS is resolved on the public internet (guests get no internal resolver). Management reachability is denied from every user/IoT/guest VLAN and permitted only from `10.10.99.10` (SRV01) and the ZTNA gateway.

### 6.4 Routing verification

- **E6.1** — `show ip route` (and `show ipv6 route`) on `HCMC-EDGE-RTR01`, `HANOI-RND-RTR01`, `DANANG-LOG-RTR01`. Expect: each site's own prefixes as connected/OSPF; the other sites' `/16` summaries via OSPF; a default via ISP-A preferred (`local-pref 200`) and ISP-B as backup.
- **E6.2** — end-to-end traceroutes from `HCMC-SRV01` to a Hanoi VLAN 20 host and a Da Nang VLAN 30 host: expected hop sequence HQ host → core → edge → `Tunnel1`/`Tunnel2` → branch router; and from a branch host to `8.8.8.8`: expected to leave through its **local** ISP after PAT, never through HQ.
- Forwarding checks: `show ip cef` for a branch prefix and `show ip interface` counters at each hop, confirming expected next-hop.

> **[EVIDENCE 6.1]** `show ip route` + `show bgp` on the three edge routers.
> **[EVIDENCE 6.2]** End-to-end traceroutes HQ→Hanoi, HQ→Da Nang and branch→internet.

### 6.5 Failover scenarios

Each scenario: command → what the user should see → how it is measured → what was actually observed.

| # | Failure | How it is injected | What should happen | Evidence |
|---|---|---|---|---|
| **F1** | One HQ core uplink member fails | `interface Ethernet1` → `shutdown` on `HCMC-CORE-SW01` | LACP bundle Po10 stays up on its remaining member; no user traffic loss | E6.3 |
| **F2** | Whole inter-core bundle fails | `interface Port-Channel10` → `shutdown` on `HCMC-CORE-SW01` | Vlan90 OSPF adjacency drops; OSPF re-routes between the cores through the edge (backup cost); ping recovers; STP unblocks where needed | E6.3 |
| **F3** | VRRP master fails | `interface Vlan10` → `shutdown` on `HCMC-CORE-SW01` | `HCMC-CORE-SW02` becomes VRRP master for VLAN 10 within the master-down interval (~3 s); pings resume; `no shutdown` lets SW01 preempt back | E6.4 |
| **F4** | ISP-A fails | `interface GigabitEthernet0/0` → `shutdown` on `HCMC-EDGE-RTR01` | eBGP session to AS 65100 drops immediately (interface down); best path moves to ISP-B through local-preference 100; traceroute to 8.8.8.8 now shows `192.0.2.2`; restore brings ISP-A back | E4.9, E6.5 |
| **F5** | IPsec tunnel to Hanoi fails | `interface Tunnel1` → `shutdown` on `HCMC-EDGE-RTR01` | OSPF area 1 and iBGP over the tunnel drop; traffic to 10.20.0.0/16 should move to the alternate path via Da Nang **if the direct Hanoi↔Da Nang tunnel (Tu3) is built**; otherwise Hanoi is isolated from HQ and this is reported as a limitation | E6.6 |

Measurement for F2–F5: continuous ping (1/s) from a host in the affected VLAN; record packets lost and seconds to recovery. Restoration is verified with `show ip ospf neighbor`, `show ip bgp summary`, `show crypto ikev2 sa`, `show vrrp brief`.

> **[EVIDENCE 6.3–6.6]** One capture pair per scenario: the `shutdown` command output plus the recovered state, with timestamps visible to prove convergence time.

**Observed results:** `[observed — fill from the captures; if a scenario cannot be run as written, record the deviation here rather than omitting the row]`.

### 6.6 Known limitations

- **Throughput is a design target, not a measurement.** 10/40 Gbps and 99.99% availability are production goals; the virtual lab proves link roles, redundancy and convergence, not line-rate performance.
- **Wireless is not built.** Wi-Fi 6 APs and WLC/CAPWAP are described in the design only; no wireless node exists in the lab.
- **ZTNA/SASE is a proof of principle.** WireGuard + per-role policy demonstrates identity-bound least privilege; no IdP, MFA, device posture or CASB exists in the lab.
- **Data-centre border is single-homed.** Both campus links terminate on `HCMC-DC-LEAF01`; if that leaf fails the DC is unreachable even though the spines and the second leaf are healthy.
- **EVPN flooding uses ingress replication.** A flood VTEP list replaces multicast; appropriate at lab scale (two leaves), not representative of a large fabric.
- **Single service host.** DHCP, DNS and NTP are centralised on `HCMC-SRV01` (as the spec requires); the server is a single point of failure — existing leases survive an outage but new ones do not.
- **Branch devices are single.** Redundancy at branches is in the WAN paths (two ISPs, IPsec overlay), not in the router hardware.
- **SD-WAN is BGP-based.** Path selection is eBGP local-preference with the second ISP as backup; there is no per-application policy engine or IP SLA/PBR tracker (unless added — see `STATUS.md`).
- **IPv6 is dual-stack but services are IPv4-centric.** OSPFv3 and IPv6 are configured on routed links and gateways; DHCP/DNS/ACL policy is documented and enforced for IPv4 only.
- **Automation is sequential.** One device at a time, no transactional rollback; timestamped backups are the rollback path.

---

# 7. Conclusion

> **DRAFT v1 (C).** Rewrite in the team's own words before submission (Criterion 7).

TechViet Innovations needed a network that could carry three very different workloads — a 2,000-user headquarters with its data centre, a 1,500-engineer R&D campus with heavy east–west traffic, and a 10,000-device logistics hub that cannot tolerate delay — off a flat, manually operated hub-and-spoke design.

The design responds with five concrete commitments, each carried through to configuration and a test in Chapter 6: redundant Layer 2/3 at every site (paired core switches, LACP bundles, MSTP, VRRP, multi-area OSPF); an EVPN-VXLAN data-centre fabric that decouples services from physical ports; a dual-ISP edge with eBGP preference and IPsec tunnels between sites; layered security from Layer 2 hardening to per-role remote access and default-deny zone policy; and idempotent automation with timestamped backups and logged failures. The limits of the lab — throughput, wireless, production SASE and the single data-centre border leaf — are stated in §6.6 rather than hidden; Chapter 3 shows that the addressing plan absorbs the 2030 growth target without leaving each site's `/16`.

Given another six weeks, the next priorities would be: (1) a second data-centre border leaf so the DC handoff loses its single point of failure; (2) IP SLA-driven path selection (or a real SD-WAN controller) and application-aware policy, measured under load; (3) an HA pair for the central DHCP/DNS/NTP service plus RADIUS/TACACS+ authentication; (4) moving the automation into a CI pipeline with configuration validation and rollback; and (5) evaluating production SASE/ZTNA with an identity provider, device posture and per-application policy.

---

## Appendix A — Device Inventory and Interface Map

> Source: A1's `Report/design/TVI_IP_Plan.xlsx` (sheets *Thiết bị*, *Link Layer 3*, *Link Layer 2*), translated. Use this as the reference for the running-config check.
>
> `REMOTE-WORKER01` (the ZTNA test client, node 19 in the lab) was added to the plan's device sheet as row 19; it is not in A1's original 18-device list.

### A.1 Devices

| # | Hostname | Site | Image | Loopback0 IPv4 | Management IP | Loopback0 IPv6 | Note |
|---|---|---|---|---|---|---|---|
| 1 | HCMC-CORE-SW01 | HQ | vEOS | 10.10.255.1/32 | 10.10.255.1 | 2001:db8:10:255::1/128 | managed on Loopback0 |
| 2 | HCMC-CORE-SW02 | HQ | vEOS | 10.10.255.2/32 | 10.10.255.2 | 2001:db8:10:255::2/128 | managed on Loopback0 |
| 3 | HCMC-ACC-SW01 | HQ | vIOS-L2 | 10.10.255.3/32 | 10.10.99.103 | 2001:db8:10:255::3/128 | managed on VLAN 99; last octet = 100 + device no. |
| 4 | HCMC-ACC-SW02 | HQ | vIOS-L2 | 10.10.255.4/32 | 10.10.99.104 | 2001:db8:10:255::4/128 | managed on VLAN 99; last octet = 100 + device no. |
| 5 | HCMC-EDGE-RTR01 | HQ | vIOS | 10.10.255.5/32 | 10.10.255.5 | 2001:db8:10:255::5/128 | managed on Loopback0 |
| 6 | HCMC-DC-SPINE01 | HQ | vEOS | 10.10.255.6/32 | 10.10.255.6 | 2001:db8:10:255::6/128 | managed on Loopback0 |
| 7 | HCMC-DC-SPINE02 | HQ | vEOS | 10.10.255.7/32 | 10.10.255.7 | 2001:db8:10:255::7/128 | managed on Loopback0 |
| 8 | HCMC-DC-LEAF01 | HQ | vEOS | 10.10.255.8/32 | 10.10.255.8 | 2001:db8:10:255::8/128 | managed on Loopback0 |
| 9 | HCMC-DC-LEAF02 | HQ | vEOS | 10.10.255.9/32 | 10.10.255.9 | 2001:db8:10:255::9/128 | managed on Loopback0 |
| 10 | HCMC-SRV01 | HQ | Ubuntu | 10.10.255.10/32 | 10.10.99.10 | 2001:db8:10:255::10/128 | DHCP, DNS, NTP, automation controller; ip helper-address target |
| 11 | HCMC-ZTNA-GW01 | HQ | Ubuntu | 10.10.255.11/32 | 10.10.70.11 | 2001:db8:10:255::11/128 | in DMZ; static NAT to 203.0.113.2 |
| 12 | HANOI-RND-RTR01 | Hanoi | vIOS | 10.20.255.12/32 | 10.20.255.12 | 2001:db8:20:255::12/128 | managed on Loopback0 |
| 13 | HANOI-RND-SW01 | Hanoi | vIOS-L2 | 10.20.255.13/32 | 10.20.99.113 | 2001:db8:20:255::13/128 | managed on VLAN 99; last octet = 100 + device no. |
| 14 | HANOI-RND-SW02 | Hanoi | vIOS-L2 | 10.20.255.14/32 | 10.20.99.114 | 2001:db8:20:255::14/128 | managed on VLAN 99; last octet = 100 + device no. |
| 15 | DANANG-LOG-RTR01 | Da Nang | vIOS | 10.30.255.15/32 | 10.30.255.15 | 2001:db8:30:255::15/128 | managed on Loopback0 |
| 16 | DANANG-LOG-SW01 | Da Nang | vIOS-L2 | 10.30.255.16/32 | 10.30.99.116 | 2001:db8:30:255::16/128 | managed on VLAN 99; last octet = 100 + device no. |
| 17 | ISP-A-RTR01 | ISP | vIOS | 198.51.100.17/32 | 198.51.100.17 | 2001:db8:a1:255::17/128 | Loopback8 8.8.8.8/32 simulates the internet |
| 18 | ISP-B-RTR01 | ISP | vIOS | 192.0.2.18/32 | 192.0.2.18 | 2001:db8:b1:255::18/128 | Loopback8 8.8.8.8/32 simulates the internet |
| 19 | REMOTE-WORKER01 | ISP segment | Ubuntu | — | — | — | ZTNA test client (lab node 19); not in A1's original sheet |

### A.2 Layer 3 links and tunnels

| # | Endpoint A (port) | Endpoint B (port) | Type | Link subnet | A address | B address | IPv6 /127 | Note |
|---|---|---|---|---|---|---|---|---|
| 1 | HCMC-CORE-SW01 Et7 | HCMC-EDGE-RTR01 Gi0/2 | HQ | 10.255.0.0/30 | 10.255.0.1 | 10.255.0.2 | 2001:db8:255:1::/127 |  |
| 2 | HCMC-CORE-SW02 Et7 | HCMC-EDGE-RTR01 Gi0/3 | HQ | 10.255.0.4/30 | 10.255.0.5 | 10.255.0.6 | 2001:db8:255:2::/127 |  |
| 3 | HCMC-CORE-SW01 Et8 | HCMC-DC-LEAF01 Et3 | HQ | 10.255.0.8/30 | 10.255.0.9 | 10.255.0.10 | 2001:db8:255:3::/127 | DC-to-campus handoff |
| 4 | HCMC-CORE-SW02 Et8 | HCMC-DC-LEAF01 Et4 | HQ | 10.255.0.12/30 | 10.255.0.13 | 10.255.0.14 | 2001:db8:255:4::/127 | DC-to-campus handoff |
| 5 | HCMC-CORE-SW01 Vlan90 | HCMC-CORE-SW02 Vlan90 | HQ | 10.255.0.16/30 | 10.255.0.17 | 10.255.0.18 | 2001:db8:255:5::/127 | OSPF between the two cores, over VLAN 90 on bundle Po10 |
| 6 | HCMC-DC-SPINE01 Et1 | HCMC-DC-LEAF01 Et1 | DC | 10.255.0.20/30 | 10.255.0.21 | 10.255.0.22 | 2001:db8:255:6::/127 |  |
| 7 | HCMC-DC-SPINE01 Et2 | HCMC-DC-LEAF02 Et1 | DC | 10.255.0.24/30 | 10.255.0.25 | 10.255.0.26 | 2001:db8:255:7::/127 |  |
| 8 | HCMC-DC-SPINE02 Et1 | HCMC-DC-LEAF01 Et2 | DC | 10.255.0.28/30 | 10.255.0.29 | 10.255.0.30 | 2001:db8:255:8::/127 |  |
| 9 | HCMC-DC-SPINE02 Et2 | HCMC-DC-LEAF02 Et2 | DC | 10.255.0.32/30 | 10.255.0.33 | 10.255.0.34 | 2001:db8:255:9::/127 |  |
| 10 | HCMC-EDGE-RTR01 Gi0/0 | ISP-A-RTR01 Gi0/0 | WAN | 198.51.100.0/30 | 198.51.100.1 | 198.51.100.2 | 2001:db8:a1:1::/127 | eBGP 65000-65100 |
| 11 | HCMC-EDGE-RTR01 Gi0/1 | ISP-B-RTR01 Gi0/0 | WAN | 192.0.2.0/30 | 192.0.2.1 | 192.0.2.2 | 2001:db8:b1:1::/127 | eBGP 65000-65200 |
| 12 | HANOI-RND-RTR01 Gi0/0 | ISP-A-RTR01 Gi0/1 | WAN | 198.51.100.4/30 | 198.51.100.5 | 198.51.100.6 | 2001:db8:a1:2::/127 | eBGP 65000-65100 |
| 13 | HANOI-RND-RTR01 Gi0/1 | ISP-B-RTR01 Gi0/1 | WAN | 192.0.2.4/30 | 192.0.2.5 | 192.0.2.6 | 2001:db8:b1:2::/127 | eBGP 65000-65200 |
| 14 | DANANG-LOG-RTR01 Gi0/0 | ISP-A-RTR01 Gi0/2 | WAN | 198.51.100.8/30 | 198.51.100.9 | 198.51.100.10 | 2001:db8:a1:3::/127 | eBGP 65000-65100 |
| 15 | DANANG-LOG-RTR01 Gi0/1 | ISP-B-RTR01 Gi0/2 | WAN | 192.0.2.8/30 | 192.0.2.9 | 192.0.2.10 | 2001:db8:b1:3::/127 | eBGP 65000-65200 |
| 16 | ISP-A-RTR01 Gi0/3 | ISP-B-RTR01 Gi0/3 | WAN | 198.51.100.252/30 | 198.51.100.253 | 198.51.100.254 | 2001:db8:a1:ff::/127 | eBGP 65100-65200 (simulated internet) |
| 17 | HCMC-EDGE-RTR01 Tu1 | HANOI-RND-RTR01 Tu1 | IPsec | 10.255.0.128/30 | 10.255.0.129 | 10.255.0.130 | 2001:db8:255:17::/127 | iBGP 65000 |
| 18 | HCMC-EDGE-RTR01 Tu2 | DANANG-LOG-RTR01 Tu1 | IPsec | 10.255.0.132/30 | 10.255.0.133 | 10.255.0.134 | 2001:db8:255:18::/127 | iBGP 65000 |
| 19 | HANOI-RND-RTR01 Tu2 | DANANG-LOG-RTR01 Tu2 | IPsec | 10.255.0.136/30 | 10.255.0.137 | 10.255.0.138 | 2001:db8:255:19::/127 | iBGP 65000, direct path not via HQ |

### A.3 Layer 2 links

| Endpoint A (port) | Endpoint B (port) | Type | VLANs carried |
|---|---|---|---|
| HCMC-CORE-SW01 Et1-2 | HCMC-CORE-SW02 Et1-2 | LACP Po10 | 10, 40, 60, 90, 99 |
| HCMC-CORE-SW01 Et3-4 | HCMC-ACC-SW01 Gi0/0-1 | LACP Po11 - Po1 | 10, 40, 60, 99 |
| HCMC-CORE-SW01 Et5-6 | HCMC-ACC-SW02 Gi0/0-1 | LACP Po12 - Po1 | 10, 40, 60, 99 |
| HCMC-CORE-SW02 Et3-4 | HCMC-ACC-SW01 Gi0/2-3 | LACP Po11 - Po2 | 10, 40, 60, 99 |
| HCMC-CORE-SW02 Et5-6 | HCMC-ACC-SW02 Gi0/2-3 | LACP Po12 - Po2 | 10, 40, 60, 99 |
| HCMC-ACC-SW01 Gi1/0 | HCMC-SRV01 eth0 | Access | 99.0 |
| HANOI-RND-RTR01 Gi0/2 | HANOI-RND-SW01 Gi0/0 | Trunk | 20, 99 |
| HANOI-RND-SW01 Gi0/1-2 | HANOI-RND-SW02 Gi0/1-2 | LACP Po1 - Po1 | 20, 99 |
| DANANG-LOG-RTR01 Gi0/2 | DANANG-LOG-SW01 Gi0/0 | Trunk | 30, 50, 99 |
| HCMC-EDGE-RTR01 Gi0/4 | HCMC-ZTNA-GW01 eth0 | Routed DMZ port | — |

> **Note on loopbacks for L2 switches and hosts:** the plan assigns Loopback0 `/32`s to `HCMC-ACC-SW01/02`, `HANOI-RND-SW01/02`, `DANANG-LOG-SW01`, `HCMC-SRV01` and `HCMC-ZTNA-GW01`. Layer 2 switches and Linux hosts in the lab do not have these loopbacks configured; those columns are an addressing convention, not a live interface.

## Appendix B — Configuration Excerpts

> Only the *relevant* stanzas, with the hostname as a caption. Full configs go in the ZIP.

## Appendix C — Automation Code

The automation package is submitted in full under `Automation/` of the archive:
`inventory.yaml`, `auto_provision.py`, `deploy_baseline.yml`, `hosts.ini`, `tests/`
(15 tests: parsing/idempotency + mocked-device pipeline) and `README.md`.
Repository: https://github.com/PhanHaoLuong/comnet-asgn-2
