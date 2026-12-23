# TVI Project — Total Summary (Track B2 + Lab Custodian)

Plain-English recap of everything built, tested, captured, and documented across **Weeks 1–5**, plus what to say during the **15-minute live demo**.

---

## 1. Your Roles
- **B2 (Transport — Routing & WAN):** Own core/site L3 routing (`OSPFv2/v3`), dual-ISP `eBGP`, `IPsec` tunnels + `iBGP`, `NAT/PAT` + static NAT, edge ACLs, `IP SLA` + `PBR` failover, and **Chapter 4** of the report (**20%** weight — highest-weighted chapter).
- **Lab Custodian (taken over from A2):** Built and hosted the **18-node EVE-NG `6.2.0-4`** lab on the 32 GB machine, uploaded all 4 images, wired all 26 links, shared Tailscale access, and kept backups/snapshots.

---

## 2. Week-by-Week Progress

| Week | What You Did | Status |
|---|---|---|
| **Week 1** | Validated `TVI IP Plan.xlsx` (zero IP overlaps across your 5 `vIOS` routers); wrote baseline + `eBGP` prep configs matching C's `SSH_BASELINE.md`; built the 18-node EVE-NG lab & Tailscale access. | ✅ Done |
| **Week 2** | Built `HCMC-CORE-SW01/02` (Arista `vEOS`: SVIs, VRRP, `OSPFv2/v3` Area 0), `HCMC-EDGE-RTR01` (OSPF + dual-ISP `eBGP`), branch ROAS + OSPF (`Area 1` Hanoi, `Area 2` Da Nang), and `ISP-A/B-RTR01` (`8.8.8.8/32`). | ✅ Done |
| **Week 3** | Tuned OSPF costs (`10` primary `SW01`, `100` backup `SW02`) and ABR summaries (`area 1/2 range` IPv4 + IPv6); configured inter-core `Po10` so all SVIs came up; drafted **§4.3**, **§4.4**, and **§4.6** (`Table 4.1`); captured `E4.3`, `E4.5`, `E4.6`, `E4.7`. | ✅ Done |
| **Week 4** | Completed **IPsec IKEv2** tunnels (`Tu1`/`Tu2`, direct `Hanoi ↔ Da Nang`), `iBGP 65000`, **NAT/PAT** overload + static NAT (`10.10.70.11 ↔ 203.0.113.2`), and edge ACLs *(done on secondary machine — import `E4.8`, `E5.1`, `E5.2`)*. | ✅ Built *(import screenshots)* |
| **Week 5** | Built **IP SLA + Track + PBR** failover on `HCMC-EDGE-RTR01` (applied pre-NAT on `Gi0/2–4`); measured all 3 failover tests live (`E4.9`/`E6.5`, `E6.4`, `E6.6`); filled real timings into `Table 4.1`; exported & sanitised all 7 `.cfg` files (**20 secrets redacted**). | ✅ Done |

---

## 3. All 7 Sanitised Startup Configs (`Configurations/`)
All formatted uniformly, ending with `end`, **0 leftover secrets** (replaced with `<REDACTED-STRONG-SECRET>`):
- `HQ_Startup_Configs/` → `HCMC-CORE-SW01.cfg`, `HCMC-CORE-SW02.cfg`, `HCMC-EDGE-RTR01.cfg`
- `Hanoi_Startup_Configs/` → `HANOI-RND-RTR01.cfg`
- `DaNang_Startup_Configs/` → `DANANG-LOG-RTR01.cfg`
- `Transit_Startup_Configs/` → `ISP-A-RTR01.cfg`, `ISP-B-RTR01.cfg`

---

## 4. Measured Failover Numbers (Say These Out Loud!)
| Scenario | What Happened | Measured Time | Evidence |
|---|---|---|---|
| **VRRP Master Down (`SW01` VLAN 10)** | `SW02` promoted to `Master`; auto-preempted back to `Backup` when `SW01` returned | **~3.6 s** | `E6.4` ☑ |
| **`ISP-A` Down (`Gi0/0`)** | `track 1` flipped `Up → Down`; traceroute shifted from `198.51.100.2` (`AS 65100`) to `192.0.2.2` (`AS 65200`) | **3.2 s** | `E4.9` / `E6.5` ☑ |
| **Direct IPsec Down (`Tu2` Hanoi↔Da Nang)** | OSPF dropped neighbor; path shifted from 1-hop (`10.255.0.138`) to 2-hop via HQ (`10.255.1.1 → 10.255.1.6`) | **~2 s** OSPF drop *(~175 s iBGP hold)* | `E6.6` ☑ |

---

## 5. Evidence Checklist (`Report/evidence/`)
- **Accepted (`☑`):** `E4.3` (4 PNGs), `E4.5`, `E4.6`, `E4.7`, `E4.9` (2 PNGs), `E6.4` (2 PNGs), `E6.5`, `E6.6` (2 PNGs) — **13 accepted screenshots**.
- **Still to drop in:** `E4.8` (`show crypto ipsec sa`), `E5.1` (ACL Guest→Corp block), `E5.2` (ACL hit counters), `E6.1` (`show ip route` on all 3 edges).

---

## 6. Your 15-Minute Live Demo Cheat Sheet
- **Minute 4–6 (BGP & IPsec):**
  ```ios
  show ip bgp summary
  show crypto ipsec sa
  ```
- **Minute 8–10 (Failover 2 — `ISP-A` Shutdown & PBR):**
  1. Show `traceroute 8.8.8.8 source GigabitEthernet0/4` → **`198.51.100.2` (`ISP-A`)**
  2. Run `interface GigabitEthernet0/0` → `shutdown`
  3. Wait ~4 s → `show track 1` (**Down**) + `traceroute 8.8.8.8 source GigabitEthernet0/4` → **`192.0.2.2` (`ISP-B`)**
  4. Say: *"Failover completed in **3.2 seconds** — well under the 3-minute spec limit."*
  5. Restore with `no shutdown`.

---

## 7. Final 3 Things Before Submission
1. Import **`E4.8`**, **`E5.1`**, **`E5.2`**, and **`E6.1`** into `Report/evidence/` and update `INDEX.md`.
2. Export one final clean **`.zip` backup** of `TVI_Enterprise` from EVE-NG.
3. Commit & push everything so **C** can assemble the final PDF and run two 15-minute rehearsals.
