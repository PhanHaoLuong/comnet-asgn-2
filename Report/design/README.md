# A1 design pack (source documents)

Copied from A1's shared Drive folder on 2026-12-23. `TVI_topology_diagrams.drawio`
is unchanged. `TVI_IP_Plan.xlsx` was reconciled by C on 2026-12-23 (see "Errata
closed" below) so it matches the report (Ch.3) and the live lab conventions.

| File | What it is |
|---|---|
| `TVI_IP_Plan.xlsx` | 7 sheets: IPv4 Plan, IPv6 Plan, Link Layer 3, Link Layer 2, Thiết bị (device inventory), Khối địa chỉ (pools), Plan 2030 |
| `TVI_topology_diagrams.drawio` | 3 pages: Fig 2.1 Logical topology, Fig 2.2 Physical and site topology, Fig 2.3 Traffic flows |

**Status:** canonical design reference. `Report/REPORT.md` Ch.2 and Ch.3 are the
English report conversion; figures are exported to `Report/figures/`:

| Figure | File | Size |
|---|---|---|
| Fig 2.1 logical | `Report/figures/fig2_1_logical.png` | 3169×2242 |
| Fig 2.2 physical | `Report/figures/fig2_2_physical.png` | 3166×2006 |
| Fig 2.3 flows | `Report/figures/fig2_3_flows.png` | 3166×2086 |

## Errata closed (2026-12-23, C)

- **DHCP pools** on IPv4 Plan: all six user VLANs now start at `.100` (was `.11`) —
  `.1–.99` reserved; matches the live leases (`10.20.16.100`, `10.30.28.100`, …).
- **VLAN 90 (CORE_OSPF_TRANSIT)** and **VLAN 999 (BLACKHOLE)** added below the
  IPv4 table as rows 13–14 (left outside the Excel table on purpose).
- **IPv6 Plan**: WireGuard `/64` (`2001:db8:10:200::/64`) added; note that user
  VLANs use SLAAC (EUI-64) and infrastructure is static.
- **Thiết bị**: row 19 `REMOTE-WORKER01` added (ZTNA test client, node 19 — not
  in A1's original list).
- **Plan 2030**: IoT row completed — 2030 need 25,000 (×2.5), current /18 short,
  expansion `10.30.64.0/18` + `10.30.128.0/18` → `10.30.64.0/17` = 32,766 hosts. Assumption stated.
- **Khối địa chỉ**: transit links used corrected 12 → 19.

## Open design questions (not C's call)

1. **Tu3** (Hanoi↔DaNang IPsec, `10.255.0.136/30`) is in the plan and Fig 2.1/2.3
   and is being built by B2 (iBGP only). If it is NOT built, remove it from the
   figures and the L3 sheet; F5 in Ch.6 then becomes a limitation.
2. **Address alignment**: B2's `HCMC-EDGE-RTR01` re-export must adopt the plan's
   tunnel subnets (`10.255.0.128/30`, `.132/30`, `.136/30`), IPsec endpoints
   (`203.0.113.3/.10/.18`), ZTNA static NAT (`10.10.70.11 ↔ 203.0.113.2`) and PAT
   pool (`.1/.9/.17`). Check with `python3 tools/audit_configs.py`.
3. **A1 review** of the Ch.2/Ch.3 team draft is a read-through for accuracy —
   no new A1 production is outstanding.
