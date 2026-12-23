# EVPN-VXLAN Data Center Fabric and WAN QoS

**Project:** TechViet Innovations — Advanced Enterprise Network Design & Implementation (Assignment 2)  
**Component directory:** `EVPN_VXLAN_QoS/`  
**Status:** Candidate configurations and static validation only; **not yet verified in a running vEOS emulator or the shared EVE-NG topology**.

> **Run it:** staged lab runbook with accept gates in [`BRINGUP.md`](BRINGUP.md) · QoS edge block and measurement procedure in [`QOS_PLAN.md`](QOS_PLAN.md) (probe: `tools/qos_probe.py`).

This directory contains the configuration design, topology metadata, validation script, and WAN QoS proposal for the **Data Center EVPN-VXLAN / QoS workstream**. Device startup-config candidates live in the repository's standard `Configurations/` tree; they are **not duplicated** here.

## 1. Repository locations

Run all examples from the **repository root** (`comnet-asgn-2/`):

```text
comnet-asgn-2/
├── Configurations/
│   └── HQ_Startup_Configs/
│       ├── HCMC-DC-SPINE01.cfg
│       ├── HCMC-DC-SPINE02.cfg
│       ├── HCMC-DC-LEAF01.cfg
│       └── HCMC-DC-LEAF02.cfg
├── EVPN_VXLAN_QoS/
│   ├── README.md                 # This guide
│   ├── topology.json             # Node, interface and IP metadata
│   ├── check_configs.py         # Static validation, no emulator needed
│   └── QOS_WAN_CANDIDATE.txt    # Review-only WAN QoS candidate
├── Automation/
├── Report/
└── TASKS.md
```

The team task labels (A1/A2/B1/B2/C) identify **people's responsibilities**, not directory names:

- **Data Center EVPN-VXLAN / QoS workstream (B1):** four candidate vEOS configurations, fabric verification, QoS proposal, figures and measurement evidence.
- **A1:** authoritative topology and IP plan; confirms host ports and primary SVI IPs chosen for the demo.
- **A2:** shared EVE-NG instance and vEOS image/version.
- **B2:** campus/WAN routing and `HCMC-EDGE-RTR01.cfg`; QoS changes to the edge **require B2 approval**.
- **C:** consolidates evidence and technical report.

## 2. Design summary

The data center uses a two-spine/two-leaf fabric:

| Device | Loopback0 | Role |
|---|---|---|
| `HCMC-DC-SPINE01` | `10.10.255.6/32` | OSPF underlay; EVPN route reflector |
| `HCMC-DC-SPINE02` | `10.10.255.7/32` | OSPF underlay; EVPN route reflector |
| `HCMC-DC-LEAF01` | `10.10.255.8/32` | VXLAN VTEP; campus handoff |
| `HCMC-DC-LEAF02` | `10.10.255.9/32` | VXLAN VTEP |

- **Underlay:** OSPF area 0 (including IPv4/IPv6 routed links).
- **Overlay:** iBGP EVPN, AS **65001**; both spines are route reflectors.
- **VXLAN mapping:** VLAN **100** ↔ VNI **10100** for `DC_SERVERS` (`10.10.100.0/24`).
- **Shared anycast gateway:** `10.10.100.1`; lab candidate shared MAC `02:00:00:00:01:00`.
- **Separate routing domain:** the campus/WAN plan uses AS **65000**. Do not confuse it with DC EVPN AS 65001.

### Underlay cabling / addressing

| Link | First endpoint | Second endpoint | IPv4 subnet |
|---|---|---|---|
| Spine 1 – Leaf 1 | SPINE01 Ethernet1 `10.255.0.21` | LEAF01 Ethernet1 `10.255.0.22` | `10.255.0.20/30` |
| Spine 1 – Leaf 2 | SPINE01 Ethernet2 `10.255.0.25` | LEAF02 Ethernet1 `10.255.0.26` | `10.255.0.24/30` |
| Spine 2 – Leaf 1 | SPINE02 Ethernet1 `10.255.0.29` | LEAF01 Ethernet2 `10.255.0.30` | `10.255.0.28/30` |
| Spine 2 – Leaf 2 | SPINE02 Ethernet2 `10.255.0.33` | LEAF02 Ethernet2 `10.255.0.34` | `10.255.0.32/30` |
| CORE01 – Leaf 1 | CORE01 Ethernet8 `10.255.0.9` | LEAF01 Ethernet3 `10.255.0.10` | `10.255.0.8/30` |
| CORE02 – Leaf 1 | CORE02 Ethernet8 `10.255.0.13` | LEAF01 Ethernet4 `10.255.0.14` | `10.255.0.12/30` |

Full IPv6 interface data is defined in `EVPN_VXLAN_QoS/topology.json` and each `.cfg`.

**Lab-only assumptions awaiting A1 approval:** `Ethernet5` for each test host; LEAF01 primary SVI `10.10.100.2/24` and LEAF02 `10.10.100.3/24`; test host addresses `10.10.100.11/24` and `10.10.100.12/24`. Both hosts use gateway `10.10.100.1`. Plan enough virtual interfaces: LEAF01 uses Ethernet1 through Ethernet5.

## 3. Static configuration validation

From the repository root, run:

```bash
python EVPN_VXLAN_QoS/check_configs.py
```

On Windows you can use `py -3.14` instead of `python`, provided that interpreter is installed.

This script reads `EVPN_VXLAN_QoS/topology.json` and the four candidate `.cfg` files in `Configurations/HQ_Startup_Configs/`. It checks link address pairs, loopback uniqueness, required OSPF/BGP/EVPN/VXLAN statements and consistency with the two campus core configurations.

**A passing static check does not mean** EOS accepts the CLI, OSPF neighbors form, BGP EVPN sessions establish, or traffic crosses VXLAN. Those must be tested in a lab.

## 4. Build a standalone fabric in EVE-NG or GNS3

1. Obtain a correctly licensed vEOS image from the team's lab custodian and confirm the image version with `show version`; verify EVPN/VXLAN support on that exact release.
2. Create four vEOS nodes (SPINE01/02, LEAF01/02). The team's planning assumption is approximately 2 GiB RAM each, subject to image needs.
3. Connect the four spine–leaf links as listed in Section 2; add one test host to Ethernet5 on each leaf.
4. Initially **leave campus CORE links disconnected**. Ensure routed Ethernet ports and loopbacks have the IPs in the corresponding `.cfg` file.
5. Apply the candidate configuration for each device from `Configurations/HQ_Startup_Configs/`. Check for syntax errors and verify accepted commands in `show running-config`; save only after review.
6. Test in stages: **OSPF underlay → BGP EVPN control plane → VXLAN data plane**. If a stage fails, troubleshoot before moving on.
7. After the standalone tests pass, coordinate with A2/B2 to connect LEAF01 Ethernet3/Ethernet4 to CORE01/CORE02 Ethernet8.

The candidate configurations set an underlay interface MTU of 1600 to allow VXLAN overhead. Validate effective MTU along every emulated path; do not assume that the emulator/bridge accepts this setting.

## 5. Verification commands and expected evidence

### A. OSPF underlay

Run on all four switches:

```text
show ip interface brief
show ip ospf neighbor
show ip route
show ipv6 route
```

Run on LEAF01:

```text
ping 10.10.255.9 source 10.10.255.8
ping 10.10.255.6 source 10.10.255.8
ping 10.10.255.7 source 10.10.255.8
```

**Accept when:** all four loopbacks are reachable; each spine sees both leaves, and each leaf sees both spines as OSPF neighbors.

### B. EVPN control plane

```text
show bgp evpn summary
show bgp evpn
```

**Accept when:** each spine sees two established EVPN sessions to the leaves, and each leaf sees two established EVPN sessions to the spines. Also inspect EVPN routes and RR configuration; `Established` alone is insufficient.

### C. VXLAN data plane

On both leaves:

```text
show interfaces Vxlan1
show vxlan vtep
show vxlan address-table
show mac address-table vlan 100
show bgp evpn route-type mac-ip
show ip virtual-router
show vxlan flood vtep
```

On the lab hosts (VPCS example; syntax may vary):

```text
Host-A> ip 10.10.100.11/24 10.10.100.1
Host-B> ip 10.10.100.12/24 10.10.100.1
Host-A> ping 10.10.100.12
Host-B> ping 10.10.100.11
```

**Accept when:** host-to-host ping succeeds across different leaves; remote MAC/VTEP entries and EVPN route information can be observed. A packet capture on a spine/leaf transit link should show **outer UDP port 4789** for VXLAN.

The candidate includes static ingress-replication flood VTEPs. If EVPN Type-3 routes already supply the needed BUM membership, verify that manual entries do not create duplicate replication; adjust for the image version.

### D. Campus integration and failure tests

After connecting the campus:

```text
show ip ospf neighbor
show ip route 10.10.100.0/24
show ip route 10.10.255.9/32
```

Verify a controlled campus test host can reach DC hosts. Temporarily disable one spine–leaf link and measure traffic disruption/recovery, then restore it. **Do not claim campus/DC border redundancy:** both campus connections currently terminate on LEAF01, so LEAF01 is a single failure point for the handoff.

Save command outputs, ping results, packet captures and measured time/delay as evidence under `Report/evidence/`. Use descriptive filenames such as `ch4_evpn_ospf_neighbors.png`, `ch4_evpn_remote_mac.png`, and `ch5_qos_policy_counters.png`.

## 6. WAN QoS proposal — review before integration

The file [`QOS_WAN_CANDIDATE.txt`](QOS_WAN_CANDIDATE.txt) is a **proposal**, not a verified or automatically applied router configuration. It includes Cisco IOS class-maps/policy-maps with Voice EF/46 and Video AF41/34, plus a sample low-latency queue for VoIP.

**Do not modify `Configurations/HQ_Startup_Configs/HCMC-EDGE-RTR01.cfg` without B2 coordination.** First agree on interface direction, trusted marking boundary, WAN link bandwidth and bottleneck/shaping parameters. The example WAN egress ports are GigabitEthernet0/0 (ISP-A) and GigabitEthernet0/1 (ISP-B); verify on the actual topology.

QoS acceptance requires more than increasing class counters:

- Confirm classified DSCP values and policy attachment with `show policy-map interface`.
- Generate controlled voice-like UDP traffic and competing bulk traffic.
- Compare measured delay, jitter and packet loss **with and without** QoS using the same traffic profile.
- For IPsec-encapsulated traffic, confirm what DSCP value appears on the outer packets before drawing conclusions.

## 7. Limits and reporting rules

- Static validation checks file content, **not real vEOS feature support**.
- No verified OSPF adjacency, EVPN session, VXLAN host forwarding or QoS measurement was included in these starter files.
- Image versions, test-host port mapping and primary SVI addresses require confirmation.
- A1's IP plan and topology drawings are separate source documents; use them as the authoritative design when resolving conflicts.
- Never commit real credentials or unlicensed vendor VM images.
- Never invent packet loss, convergence time, throughput, latency or jitter results for the final report.

## 8. Reference material

- [Arista EVPN-VXLAN lab](https://labguides.testdrive.arista.com/2025.3/data_center/l2_evpn/)
- [Arista EOS VXLAN configuration](https://www.arista.com/en/um-eos/eos-vxlan-configuration)
- [Arista EOS EVPN overview](https://www.arista.com/en/um-eos/eos-evpn-overview)
