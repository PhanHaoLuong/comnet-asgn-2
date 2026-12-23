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
| E4.1 | `show spanning-tree root` per instance | HCMC-ACC-SW01, HCMC-CORE-SW01 | A2 | ◐ |
| E4.2 | `show etherchannel summary` all bundles `SU` | HCMC-CORE-SW01, HCMC-ACC-SW01 | A2 | ◐ |
| E4.3 | `show vrrp` master / backup | HCMC-CORE-SW01 + SW02 | B2 | ☑ |
| E4.4 | Branch client obtains address via relay | HANOI-RND-SW01 | A2 | ☐ |
| E4.5 | `show ip ospf neighbor` all adjacencies Full | HCMC-CORE-SW01, HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.6 | `show ip route ospf` preferred next-hop | HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.7 | `show ip bgp summary` both ISPs Established | HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.8 | `show crypto ipsec sa` tunnel UP, counters | HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.9 | traceroute before/after `shutdown` ISP-A | HCMC-EDGE-RTR01 | B2 | ☑ |
| E4.10 | `show vxlan vtep` + `show vxlan address-table` | HCMC-DC-LEAF01 | B1 | ☐ |
| E5.1 | ACL applied + blocked ping guest -> corporate | HCMC-CORE-SW01, HCMC-EDGE-RTR01 | B2 | ☑ |
| E5.2 | `show ip access-list` hit counters incrementing | HCMC-EDGE-RTR01 | B2 | ☑ |
| E5.3 | Port-security violation on a test port + recovery | HCMC-ACC-SW01 | A2 | ◐ |
| E5.4 | `ztna/verify.sh` output (8 PASS), plus `sudo wg show` | REMOTE-WORKER01 (`ztna/`) | C | ☐ |
| E5.5 | `show policy-map interface` counters + jitter under load | HCMC-EDGE-RTR01 | B1 | ☐ |
| E5.6 | Automation run 1 (changes) vs run 2 (no changes) | SRV01 terminal | C | ☐ |
| E5.7 | `logs/automation.log` success + timeout line | HCMC-SRV01 | C | ☐ |
| E5.8 | `ls backups/` with timestamped files | HCMC-SRV01 | C | ☐ |
| E6.1 | `show ip route` on each site edge | all 3 edge routers | B2 | ☑ |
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

---

## Captured so far — Dec 22 bundle (A2 branch `feat/hq-acc-configs-and-evidence`)

Bundled multi-command shots, kept in their original filenames. Map to slots as
follows; "◐" in the table means *captured, needs redo* for the reason listed.

| File | Covers | Caveat |
|---|---|---|
| `Shot1_topology_full_lab_EVE-NG.png` | lab topology — source for Fig 2.1/2.2, not a numbered slot | 877×812; too low-res for print — A1's Draw.io diagram must replace it |
| `E4.1-E4.2_vlans_trunks_lacp_mstp_HCMC-ACC-SW01.png` | E4.1, E4.2 (ACC-SW01): VLANs, trunks, LACP `Po1/Po2`, MSTP region | good; covers only ACC-SW01, not root/port roles |
| `E4.1-E4.3_lacp_mstp_vrrp_lldp_HCMC-CORE-SW01.png` | E4.1, E4.2, E4.3 (CORE-SW01): LACP, MSTP, VRRP, LLDP | `Vl60` Master on SW01 (design: SW02 prio 110); `Vl90` missing from `show ip interface brief` → check core-core OSPF; `Po12(D)` because ACC-SW02 off |
| `E4.5_E4.7_ospf_bgp_summary_HCMC-EDGE-RTR01.png` | E4.5, E4.7 (EDGE): OSPF neighbors, BGP summary, BGP routes | only edge↔core OSPF (no core↔core adjacency / no Hanoi–DaNang adjacency); Da Nang iBGP `Idle` (powered off) |
| `E4.8_ikev2_ipsec_sa_HCMC-EDGE-RTR01.png` | E4.8 (EDGE): IKEv2 SA + IPsec SA for Tunnel1 | Tunnel2 `IN-NEG` — Da Nang was powered off; re-shoot with all nodes up |
| `E5.3_portsec_dhcpsnoop_dai_HCMC-ACC-SW01.png` | E5.3: port-security, DHCP snooping, DAI status | shows configuration, `0` violations/drops — no deliberate violation event yet |
| `Shot5_ssh_acl_rsa_hardening_HCMC-ACC-SW01.png` | hardening (supports §5.2): SSHv2, `MGMT-SSH-ONLY` hits, 2048-bit RSA | note: config still has `ip http server` — fix or re-word |
| `Shot6_static_ip_ssh_login_HCMC-SRV01.png` | SRV01 static IP + live SSH to ACC-SW01 (`10.10.99.103`) | proves SSH works; note OpenSSH legacy KEX flags |
| `evidence_guide_shots_1_to_8.md` | A2's capture notes / verified output values | keep with evidence; useful for Ch.4/6 wording |

**Not yet captured:** E4.4, E4.6, E4.9, E4.10, E5.1, E5.2, E5.4, E5.5, E5.6–5.8,
E6.1–E6.6. See `STATUS.md` §4 for the exact sequence.
