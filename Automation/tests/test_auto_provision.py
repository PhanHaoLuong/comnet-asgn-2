"""Unit tests for the pure logic in auto_provision.py.

Run from the Automation directory:
    python3 -m unittest discover -s tests -v

These tests do not need a lab or Netmiko installed at import time if run in
an environment with the requirements installed; they cover the parsing and
idempotency decisions that the Step 9 rubric grades.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auto_provision import (  # noqa: E402
    BANNER_TEXT,
    NTP_SERVER,
    SYSLOG_SERVER,
    parse_vlans,
    plan_baseline_commands,
    plan_vlan_commands,
    required_baseline,
)

CISCO_SHOW_VLAN_BRIEF = """\
VLAN Name                             Status    Ports
---- -------------------------------- --------- -------------------------------
1    default                          active    Gi0/1, Gi0/2
10   EXEC_FINANCE                     active
20   RND_ENGINEERING                  active

VLAN Type  SAID       MTU   Parent RingNo BridgeNo Stp  BrdgMode Trans1 Trans2
"""

ARISTA_SHOW_VLAN = """\
VLAN  Name                             Status    Ports
----- -------------------------------- --------- -------------------------------
1     default                          active    Et1, Et2
10    EXEC_FINANCE                     active
99    MANAGEMENT                       active
"""


class ParseVlansTests(unittest.TestCase):
    def test_cisco_output(self):
        vlans = parse_vlans(CISCO_SHOW_VLAN_BRIEF)
        self.assertEqual(vlans[1], "default")
        self.assertEqual(vlans[10], "EXEC_FINANCE")
        self.assertEqual(vlans[20], "RND_ENGINEERING")

    def test_arista_output(self):
        vlans = parse_vlans(ARISTA_SHOW_VLAN)
        self.assertEqual(vlans[99], "MANAGEMENT")
        self.assertNotIn(20, vlans)


class PlanVlanTests(unittest.TestCase):
    def test_creates_only_missing_vlans(self):
        existing = {1: "default", 10: "EXEC_FINANCE"}
        desired = {10: "EXEC_FINANCE", 20: "RND_ENGINEERING", 30: "LOGISTICS_OPS", 99: "MANAGEMENT"}
        commands, actions, warnings = plan_vlan_commands(existing, desired)
        self.assertEqual(
            commands,
            ["vlan 20", "name RND_ENGINEERING", "vlan 30", "name LOGISTICS_OPS", "vlan 99", "name MANAGEMENT"],
        )
        self.assertEqual(len(actions), 3)
        self.assertEqual(warnings, [])

    def test_second_run_is_a_noop(self):
        existing = {10: "EXEC_FINANCE", 20: "RND_ENGINEERING", 30: "LOGISTICS_OPS", 99: "MANAGEMENT"}
        desired = {10: "EXEC_FINANCE", 20: "RND_ENGINEERING", 30: "LOGISTICS_OPS", 99: "MANAGEMENT"}
        commands, actions, warnings = plan_vlan_commands(existing, desired)
        self.assertEqual(commands, [])
        self.assertEqual(actions, [])
        self.assertEqual(warnings, [])

    def test_renames_wrong_name(self):
        existing = {10: "WRONG_NAME"}
        desired = {10: "EXEC_FINANCE"}
        commands, actions, warnings = plan_vlan_commands(existing, desired)
        self.assertEqual(commands, ["vlan 10", "name EXEC_FINANCE"])
        # a rename is an applied change (it must not fall through as "no changes")
        self.assertEqual(actions, ["rename VLAN 10: WRONG_NAME -> EXEC_FINANCE"])
        self.assertEqual(warnings, ["rename VLAN 10: WRONG_NAME -> EXEC_FINANCE"])


class BaselineTests(unittest.TestCase):
    def test_cisco_pushes_missing_only(self):
        running = f"ntp server {NTP_SERVER}\ninterface Gi0/1\n"
        commands, actions = plan_baseline_commands(running, "cisco_ios")
        self.assertNotIn(f"ntp server {NTP_SERVER}", commands)
        self.assertTrue(any(SYSLOG_SERVER in cmd for cmd in commands))
        self.assertTrue(any(BANNER_TEXT in cmd for cmd in commands))
        self.assertEqual(len(actions), 2)

    def test_compliant_device_is_noop(self):
        running = f"ntp server {NTP_SERVER}\nlogging host {SYSLOG_SERVER}\nbanner motd {BANNER_TEXT}\n"
        commands, actions = plan_baseline_commands(running, "cisco_ios")
        self.assertEqual(commands, [])
        self.assertEqual(actions, [])

    def test_arista_uses_multiline_banner(self):
        entries = required_baseline("arista_eos")
        self.assertEqual(entries[-1][1], ["banner motd", BANNER_TEXT, "EOF"])


if __name__ == "__main__":
    unittest.main()
