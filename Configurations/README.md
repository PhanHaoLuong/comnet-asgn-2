# Configuration files

One file per network device, exported **before** submission and after the
final verification pass:

```
Configurations/
├── HQ_Startup_Configs/        # 9 files (core, edge, access, DC fabric)
├── Hanoi_Startup_Configs/     # 3 files
├── DaNang_Startup_Configs/    # 2 files
└── Transit_Startup_Configs/   # 2 ISP files
```

## Rules

1. Filename is exactly `<hostname>.cfg` — e.g. `HCMC-CORE-SW01.cfg`.
2. Content is the output of `show running-config` (not `show startup-config`)
   after the device is known-good.
3. Never commit a real `enable secret` / `username ... secret` / PSK.
   Replace the secret value with `<REDACTED-STRONG-SECRET>` in the export that
   is handed in; keep the real one only on the device and in the team
   password manager.
4. `write memory` before exporting, or the hand-in does not match what boots.
5. The matching automation backup lives in `Automation/backups/`; these are
   the curated, cleaned copies.

## Smoke check before hand-in

Every file should satisfy:

- has the expected `hostname`
- has the expected management IP / interface
- contains no plaintext password
- is non-empty (a blank config is a broken export, not a valid file)
