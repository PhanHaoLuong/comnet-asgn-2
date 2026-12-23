# Week 1 Summary — Prep, IP Validation & Router Baselines

## Key Terms (Plain English)
- **Baseline config:** A starter setup file given to every router before adding fancy routing features (name, login rules, SSH, clock sync).
- **IP plan / VLSM:** A spreadsheet assigning non-overlapping address ranges to every office, VLAN, and link so devices do not collide.
- **Subnet / Prefix (`/24`, `/30`, `/32`, `/127`):** A way of saying how big an address block is. Smaller number = bigger block (`/24` ≈ 254 hosts, `/30` = 2 usable link ends, `/32` = 1 single loopback address).
- **Loopback (`Loopback0`):** A virtual interface that never goes down as long as the router is on. Used as the router's stable ID.
- **SSHv2:** An encrypted way to log into a router remotely (replaces insecure Telnet).
- **NTP:** A protocol that keeps all devices on the exact same clock so logs match up during troubleshooting.
- **eBGP / AS number:** BGP is the routing protocol used to talk to internet providers (ISPs). An **AS (Autonomous System)** number is like a company's postal code on the internet (`65000` = TVI, `65100` = ISP-A, `65200` = ISP-B).
- **`no keepalive`:** A setting needed on virtual Cisco `vIOS` routers in EVE-NG so point-to-point links do not falsely flap down.
- **EVE-NG:** The network simulator where all 18 virtual routers, switches, and servers run.

---

## Why the Project Needed Week 1
1. **Prevent address conflicts:** Every later task (OSPF, BGP, DHCP, automation) depends on A1's IP plan. If two routers get overlapping IPs, nothing routes properly.
2. **Match automation rules from day one:** Teammate **C**'s Python/Ansible scripts connect over SSH. Setting up uniform usernames, SSHv2, and password rules early avoids rewriting configs later.
3. **Get the shared lab ready:** Without EVE-NG, the right VM images, and cabled links, nobody can actually boot and test their configs.

---

## What Week 1 Built
- **Validated `TVI IP Plan.xlsx`** by mapping out real interface, loopback, and transit addresses for all 5 Cisco `vIOS` routers (`HCMC-EDGE-RTR01`, `HANOI-RND-RTR01`, `DANANG-LOG-RTR01`, `ISP-A-RTR01`, `ISP-B-RTR01`) with zero overlaps.
- **Built 5 starter config files** in `Configurations/` following C's `SSH_BASELINE.md` (SSHv2, login lockout, `service password-encryption`, `no ip source-route`, `no ip http server`, `no keepalive` on vIOS links, NTP pointing to `10.10.99.10`, and placeholder secrets so real passwords stay out of Git).
- **Prepped eBGP peering** offline for `AS 65000` (TVI) talking to `AS 65100` (ISP-A) and `AS 65200` (ISP-B).
- **Lab Custodian setup:** Installed EVE-NG `6.2.0-4`, imported all 4 device images (`vios-159-3.M6`, `viosl2-high_iron`, `veos-4.29.2F`, `ubuntu-20.04`), placed and cabled all **18 nodes (26 links)**, and prepared Tailscale access for teammates.

---

## How It Works
Think of Week 1 as **pouring the concrete foundation before building the house**:
1. Every router gets a unique name, a safe way to log in (SSHv2 + lockout), a synchronized clock (NTP), and an unchanging ID (`Loopback0`).
2. Each physical link gets its own tiny point-to-point subnet (`/30` for IPv4, `/127` for IPv6) so two neighboring devices can always find each other.
3. Real passwords are replaced with `<REDACTED-STRONG-SECRET>` in Git so the repo stays safe while the running lab uses real credentials.
4. Once EVE-NG boots the 18 wired nodes, Week 2 can immediately turn on routing and redundancy without fighting broken cables or bad IPs.
