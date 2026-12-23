# A1 design pack (source documents)

Copied from A1's shared Drive folder on 2026-12-23, unmodified.

| File | What it is |
|---|---|
| `TVI_IP_Plan.xlsx` | 7 sheets: IPv4 Plan, IPv6 Plan, Link Layer 3, Link Layer 2, Thiết bị (device inventory), Khối địa chỉ (pools), Plan 2030 |
| `TVI_topology_diagrams.drawio` | 3 pages: Fig 2.1 Logical topology, Fig 2.2 Physical and site topology, Fig 2.3 Traffic flows |

**Status:** this is the canonical design reference. Everything else (configs,
report chapters, automation inventory, ZTNA docs) is being aligned to it.
`Report/REPORT.md` Ch.2 and Ch.3 are the English report conversion of these files.

## Still to do on this pack

1. ~~Export the three drawio pages to `Report/figures/`~~ — **done 2026-12-23** with draw.io desktop 33.0.6 CLI, 2× scale + 10 px border:
   `fig2_1_logical.png` (3169×2242), `fig2_2_physical.png` (3166×2006), `fig2_3_flows.png` (3166×2086).
2. Complete the open cells: DHCP ranges for HQ_STAFF/GUEST/RND/LOGISTICS/IOT
   (only EXEC_FINANCE has one), the 2030 IoT forecast row, and the IPv6
   host-address convention.
3. Add rows/notes for VLAN 90 (core transit) and VLAN 999 (blackhole) in the
   master IPv4 table; fix the "12 of 64 transit links used" count (19 are used);
   add an IPv6 `/64` for the WireGuard segment; add REMOTE-WORKER01 to the
   device inventory.
4. Confirm the deltas listed in `STATUS.md` §7 before the report is final.
