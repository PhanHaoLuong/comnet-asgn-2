#!/usr/bin/env bash
# Verify least-privilege ZTNA access from REMOTE-WORKER01.
#
# Prerequisite: the role configs from the gateway are copied to
#   /etc/wireguard/exec.conf, /etc/wireguard/rnd.conf, /etc/wireguard/contractor.conf
# Run as root: sudo ./verify.sh
#
# For each role the script brings the tunnel up, checks one destination the role
# SHOULD reach and one it MUST NOT reach, then tears the tunnel down.
# Ping targets are the site gateway VIPs from TASKS.md (10.10.10.1 EXEC,
# 10.20.20.1 RND) and DNS (10.10.99.10).
set -u

PASS=0
FAIL=0

check() {
  # check <allow|deny> <target_ip> <label>
  local expect="$1" target="$2" label="$3" got
  if ping -c 2 -W 1 -q "$target" >/dev/null 2>&1; then got="allow"; else got="deny"; fi
  if [[ "$got" == "$expect" ]]; then
    printf 'PASS  %-28s %-16s expected=%-5s got=%s\n' "$label" "$target" "$expect" "$got"
    PASS=$((PASS + 1))
  else
    printf 'FAIL  %-28s %-16s expected=%-5s got=%s\n' "$label" "$target" "$expect" "$got"
    FAIL=$((FAIL + 1))
  fi
}

run_role() {
  local role="$1"; shift
  wg-quick up "$role" >/dev/null 2>&1 || true
  sleep 1
  while [[ $# -ge 3 ]]; do
    check "$1" "$2" "$3"
    shift 3
  done
  wg-quick down "$role" >/dev/null 2>&1 || true
}

echo "== exec: corporate finance + DNS =="
run_role exec \
  allow 10.10.10.1  "exec -> EXEC gateway" \
  allow 10.10.99.10 "exec -> DNS" \
  deny  10.20.20.1  "exec -> RND gateway"

echo "== rnd: R&D subnet + DNS =="
run_role rnd \
  allow 10.20.20.1  "rnd -> RND gateway" \
  deny  10.10.10.1  "rnd -> EXEC gateway"

echo "== contractor: DNS only =="
run_role contractor \
  allow 10.10.99.10 "contractor -> DNS" \
  deny  10.10.10.1  "contractor -> EXEC gateway" \
  deny  10.20.20.1  "contractor -> RND gateway"

echo
echo "PASS=$PASS FAIL=$FAIL"
[[ $FAIL -eq 0 ]]
