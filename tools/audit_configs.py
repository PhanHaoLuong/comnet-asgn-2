#!/usr/bin/env python3
"""Offline audit of the committed device configurations against A1's IP plan.

No lab required. Reads Configurations/**/*.cfg and reports:

  * completeness  — all 16 devices present, hostname matches the file name
  * management    — the device's management address from A1's plan exists,
                    and SSH is enabled the right way for the platform
  * secrets       — no plaintext enable/username/pre-shared-key values
  * plan deltas   — the known differences between the committed configs and
                    A1's design: ZTNA static NAT, IPsec/tunnel addressing,
                    PAT pool address, Layer 2 sections on the core switches,
                    HTTP server on access switches, missing L2 hardening

Exit code 0 = no FAIL lines (WARNs allowed); 1 = at least one FAIL.
Use --secrets-only from tools/package.sh to block the archive on leaks only.

Source of expectations: Report/design/TVI_IP_Plan.xlsx (A1's plan) and
Report/REPORT.md (Ch.3 tables).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "Configurations"

# hostname -> (relative cfg path, management IP, kind)
EXPECTED = {
    "HCMC-CORE-SW01": ("HQ_Startup_Configs/HCMC-CORE-SW01.cfg", "10.10.255.1", "eos-core"),
    "HCMC-CORE-SW02": ("HQ_Startup_Configs/HCMC-CORE-SW02.cfg", "10.10.255.2", "eos-core"),
    "HCMC-EDGE-RTR01": ("HQ_Startup_Configs/HCMC-EDGE-RTR01.cfg", "10.10.255.5", "ios-edge"),
    "HCMC-ACC-SW01": ("HQ_Startup_Configs/HCMC-ACC-SW01.cfg", "10.10.99.103", "ios-access"),
    "HCMC-ACC-SW02": ("HQ_Startup_Configs/HCMC-ACC-SW02.cfg", "10.10.99.104", "ios-access"),
    "HCMC-DC-SPINE01": ("HQ_Startup_Configs/HCMC-DC-SPINE01.cfg", "10.10.255.6", "eos-dc"),
    "HCMC-DC-SPINE02": ("HQ_Startup_Configs/HCMC-DC-SPINE02.cfg", "10.10.255.7", "eos-dc"),
    "HCMC-DC-LEAF01": ("HQ_Startup_Configs/HCMC-DC-LEAF01.cfg", "10.10.255.8", "eos-dc"),
    "HCMC-DC-LEAF02": ("HQ_Startup_Configs/HCMC-DC-LEAF02.cfg", "10.10.255.9", "eos-dc"),
    "HANOI-RND-RTR01": ("Hanoi_Startup_Configs/HANOI-RND-RTR01.cfg", "10.20.255.12", "ios-branch"),
    "HANOI-RND-SW01": ("Hanoi_Startup_Configs/HANOI-RND-SW01.cfg", "10.20.99.113", "ios-access"),
    "HANOI-RND-SW02": ("Hanoi_Startup_Configs/HANOI-RND-SW02.cfg", "10.20.99.114", "ios-access"),
    "DANANG-LOG-RTR01": ("DaNang_Startup_Configs/DANANG-LOG-RTR01.cfg", "10.30.255.15", "ios-branch"),
    "DANANG-LOG-SW01": ("DaNang_Startup_Configs/DANANG-LOG-SW01.cfg", "10.30.99.116", "ios-access"),
    "ISP-A-RTR01": ("Transit_Startup_Configs/ISP-A-RTR01.cfg", "198.51.100.17", "ios-isp"),
    "ISP-B-RTR01": ("Transit_Startup_Configs/ISP-B-RTR01.cfg", "192.0.2.18", "ios-isp"),
}

SECRET_LINE_RE = re.compile(r"^\s*(?:enable secret|pre-shared-key)\s+(\S+)")
USER_SECRET_RE = re.compile(r"^\s*username\s+.*?\b(?:secret|password)\s+(\S+)")
SNMP_COMMUNITY_RE = re.compile(r"^\s*snmp-server community\s+(\S+)", re.M)


def secret_is_safe(value: str) -> bool:
    """Placeholders (<...>), hashes ($...$, type 5/8/9, sha512) are acceptable."""
    v = value.strip()
    if not v:
        return True
    if v.startswith("<") or v.startswith("$"):
        return True
    if v.lower().startswith("sha"):  # EOS "secret sha512 $6$..."
        return True
    if v in {"0", "5", "7", "8", "9"}:  # IOS type number prefix
        return True
    return False


def secret_findings(hostname: str, text: str) -> list[str]:
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("!") or stripped.startswith("#"):
            continue
        for regex in (SECRET_LINE_RE, USER_SECRET_RE):
            m = regex.match(line)
            if m and not secret_is_safe(m.group(1)):
                out.append(f"{hostname}:{lineno}: plaintext secret value — {stripped[:80]}")
    return out


def audit_device(hostname: str, relpath: str, mgmt_ip: str, kind: str) -> tuple[list[str], list[str]]:
    fails: list[str] = []
    warns: list[str] = []
    path = CONFIG_DIR / relpath
    if not path.is_file():
        return [f"missing file {relpath}"], warns

    text = path.read_text(encoding="utf-8", errors="replace")

    # ---- hostname matches the file name -----------------------------------
    m = re.search(r"^hostname\s+(\S+)", text, re.M)
    if not m:
        fails.append("no hostname line")
    elif m.group(1) != hostname:
        fails.append(f"hostname is {m.group(1)}, expected {hostname}")

    # ---- management address from A1's plan --------------------------------
    if not re.search(rf"ip address\s+{re.escape(mgmt_ip)}(?:\s|/|$)", text, re.M):
        fails.append(f"management address {mgmt_ip} not found (A1 plan: routing devices on Lo0, switches on VLAN 99)")

    # ---- SSH enabled the platform way --------------------------------------
    if kind.startswith("eos"):
        if "management ssh" not in text:
            if kind == "eos-core":
                fails.append("management ssh missing (EOS)")
            else:
                warns.append(
                    "management ssh not set explicitly (EOS enables SSH by default; core configs set it)"
                )
    elif kind != "ios-isp":
        if "ip ssh version 2" not in text:
            fails.append("ip ssh version 2 missing (IOS)")
        if "transport input ssh" not in text:
            warns.append("line vty transport input ssh not found")

    # ---- plaintext secrets (the list is returned by the caller too) --------
    for finding in secret_findings(hostname, text):
        fails.append(finding.split(": ", 1)[-1])

    # ---- platform / role-specific checks ------------------------------------
    if kind == "ios-access":
        has_user_ports = bool(re.search(r"switchport access vlan (?!999)\d+", text))
        for needed, label in [
            ("spanning-tree mode mst", "MSTP mode"),
            ("spanning-tree mst configuration", "MSTP region"),
            ("port-security", "port-security"),
            ("ip dhcp snooping", "DHCP snooping"),
            ("ip arp inspection", "DAI"),
            ("vlan 999", "blackhole VLAN 999"),
        ]:
            if needed not in text:
                if label in ("port-security",) and not has_user_ports:
                    continue  # no user access port on this switch (all ports are VLAN 999 / shutdown)
                warns.append(f"{label} not found")
        if has_user_ports and "bpduguard" not in text:
            warns.append("BPDU Guard not configured on any access port")
        if re.search(r"^ip http (secure-)?server", text, re.M):
            fails.append("ip http server still enabled (design: HTTP off; remove it)")
        if "no service password-encryption" in text:
            warns.append("service password-encryption is disabled")
        if "ip ssh version 2" not in text:
            pass

    if kind == "eos-core":
        # The exported core config must be the full running-config, not only SVIs.
        eth = len(re.findall(r"^interface Ethernet\d+", text, re.M))
        po = len(re.findall(r"^interface Port-Channel\d+", text, re.M))
        if eth == 0 or po == 0:
            fails.append(
                f"L2 section missing from export (Ethernet interfaces: {eth}, port-channels: {po}) — full running-config required"
            )
        if "spanning-tree" not in text:
            fails.append("no spanning-tree/MSTP configuration in export")

    if kind == "ios-edge":
        if "ip nat inside source static 10.10.70.11 203.0.113.2" not in text:
            fails.append("ZTNA static NAT missing (plan: 10.10.70.11 <-> 203.0.113.2)")
        if "203.0.113.5" in text:
            fails.append("old ZTNA address 203.0.113.5 still present (plan uses 203.0.113.2)")
        if re.search(r"10\.255\.1\.", text):
            fails.append("old tunnel addressing 10.255.1.x still present (plan: 10.255.0.128/30, 10.255.0.132/30)")
        for ip in ("10.255.0.129", "10.255.0.133"):
            if ip not in text:
                fails.append(f"tunnel address {ip} missing (A1 plan)")
        for peer in ("203.0.113.10", "203.0.113.18"):
            if peer not in text:
                fails.append(f"IPsec peer {peer} missing (A1 plan)")
        if "203.0.113.1" not in text:
            warns.append("PAT pool address 203.0.113.1 not seen — plan says PAT uses .1")
        if "ACL_WAN_IN" not in text:
            warns.append("ACL_WAN_IN not found")
        if "bgp redistribute-internal" not in text:
            warns.append("bgp redistribute-internal not found (the live lab added it)")

    if kind == "ios-branch":
        tunnel = {"HANOI-RND-RTR01": "10.255.0.130", "DANANG-LOG-RTR01": "10.255.0.134"}[hostname]
        if tunnel not in text:
            fails.append(f"tunnel address {tunnel} missing (A1 plan)")
        if re.search(r"10\.255\.1\.", text):
            fails.append("old tunnel addressing 10.255.1.x still present (A1 plan uses 10.255.0.128/30+)")
        if "203.0.113.3" not in text and "198.51.100.1" in text:
            warns.append("IPsec peer still 198.51.100.1 — plan's HQ IPsec endpoint is 203.0.113.3")
        if "Tu3" not in text and tunnel != "10.255.0.130":
            warns.append("third tunnel Tu3 (plan: Hanoi<->DaNang 10.255.0.136/30) not configured")
        if "tu3" not in text.lower() and "10.255.0.137" not in text and hostname == "HANOI-RND-RTR01":
            warns.append("Tu3 10.255.0.137/30 not configured (plan: direct Hanoi-DaNang)")

    if kind == "eos-dc":
        has_vxlan = "vxlan" in text.lower()
        if "LEAF" in hostname and not has_vxlan:
            fails.append("no VXLAN configuration on a leaf")
        if not has_vxlan and "SPINE" in hostname and "bgp" not in text.lower():
            warns.append("neither VXLAN nor BGP on spine")
        if "router bgp 65001" not in text:
            warns.append("BGP AS 65001 not found")
        if "Vlan99" not in text and "10.10.99." not in text:
            warns.append("no VLAN 99 management interface — automation reaches this node on Loopback0 only")

    if kind == "ios-isp":
        if "8.8.8.8" not in text:
            warns.append("internet simulator loopback 8.8.8.8 not found")

    return fails, warns


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline audit of TVI device configs")
    parser.add_argument("--secrets-only", action="store_true",
                        help="only scan for plaintext secrets (used by tools/package.sh)")
    args = parser.parse_args(argv)

    if args.secrets_only:
        leaks: list[str] = []
        files = sorted(CONFIG_DIR.rglob("*.cfg"))
        for path in files:
            leaks.extend(secret_findings(path.name, path.read_text(encoding="utf-8", errors="replace")))
        if leaks:
            print(f"SECRET SCAN FAILED — {len(leaks)} plaintext finding(s):")
            for leak in leaks:
                print("  " + leak)
            return 1
        print(f"Secret scan OK — {len(files)} config files, no plaintext secret values")
        return 0

    total_fail = total_warn = 0
    for hostname, (relpath, mgmt_ip, kind) in EXPECTED.items():
        fails, warns = audit_device(hostname, relpath, mgmt_ip, kind)
        total_fail += len(fails)
        total_warn += len(warns)
        if not fails and not warns:
            print(f"OK    {hostname}")
        for f in fails:
            print(f"FAIL  {hostname}: {f}")
        for w in warns:
            print(f"WARN  {hostname}: {w}")

    # Are there cfg files that are not in the expected list?
    known = {rel for (rel, _, _) in EXPECTED.values()}
    for path in sorted(CONFIG_DIR.rglob("*.cfg")):
        rel = path.relative_to(CONFIG_DIR).as_posix()
        if rel not in known:
            print(f"WARN  extra config file not in the plan: {rel}")
            total_warn += 1

    print(f"\nSummary: {len(EXPECTED)} devices, {total_fail} FAIL, {total_warn} WARN")
    print("Checks: management/IP plan, SSH, plaintext secrets, partial exports, L2 hygiene, plan deltas.")
    print("Source of truth: Report/design/TVI_IP_Plan.xlsx + Report/REPORT.md Ch.3.")
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
