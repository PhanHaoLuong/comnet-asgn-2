# TVI Project — Team Brief

**Read this first. Ten minutes.** This is the assignment rewritten so it makes sense.
The original PDF is 25 pages, contradicts itself in three places, and contains content
from a different assignment. Everything you need is here.

Supporting docs: `PLAN.md` (device list, RAM budget, weekly schedule, definitions of done)
and `Report/REPORT.md` (report skeleton, chapter by chapter).
Repo: `Automation/` (script + inventory), `ztna/` (ZTNA proof-of-principle), `Configurations/`
(device configs), `Report/evidence/INDEX.md` (the 24 screenshots every chapter needs).

---

## 1. The job

**TechViet Innovations (TVI)** is a Vietnamese tech-and-logistics company on a flat, outdated
network that suffers broadcast storms, latency, and a single security perimeter. We are the
network architects hired to replace it.

Three sites:

| Site | Users | What matters there |
|---|---|---|
| HCMC — HQ | 2,000+ | Data centre, executives, finance. Security and uptime. |
| Hanoi — R&D | 1,500+ | AI labs. Massive server-to-server bandwidth. |
| Da Nang — Logistics | 500+, 10,000 IoT | Warehouse robots and scanners. Millisecond latency. |

We design the network, build it in a simulator, prove it works, and hand in a report.
**We are not configuring real hardware.** Everything runs in EVE-NG on one 32 GB machine.

---

## 2. What we hand in — three things, nothing else

1. **Report (PDF)** — 7 chapters, ~20–25 pages, TOC and page numbers.
2. **Configs** — the startup-config of every router and switch, plus the automation code.
3. **Live demo (15 min)** — show end-to-end ping, kill a link and show it recover, run the
   automation script live.

---

## 3. How we're graded

Two separate scores. Both matter.

**A. Build quality — 10 steps, 1.0 mark each.** Design doc, IP plan, L2, FHRP/DHCP, OSPF,
BGP/WAN, security, QoS, automation, testing.

**B. The report — 7 criteria, weighted.** This is the bigger and more mechanical score:

| Criterion | Weight | What it really means |
|---|---|---|
| Executive summary | 10% | Explain the business problem without jargon |
| Architecture & diagrams | 15% | Correct, legible, every link labelled |
| IP schema | 15% | Arithmetic is right, no overlaps, IPv6 included |
| Core infrastructure rationale | 20% | **Justify each protocol against TVI's numbers** |
| Security, QoS, automation | 15% | Policies enforced by config, script has error handling |
| Testing & failover | 15% | Screenshots, not the words "it works" |
| Formatting | 10% | TOC, page numbers, readable English |

The 20% chapter is where most marks are won or lost. "We used OSPF because it is standard"
scores 60%. "We used multi-area OSPF so Da Nang's 2,000 daily DHCP leases never trigger an
SPF run in the HQ backbone" scores 90%.

---

## 4. What we're building (decided — don't relitigate)

**19 nodes on one EVE-NG host.** Architecture, site by site:

- **HQ campus** — 2 Arista core switches (real SVIs, redundant gateway via VRRP, bundled
  LACP links), 2 access switches, 4 VLANs of users.
- **HQ data centre** — 4 Arista switches in spine-leaf, running EVPN-VXLAN. Isolated pod.
- **WAN** — each site has an edge router. Two ISPs at HQ. OSPF inside each site,
  BGP to the ISPs, IPsec tunnels between sites.
- **Branches** — Hanoi and Da Nang: one router, one or two access switches, DHCP relayed
  back to HQ.
- **Services** — one Linux box at HQ does DHCP, DNS, and runs the automation script.
- **Automation** — Python pushes VLANs and baseline config, backs up every device, logs errors.

Built vs. written-about:

| Really built and proven | Written about only |
|---|---|
| VLANs, LACP, STP, VRRP, DHCP relay | Wireless controller (CAPWAP) |
| OSPFv3, eBGP, IPsec, NAT, ACLs | Real SD-WAN product (vManage) |
| QoS marking and queuing | Real SASE/ZTNA cloud service |
| EVPN-VXLAN fabric | 10/40 Gbps throughput, 99.99% uptime |
| Python automation | Fabric at production scale |

---

## 5. What the spec says vs. what it means

| The PDF says | It actually means |
|---|---|
| "10/40 Gbps backbone, 99.99% uptime" | A design target. Prove the *mechanism* (bundled links, redundant paths), not the number. |
| "Spine-and-leaf EVPN-VXLAN data centre fabric" | A 4-switch pod at HQ only. Not the whole campus. |
| "SD-WAN with dual-ISP and MPLS underlays" | Two ISPs, encrypted tunnels, automatic failover. **No MPLS** — it isn't simulatable. |
| "ZTNA and SASE for a hybrid workforce" | A design chapter, plus a WireGuard gateway to prove the principle. |
| "WLC integrated via CAPWAP" | Write one paragraph. Don't build it. It's worth zero marks. |
| "10-step implementation process" | Each step is a build mark. The report is graded separately. |
| "Required Submission Content: client and server scripts, packet structures, sequence diagrams, deadlocks" | **Ignore entirely.** Copied from a socket-programming assignment. |

---

## 6. Who does what — and what to do first

| Code | Track | You own | Your first three actions |
|---|---|---|---|
| **A1** | Foundation | IP plan (IPv4 + IPv6), both topology diagrams | 1. Build the IPv4 subnet table from the transit `/30` pool outward. 2. Add the IPv6 `/48`-per-site hierarchy. 3. Draw the logical topology from the device list in `PLAN.md`. |
| **A2** | Foundation + **lab custodian** | The 32 GB host, topology build, VLAN/LACP/STP/VRRP/DHCP relay | 1. Shrink the Windows partition, install the **EVE-NG 6.2 ISO** to the free space. 2. Import vIOS, vIOS-L2, vEOS images. 3. Verify 19 nodes boot, then cable the topology with the team. |
| **B1** | Transport | EVPN-VXLAN fabric, QoS | 1. Get vEOS 4.29/4.30 qcow2. 2. Build a 4-node fabric **standalone on a 16 GB laptop** — it doesn't need the shared host. 3. Get a VXLAN tunnel up and a MAC learned over the overlay. |
| **B2** | Transport | OSPFv3, eBGP, IPsec, NAT, ACLs | 1. Configure site routers with addressing from A1's sheet. 2. Get OSPF adjacency between the two HQ core routers. 3. Then branch OSPF, then dual-ISP BGP. |
| **C** | Assurance | Automation (Python + Ansible), evidence, report assembly, demo script | 1. **Baseline is in `Automation/`** — read its README. 2. Verify SSH to the first node from SRV01. 3. `--dry-run`, then real run, capture E5.6. |

**Dependency order:** A1's IP plan unblocks everyone. A2's host unblocks the lab.
Nothing else is a hard block — B1 can work entirely independently.

**If you don't want your role, say so in week 1.** Swapping in week 4 costs everyone.

---

## 7. Five rules

1. **Git is the truth, not the running lab.** The lab host is disposable; commit configs.
2. **No screenshot, no claim.** Every sentence in the report needs a capture filed as
   `Report/evidence/E<chapter>.<n>_<what>_<device>.png` — the slot list is
   `Report/evidence/INDEX.md`.
3. **Don't paste the spec's starter code.** It isn't idempotent and it misses required
   features. Identical code across groups triggers a plagiarism review.
4. **One owner per artifact.** A reviewer is named. Co-authors mean nobody finishes.
5. **Two people in the lab at a time, maximum.** A2 publishes slots. Coordinate, don't collide.

---

## 8. Jargon you'll meet

| Term | Plain English |
|---|---|
| VLSM | Slicing a subnet into differently-sized pieces so you don't waste addresses |
| VLAN | A virtual switch inside a switch; keeps groups apart |
| LACP / EtherChannel | Gluing several cables into one fat logical link |
| STP | Loop prevention; switches vote for a "root" and block redundant paths |
| VRRP / HSRP | Two routers or switches share one virtual gateway IP; one takes over if the other dies |
| OSPF | Routing protocol *inside* a company |
| BGP | Routing protocol *between* companies and ISPs |
| IPsec | Encrypting traffic between two sites over the internet |
| NAT / PAT | Hiding many private addresses behind one public address |
| EVPN-VXLAN | Wrapping network frames inside IP packets so a "flat" network spans many switches |
| DSCP | A 6-bit tag on each packet saying how urgent it is; QoS acts on it |
| IaC | Configuring devices from code instead of typing into each one |
