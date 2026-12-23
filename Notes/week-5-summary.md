# Week 5 Summary — SD-WAN Failover, Convergence Tests & Report Lock

## Key Terms (Plain English)
- **IP SLA:** A tiny automatic ping test built into the router. Here, `HCMC-EDGE-RTR01` pings `8.8.8.8` every 5 seconds out of `ISP-A` to make sure the internet path is actually alive (not just "cable plugged in").
- **Track Object (`track 1`):** A simple UP/DOWN light switch connected to IP SLA. If the pings fail for 2 seconds, the switch flips `Down`. When pings work again for 5 seconds, it flips back `Up`.
- **PBR (Policy-Based Routing):** A custom rule that tells the router "send internet traffic to `ISP-A` while `track 1` is `Up`, otherwise send it straight to `ISP-B`."
- **PBR-before-NAT:** Cisco routers always check PBR rules *before* translating private IPs to public IPs (NAT). That is why PBR is placed on the **inside (LAN-facing)** ports (`Gi0/2`, `Gi0/3`, `Gi0/4`) rather than the outside WAN port.
- **VRRP Failover & Preemption:** When `SW01` loses VLAN 10, `SW02` notices after ~3.6 seconds and takes over as Master for `10.10.10.1`. When `SW01` comes back, `preempt` hands the Master role back to `SW01` automatically.
- **Tunnel Fallback:** Normally Hanoi talks directly to Da Nang over `Tu2` (1 hop). If `Tu2` drops, traffic automatically detours through HQ (`Tu1` → `Tu1`, 2 hops).

---

## Why the Project Needed Week 5
1. **Beat "silent" ISP outages:** Regular BGP catches a dead cable, but misses a broken upstream ISP. IP SLA + PBR catches both and shifts traffic in **under 10 seconds** (required by the demo!).
2. **Prove every claim with real timestamps:** Criterion 6 docks marks for saying "failover works" without before/after outputs and real recovery times.
3. **Lock Chapter 4 before Week 6:** Teammate **C** needs your measured timings in `Table 4.1` to assemble the final PDF and rehearse the 15-minute live demo.

---

## What Week 5 Built & Measured
- **Configured IP SLA + Track + PBR** on `HCMC-EDGE-RTR01` (`Gi0/0` `ISP-A` primary `198.51.100.2`, `Gi0/1` `ISP-B` backup `192.0.2.2`, applied pre-NAT on `Gi0/2`, `Gi0/3`, `Gi0/4`).
- **Recorded real lab failover times** and filled them into **`Table 4.1`** in `Report/REPORT.md`:
  - **`ISP-A` down (`E4.9` / `E6.5`):** **3.2 seconds** (`09:06:50.749` BGP down → `09:06:53.971` `track 1` Down); traceroute shifted cleanly from `198.51.100.2` (`AS 65100`) to `192.0.2.2` (`AS 65200`).
  - **VRRP master down (`E6.4`):** **~3.6 seconds** default down interval; `SW02` promoted VLAN 10 to `Master`, then cleanly stepped back to `Backup` once `SW01` recovered.
  - **Direct IPsec tunnel down (`E6.6`):** OSPF neighbor dropped in **~2 seconds** (`10:23:12` → `10:23:14`), shifting Hanoi→Da Nang from 1-hop (`10.255.0.138`) to 2-hop via HQ (`10.255.1.1` → `10.255.1.6`). *(iBGP hold timer expired at ~175 s.)*
- **Updated `Report/evidence/INDEX.md`** — marked **`E4.9`**, **`E6.4`**, **`E6.5`**, and **`E6.6`** as **`☑` Accepted**.

---

## What Is Left Before Week 6 Submission
1. Import your Week 4 screenshots from your other machine (**`E4.8`**, **`E5.1`**, **`E5.2`**) + grab **`E6.1`** (`show ip route` on all 3 edge routers).
2. Export clean final `show running-config` files (secrets redacted as `<REDACTED-STRONG-SECRET>`) for all 7 devices into `Configurations/`.
3. Rehearse your two 2-minute live demo slots with **C** (`4–6 min` BGP/IPsec check; `8–10 min` `ISP-A` shutdown & PBR failover).
