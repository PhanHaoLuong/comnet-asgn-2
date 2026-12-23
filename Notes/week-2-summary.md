# Week 2 Summary — Core Gateways, Multi-Site OSPF & Dual-ISP eBGP

## Key Terms (Plain English)
- **VLAN:** A virtual network that splits one physical switch into separate isolated groups (e.g., Finance, Guest, IoT, Management).
- **SVI (Switch Virtual Interface):** A router interface built *inside* a switch for a VLAN (like `interface Vlan10`). It acts as the default gateway for devices in that VLAN.
- **VRRP (Virtual Router Redundancy Protocol):** Lets two switches share one fake "virtual gateway" IP (like `.1`). If the main switch dies, the backup takes over automatically. (We use VRRP instead of HSRP because the HQ core uses Arista switches, and HSRP is Cisco-only.)
- **Priority & Preempt:** Higher priority wins the active/Master role (`110` beats `100`). `preempt` means when the main switch comes back online, it takes its Master job back automatically.
- **ROAS (Router-on-a-Stick):** Splitting one physical cable between a branch router and switch into sub-interfaces (`Gi0/2.20`, `Gi0/2.30`, etc.), one per VLAN.
- **OSPFv2 / OSPFv3:** The routing protocol used *inside* TVI to learn internal networks automatically. `v2` handles IPv4; `v3` handles IPv6.
- **OSPF Area (0, 1, 2):** Dividing OSPF into zones so constant changes in one branch (like Da Nang IoT devices) do not force every HQ switch to recalculate its map.
- **Passive interface:** Tells OSPF "advertise this subnet, but do not send Hello messages or form neighbors here." Used on user VLANs for safety and less noise.
- **DHCP relay (`ip helper-address`):** Lets a branch router forward a user's "give me an IP" request straight to the single central DHCP server (`10.10.99.10`) at HQ.
- **Dual-ISP eBGP & Local Preference:** Connecting HQ to two internet providers (`ISP-A` and `ISP-B`). `local-preference 200` on `ISP-A` vs `100` on `ISP-B` makes TVI prefer `ISP-A` for outbound traffic when both are healthy.
- **`Null0` anchor route:** A fake route pointing to the "trash bin" that keeps a router advertising its public IP block (`203.0.113.0/29`) in BGP even if no single interface owns the whole block.

---

## Why the Project Needed Week 2
1. **Eliminate single points of failure at HQ:** If a single core switch crashed on a flat network, every HQ user would lose their gateway. VRRP keeps the gateway alive.
2. **Make internal sites routable (dual-stack):** Both IPv4 and IPv6 needed automatic internal routing so HQ, Hanoi, and Da Nang know their own subnets and can reach the central HQ server (`10.10.99.10`).
3. **Give TVI redundant internet access:** Connecting to both `ISP-A` and `ISP-B` over eBGP is the prerequisite for Week 4's IPsec tunnels and Week 5's automatic SD-WAN failover.

---

## What Week 2 Built
- **HQ Core (`HCMC-CORE-SW01` & `SW02`, Arista `vEOS`):**
  - Created VLANs `10` (Exec/Finance), `40` (Guest), `60` (HQ Staff), `90` (Inter-core transit), and `99` (Management).
  - Configured SVIs with VRRP virtual gateways (`.1`), DHCP relay (`10.10.99.10`), and OSPFv2/v3 in **Area 0**.
  - Set `SW01` as VRRP Master (`priority 110`) for VLANs `10/40/99` and `SW02` as Master for VLAN `60` so both switches share the load.
  - Configured routed point-to-point links to `HCMC-EDGE-RTR01` (`Et7`), `HCMC-DC-LEAF01` (`Et8`), and inter-core `Vlan90` (`cost 10`).
- **HQ Edge (`HCMC-EDGE-RTR01`, Cisco `vIOS`):**
  - Brought up OSPFv2/v3 **Area 0** neighbors with both core switches.
  - Brought up eBGP peering (`AS 65000`) with `ISP-A-RTR01` (`AS 65100`, `local-preference 200`) and `ISP-B-RTR01` (`AS 65200`, `local-preference 100`), advertising `203.0.113.0/29`.
- **Branches (`HANOI-RND-RTR01` & `DANANG-LOG-RTR01`):**
  - Set up ROAS sub-interfaces for branch VLANs (`20/99` in Hanoi, `30/50/99` in Da Nang) with DHCP relay to `10.10.99.10`.
  - Enabled OSPFv2/v3 locally (**Area 1** for Hanoi, **Area 2** for Da Nang) with `passive-interface default`.
  - Prepped dual-ISP eBGP peering advertising each branch's public `/29` (`203.0.113.8/29` and `203.0.113.16/29`).
- **ISP Simulation (`ISP-A-RTR01` & `ISP-B-RTR01`):**
  - Verified eBGP sessions and reachability to the simulated internet target `8.8.8.8`.

---

## How It Works
1. **User gets a reliable gateway:** An HQ user sends traffic to their VRRP virtual IP (`.1`). Whichever core switch has the higher priority answers; if it dies, the other switch takes over the `.1` IP automatically.
2. **Packets navigate HQ safely:** `SW01`, `SW02`, and `HCMC-EDGE-RTR01` exchange internal IPv4 and IPv6 routes over OSPFv2/v3 Area 0. Only real transit links (`Vlan90`, `Et7`, `Et8`, `Gi0/2`, `Gi0/3`) talk OSPF; user VLANs stay passive so end-user devices cannot mess with routing.
3. **Branches prepare for HQ connection:** Hanoi (Area 1) and Da Nang (Area 2) route all their local VLANs and advertise their public `/29` blocks to the ISPs. *(Right now the branches are reachable over the simulated internet; Week 4's IPsec/GRE tunnels will stitch Areas 1 and 2 directly into HQ's `HCMC-EDGE-RTR01` ABR.)*
4. **Traffic leaves via the preferred ISP:** `HCMC-EDGE-RTR01` learns routes from both `ISP-A` and `ISP-B`, tags `ISP-A` with `local-preference 200` and `ISP-B` with `100`, and sends outbound traffic out `ISP-A` unless it fails.
