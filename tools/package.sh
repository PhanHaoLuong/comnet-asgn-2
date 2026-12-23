#!/usr/bin/env bash
# Build the TVI submission archive in the layout required by the brief.
#
#   TVI_Project_GroupXX/
#   ├── README.md
#   ├── Report/
#   │   └── TVI_Technical_Explanation_Report.pdf
#   ├── Configurations/
#   │   ├── HQ_Startup_Configs/*.cfg       (9)
#   │   ├── Hanoi_Startup_Configs/*.cfg    (3)
#   │   ├── DaNang_Startup_Configs/*.cfg   (2)
#   │   └── Transit_Startup_Configs/*.cfg  (2)
#   ├── Automation/
#   │   ├── inventory.yaml, auto_provision.py, deploy_baseline.yml, hosts.ini
#   │   ├── README.md, SSH_BASELINE.md, requirements.txt, tests/
#   │   ├── backups/   (timestamped device backups)
#   │   └── logs/automation.log
#   └── ztna/  (extra evidence for report §5.3)
#
# Usage:  tools/package.sh [--group XX] [--out DIR] [--allow-missing-pdf]
#   --group  group number used in the folder and zip name (default: XX)
#   --out    output directory (default: <repo>/dist)
#   --allow-missing-pdf  DEV ONLY: build without the report PDF (plumbing test)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GROUP="XX"
OUT="$ROOT/dist"
ALLOW_MISSING_PDF=0

while [ $# -gt 0 ]; do
  case "$1" in
    --group) GROUP="${2:-}"; shift 2 ;;
    --out)   OUT="${2:-}"; shift 2 ;;
    --allow-missing-pdf) ALLOW_MISSING_PDF=1; shift ;;
    -h|--help) sed -n '2,24p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

fail() { echo "ERROR: $*" >&2; exit 1; }

[ -n "$GROUP" ] || fail "empty --group"
NAME="TVI_Project_Group${GROUP}"
STAGE="$OUT/$NAME"
PDF="$ROOT/Report/TVI_Technical_Explanation_Report.pdf"

echo "== TVI submission package: $NAME =="

# --- 1. required inputs -----------------------------------------------------
[ -f "$ROOT/README.md" ] || fail "missing README.md at the repo root"
for f in inventory.yaml auto_provision.py deploy_baseline.yml hosts.ini README.md; do
  [ -f "$ROOT/Automation/$f" ] || fail "missing Automation/$f"
done

CFG_COUNT=$(find "$ROOT/Configurations" -type f -name '*.cfg' | wc -l | tr -d ' ')
[ "$CFG_COUNT" = "16" ] || fail "expected 16 .cfg files in Configurations/, found $CFG_COUNT"

if [ ! -f "$PDF" ]; then
  if [ "$ALLOW_MISSING_PDF" = "1" ]; then
    echo "WARN: $PDF is missing - continuing because --allow-missing-pdf (NOT submittable)"
  else
    fail "missing $PDF - export the report PDF first, then rerun"
  fi
fi

# --- 2. secret / hygiene gates ---------------------------------------------
if command -v python3 >/dev/null 2>&1; then
  python3 "$ROOT/tools/audit_configs.py" --secrets-only || fail "secret scan failed - fix before packaging"
else
  echo "WARN: python3 not found - secret scan skipped"
fi

STRAY=$(find "$ROOT" -maxdepth 3 -type f \( -name '*.key' -o -name '*.pem' -o -name '.env' \) \
        -not -path '*/.venv/*' -not -path '*/.git/*' 2>/dev/null || true)
if [ -n "$STRAY" ]; then
  printf '%s\n' "$STRAY" >&2
  fail "private key or .env file found in the repository"
fi

# --- 3. stage ---------------------------------------------------------------
rm -rf "$STAGE"
mkdir -p "$STAGE/Report" "$STAGE/Configurations" "$STAGE/Automation/backups" \
         "$STAGE/Automation/logs" "$STAGE/Automation/tests" "$STAGE/ztna"

if [ -f "$PDF" ]; then
  cp "$PDF" "$STAGE/Report/TVI_Technical_Explanation_Report.pdf"
fi

cp -R "$ROOT/Configurations/." "$STAGE/Configurations/"
find "$STAGE/Configurations" \( -name '.gitkeep' -o -name 'README.md' \) -delete

cp "$ROOT/Automation/inventory.yaml" "$ROOT/Automation/auto_provision.py" \
   "$ROOT/Automation/deploy_baseline.yml" "$ROOT/Automation/hosts.ini" \
   "$ROOT/Automation/requirements.txt" "$ROOT/Automation/README.md" \
   "$ROOT/Automation/SSH_BASELINE.md" "$STAGE/Automation/"
cp "$ROOT"/Automation/tests/*.py "$STAGE/Automation/tests/"

# backups: every real backup, no .gitkeep
if [ -d "$ROOT/Automation/backups" ]; then
  ( cd "$ROOT/Automation/backups" && find . -type f ! -name '.gitkeep' -exec cp {} "$STAGE/Automation/backups/" \; )
fi
if [ -f "$ROOT/Automation/logs/automation.log" ] && [ -s "$ROOT/Automation/logs/automation.log" ]; then
  cp "$ROOT/Automation/logs/automation.log" "$STAGE/Automation/logs/"
fi

for f in README.md roles.conf setup_ztna.sh verify.sh; do
  [ -f "$ROOT/ztna/$f" ] && cp "$ROOT/ztna/$f" "$STAGE/ztna/"
done
chmod +x "$STAGE/ztna/setup_ztna.sh" "$STAGE/ztna/verify.sh"

cp "$ROOT/README.md" "$STAGE/README.md"

# strip cruft
find "$STAGE" \( -name '.DS_Store' -o -name '__pycache__' -o -name '*.pyc' \) -exec rm -rf {} +

# --- 4. checks on the staged tree ------------------------------------------
BACKUP_COUNT=$(find "$STAGE/Automation/backups" -type f | wc -l | tr -d ' ')
if [ "$BACKUP_COUNT" = "0" ]; then
  echo "WARN: Automation/backups is empty - the automation has not been run against the lab yet"
fi
if [ ! -s "$STAGE/Automation/logs/automation.log" ]; then
  echo "WARN: Automation/logs/automation.log is empty or missing - no live automation run captured"
fi

# --- 5. zip -----------------------------------------------------------------
ZIP="$OUT/$NAME.zip"
rm -f "$ZIP"
( cd "$OUT" && zip -qr "$NAME.zip" "$NAME" -x '*.DS_Store' )

echo
echo "Created: $ZIP ($(du -h "$ZIP" | awk '{print $1}'))"
echo "Files:"
( cd "$STAGE" && find . -type f | sort | sed 's|^\./|  |' )
echo
echo "Done."
