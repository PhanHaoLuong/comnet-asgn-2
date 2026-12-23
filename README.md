# TechViet Innovations (TVI) — Enterprise Network Design & Implementation

Assignment 2 — Computer Networking & Network Administration.
A three-site enterprise network (HCMC HQ, Hanoi R&D, Da Nang Logistics) designed
from TVI's requirements, built in EVE-NG, and verified with evidence.

> **New to the repo?** Read [`BRIEF.md`](BRIEF.md) first (10 minutes). The latest
> review, open items and who does what is [`STATUS.md`](STATUS.md),
> [`PLAN.md`](PLAN.md), [`TASKS.md`](TASKS.md).

## Repository map

| Path | What it is |
|---|---|
| `Report/REPORT.md` | The technical explanation report (Markdown source, 7 chapters + appendices) — export to PDF |
| `Report/design/` | A1's design pack: `TVI_IP_Plan.xlsx` (7 sheets) and `TVI_topology_diagrams.drawio` (3 figures) |
| `Report/evidence/` | Screenshots captured from the lab + `INDEX.md` (24 evidence slots, owners, status) |
| `Report/demo_run_sheet.md` | The 15-minute live demo plan, pre-flight checks, fallbacks, Q&A |
| `Configurations/` | Startup configs for the 16 network devices, in four site folders |
| `Automation/` | `auto_provision.py` (Python + Netmiko), inventory, tests, Ansible appendix, backups/logs |
| `ztna/` | WireGuard ZTNA proof-of-principle: roles, gateway setup script, verify script |
| `EVPN_VXLAN_QoS/` | B1's EVPN-VXLAN candidate configs, static checker and QoS proposal |
| `tools/` | `audit_configs.py` (offline config audit), `package.sh` (builds the submission zip) |
| `BRIEF.md`, `PLAN.md`, `TASKS.md`, `STATUS.md`, `HANDOFF.md` | Team brief, plan, technical breakdown, latest review, and the **close-out handoff to B2** |

## The lab at a glance

- **EVE-NG Community 6.2**, bare metal on the 32 GB host; 19 nodes (see `TASKS.md` §T2.1).
- Images: Cisco `vIOS` (routers), `vIOS-L2` (access switches), Arista `vEOS`
  (HQ core + data-centre fabric), Ubuntu (SRV01, ZTNA gateway, remote worker).
- Addressing and interfaces: `Report/design/TVI_IP_Plan.xlsx`; summary tables in
  `Report/REPORT.md` Ch.3 and Appendix A.
- Management addresses: `Automation/inventory.yaml` — routing devices on
  **Loopback0**, Layer 2 switches on VLAN 99.
- SSH baseline for a fresh node: `Automation/SSH_BASELINE.md`.
- Snapshot the lab before any multi-device change.

## Run the automation

```bash
cd Automation
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export TVI_USER=admin
export TVI_PASSWORD='...'        # if unset the script prompts with getpass

python auto_provision.py --dry-run                 # read-only, all 14 devices
python auto_provision.py --only HCMC-CORE-SW01     # one device
python auto_provision.py                           # provision + backup + log
python -m unittest discover -s tests -v            # 15 tests, no lab needed
```

Outputs: `Automation/backups/<host>_<UTC>_backup.cfg` (plus ipbrief before/after and
post config) and `Automation/logs/automation.log`. A second run logs
`no changes needed` on every device — that is the idempotency proof.

## ZTNA proof-of-principle

See [`ztna/README.md`](ztna/README.md): three roles (`exec`, `rnd`, `contractor`),
WireGuard gateway on `HCMC-ZTNA-GW01`, per-role forwarding policy on the gateway,
verification from `REMOTE-WORKER01`. Public endpoint `203.0.113.2:51820`.

## Checks (no lab required)

```bash
python3 -m unittest discover -s Automation/tests -v   # use Automation/.venv
python3 EVPN_VXLAN_QoS/check_configs.py               # B1 static EVPN/QoS check
python3 tools/audit_configs.py                        # configs vs A1's plan (offline audit)
python3 tools/audit_configs.py --secrets-only         # plaintext secret scan
```

`audit_configs.py` is the checklist for the running-config re-export: it reports
missing management addresses, partial exports, plan deltas (tunnel/NAT), stale
`ip http server` and L2 hardening gaps.

## Build the submission package

1. Export the final report to PDF at `Report/TVI_Technical_Explanation_Report.pdf`.
2. Run:

```bash
tools/package.sh --group XX          # writes dist/TVI_Project_GroupXX.zip
```

The script checks the 16 configs exist, runs the secret scan and refuses to build
if a private key / `.env` is in the tree. `--allow-missing-pdf` exists only to test
the plumbing before the report is exported. Final archive layout:

```
TVI_Project_GroupXX/
├── README.md                       (this file)
├── Report/TVI_Technical_Explanation_Report.pdf
├── Configurations/{HQ,Hanoi,DaNang,Transit}_Startup_Configs/*.cfg
├── Automation/{inventory.yaml, auto_provision.py, deploy_baseline.yml, hosts.ini,
│                README.md, tests/, backups/, logs/automation.log}
└── ztna/{README.md, roles.conf, setup_ztna.sh, verify.sh}
```

## Conventions

- **No secrets in git.** Configs use `<REDACTED-STRONG-SECRET>` /
  `<REDACTED-STRONG-PSK>` placeholders; credentials reach scripts through environment
  variables or `getpass`. Never commit images, keys, `.venv` or `.env`.
- **Git is the source of truth**, not the running lab: `git commit` before closing
  EVE-NG. Configs come from `show running-config` (sanitised).
- **Evidence naming:** `Report/evidence/E<chapter>.<n>_<what>_<device>.png`
  (see `Report/evidence/INDEX.md`). No capture, no claim.
- **Device naming:** `HCMC-*`, `HANOI-*`, `DANANG-*`, `ISP-A-*`, `ISP-B-*`.
