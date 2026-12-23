# Week 3 Summary — OSPF Costs, Route Summaries & Underlay Report

## Key Terms (Plain English)
- **OSPF Cost:** A "score" put on each cable. Lower score wins. Think of it like road tolls — traffic takes the cheap road first and only uses the expensive road if the cheap one breaks.
- **Primary vs. Backup Path:** Setting `cost 10` on `SW01` links and `cost 100` on `SW02` links makes traffic use `SW01` normally and switch to `SW02` automatically if `SW01` goes down.
- **Point-to-Point (`network point-to-point`):** Tells OSPF "there are only 2 routers on this cable, no one else." This skips the slow election step (DR/BDR) so links come up faster.
- **ABR (Area Border Router):** The router sitting right between Area 0 (HQ) and the branch areas (Area 1 Hanoi, Area 2 Da Nang). For TVI, that is `HCMC-EDGE-RTR01`.
- **Route Summarisation (`area range`):** Instead of telling HQ every single branch VLAN one by one, the ABR packs them into one big label (like saying "everything in `10.20.x.x` is Hanoi"). Smaller table = faster routers.
- **LSA / SPF Run:** An **LSA** is a small update message routers send when a link changes. An **SPF run** is when a router redraws its map after hearing an update. Keeping branch churn inside its own area stops HQ from redrawing its map all day.
- **Evidence Slot (`E4.x`):** A numbered screenshot saved in `Report/evidence/` to prove a claim in the report. Rule: no screenshot, no claim.

---

## Why the Project Needed Week 3
1. **Stop traffic from bouncing unpredictably:** On default virtual links, `SW01` and `SW02` both had the exact same OSPF cost (`11` in the earlier screenshot), so traffic could split randomly instead of cleanly preferring `SW01` first.
2. **Protect HQ from Da Nang's IoT noise:** Da Nang has 10,000 IoT devices and lots of DHCP renewals. Summarising branches at the ABR keeps HQ's routing table tiny and stable.
3. **Write the report while details are fresh:** Chapter 4 is worth **20%** of the report grade — the biggest score in the whole project.

---

## What Week 3 Built
- **Updated OSPF costs (IPv4 + IPv6)** in the repo startup configs (`HQ_Startup_Configs/`):
  - `HCMC-CORE-SW01` (`Et7`, `Et8`, `Vlan90`) → **`cost 10`** (primary).
  - `HCMC-CORE-SW02` (`Et7`, `Et8`) → **`cost 100`** (backup); `Vlan90` stays **`cost 10`**.
  - `HCMC-EDGE-RTR01` (`Gi0/2` toward `SW01` → **`cost 10`**, `Gi0/3` toward `SW02` → **`cost 100`**).
- **Added ABR route summaries** on `HCMC-EDGE-RTR01`:
  - IPv4: `area 1 range 10.20.0.0 255.255.0.0` (Hanoi) and `area 2 range 10.30.0.0 255.255.0.0` (Da Nang).
  - IPv6: `area 1 range 2001:db8:20::/48` and `area 2 range 2001:db8:30::/48`.
- **Merged & wrote Chapter 4 report sections** in `Report/REPORT.md`:
  - **§4.3** Underlay Routing (OSPFv3) — clean client-ready draft justifying multi-area, costs, and passive interfaces.
  - **§4.4** Overlay Routing (BGP) & WAN Edge — dual-ISP eBGP, IPsec vs. MPLS, 2030 scaling, and PBR-before-NAT.
  - **§4.6** Convergence Summary (`Table 4.1`) — ready for measured failover times from Chapter 6 tests.
- **Renamed and checked evidence captures** in `Report/evidence/`:
  - `E4.7_bgp_summary_HCMC-EDGE-RTR01.png` — ✅ Accepted (`ISP-A` and `ISP-B` both Established, `ping 8.8.8.8` 5/5).
  - `E4.6_ospf_route_HCMC-EDGE-RTR01.png` — ◐ Needs re-capture after applying `cost 10/100` in the live lab (current screenshot still shows equal cost `[110/11]` on both paths).

---

## How It Works
Think of Week 3 as **adding lane markers and highway signs** to the roads we built in Week 2:
1. Every road to `SW01` gets a low toll (`cost 10`), and every road to `SW02` gets a high toll (`cost 100`). Normal traffic always takes `SW01`; if `SW01` breaks, traffic switches straight to `SW02`.
2. When Hanoi and Da Nang connect through the encrypted tunnels, `HCMC-EDGE-RTR01` acts like a postcode sorter — it tells HQ only one summary address per branch (`10.20.0.0/16` and `10.30.0.0/16`).
3. Once your friend finishes using EVE-NG, paste the `cost 10/100` and `area range` lines onto the live devices, run `write memory`, and re-capture `E4.3` (`show vrrp`), `E4.5` (`show ip ospf neighbor`), and `E4.6` (`show ip route ospf`).
