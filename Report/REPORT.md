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

**Weight 15% · Owner: A1 · Target: 4 pages incl. 2 diagrams**

> **Purpose:** prove the design is a real, buildable, redundant topology — not a drawing.
> Criterion 2 grades legibility and correct L2/L3 demarcation above prose.

### 2.1 Design Principles

- Three-tier HQ (core / distribution / access) collapsed where user density allows; two-tier branches.
- Every L2 domain has two paths; every L3 next-hop has two candidates.
- Trust boundaries drawn explicitly: corporate / IoT / guest / management / internet edge.

### 2.2 Logical Topology

> **[FIGURE 2.1]** Draw.io, exported at 2× scale, PNG.
> Must label: every device hostname, every inter-device link with its subnet, VLAN IDs on
> access/trunk links, and the ISP demarcation points. Use standard Cisco/Arista iconography.

### 2.3 Physical / Site Topology

> **[FIGURE 2.2]** HQ rack-level view + branch views. Show the DC fabric as an isolated pod
> off the HQ core, and mark which links are fibre vs. WAN.

### 2.4 Traffic Flows

- North–south: branch → ISP → SaaS, **without** HQ backhaul (this is the SD-WAN payoff).
- East–west: Hanoi AI lab → HCMC private cloud, over the IPsec overlay.
- Management: out-of-band VLAN 99 reachable from the automation node only.

> **[FIGURE 2.3]** Annotated flow diagram with the three paths colour-coded.

### 2.5 Demarcation & Vendor Boundaries

- ISP handoff point, public /29 per site, CE vs. PE responsibility split.

---

# 3. IP Addressing Schema (IPv4/IPv6)

**Weight 15% · Owner: A1 · Target: 4 pages, mostly tables**

> **Purpose:** show VLSM was *calculated*, not guessed, and that the plan survives 10k endpoints
> without waste. This is the most mechanically gradable chapter — get the arithmetic right.

### 3.1 IPv4 Allocation Strategy

- Private block split per site, then per function. State the block and the reason.
- Point-to-point links: `/30` from a dedicated transit pool, numbered `.1`/`.2` by convention
  (lower device ID = lower address). Document the convention once.
- Loopbacks: `/32` from a per-site loopback pool, contiguous with the device ID.

> **[TABLE 3.1]** Master IPv4 plan: site | function | VLAN | subnet | mask | usable range | gateway | device.
> Must include the *justification column* — "VLSM because 2,000 users need /21 not /24".

### 3.2 Growth & Waste Analysis

- Show the arithmetic for the three largest domains (HQ exec, Hanoi R&D, Da Nang IoT).
- State the spare capacity left per site for the 2030 target.

### 3.3 IPv6 Hierarchical Design

- `/48` per site from a documented global prefix; `/64` per VLAN; `/127` on transit links.
- State the interface-ID convention (EUI-64 vs. static) and why.

> **[TABLE 3.2]** IPv6 plan at the same granularity as 3.1.

### 3.4 Address Management

- DHCP scope ownership, reservations for infrastructure, relay targets per branch.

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
- `Tu2` (`10.255.0.136/30`): **Hanoi ↔ Da Nang** (direct branch-to-branch path avoiding HQ hairpinning).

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
| **Direct IPsec tunnel down (`Hanoi↔DaNang`, `Tu2`)** | Interface/OSPF down (fast) + iBGP hold timer | **~2 s** OSPF drop (`10:23:12` → `10:23:14`); ~175 s iBGP hold expiry (`10:26:07`) | Branch-to-branch traffic falls back from 1-hop (`10.255.0.138`) to 2-hop via HQ (`10.255.1.1` → `10.255.1.6`) | `E6.6` |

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

**Weight 15% · Owner: C · Target: 5 pages**

> **Purpose:** evidence, not assertion. Every claim gets a command output. Criterion 6
> explicitly docks for "it works" without proof, and the instructor cross-checks this
> chapter against the live demo.

### 6.1 Test Methodology

- Test matrix: what was tested, from where, expected vs. observed.

> **[TABLE 6.1]** Test ID | Objective | Command | Expected | Observed | Pass.

### 6.2 Connectivity Matrix

> **[TABLE 6.2]** Source site/VLAN × destination site/VLAN, with pass/fail per cell.

### 6.3 Routing Verification

> **[EVIDENCE 6.1]** `show ip route` on each site edge.
> **[EVIDENCE 6.2]** End-to-end `traceroute` HQ → Hanoi and HQ → Da Nang.

### 6.4 Failover Scenarios

For each: what was broken, what should happen, what was observed, how long it took.

1. **HQ core link down** — LACP member failure, no traffic loss.
2. **VRRP master down** — backup takes over, preemption behaviour.
3. **ISP-A down** — PBR/IP SLA re-routes via ISP-B.
4. **IPsec tunnel down** — traffic falls back to HQ transit.

> **[EVIDENCE 6.3–6.6]** One capture pair per scenario: `shutdown` + recovered state,
> with timestamps visible to prove convergence time.

### 6.5 Known Limitations

- What is simulated vs. production (throughput, WLC, SASE, fabric scale).
- Being explicit here is graded positively; hiding it is graded as a mismatch.

---

# 7. Conclusion

**Weight: part of Criterion 7 · Owner: C · Target: 0.5 page**

- Restate the four bets from Ch.1 and confirm each was delivered and verified.
- One paragraph on what the team would do next given another six weeks.

---

## Appendix A — Device Inventory and Interface Map

> Every device: hostname | model/image | mgmt IP | interfaces | connected to | subnet.

## Appendix B — Configuration Excerpts

> Only the *relevant* stanzas, with the hostname as a caption. Full configs go in the ZIP.

## Appendix C — Automation Code

> `inventory.yaml`, `auto_provision.py`, `deploy_baseline.yml`, plus the README run instructions.
> Link to the private GitHub repo here.
