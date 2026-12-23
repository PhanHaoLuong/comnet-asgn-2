#!/usr/bin/env python3
"""TVI network automation - baseline provisioning, verification and backup.

Connects to every device in inventory.yaml over SSH, captures pre-change
state, applies only what is missing (idempotent), captures post-change
state, and logs everything to logs/automation.log.

Credentials are never read from disk:

    export TVI_USER=admin
    export TVI_PASSWORD='...'      # if unset, the script prompts with getpass

Examples:
    python auto_provision.py --dry-run
    python auto_provision.py --only HCMC-CORE-SW01
    python auto_provision.py
"""
from __future__ import annotations

import argparse
import logging
import os
import re
import sys
import time
from datetime import datetime, timezone
from getpass import getpass
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml
from netmiko import (
    ConnectHandler,
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

# --------------------------------------------------------------------------- #
# Paths and constants
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent
BACKUP_DIR = BASE_DIR / "backups"
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "automation.log"
DEFAULT_INVENTORY = BASE_DIR / "inventory.yaml"

NTP_SERVER = "10.10.99.10"
SYSLOG_SERVER = "10.10.99.10"
BANNER_TEXT = "Unauthorized access to TVI Corporate Infrastructure is prohibited."

# Every TVI switch must carry these VLANs (Step 9 baseline).
# Extend with 40 (GUEST), 50 (IOT), 999 (BLACKHOLE) once A2/B2 own them.
STANDARD_VLANS = {
    10: "EXEC_FINANCE",
    20: "RND_ENGINEERING",
    30: "LOGISTICS_OPS",
    99: "MANAGEMENT",
}

VLAN_SHOW_CMD = {
    "cisco_ios": "show vlan brief",
    "arista_eos": "show vlan",
}

LOG = logging.getLogger("auto_provision")
_VLAN_LINE = re.compile(r"^\s*(\d{1,4})\s+([A-Za-z0-9_.\-]+)")


# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #
def setup_logging(verbose: bool = False) -> None:
    """Console output for the operator, rotating file log for evidence."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.Formatter.converter = time.gmtime  # timestamps in UTC
    formatter = logging.Formatter(
        "%(asctime)sZ %(levelname)-7s %(message)s", datefmt="%Y-%m-%dT%H:%M:%S"
    )

    LOG.setLevel(logging.DEBUG)
    for handler in list(LOG.handlers):
        handler.close()
    LOG.handlers.clear()

    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    LOG.addHandler(file_handler)

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    console.setFormatter(formatter)
    LOG.addHandler(console)


# --------------------------------------------------------------------------- #
# Pure logic (unit-tested in tests/test_auto_provision.py)
# --------------------------------------------------------------------------- #
def parse_vlans(output: str) -> Dict[int, str]:
    """Parse {vlan_id: name} from `show vlan brief` (IOS) / `show vlan` (EOS)."""
    vlans: Dict[int, str] = {}
    for line in output.splitlines():
        match = _VLAN_LINE.match(line)
        if not match:
            continue
        vlan_id = int(match.group(1))
        if 1 <= vlan_id <= 4094:
            vlans[vlan_id] = match.group(2)
    return vlans


def plan_vlan_commands(
    existing: Dict[int, str], desired: Dict[int, str]
) -> Tuple[List[str], List[str], List[str]]:
    """Return (commands, actions, warnings) for the minimal VLAN change set.

    Existing VLANs with the right name produce nothing - that is what makes
    the second run of the script a no-op.
    """
    commands: List[str] = []
    actions: List[str] = []
    warnings: List[str] = []

    for vlan_id, name in sorted(desired.items()):
        if vlan_id not in existing:
            commands.extend([f"vlan {vlan_id}", f"name {name}"])
            actions.append(f"create VLAN {vlan_id} ({name})")
        elif existing[vlan_id].lower() != name.lower():
            commands.extend([f"vlan {vlan_id}", f"name {name}"])
            action = f"rename VLAN {vlan_id}: {existing[vlan_id]} -> {name}"
            actions.append(action)
            warnings.append(action)
    return commands, actions, warnings


def required_baseline(device_type: str) -> List[Tuple[str, List[str], str]]:
    """(marker found in running-config, commands, description) per platform."""
    if device_type.startswith("arista"):
        return [
            (
                f"ntp server {NTP_SERVER}",
                [f"ntp server {NTP_SERVER}"],
                "NTP server",
            ),
            (
                f"logging host {SYSLOG_SERVER}",
                [f"logging host {SYSLOG_SERVER}"],
                "syslog host",
            ),
            # EOS banner is multi-line and terminated with EOF
            (BANNER_TEXT, ["banner motd", BANNER_TEXT, "EOF"], "MOTD banner"),
        ]
    return [
        (
            f"ntp server {NTP_SERVER}",
            [f"ntp server {NTP_SERVER}"],
            "NTP server",
        ),
        (
            f"logging host {SYSLOG_SERVER}",
            [f"logging host {SYSLOG_SERVER}"],
            "syslog host",
        ),
        (BANNER_TEXT, [f"banner motd ^C {BANNER_TEXT} ^C"], "MOTD banner"),
    ]


def plan_baseline_commands(
    running_config: str, device_type: str
) -> Tuple[List[str], List[str]]:
    """Return (commands, actions) for baseline lines not already configured."""
    commands: List[str] = []
    actions: List[str] = []
    for marker, cmds, description in required_baseline(device_type):
        if marker not in running_config:
            commands.extend(cmds)
            actions.append(f"set {description}")
    return commands, actions


# --------------------------------------------------------------------------- #
# Device I/O
# --------------------------------------------------------------------------- #
def write_backup(filename: str, content: str) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    path = BACKUP_DIR / filename
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    return path


def connect(device: dict, username: str, password: str, enable_secret: str):
    device_type = device["device_type"]
    params = {
        "device_type": device_type,
        "host": device["ip"],
        "port": int(device.get("port", 22)),
        "username": username,
        "password": password,
        "conn_timeout": int(device.get("conn_timeout", 15)),
        "timeout": int(device.get("timeout", 30)),
        "fast_cli": False,
    }
    if device_type.startswith("cisco"):
        params["secret"] = enable_secret

    connection = ConnectHandler(**params)
    if device_type.startswith("cisco") and not connection.check_enable_mode():
        connection.enable()
    return connection


def process_device(
    device: dict,
    username: str,
    password: str,
    enable_secret: str,
    run_ts: str,
    dry_run: bool = False,
) -> None:
    hostname = device["hostname"]
    device_type = device["device_type"]
    LOG.info("%s (%s): connecting", hostname, device["ip"])

    connection = connect(device, username, password, enable_secret)
    try:
        # --- state before -------------------------------------------------
        pre_config = connection.send_command("show running-config")
        pre_brief = connection.send_command("show ip interface brief")
        write_backup(f"{hostname}_{run_ts}_backup.cfg", pre_config)
        write_backup(f"{hostname}_{run_ts}_ipbrief_before.txt", pre_brief)
        LOG.info("%s: pre-change backup saved (%d bytes)", hostname, len(pre_config))

        # --- compute the minimal change set -------------------------------
        existing_vlans = parse_vlans(connection.send_command(VLAN_SHOW_CMD[device_type]))
        vlan_cmds, vlan_actions, vlan_warnings = plan_vlan_commands(
            existing_vlans, STANDARD_VLANS
        )
        base_cmds, base_actions = plan_baseline_commands(pre_config, device_type)

        for warning in vlan_warnings:
            LOG.warning("%s: %s", hostname, warning)

        commands = vlan_cmds + base_cmds
        actions = vlan_actions + base_actions

        if not actions:
            LOG.info("%s: no changes needed (already compliant)", hostname)
        elif dry_run:
            LOG.info("%s: DRY RUN would apply: %s", hostname, "; ".join(actions))
        else:
            output = connection.send_config_set(commands)
            LOG.debug("%s: config output:\n%s", hostname, output)
            for action in actions:
                LOG.info("%s: applied - %s", hostname, action)
            connection.save_config()
            LOG.info("%s: running-config saved to startup-config", hostname)

        # --- state after --------------------------------------------------
        post_brief = connection.send_command("show ip interface brief")
        post_config = connection.send_command("show running-config")
        write_backup(f"{hostname}_{run_ts}_ipbrief_after.txt", post_brief)
        write_backup(f"{hostname}_{run_ts}_post.cfg", post_config)
        LOG.info("%s: post-change capture saved", hostname)
    finally:
        connection.disconnect()


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def load_inventory(path: Path) -> List[dict]:
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    devices = payload.get("devices") or []
    if not devices:
        raise ValueError(f"No devices found in {path}")
    for device in devices:
        missing = {"hostname", "ip", "device_type"} - set(device)
        if missing:
            raise ValueError(f"Inventory entry missing {sorted(missing)}: {device}")
    return devices


def resolve_credentials(args) -> Tuple[str, str, str]:
    username = args.username or os.environ.get("TVI_USER", "admin")
    password = os.environ.get("TVI_PASSWORD")
    if not password:
        password = getpass(f"SSH password for {username}: ")
    enable_secret = os.environ.get("TVI_ENABLE_SECRET") or password
    return username, password, enable_secret


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="TVI baseline provisioning and configuration backup"
    )
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument(
        "--only",
        default="",
        help="comma-separated hostnames to target (default: all)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report changes without applying them",
    )
    parser.add_argument(
        "--username",
        default=None,
        help="SSH username (default: $TVI_USER or admin)",
    )
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    setup_logging(args.verbose)
    devices = load_inventory(args.inventory)

    if args.only:
        wanted = {name.strip() for name in args.only.split(",") if name.strip()}
        known = {device["hostname"] for device in devices}
        unknown = wanted - known
        if unknown:
            LOG.error("Unknown hostname(s) in --only: %s", ", ".join(sorted(unknown)))
            return 2
        devices = [device for device in devices if device["hostname"] in wanted]

    username, password, enable_secret = resolve_credentials(args)
    run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    LOG.info(
        "Run started: %d device(s), stamp %s%s",
        len(devices),
        run_ts,
        " [DRY RUN]" if args.dry_run else "",
    )

    succeeded: List[str] = []
    failed: List[str] = []
    for device in devices:
        hostname = device["hostname"]
        try:
            process_device(
                device, username, password, enable_secret, run_ts, args.dry_run
            )
            succeeded.append(hostname)
        except NetmikoAuthenticationException:
            failed.append(hostname)
            LOG.error("%s (%s): authentication failed", hostname, device["ip"])
        except NetmikoTimeoutException:
            failed.append(hostname)
            LOG.error("%s (%s): connection timed out", hostname, device["ip"])
        except Exception as exc:  # one bad node must not stop the run
            failed.append(hostname)
            LOG.exception("%s (%s): unexpected error: %s", hostname, device["ip"], exc)

    LOG.info("Run finished: %d succeeded, %d failed", len(succeeded), len(failed))
    if failed:
        LOG.error("Failed devices: %s", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
