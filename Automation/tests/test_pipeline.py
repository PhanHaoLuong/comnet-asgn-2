"""End-to-end tests of the provisioning pipeline with a mocked Netmiko device.

No lab needed. Proves the claims behind the Step 9 rubric:

  * first run against a bare device sends only the missing VLANs / baseline lines
  * a second run against the same (now compliant) device sends NO config commands
    and does not save — the idempotency claim
  * --dry-run connects, reads and reports, but sends nothing
  * an Arista vEOS device takes the multi-line banner syntax and no enable step
  * a VLAN with the wrong name is renamed (a rename must not report "no changes")
  * a dead device is logged and skipped; healthy devices still finish; exit 1

Run from Automation/:
    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import auto_provision as ap  # noqa: E402
from netmiko import NetmikoTimeoutException  # noqa: E402


def cisco_vlans(rows: str) -> str:
    return (
        "VLAN Name                             Status    Ports\n"
        "---- -------------------------------- --------- -------------------------------\n"
        + rows
    )


FRESH_RUNNING = "hostname TEST-SW01\n!\ninterface Vlan1\n no ip address\n!\nend\n"
FRESH_VLANS = cisco_vlans("1    default                          active    Gi0/1\n")

COMPLIANT_RUNNING = f"""hostname TEST-SW01
ntp server {ap.NTP_SERVER}
logging host {ap.SYSLOG_SERVER}
banner motd {ap.BANNER_TEXT}
vlan 10
 name EXEC_FINANCE
vlan 20
 name RND_ENGINEERING
vlan 30
 name LOGISTICS_OPS
vlan 99
 name MANAGEMENT
end
"""

COMPLIANT_VLANS = cisco_vlans(
    "1    default                          active    Gi0/1\n"
    "10   EXEC_FINANCE                     active\n"
    "20   RND_ENGINEERING                  active\n"
    "30   LOGISTICS_OPS                    active\n"
    "99   MANAGEMENT                       active\n"
)

ARISTA_VLANS = (
    "VLAN  Name                             Status    Ports\n"
    "----- -------------------------------- --------- -------------------------------\n"
    "1     default                          active    Et1\n"
)


class FakeConnection:
    """Minimal stand-in for a Netmiko connection to one device."""

    def __init__(self, host: str, state: dict):
        self.host = host
        self.state = state
        self.commands = []
        self.sent = []
        self.saved = 0
        self.enabled = False
        self.disconnected = False

    # -- Netmiko surface used by auto_provision.py -------------------------
    def check_enable_mode(self):
        return self.enabled

    def enable(self):
        self.enabled = True

    def send_command(self, command):
        self.commands.append(command)
        if command == "show running-config":
            return self.state["running"]
        if command in ("show vlan brief", "show vlan"):
            return self.state["vlans"]
        if command == "show ip interface brief":
            return "Interface IP-Address OK? Method Status Protocol\nGi0/0 unassigned YES NVRAM up up\n"
        raise AssertionError(f"unexpected command sent: {command!r}")

    def send_config_set(self, commands):
        self.sent.append(list(commands))
        return "config applied"

    def save_config(self):
        self.saved += 1

    def disconnect(self):
        self.disconnected = True


class PipelineTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

        self._orig = (ap.BACKUP_DIR, ap.LOG_DIR, ap.LOG_FILE)
        ap.BACKUP_DIR = self.base / "backups"
        ap.LOG_DIR = self.base / "logs"
        ap.LOG_FILE = ap.LOG_DIR / "automation.log"
        self.addCleanup(self._restore_paths)
        ap.setup_logging()

        self.connections: list[FakeConnection] = []

    def _restore_paths(self):
        for handler in list(ap.LOG.handlers):
            handler.close()
        ap.LOG.handlers.clear()
        ap.BACKUP_DIR, ap.LOG_DIR, ap.LOG_FILE = self._orig

    def factory_for(self, states: dict, dead: set | None = None):
        dead = dead or set()

        def factory(**params):
            host = params["host"]
            if host in dead:
                raise NetmikoTimeoutException(f"connection timed out to {host}")
            conn = FakeConnection(host, states[host])
            self.connections.append(conn)
            return conn

        return factory

    def log_text(self) -> str:
        for handler in ap.LOG.handlers:
            handler.flush()
        return ap.LOG_FILE.read_text(encoding="utf-8")

    # ------------------------------------------------------------------ tests
    def test_first_run_applies_missing_vlans_and_baseline(self):
        device = {"hostname": "TEST-SW01", "ip": "192.0.2.1", "device_type": "cisco_ios"}
        states = {"192.0.2.1": {"running": FRESH_RUNNING, "vlans": FRESH_VLANS}}

        with mock.patch.object(ap, "ConnectHandler", side_effect=self.factory_for(states)):
            ap.process_device(device, "admin", "pw", "pw", "20260101T000000Z")

        conn = self.connections[0]
        self.assertTrue(conn.enabled, "Cisco device must enter enable mode")
        self.assertTrue(conn.disconnected)
        self.assertEqual(conn.saved, 1)
        self.assertEqual(len(conn.sent), 1)
        cmds = conn.sent[0]
        for expected in (
            "vlan 10", "name EXEC_FINANCE",
            "vlan 20", "name RND_ENGINEERING",
            "vlan 30", "name LOGISTICS_OPS",
            "vlan 99", "name MANAGEMENT",
            f"ntp server {ap.NTP_SERVER}",
            f"logging host {ap.SYSLOG_SERVER}",
            f"banner motd ^C {ap.BANNER_TEXT} ^C",
        ):
            self.assertIn(expected, cmds)
        self.assertNotIn("vlan 40", cmds)

        backups = ap.BACKUP_DIR
        for suffix in ("_backup.cfg", "_ipbrief_before.txt", "_ipbrief_after.txt", "_post.cfg"):
            path = backups / f"TEST-SW01_20260101T000000Z{suffix}"
            self.assertTrue(path.is_file(), f"missing {path.name}")
        self.assertEqual(
            (backups / "TEST-SW01_20260101T000000Z_backup.cfg").read_text(encoding="utf-8").rstrip(),
            FRESH_RUNNING.rstrip(),
        )

    def test_second_run_is_a_noop(self):
        device = {"hostname": "TEST-SW01", "ip": "192.0.2.1", "device_type": "cisco_ios"}
        states = {"192.0.2.1": {"running": COMPLIANT_RUNNING, "vlans": COMPLIANT_VLANS}}

        with mock.patch.object(ap, "ConnectHandler", side_effect=self.factory_for(states)):
            ap.process_device(device, "admin", "pw", "pw", "20260101T010000Z")

        conn = self.connections[0]
        self.assertEqual(conn.sent, [], "compliant device must receive no config commands")
        self.assertEqual(conn.saved, 0, "compliant device must not be saved")
        self.assertIn("no changes needed", self.log_text())
        # state capture still happens before and after
        self.assertEqual(conn.commands.count("show running-config"), 2)
        self.assertEqual(conn.commands.count("show ip interface brief"), 2)

    def test_dry_run_sends_nothing(self):
        device = {"hostname": "TEST-SW01", "ip": "192.0.2.1", "device_type": "cisco_ios"}
        states = {"192.0.2.1": {"running": FRESH_RUNNING, "vlans": FRESH_VLANS}}

        with mock.patch.object(ap, "ConnectHandler", side_effect=self.factory_for(states)):
            ap.process_device(device, "admin", "pw", "pw", "20260101T020000Z", dry_run=True)

        conn = self.connections[0]
        self.assertEqual(conn.sent, [])
        self.assertEqual(conn.saved, 0)
        self.assertIn("DRY RUN", self.log_text())

    def test_arista_uses_multiline_banner_and_no_enable(self):
        device = {"hostname": "TEST-EOS01", "ip": "10.0.0.1", "device_type": "arista_eos"}
        states = {"10.0.0.1": {"running": "hostname TEST-EOS01\n!\nend\n", "vlans": ARISTA_VLANS}}

        with mock.patch.object(ap, "ConnectHandler", side_effect=self.factory_for(states)):
            ap.process_device(device, "admin", "pw", "pw", "20260101T030000Z")

        conn = self.connections[0]
        self.assertFalse(conn.enabled, "Arista must not call enable()")
        self.assertIn("show vlan", conn.commands)
        cmds = conn.sent[0]
        self.assertEqual(cmds[-3:], ["banner motd", ap.BANNER_TEXT, "EOF"])

    def test_wrong_vlan_name_is_renamed_not_ignored(self):
        device = {"hostname": "TEST-SW01", "ip": "192.0.2.1", "device_type": "cisco_ios"}
        vlans = COMPLIANT_VLANS.replace("EXEC_FINANCE", "OLD_NAME")
        running = COMPLIANT_RUNNING.replace("name EXEC_FINANCE", "name OLD_NAME")
        states = {"192.0.2.1": {"running": running, "vlans": vlans}}

        with mock.patch.object(ap, "ConnectHandler", side_effect=self.factory_for(states)):
            ap.process_device(device, "admin", "pw", "pw", "20260101T040000Z")

        conn = self.connections[0]
        self.assertEqual(len(conn.sent), 1, "a rename must be applied, not reported as no-op")
        self.assertIn("vlan 10", conn.sent[0])
        self.assertIn("name EXEC_FINANCE", conn.sent[0])
        self.assertEqual(conn.saved, 1)
        self.assertIn("WARNING", self.log_text())

    def test_dead_device_is_skipped_and_run_continues(self):
        inventory = self.base / "inventory.yaml"
        inventory.write_text(
            "devices:\n"
            "  - {hostname: DEAD-RTR01, ip: 10.0.0.1, device_type: cisco_ios, port: 22}\n"
            "  - {hostname: ALIVE-SW01, ip: 10.0.0.2, device_type: cisco_ios, port: 22}\n",
            encoding="utf-8",
        )
        states = {"10.0.0.2": {"running": COMPLIANT_RUNNING, "vlans": COMPLIANT_VLANS}}

        with mock.patch.object(ap, "ConnectHandler", side_effect=self.factory_for(states, dead={"10.0.0.1"})):
            with mock.patch.dict(os.environ, {"TVI_PASSWORD": "x", "TVI_USER": "admin"}):
                rc = ap.main(["--inventory", str(inventory)])

        self.assertEqual(rc, 1)
        self.assertEqual(len(self.connections), 1, "healthy device must still be processed")
        self.assertEqual(self.connections[0].host, "10.0.0.2")
        log = self.log_text()
        self.assertIn("connection timed out", log)
        self.assertIn("DEAD-RTR01", log)
        self.assertIn("1 succeeded, 1 failed", log)
        self.assertTrue(any(ap.BACKUP_DIR.glob("ALIVE-SW01_*_backup.cfg")))
        self.assertEqual(list(ap.BACKUP_DIR.glob("DEAD-RTR01_*")), [])

    def test_unknown_only_hostname_returns_2(self):
        inventory = self.base / "inventory.yaml"
        inventory.write_text(
            "devices:\n  - {hostname: A, ip: 10.0.0.1, device_type: cisco_ios, port: 22}\n",
            encoding="utf-8",
        )
        with mock.patch.dict(os.environ, {"TVI_PASSWORD": "x"}):
            rc = ap.main(["--inventory", str(inventory), "--only", "NOPE"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
