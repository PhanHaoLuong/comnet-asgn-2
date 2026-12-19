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

**Weight 10% · Owner: C · Target: 1 page · No diagrams**

> **Purpose:** translate three business problems into three technical decisions.
> Written for a CFO, not an engineer. No protocol names in the first paragraph.

Must state, in this order:

- TVI's three commercial pressures: hybrid workforce, AI/IoT data growth, latency-sensitive logistics.
- What the legacy flat hub-and-spoke costs them in business terms (broadcast storms → warehouse downtime;
  backhauled cloud traffic → engineer productivity loss; flat perimeter → single breach = full exposure).
- The four architectural bets and what each buys: spine-leaf EVPN for scale, dual-ISP SD-WAN for
  uptime and direct cloud egress, micro-segmentation for breach containment, IaC for provisioning speed.
- The headline numbers: 99.99% target, 4,000 users / 10,000 IoT endpoints today, 10,000+ users by 2030.

**Do not** include CLI, VLAN IDs, or subnet masks here.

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

- Single-area vs. multi-area, and the area boundaries chosen.
- Metric manipulation to prefer the primary core path.
- Passive interfaces on all user subnets — and why this matters at TVI's churn rate.

> **[EVIDENCE 4.5]** `show ip ospf neighbor` full adjacency at all three sites.
> **[EVIDENCE 4.6]** `show ip route ospf` showing the expected next-hop preference.

### 4.4 Overlay Routing (BGP) and WAN Edge

- eBGP to two ISPs: AS numbering, what is advertised, local-preference for primary egress.
- iBGP/IPsec overlay between HQ and branches: why IPsec and not MPLS at this budget.
- Route summarisation at branch edges — connect it to the 2030 table-size target.
- **SD-WAN implementation:** IP SLA tracking + PBR path selection; what happens when ISP-A dies.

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

- One table: failure | detected by | reconverges in | user impact. This table is what
  Criterion 6 is actually looking for.

---

# 5. Security, QoS & Automation Strategy

**Weight 15% · Owner: C (QoS: B1) · Target: 5 pages**

> **Purpose:** show defence is layered and *enforced by config*, and that automation is real
> code with error handling — not a screenshot of a script that ran once.

### 5.1 Segmentation & Micro-segmentation

- Zone model: corporate / IoT / guest / management / DC. What may talk to what, and why.
- Guest: internet only, no RFC1918 reachability. IoT: no lateral movement to corporate.
- ACL logic explained **as intent**, then the config excerpt.

> **[EVIDENCE 5.1]** ACL applied, plus a blocked ping from guest → corporate.
> **[EVIDENCE 5.2]** `show ip access-list` with hit counters incrementing.

### 5.2 Layer 2 Hardening

- Port-security violation mode and why; DHCP snooping trust boundaries; DAI.
- Disabled insecure protocols (Telnet, HTTP, SNMPv1/v2c).

> **[EVIDENCE 5.3]** Port-security violation on a test port, and the recovery.

### 5.3 Remote Access (ZTNA)

- Why perimeter VPN fails for a hybrid workforce; identity-first access model.
- The lab proof: WireGuard gateway + per-role policy. Label it a proof-of-principle,
  not a production SASE deployment.
- What production would add: device posture, continuous verification, CASB.

> **[EVIDENCE 5.4]** Authenticated remote client reaching one permitted resource and
> being refused another.

### 5.4 QoS

- Classification at the trust boundary (access edge), not at the WAN edge.
- DSCP scheme: EF voice, AF41 video, AF31 signalling, CS1 scavenger. Justify each.
- Queuing/LLQ and bandwidth allocation per class on the WAN interface.
- **Proof:** voice survives congestion while a bulk transfer runs.

> **[EVIDENCE 5.5]** `show policy-map interface` with class counters, and a before/after
> comparison of voice latency/jitter under load.

### 5.5 Automation (IaC)

- Architecture: inventory → connect → capture → configure → verify → log.
- What was hardened over the spec's starter code: **idempotency**, pre/post
  `show ip interface brief`, timestamped backups, exception handling for timeout/auth failures,
  no plaintext credentials (`getpass` / env vars).
- Error-handling matrix: failure mode → detected → logged → operator sees what.
- Ansible appendix: what the playbook does differently and why both exist.

> **[EVIDENCE 5.6]** First run (changes applied) vs. second run (no changes) — this pair
> *is* the idempotency proof.
> **[EVIDENCE 5.7]** `automation.log` showing a successful run and a deliberate timeout.
> **[EVIDENCE 5.8]** `/backups/` listing with timestamps.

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
