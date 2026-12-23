# Automation — Step 9

Owner: **C**. Python is the graded deliverable; Ansible is the appendix.

## Files

| File | Purpose |
|---|---|
| `inventory.yaml` | 14 TVI devices: hostname, mgmt IP, Netmiko driver, SSH port |
| `hosts.ini` | Same devices grouped for the Ansible appendix |
| `auto_provision.py` | Main script: backup, idempotent VLAN/baseline push, verify, log |
| `deploy_baseline.yml` | Ansible appendix (backup, VLANs, NTP/syslog) |
| `tests/test_auto_provision.py` + `tests/test_pipeline.py` | 15 tests: parsing/idempotency + mocked-device pipeline (first run applies, second run no-op, dry-run, rename, dead node) |
| `backups/` | `HOST_TIMESTAMP_backup.cfg` + ipbrief before/after + post config |
| `logs/automation.log` | Rotating, UTC timestamps |

## Run

From this directory:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# keep the venv out of git: it is already in .gitignore as .venv/

export TVI_USER=admin
export TVI_PASSWORD='...'        # optional: if unset the script prompts

python auto_provision.py --dry-run                  # read-only preview, all devices
python auto_provision.py --only HCMC-CORE-SW01      # single device while building
python auto_provision.py                            # real run
```

Exit codes: `0` all devices succeeded, `1` at least one failed (see log),
`2` bad `--only` hostname.

## What the script does per device

1. Connect over SSH (Netmiko).
2. Capture `show running-config` + `show ip interface brief` -> `backups/`.
3. Read `show vlan brief` (IOS) / `show vlan` (EOS) and compute the missing VLANs.
4. Read running-config and compute the missing baseline lines.
5. `send_config_set` **only** the missing commands, then `save_config()`.
   If nothing is missing, nothing is sent - that is the idempotency proof.
6. Re-capture `show ip interface brief` and running-config after the change.
7. Log every action; any exception is logged and the run continues.

Second run against the same lab must log `no changes needed` for every device
and create no new config commands.

## Expected evidence for the report

- `[EVIDENCE 5.6]` first run (changes applied) vs second run (`no changes needed`)
- `[EVIDENCE 5.7]` `logs/automation.log` with a success line and a deliberately
  unreachable device (`connection timed out`)
- `[EVIDENCE 5.8]` `ls backups/` showing timestamped files

## Extending

- More VLANs: add to `STANDARD_VLANS` at the top of `auto_provision.py`
  (40 GUEST, 50 IOT, 999 BLACKHOLE once those are owned).
- New device: add an entry to `inventory.yaml` and `hosts.ini`.
- Changing secrets: use `TVI_PASSWORD` / `TVI_ENABLE_SECRET`; never edit them
  into a file.

## Unit tests

```bash
python3 -m unittest discover -s tests -v
```

Run before every push that touches `auto_provision.py`.

## Ansible appendix

```bash
pip install "ansible>=9"
ansible-galaxy collection install cisco.ios arista.eos
ansible-playbook -i hosts.ini deploy_baseline.yml --ask-pass --ask-become-pass
```

Ansible relies on `ios_vlans` / `eos_vlans` modules for idempotency and does
not push the EOS multi-line banner (handled by `auto_provision.py`).
