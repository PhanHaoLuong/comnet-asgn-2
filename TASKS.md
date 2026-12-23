# TVI Project — Deliverables & Technical Breakdown

Companion to `BRIEF.md` (what/why) and `PLAN.md` (schedule, RAM budget).
This file is the **engineering** view: exactly what we hand in, how the network works,
and what each person builds. Reference sections as `D1.2`, `T2.4`, `P3.A2`.

---

# PART 1 — DELIVERABLES

## D1.1 Submission package

```
TVI_Project_GroupXX/
├── Report/
│   └── TVI_Technical_Explanation_Report.pdf
├── Configurations/
│   ├── HQ_Startup_Configs/          # 9 files
│   ├── Hanoi_Startup_Configs/       # 3 files
│   ├── DaNang_Startup_Configs/      # 2 files
│   └── Transit_Startup_Configs/     # 2 ISP files
├── Automation/
│   ├── inventory.yaml
│   ├── auto_provision.py
│   ├── deploy_baseline.yml          # appendix
│   ├── README.md
│   ├── backups/                     # <hostname>_<UTC-timestamp>.cfg
│   └── logs/automation.log
├── ztna/                            # §5.3 proof-of-principle (extra evidence)
│   ├── roles.conf
│   ├── setup_ztna.sh
│   └── verify.sh
└── README.md                        # repo root: what this is, how to run
```

`README.md` is not in the spec's list but the grading note on "operational documentation"
makes it worth 20 minutes. It must state: node count, image versions, how to boot the lab,
how to run the automation, and where the evidence lives.

## D1.2 The report — exact content inventory

Target **20–25 pages** excluding appendix. Every figure and table below is mandatory;
adding more is how you lose Criterion 7.

| Item | Type | Owner | Content |
|---|---|---|---|
| Fig 2.1 | Diagram | A1 | Logical topology: all 18 devices, link subnets, VLANs, AS numbers, trust zones |
| Fig 2.2 | Diagram | A1 | Physical/site view: rack-level HQ, branch views, DC fabric as isolated pod |
| Fig 2.3 | Diagram | A1 | Three annotated traffic flows: branch→SaaS, Hanoi→HQ DC, automation→mgmt |
| Fig 4.1 | Diagram | B1 | EVPN-VXLAN: underlay, VTEPs, VNI mapping, anycast gateway |
| Fig 6.1 | Diagram | C | Failover timeline: detection → reconvergence → restored, one bar per scenario |
| Tab 3.1 | Table | A1 | IPv4 master plan: site, function, VLAN, subnet, usable range, gateway, justification |
| Tab 3.2 | Table | A1 | IPv6 plan at the same granularity |
| Tab 3.3 | Table | A1 | Growth/waste analysis: three largest domains + 2030 headroom |
| Tab 4.1 | Table | B2 | Convergence matrix: failure, detection method, time, user impact |
| Tab 6.1 | Table | C | Test matrix: ID, objective, command, expected, observed, pass/fail |
| Tab 6.2 | Table | C | Connectivity matrix: source VLAN × destination VLAN |

Evidence: **24 numbered captures** (slotted in `Report/REPORT.md` and tracked in
`Report/evidence/INDEX.md` as `[EVIDENCE 4.7]` etc.).
Filename convention `Report/evidence/E4.7_<what>_<device>.png`.
A claim without a capture is deleted at assembly, not softened.

## D1.3 Configuration files

One file per device, named `<hostname>.cfg`, containing the output of
`show running-config` (write it yourself from the terminal, don't paste a diff).
Devices: 9 HQ, 3 Hanoi, 2 Da Nang, 2 ISP = 16 (the two Ubuntu boxes are excluded;
their config lives in `Automation/` and the report appendix).

Must include `service password-encryption` and no plaintext `enable secret` in the file —
use a documented placeholder so the marker sees you know the issue.

## D1.4 Automation package — graded 50/30/20

| Criterion | What earns it |
|---|---|
| **Execution (50%)** | Runs against 16 live devices, no manual intervention, exits 0 |
| **Error handling & idempotency (30%)** | Dead node → logged, loop continues, summary at end. Second run changes nothing. |
| **Code quality (20%)** | Modular functions, comments, rotating log, zero hardcoded secrets |

Required behaviours — all four, not three:

1. `inventory.yaml` externalised: hostname, IP, `device_type`, SSH port.
2. Credentials via `getpass` or env var. **No plaintext password anywhere.**
3. Per device: back up `show running-config` → capture `show ip interface brief` →
   create only *missing* VLANs → verify → write memory.
4. Backups as `backups/<hostname>_<UTC>.cfg`; all outcomes to `logs/automation.log`.

## D1.5 Live demo — 15 minutes

| Min | What | Who |
|---|---|---|
| 0–2 | Scenario + diagram walkthrough | A1 |
| 2–4 | Connectivity matrix: ping/trace across all three sites | C |
| 4–6 | `show ip bgp summary`, `show crypto ipsec sa` up | B2 |
| 6–8 | **Failover 1:** shutdown HQ core link — gateway survives | A2 |
| 8–10 | **Failover 2:** shutdown ISP-A — traffic re-routes via PBR | B2 |
| 10–12 | Run automation; run it again and show "no change" | C |
| 12–14 | Voice under load: `show policy-map interface` counters | B1 |
| 14–15 | Limitations, then stop talking | C |

The spec requires convergence in **under 3 minutes**. Ours should be under 10 seconds;
say the number out loud.

---

# PART 2 — HOW THE NETWORK WORKS

## T2.1 Nodes and images

| # | Hostname | Image | RAM | Role |
|---|---|---|---|---|
| 1–2 | HCMC-CORE-SW01/02 | vEOS | 2 GB | L3 core: SVIs, VRRP, LACP, OSPF ABR |
| 3–4 | HCMC-ACC-SW01/02 | vIOS-L2 | 1 GB | Access: VLANs, MSTP, port-security |
| 5 | HCMC-EDGE-RTR01 | vIOS | 512 MB | eBGP ×2, NAT, IPsec, PBR |
| 6–7 | HCMC-DC-SPINE01/02 | vEOS | 2 GB | EVPN route reflectors |
| 8–9 | HCMC-DC-LEAF01/02 | vEOS | 2 GB | VTEP, anycast gateway |
| 10 | HCMC-SRV01 | Ubuntu | 1 GB | DHCP, DNS, Netmiko control node |
| 11 | HCMC-ZTNA-GW01 | Ubuntu | 512 MB | WireGuard gateway |
| 12 | HANOI-RND-RTR01 | vIOS | 512 MB | Branch edge, IPsec, DHCP relay |
| 13–14 | HANOI-RND-SW01/02 | vIOS-L2 | 1 GB | Access |
| 15 | DANANG-LOG-RTR01 | vIOS | 512 MB | Branch edge |
| 16 | DANANG-LOG-SW01 | vIOS-L2 | 1 GB | Access (IoT + scanners) |
| 17–18 | ISP-A/B-RTR01 | vIOS | 256 MB | Transit, one loopback each |
| 19 | REMOTE-WORKER01 | Ubuntu | 512 MB | ZTNA test client on the ISP-A public /29 |

**Why mixed images:** vIOS-L2 gives you the Cisco L2 feature set the rubric names
(port-security, DHCP snooping, DAI) but cannot route. vEOS gives real SVIs, VRRP, LACP and
VXLAN but has no HSRP. Neither image alone satisfies the spec; the split is a deliberate,
documented trade-off — write that sentence in Ch.4.

## T2.2 Addressing

> **Synced with A1's plan** (`Report/design/TVI_IP_Plan.xlsx`). Report-ready tables live in
> `Report/REPORT.md` Ch.3 and Appendix A — this is a summary only.

| Pool | Block | Use |
|---|---|---|
| HQ | `10.10.0.0/16` | HCMC campus + DC |
| Hanoi | `10.20.0.0/16` | R&D campus |
| Da Nang | `10.30.0.0/16` | Logistics + IoT |
| Transit | `10.255.0.0/24` | `/30` per point-to-point link or tunnel (19 of 64 used) |
| Loopbacks | `10.<site>.255.0/24` | `/32` per routing device, last octet = device number |
| Remote workers | `10.10.200.0/24` | WireGuard clients (`exec` .2, `rnd` .3, `contractor` .4) |
| Public | `203.0.113.0/29` HQ · `.8/29` Hanoi · `.16/29` Da Nang | PAT `.1/.9/.17`; ZTNA `.2`; IPsec `.3/.10/.18` |
| IPv6 | `2001:db8:10::/48` · `:20::` · `:30::` · `:255::` | `/64` per VLAN, `/127` per link, `/128` loopbacks |

VLANs and segments as built (Ch.3 Table 3.1):

| VLAN | Name | Site | Subnet | Size | Why |
|---|---|---|---|---|---|
| 10 | EXEC_FINANCE | HQ | `10.10.10.0/23` | 510 | 400 users; /24 only 254 |
| 60 | HQ_STAFF | HQ | `10.10.16.0/21` | 2,046 | 1,600 staff; /22 only 1,022 |
| 40 | GUEST | HQ | `10.10.40.0/23` | 510 | variable visitors |
| 99 | MANAGEMENT | all | `10.<site>.99.0/24` | 254 | static only |
| 100 | DC_SERVERS | HQ | `10.10.100.0/24` | 254 | anycast gateway, VNI 10100 |
| — | DMZ_ZTNA | HQ | `10.10.70.0/28` | 14 | routed `Gi0/4` on edge, **not a VLAN** |
| 20 | RND_ENGINEERING | Hanoi | `10.20.16.0/21` | 2,046 | 1,500 users |
| 30 | LOGISTICS_OPS | Da Nang | `10.30.28.0/22` | 1,022 | 500 staff |
| 50 | IOT | Da Nang | `10.30.128.0/18` | 16,382 | 10k endpoints, 2030 growth |
| 90 | CORE_OSPF_TRANSIT | HQ | `10.255.0.16/30` | 2 | inter-core OSPF over Po10 |
| 999 | BLACKHOLE | all | — | — | unused ports, shutdown |

Convention: gateway `.1` (VRRP VIP at HQ; router at branches; anycast at DC), real core
addresses `.2/.3`, loops on Loopback0 for routing devices and VLAN 99 for L2 switches.
`[A1]` DHCP pool ranges beyond EXEC_FINANCE and the 2030 IoT forecast are still open.

## T2.3 Layer 2

- **Trunks:** explicit `switchport trunk allowed vlan` list, never `all`. Native VLAN 999.
- **LACP:** each access switch has `Po1` (2 links → CORE-SW01) and `Po2` (2 links → CORE-SW02).
  Cores also bundle their interconnect. All `mode active`, never static.
- **STP:** **MSTP on both vendors** — PVST+ does not interoperate cleanly with Arista's RSTP.
  Region `TVI-MST`, revision 1; `instance 1` = VLAN 10,20,30,40,90,99; `instance 2` = VLAN 50,60,100.
  CORE-SW01 root for instance 1, CORE-SW02 root for instance 2 (and VRRP master for VLAN 60)
  → per-instance load balancing.
- **Edge protection:** PortFast + BPDU Guard on all access ports.
- **Port-security:** max 1 MAC, sticky, violation `restrict`, on user ports only.
- **DHCP snooping:** trust only uplinks; rate-limit 10 pps on user ports.
- **DAI:** validate src-mac + ip, trust uplinks, `ip arp inspection limit`.
- **Unused ports:** VLAN 999 + `shutdown`. Non-negotiable — it's a checklist item.

## T2.4 Gateway redundancy and IP services

- VRRP groups 10, 40, 60, 99 on both cores' SVIs: VIP `.1`. CORE-SW01 priority 110 for
  VLAN 10/40/99 (master); CORE-SW02 priority 110 for VLAN 60 (master) and 100 elsewhere.
  Preempt on both sides, so recovery is automatic.
- **DHCP centralised at HCMC-SRV01** (ISC dhcpd — known from `/var/lib/dhcp/dhcpd.leases`).
  Branch SVIs carry
  `ip helper-address 10.10.99.10`; relayed requests arrive with the correct `giaddr`.
- DNS: SRV01 resolves internal names; forwarders point at ISP-A.
- NTP: SRV01 is stratum-2 for all devices — needed for accurate log timestamps in evidence.

## T2.5 Routing — OSPFv3

- **Areas:** 0 = HQ backbone (cores + edge + DC border), 1 = Hanoi, 2 = Da Nang.
  Multi-area is the justification: IoT churn in Da Nang must not trigger SPF in the HQ backbone.
- Dual-stack: OSPFv2 + OSPFv3 on every transit and loopback interface.
- Passive interfaces on all user SVIs; loopbacks advertised but passive.
- Cost: core interconnect bundle cost 10, backup path 100, branch links 100.
- **Summarisation:** cores are ABRs and emit `area 1 range` / `area 2 range` summaries, so the
  HQ table carries one prefix per branch, not one per VLAN. This is the "route summarisation
  at branch edges" checklist item.

## T2.6 WAN — BGP, IPsec, NAT, PBR

| Element | Design |
|---|---|
| AS numbers | TVI `65000`, ISP-A `65100`, ISP-B `65200` |
| eBGP | HCMC-EDGE-RTR01 peers with both ISPs; advertises its public `/29` only; each site advertises its own `/29` |
| Egress choice | `local-preference 200` via ISP-A, `100` via ISP-B |
| Overlay | IPsec IKEv2 (AES-256/SHA-256, PSK in a documented placeholder) HQ↔Hanoi (`Tu1` 10.255.0.128/30), HQ↔DaNang (`Tu2` 10.255.0.132/30), **`Tu3` Hanoi↔DaNang 10.255.0.136/30 per A1 plan** (not yet built — decide); **iBGP 65000 over the tunnels** with `next-hop-self`; OSPF runs over the tunnels too (areas 1 and 2) |
| NAT | PAT to the site's public address (plan: `.1/.9/.17`); static NAT for the ZTNA gateway; inter-site RFC1918 excluded from NAT |
| SD-WAN | **As built: dual-ISP eBGP with local-preference** (ISP-A preferred, ISP-B backup; failover when the session drops). IP SLA + PBR is *not* deployed — add only if time allows, or describe honestly as BGP active/standby |
| Edge ACL | `ACL_WAN_IN` inbound: deny RFC1918/bogons, permit IPsec/GRE/BGP/WireGuard/ICMP/established. Guest→internal needs SVI ACLs on the cores too (the edge ACL only sees traffic that reaches the edge) |

**If PBR is added:** it is evaluated before NAT translation. Put the `route-map` on the
LAN-facing interface and document it, or you will spend a day on a "NAT is broken" bug that
is actually a routing-order bug. This is a good sentence for Ch.4.

## T2.7 Data centre — EVPN-VXLAN

- **Underlay:** OSPF area 0 inside the pod, `/30` p2p links, loopback per device as VTEP source.
- **Overlay:** iBGP AS `65001`; spines are route reflectors for the leaves.
- **VNI mapping:** VLAN 100 → VNI 10100 (L2 VNI). Add a second VLAN/VNI pair for the
  east–west demonstration if time allows.
- **Anycast gateway:** identical SVI IP + MAC on both leaves.
- **Flooding: ingress replication, not multicast.** `flood vlan 100 vtep-list <ip> <ip>`.
  This removes the need for PIM and saves roughly a day — say so in Ch.4 as a deliberate
  lab-scale decision.
- **Border:** LEAF01 connects to CORE-SW01/02 to hand traffic to the campus (both links on one
  leaf — single-homed limitation, stated in Ch.6).
- Evidence: `show vxlan vtep`, `show vxlan address-table` (a MAC learned remotely),
  `show bgp evpn summary` (sessions Established).

## T2.8 Security

Zone model (write it as a table in Ch.5):

| Zone | May reach | Must not reach |
|---|---|---|
| CORP | Internet, DC servers, intra-site | — |
| IOT | LOG app servers, NTP/DNS | CORP, MGMT, Internet |
| GUEST | Internet only | Any RFC1918 |
| MGMT | All devices (from SRV01 only) | — |
| DC | CORP, other DC subnets per policy | GUEST, IOT |

- ACLs are stateful where possible (zone-based firewall on the edge) and stateless on SVIs.
- Hardening: SSHv2 only, Telnet/HTTP off, SNMPv3 or disabled, `login block-for`,
  `exec-timeout`, banner, `no ip source-route`.
- **ZTNA:** WireGuard on HCMC-ZTNA-GW01 (single NIC ens3 = 10.10.70.11/28, DMZ segment on
  edge Gi0/4 10.10.70.0/28), published to the internet as **203.0.113.2:51820** by the
  edge's static NAT (`ip nat inside source static 10.10.70.11 203.0.113.2`, public /29
  advertised by BGP; `ACL_WAN_IN` permits UDP 51820). One peer per role (`exec`, `rnd`,
  `contractor`), server-side `AllowedIPs` = tunnel IP/32 per peer, iptables FORWARD
  allow-list per role then `-i wg0 -j DROP`, MASQUERADE out ens3. Client is node 19
  REMOTE-WORKER01 on an ISP segment. Artifacts in `ztna/`; label it a proof-of-principle.

## T2.9 QoS

- **Trust boundary: the access edge.** Mark at ingress, never re-mark at the WAN edge.
- DSCP: Voice EF (46), Video AF41 (34), Signalling CS3 (24), Management CS2 (16),
  Bulk AF11 (10), default 0.
- On the WAN interface: LLQ `priority percent 30` for voice, `bandwidth remaining percent`
  for the rest — voice must never see the queue.
- Verify under load: saturate the link with a bulk transfer, then show voice jitter unchanged
  and `show policy-map interface` class counters. That pair of outputs *is* the evidence.
- Watch out: vIOS-L2 has limited `mls qos` support. If classification cannot be done on the
  access switch, mark at the edge router and document the limitation rather than faking it.

## T2.10 Automation flow

```
inventory.yaml ──► connect (SSH) ──► backup running-config
                                    └─► capture ip int brief
                                         └─► diff desired VLANs vs show vlan brief
                                              └─► configure only missing
                                                   └─► verify ──► log
```

Idempotency comes from **reading before writing** — parse `show vlan brief`, skip what exists.
That single design choice is worth most of the 30%.

---

# PART 3 — PER-PERSON TASKS

Effort: S ≈ half a day, M ≈ 1–2 days, L ≈ 3+ days.

## A1 — IP plan and diagrams

| # | Task | Effort | Done when |
|---|---|---|---|
| 1 | Complete IPv4 plan for all sites from `T2.2`; derive all `/30`s from the transit pool | M | B2 can configure two routers from the sheet with no conflict |
| 2 | IPv6 `/48` plan, `/64` per VLAN, `/127` transit | S | Same granularity as IPv4 |
| 3 | Loopback + device-ID convention, applied to all 16 network devices | S | Last octet matches device number |
| 4 | Fig 2.1 logical topology | L | Every link labelled with subnet + VLAN + AS |
| 5 | Fig 2.2 physical/site view | M | DC pod visibly isolated |
| 6 | Fig 2.3 traffic flows | M | Three flows, colour-coded |
| 7 | Write Ch.2 + Ch.3, including the waste/headroom table | L | Matches diagrams exactly |

## A2 — Lab custodian + Layer 2

| # | Task | Effort | Done when |
|---|---|---|---|
| 1 | Partition, install EVE-NG 6.2 ISO, import vIOS/vIOS-L2/vEOS | L | 19 nodes boot; images at the right RAM |
| 2 | Cable the topology with the whole team in one session | M | Matches Fig 2.1 |
| 3 | VLANs + explicit trunk lists on 5 access switches | M | `show vlan brief` correct on all |
| 4 | LACP `Po1`/`Po2`, verify `SU` on every member | M | `show etherchannel summary` clean |
| 5 | MSTP region on both vendors, per-instance roots | L | `show spanning-tree` shows the intended root per instance |
| 6 | Port-security, DHCP snooping, DAI, blackhole VLAN, BPDU Guard | L | One deliberate violation captured as evidence |
| 7 | DHCP/DNS on SRV01 + relay on all branch SVIs | M | A branch client gets a lease via relay |
| 8 | Snapshot before every multi-device change; publish lab slots | S/wk | Zero unexplained losses in week 6 |

## B1 — EVPN-VXLAN + QoS

| # | Task | Effort | Done when |
|---|---|---|---|
| 1 | Get vEOS images; build 4-node fabric **standalone on a laptop** | L | Fabric boots independent of the shared lab |
| 2 | DC underlay: OSPF on p2p links, loopbacks as VTEP source | M | All loopbacks reachable inside the pod |
| 3 | iBGP EVPN, spines as RRs, VNI 10100 | L | `show bgp evpn summary` all Established |
| 4 | Anycast gateway + ingress-replication flood list | M | `show vxlan address-table` shows a remote MAC |
| 5 | Border leaf to campus core | M | Ping from a campus VLAN to a DC server |
| 6 | QoS class-maps, marking, LLQ on WAN interfaces | L | Voice class counters increment under load |
| 7 | Fig 4.1 + QoS half of Ch.5 | M | Diagram matches running config |

## B2 — Routing and WAN

| # | Task | Effort | Done when |
|---|---|---|---|
| 1 | Core SVIs, VRRP, OSPFv2/v3 in area 0 | M | `show vrrp` shows master/backup, adjacency Full |
| 2 | Branch OSPF (areas 1/2), passive interfaces, costs | M | All site routes present |
| 3 | Area summarisation on the ABRs | M | HQ table has one prefix per branch |
| 4 | eBGP to both ISPs, local-preference, prefix advertisement | L | Both sessions Established, best path via ISP-A |
| 5 | IPsec HQ↔Hanoi, HQ↔DaNang + iBGP over tunnels | L | `show crypto ipsec sa` UP, counters incrementing |
| 6 | PAT overload + static NAT for ZTNA gateway | M | Internal host reaches the internet |
| 7 | Edge ACLs / zone policy | M | Guest cannot reach RFC1918 |
| 8 | IP SLA + PBR failover | M | Kill ISP-A, traceroute shifts in <10 s |
| 9 | Ch.4 + convergence matrix (Tab 4.1) | L | Every row has a capture |

## C — Automation, evidence, report

| # | Task | Effort | Done when |
|---|---|---|---|
| 1 | Repo skeleton, evidence naming rule, `.gitignore` for images | S | Everyone can commit without conflicts |
| 2 | SSH baseline (crypto key, user, vty) for every device | S | B2/A2 can log in to all 16 |
| 3 | `inventory.yaml` with all devices, no secrets | S | Script runs from it |
| 4 | `auto_provision.py`: backup, diff, idempotent VLANs, logging, exceptions | L | Second run reports "no change" |
| 5 | `deploy_baseline.yml` (Ansible appendix) | M | Runs against one device cleanly |
| 6 | Test matrix + connectivity matrix; run every failover | L | Tab 6.1/6.2 complete |
| 7 | Collect all ~20 evidence captures, reject unproven claims | M | No `[EVIDENCE]` slot left empty |
| 8 | Ch.1, security+automation in Ch.5, Ch.6, Ch.7; assemble PDF | L | TOC, page numbers, no orphan headings |
| 9 | Demo run sheet + two rehearsals | M | 15:00 on the clock, twice |

---

# PART 4 — SEQUENCING AND RISKS

**Hard dependencies:** A1's IP plan → everything. A2's host → any verification.
B1 is fully independent until task 5.

| Risk | Mitigation |
|---|---|
| EVE install eats the Windows partition | Manual partitioning, custodian only, backup password holder |
| Mixed-vendor STP misbehaves | MSTP with one region on both vendors; verify roots before adding VLANs |
| vIOS-L2 QoS gaps | Mark at the edge; document the limitation honestly |
| EVPN eats a week | Fabric is standalone and off the critical path; drop to 2 leaves + 1 spine if needed |
| Automation not idempotent at week 5 | Read-before-write from week 2; the second run is a demo item, not an afterthought |
| Report written in week 6 | Each owner writes their chapter as they build, in `REPORT.md`, not at the end |
