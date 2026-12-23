# Evidence index

Every slot below is referenced by number in `Report/REPORT.md`. A claim with
no capture is deleted at assembly.

**Naming:** `<Slot>_<what>_<device>.png` inside this directory, e.g.
`E4.7_bgp_summary_HCMC-EDGE-RTR01.png`.

**Capture rule:** terminal must show the device prompt, the command, and the
output in one frame. Crop out unrelated windows. Do not edit the text.

---

| Slot | What to capture | Device | Owner | Status |
|---|---|---|---|---|
| E4.1 | `show spanning-tree root` per instance | HCMC-ACC-SW01, HCMC-CORE-SW01 | A2 | ☐ |
| E4.2 | `show etherchannel summary` all bundles `SU` | HCMC-CORE-SW01, HCMC-ACC-SW01 | A2 | ☐ |
| E4.3 | `show vrrp` master / backup | HCMC-CORE-SW01 + SW02 | B2 | ☑ |
| E4.4 | Branch client obtains address via relay | HANOI-RND-SW01 | A2 | ☐ |
| E4.5 | `show ip ospf neighbor` all adjacencies Full | HCMC-CORE-SW01 | B2 | ☑ |
| E4.6 | `show ip route ospf` preferred next-hop | HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.7 | `show ip bgp summary` both ISPs Established | HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.8 | `show crypto ipsec sa` tunnel UP, counters | HCMC-EDGE-RTR01 | B2 | ☐ |
| E4.9 | traceroute before/after `shutdown` ISP-A | HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.10 | `show vxlan vtep` + `show vxlan address-table` | HCMC-DC-LEAF01 | B1 | ☐ |
| E5.1 | ACL applied + blocked ping guest -> corporate | HCMC-EDGE-RTR01 | B2 | ☐ |
| E5.2 | `show ip access-list` hit counters incrementing | HCMC-EDGE-RTR01 | B2 | ☐ |
| E5.3 | Port-security violation on a test port + recovery | HCMC-ACC-SW01 | A2 | ☐ |
| E5.4 | `ztna/verify.sh` output (8 PASS), plus `sudo wg show` | REMOTE-WORKER01 (`ztna/`) | C | ☐ |
| E5.5 | `show policy-map interface` counters + jitter under load | HCMC-EDGE-RTR01 | B1 | ☐ |
| E5.6 | Automation run 1 (changes) vs run 2 (no changes) | SRV01 terminal | C | ☐ |
| E5.7 | `logs/automation.log` success + timeout line | HCMC-SRV01 | C | ☐ |
| E5.8 | `ls backups/` with timestamped files | HCMC-SRV01 | C | ☐ |
| E6.1 | `show ip route` on each site edge | all 3 edge routers | B2 | ☐ |
| E6.2 | End-to-end traceroute HQ -> Hanoi, HQ -> Da Nang | HCMC-SRV01 | C | ☐ |
| E6.3 | HQ core link down: `shutdown` + recovered | HCMC-CORE-SW01 | A2 | ☐ |
| E6.4 | VRRP master down: `shutdown` + recovered | HCMC-CORE-SW01 + SW02 | B2 | ☑ |
| E6.5 | ISP-A down: traceroute before/after (PBR) | HCMC-EDGE-RTR01 | B2 | ☑ |
| E6.6 | IPsec tunnel down: traffic falls back to HQ transit | HANOI-RND-RTR01 | B2 | ☑ |

---

## Status key

- ☐ not captured
- ◐ captured, needs redo (paste illegible, wrong device, cut output)
- ☑ captured and accepted

## Who updates this

The **owner** captures; **C** marks status at each evidence pass (weeks 3 and 5).
If a slot cannot be produced, tell C early - the report changes instead of
being submitted with a dead claim.
