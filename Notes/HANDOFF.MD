
# Handoff to B2 — lead the close-out

> **To:** B2 — project lead and lab custodian (the owner of the 32 GB lab host) · **From:** C (PhanHaoLuong)
> **Date:** 2026-12-23 · **Repo:** https://github.com/PhanHaoLuong/comnet-asgn-2
> Read first: [`BRIEF.md`](BRIEF.md) (10 min) → this file. `git pull` before touching anything.

## 0. What you are taking on

You become the **lead + lab custodian** for the final stretch. The design, L2, routing, automation, ZTNA and report skeleton are already in the repo. What remains is: make the repository's configs equal the live lab, prove the last two technologies (EVPN-VXLAN, QoS), enforce the ACL matrix, capture the missing evidence, write the one missing report chapter, and package/submit.

**Three gates define "done":**

| Gate                   | Check                                                           | Now                                     |
| ---------------------- | --------------------------------------------------------------- | --------------------------------------- |
| **Config truth** | `python3 tools/audit_configs.py` → **0 FAIL**          | 15 FAIL (all in your sections, §2.1)   |
| **Evidence**     | `Report/evidence/INDEX.md` — all 24 slots ☑                 | 7 captured (bundled shots), 17 open     |
| **Submission**   | `tools/package.sh --group XX` builds the zip with no warnings | needs report PDF + live-run backups/log |

## 1. Where the project stands

| Area               | State                                                                                                                         | Where it lives                                                        |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Design (A1)        | **Complete** — IP plan + 3 figures; Ch.2/Ch.3 converted                                                                | `Report/design/`, `Report/figures/`, `Report/REPORT.md` Ch.2–3 |
| Access L2 (A2)     | Configs complete; C applied repo-level hardening (port-security, BPDU guard, HTTP off, pw-enc) — apply same to live switches | `Configurations/{HQ,Hanoi,DaNang}/*SW*.cfg`                         |
| Core L2            | Live lab has Po10/11/12 + MSTP; **missing from committed core configs**                                                 | audit FAIL                                                            |
| WAN / routing (B2) | Live lab beyond committed files; committed edge/branch configs still on old tunnel/NAT addresses                              | audit FAIL                                                            |
| EVPN-VXLAN (B1)    | Candidate configs only — never booted                                                                                        | `EVPN_VXLAN_QoS/BRINGUP.md`                                         |
| QoS (B1)           | Design + integration block + measurement probe ready; not applied                                                             | `EVPN_VXLAN_QoS/QOS_PLAN.md`, `tools/qos_probe.py`                |
| Security matrix    | Only edge WAN ACL + guest→RFC1918 at edge + mgmt SSH ACL exist; SVI-level isolation is not built                             | Ch.6 Table 6.2                                                        |
| Automation         | Code + 15 tests pass; **never run on live devices**                                                                     | `Automation/`                                                       |
| ZTNA               | Code ready; depends on edge static NAT alignment; never run                                                                   | `ztna/`                                                             |
| Report             | Ch.1, 2, 3, 5, 6, 7 drafted; **Ch.4 not written**; `[observed]`/`[MEASURED]` cells open                             | `Report/REPORT.md`                                                  |
| Evidence           | 8 bundled shots + guide; 17 slots open                                                                                        | `Report/evidence/INDEX.md`                                          |
| Demo / packaging   | Run sheet + package script ready; no rehearsal yet                                                                            | `Report/demo_run_sheet.md`, `tools/package.sh`                    |

Decisions already made (do not re-open): A1's plan is canonical; SD-WAN = dual-ISP eBGP with local preference (IP SLA/PBR not deployed — describe honestly); evidence stays in bundled shots.

---

## 2. Your own work (B2) — in this order

### 2.1 Config truth (do first — everything else depends on it)

**(a) Sync the access-switch hardening to the live lab.** The committed access configs were edited by C on Dec 23; the running switches still have `ip http server` and the old hardening state. Apply this on the live switches, then re-export:

```ios
conf t
service password-encryption
no ip http server
no ip http secure-server
!
! user access ports that lack port-security / BPDU guard:
!   HCMC-ACC-SW02  Gi1/1        (VLAN 60)
!   HANOI-RND-SW01 Gi0/3        (VLAN 20)
!   DANANG-LOG-SW01 Gi0/1, Gi0/2 (VLAN 30, 50)
interface <port>
 switchport port-security violation restrict
 switchport port-security mac-address sticky
 switchport port-security
 spanning-tree bpduguard enable
end
write memory
```

(`HCMC-ACC-SW01` already has it; `HANOI-RND-SW02` has no user ports — skip.)

**(b) Core switches.** Re-export the **full** `show running-config` including the L2 part (`interface Ethernet1–6`, `Port-channel10/11/12`, trunks with allowed lists, MSTP region/roots). While there, fix and verify:

- `Vl90` SVI must be up: VLAN 90 allowed on `Po10` on both cores; `show ip interface brief` shows `Vlan90` up; `show ip ospf neighbor` shows the core↔core adjacency over `10.255.0.16/30`.
- `Vl60` must be VRRP master on `CORE-SW02` (priority 110, preempt). Shot 2 showed it on `CORE-SW01` — check `show vrrp brief`; fix priority/preempt if wrong.
- Re-capture **E4.1, E4.2, E4.3** after the fixes.

**(c) Edge + branch routers — align to A1's plan.** Current committed values are old; the live lab already shows the plan's tunnel values in evidence. Make every config, live device and the report use this:

| Item                          | Old (committed)               | Plan (canonical)                                                                                                                                                           |
| ----------------------------- | ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ZTNA static NAT               | `10.10.70.2 ↔ 203.0.113.5` | `10.10.70.11 ↔ 203.0.113.2`; ZTNA-GW IP = `10.10.70.11/28`                                                                                                            |
| HQ PAT                        | overload on Gi0/0             | pool/address `203.0.113.1` (Hanoi `.9`, Da Nang `.17`)                                                                                                               |
| HQ↔Hanoi tunnel `Tu1`      | `10.255.1.1/30–.2`         | `10.255.0.128/30` (.129 HQ ↔ .130 Hanoi)                                                                                                                                |
| HQ↔Da Nang tunnel `Tu2`    | `10.255.1.5/30–.6`         | `10.255.0.132/30` (.133 HQ ↔ .134 Da Nang)                                                                                                                              |
| Hanoi↔Da Nang `Tu3`        | not built                     | `10.255.0.136/30` (.137 Hanoi ↔ .138 Da Nang), **iBGP only**; when you build it add `neighbor … next-hop-self` so a Tu1 failure reroutes via Da Nang (Ch.6 F5) |
| IPsec endpoints               | `198.51.100.5/.9`           | `203.0.113.3` HQ, `.10` Hanoi, `.18` Da Nang                                                                                                                         |
| `bgp redistribute-internal` | absent from file              | present on live edge — keep                                                                                                                                               |

**(d) Re-export all 16 configs** (`show running-config`, then replace secrets with `<REDACTED-STRONG-SECRET>` / `<REDACTED-STRONG-PSK>`), commit, then:

```bash
python3 tools/audit_configs.py     # goal: 0 FAIL
```

The 15 current FAILs are exactly: 4 core-L2 export, 7 edge (ZTNA, tunnels, IPsec peers), 4 branch tunnel addresses.

**(e) Management reachability for automation** — the inventory expects:

| Devices                                       | Address                                                                     |
| --------------------------------------------- | --------------------------------------------------------------------------- |
| cores, edge, DC spines/leaves, branch routers | Loopback0: `10.10.255.1/.2/.5/.6–.9`, `10.20.255.12`, `10.30.255.15` |
| access switches                               | VLAN 99: `.103/.104/.113/.114/.116`                                       |

Test from SRV01: `ssh admin@10.10.255.6` (DC spine) and `ssh admin@10.10.255.5` (edge). DC configs now include `management ssh` + placeholder admin user (C). If SSH refuses from SRV01, see `Automation/SSH_BASELINE.md` (Ubuntu OpenSSH needs legacy KEX flags: `-o kexalgorithms=diffie-hellman-group14-sha1 -o hostkeyalgorithms=ssh-rsa`).

### 2.2 ACL policy — enforce the connectivity matrix (Ch.6 Table 6.2)

Only the edge WAN ingress ACL, the guest→RFC1918 rule on edge LAN interfaces and `MGMT-SSH-ONLY` exist today. A guest at HQ reaching a corporate host is routed by the **core SVI** — it never touches the edge, so it is not blocked. To make Table 6.2 true:

- **HQ cores (SVI ACLs, inbound)**: guest (VLAN 40) deny any `10.0.0.0/8`; IoT (VLAN 50) deny all except the logistics application servers and DNS/NTP; management `10.10.99.0/24` reachable only from `10.10.99.10` (SRV01) / gateway.
- **Branch routers**: same pattern for IoT (Da Nang VLAN 50) and any local restrictions; management reachable only from SRV01.
- Keep the edge WAN ACL inbound; ensure internet inbound only the public `/29` services (IPsec, GRE, BGP, WireGuard, ICMP).
- Test: T10/T18 in Ch.6; capture **E5.1** (blocked ping guest→corp) and **E5.2** (`show ip access-list` with hit counters).

### 2.3 Evidence pass (all nodes up — Da Nang and the 4 DC nodes included)

Old shots 7–8 were taken with Da Nang off. Re-shoot and capture the rest:

| Slot                   | What                                                                                                          | Owner (default) |
| ---------------------- | ------------------------------------------------------------------------------------------------------------- | --------------- |
| E4.1, E4.2, E4.3, E4.5 | fresh captures after Vl60/Vl90 + config alignment                                                             | B2              |
| E4.4                   | branch host gets DHCP lease via relay (leases exist — `10.20.16.100`, `10.30.28.100`, `10.30.128.100`) | A2 → you       |
| E4.6                   | `show ip route ospf` on a core (preferred path + backup)                                                    | B2              |
| E4.7                   | `show ip bgp summary` on edge — 4 sessions Established (incl. iBGP)                                        | B2              |
| E4.8                   | `show crypto ikev2 sa` / `show crypto ipsec sa` — both tunnels READY/ACTIVE                              | B2              |
| E4.9 / E6.5            | ISP-A down: traceroute before/after + BGP state → via ISP-B                                                  | B2              |
| E4.10                  | EVPN: `show bgp evpn summary`, `show vxlan vtep`, `show vxlan address-table`, cross-leaf host ping      | B1              |
| E5.1, E5.2             | ACL policy: blocked ping + hit counters                                                                       | B2              |
| E5.3                   | **deliberate** port-security violation + recovery (existing shot shows 0 violations)                    | A2 → you       |
| E5.4                   | ZTNA `verify.sh` 8 PASS + `wg show`                                                                       | C → you        |
| E5.5                   | QoS `show policy-map interface` under load + probe outputs (Run A vs Run B)                                 | B1              |
| E5.6, E5.7, E5.8       | automation run1/run2, log with timeout, backups listing                                                       | C → you        |
| E6.1                   | `show ip route` on all three edge routers                                                                   | B2              |
| E6.2                   | end-to-end traceroutes HQ→Hanoi, HQ→Da Nang, branch→8.8.8.8                                                | B2              |
| E6.3                   | HQ core link down: F1/F2 (see Ch.6 §6.5)                                                                     | A2 → you       |
| E6.4                   | VRRP master down                                                                                              | B2              |
| E6.6                   | IPsec tunnel down — needs Tu3 for fallback                                                                   | B2              |

Filenames: `Report/evidence/E<slot>_<what>_<device>.png`; update `INDEX.md` statuses. The full procedures are in `Report/REPORT.md` §6.2–6.5 and `Report/evidence/INDEX.md`.

### 2.4 QoS (with B1)

Follow `EVPN_VXLAN_QoS/QOS_PLAN.md`: apply the marking + 10 Mbps shaper + LLQ block on `HCMC-EDGE-RTR01`; run the two probe runs (shaper-only vs shaper+LLQ) from HCMC-SRV01 to a host beyond the WAN; capture **E5.5** and save the probe outputs. (Nested shaper policy support on vIOS is untested — if it rejects, tell B1 before burning time.)

### 2.5 Ch.4 of the report — 20% of the rubric, not written yet

`Report/REPORT.md` §4 has the argument skeleton; `TASKS.md` T2.3–T2.7 has the technical detail. Required: 4.1 L2 (MSTP/LACP), 4.2 FHRP & IP services, 4.3 OSPF, 4.4 BGP/IPsec/NAT/SD-WAN (be honest: eBGP local-pref, no PBR unless added), 4.5 EVPN-VXLAN (+ Fig 4.1), 4.6 convergence summary (Table 4.1). Justify protocols against TVI's numbers, not "it is standard".

---

## 3. Delegation — what to ask of the others

| To           | Ask                                                                                                                                           | Deliverable                                                                                             | Time          |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------- |
| **B1** | Run `EVPN_VXLAN_QoS/BRINGUP.md` gates G1–G4 on the lab; capture E4.10; QoS measurement with your edge block                                | E4.10 PNGs, E5.5 outputs, Fig 4.1 + EVPN/QoS paragraphs for Ch.4, verified `EVPN_VXLAN_QoS/README.md` | 1 lab session |
| **A1** | Read Ch.2/Ch.3 against the xlsx for accuracy; no new production. Confirm Tu3 is in (it is being built)                                        | Comments/edits; state Tu3 final                                                                         | ~30 min       |
| **A2** | Evidence: E4.4, E5.3 (violation), E6.3; commit SRV01 `dhcpd.conf` + `dhcpd.leases` into the repo; confirm access-switch hardening applied | 3 screenshots + service config                                                                          | ~1 h          |
| **C**  | Automation live run (E5.6–8), ZTNA (E5.4), Ch.6 observed cells, assemble PDF, package, demo rehearsal                                        | report PDF + verified automation + package                                                              | 1–2 days     |

Copy-paste messages:

- **B1** — "EVPN is the last unproven piece. Please run `EVPN_VXLAN_QoS/BRINGUP.md` gates G1→G4 on the lab, capture E4.10 as listed, then run the QoS A/B per `QOS_PLAN.md` (I'll apply the edge block — send me the exact config you want on Gi0/0..3). Send: E4.10 PNGs, probe outputs, Fig 4.1, and your EVPN/QoS notes for Ch.4."
- **A1** — "Your plan is canonical and figures are exported. Please do a 30-minute accuracy read of Ch.2/Ch.3 in `Report/REPORT.md` (they're converted from your xlsx) and reply with any corrections. Also confirm Tu3 is staying in the figures."
- **A2** — "Please send: (1) a screenshot of a branch client getting its DHCP lease via relay (E4.4), (2) a deliberate port-security violation + recovery on a test port (E5.3), (3) `shutdown`/recovery capture for an HQ core link (E6.3), and (4) commit HCMC-SRV01's `dhcpd.conf` (+ lease file) under `Automation/services/`. Also confirm the access-switch hardening commands (HTTP off, port-security on the four user ports) are applied live."
- **C** — "Run automation live against the aligned lab (E5.6–5.8), ZTNA with the new static NAT (E5.4), fill `[observed]`/`[MEASURED]` in Ch.5/6, assemble the PDF and package, then rehearse the demo."

If someone is unavailable, do their part yourself with the runbooks below.

---

## 4. C's remaining runbook (if you or C does it)

### 4.1 Automation live run → E5.6 / E5.7 / E5.8

```bash
cd Automation
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export TVI_USER=admin
export TVI_PASSWORD='...'

python auto_provision.py --dry-run                  # expect 14 devices reachable, read-only
# (optional staged diff) on one access switch:  no vlan 40
python auto_provision.py --only HCMC-ACC-SW02       # applies only what is missing -> capture (E5.6)
python auto_provision.py                            # full run 1 -> capture
python auto_provision.py                            # full run 2 -> every device "no changes needed" (E5.6)
# error path: shutdown one device in EVE (e.g. HANOI-RND-SW02), then:
python auto_provision.py                            # exit 1, ERROR timeout logged, other devices still processed (E5.7)
ls -l backups/ | tail                               # E5.8
tail logs/automation.log
```

Notes: first check `ping`/`ssh admin@10.10.255.6` from SRV01. vIOS SSH may need legacy algorithms — see `Automation/SSH_BASELINE.md` and the evidence guide (Shot 6). Backup files are `backups/<host>_<UTC>_backup.cfg` + `_ipbrief_before/after.txt` + `_post.cfg`.

### 4.2 ZTNA → E5.4

Prereqs: edge static NAT `10.10.70.11 ↔ 203.0.113.2`; HCMC-ZTNA-GW01 has `10.10.70.11/28` gw `10.10.70.1`; REMOTE-WORKER01 can route to `203.0.113.2`.

```bash
# on HCMC-ZTNA-GW01 (repo checked out, or copy ztna/)
sudo LAN_IF=ens3 ./ztna/setup_ztna.sh
# copy /root/ztna-clients/{exec,rnd,contractor}.conf to REMOTE-WORKER01:/etc/wireguard/
# on REMOTE-WORKER01
sudo ./ztna/verify.sh            # expect 8 PASS / 0 FAIL -> E5.4
sudo wg show                     # optional capture on the gateway
```

If it fails, `ztna/README.md` has the topology and troubleshooting. The Windows/NAT nuance is already handled (edge static NAT + ACL_WAN_IN permits UDP 51820).

### 4.3 Finish the report

1. **Ch.4** — write it (see §2.5). Add Fig 4.1 (EVPN diagram — ask B1) and Table 4.1 (convergence summary from Ch.6 results).
2. **Fill placeholders** — every `[observed]` in Ch.6 Tables 6.1/6.2 & 6.5, every `[MEASURED: …]` in Ch.5 (§5.4 QoS with the probe outputs; §5.3 ZTNA with `verify.sh`), remove `[A1]`-type notes that are done.
3. **Rewrite in the team's own words** — all chapters carry a `DRAFT` note; the rubric penalises unedited AI prose and the plagiarism check is real. At minimum re-word every paragraph and add your own measured numbers.
4. **Export PDF** to `Report/TVI_Technical_Explanation_Report.pdf` (pandoc / Word / Google Docs → PDF), with **TOC + page numbers**; embed the 3 figures from `Report/figures/`. Suggested pandoc: `pandoc Report/REPORT.md -o Report/TVI_Technical_Explanation_Report.pdf --toc --number-sections -V geometry:margin=2cm` (from `Report/`, so `figures/...` paths resolve; check the image paths).
5. Appendix B: paste 3–4 short key excerpts (VRRP, OSPF, IPsec, ACL) with hostnames; Appendix C already written.

### 4.4 Package and submit

```bash
tools/package.sh --group XX      # → dist/TVI_Project_GroupXX.zip
```

Checks 16 configs, runs the secret scan, warns if `Automation/backups/` empty or `logs/automation.log` empty. Submit the ZIP or the private repo link + the PDF (depending on what the instructor asked). Archive layout: `Report/…pdf`, `Configurations/{HQ,Hanoi,DaNang,Transit}_Startup_Configs/*.cfg`, `Automation/…`, `ztna/…`, `README.md`.

### 4.5 Demo

`Report/demo_run_sheet.md`: 15-minute run of show, pre-flight, fallbacks, Q&A. Rehearse twice with all 19 nodes up. Required: connectivity, core-link failover, automation. Have fallback captures in a folder.

---

## 5. Tools cheat-sheet

```bash
python3 tools/audit_configs.py            # config vs A1 plan; 0 FAIL = gate
python3 tools/audit_configs.py --secrets-only
python3 EVPN_VXLAN_QoS/check_configs.py   # EVPN candidate static check
Automation/.venv/bin/python -m unittest discover -s Automation/tests -v   # 15 tests
python3 tools/qos_probe.py recv|voice|bulk --help
tools/package.sh --group XX
```

## 6. Lab host notes (you are custodian)

- 19 nodes, ~21 GB RAM budget (`PLAN.md` §1). vEOS 2 GB each, never 4. EVE allows 2 concurrent admins — schedule slots.
- **Snapshot before multi-device changes.** After `write memory`, wait ~15–20 s before stopping; `bash sync` on vEOS before closing.
- For final evidence keep **all** nodes up — earlier shots 7–8 were taken with Da Nang off and must be redone.
- Don't run automation while editing configs by hand.
- Secrets: `<REDACTED-STRONG-SECRET>` / `<REDACTED-STRONG-PSK>` placeholders in committed configs; real ones on devices only.

## 7. Traps already hit (don't repeat)

- Live lab ≠ committed configs (old `10.255.1.x` tunnels, `198.51.100.x` IPsec peers, `10.10.70.2 ↔ 203.0.113.5`). **A1 plan is canonical.**
- Guest isolation at the edge ACL does nothing for local HQ traffic — needs core SVI ACLs.
- `Vl60` master on the wrong core / `Vl90` down → check Po10 allowed list + VRRP state.
- Access switches had `ip http server` and no port-security except ACC-SW01 — fixed in repo, apply live.
- DHCP pool convention: `.100` start (live leases), `.1–.99` reserved.
- ZTNA is exposed by edge static NAT (`203.0.113.2 → 10.10.70.11`), not by a public NIC on the gateway.
- Evidence without capture = no claim (rubric Criterion 6).

## 8. Final submission checklist

- [ ] `python3 tools/audit_configs.py` → **0 FAIL**
- [ ] all 16 configs exported from live, full, sanitised; committed
- [ ] E4.10 (EVPN) and E5.5 (QoS) proven; Tu3 built (or removed from plan/figures and F5 noted as limitation)
- [ ] all 24 evidence slots ☑ in `Report/evidence/INDEX.md`
- [ ] Ch.4 written; all `[observed]`/`[MEASURED]` filled; team rewrote the prose
- [ ] `Report/TVI_Technical_Explanation_Report.pdf` exported with TOC + page numbers
- [ ] automation: 14/14 clean; second run no-op; timeout logged; `backups/` + `automation.log` present
- [ ] ZTNA `verify.sh` 8 PASS captured
- [ ] demo rehearsed ×2, ≤ 15 min
- [ ] `tools/package.sh` builds the zip with no warnings; submitted (+ repo link)

*Group number for the archive is whatever the instructor assigned — pass it to `tools/package.sh --group XX`.*
