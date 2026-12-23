# SSH baseline — how every device is made reachable

Run these on each device **before** the automation can touch it. This is
A2's and B2's job during image import / topology build; C documents it.

Use the same `admin` account with a 12+ character secret on every node.
Never commit the secret: it is typed on the console, and passed to the
scripts through an environment variable or `getpass`.

---

## Cisco vIOS router and vIOS-L2 switch

```
configure terminal
hostname <HOSTNAME>
ip domain name tvi.lab
no ip domain-lookup
service password-encryption
username admin privilege 15 secret <SECRET>
crypto key generate rsa modulus 2048
ip ssh version 2
line vty 0 4
 transport input ssh
 login local
 exec-timeout 10 0
end
write memory
```

Check: `show ip ssh` -> `SSH Enabled - version 2.0`; from SRV01:
`ssh admin@<ip>`.

> **vIOS-L2 note:** create the management VLAN before the SVI —
> `vlan 99` / `name MANAGEMENT` / `exit`, then
> `interface Vlan99` / `ip address <ip> 255.255.255.0` / `no shutdown`.

---

## Arista vEOS switch

```
configure terminal
hostname <HOSTNAME>
username admin privilege 15 role network-admin secret <SECRET>
management ssh
   idle-timeout 30
   login max-attempts 5
   no shutdown
management api http-commands
   no shutdown
ntp server 10.10.99.10
end
write memory
```

Check: from SRV01 `ssh admin@<ip>`.

> **vEOS note:** enable SSH **before** you try to automate, and
> `write memory` (or `copy running-config startup-config`) after every
> change — `auto_provision.py` does not trust unsaved state.
> Management addressing for the DC nodes: A2/B1 confirm whether it is a
> `Vlan99` SVI, a management loopback advertised by OSPF, or `Management1`.

---

## Management addressing (from the Dec 22 configs; verify against live lab)

| Device / range | Address | Notes |
|---|---|---|
| HCMC-CORE-SW01/02 | `10.10.99.2` / `.3` | Vlan99 SVI; VRRP VIP `10.10.99.1` |
| HCMC-ACC-SW01/02 | `10.10.99.103` / `.104` | Vlan99 SVI |
| HCMC-EDGE-RTR01 | `10.10.255.5` **proposed** | no Vlan99 SVI in config — Loopback0 |
| HCMC-DC-* (4) | `10.10.255.6`–`.9` **proposed** | no mgmt interface in DC configs yet |
| HCMC-SRV01 | `10.10.99.10` | automation / DHCP / DNS / NTP |
| HCMC-ZTNA-GW01 | `10.10.70.2` (DMZ 70) | public `203.0.113.5` via static NAT |
| HANOI-RND-RTR01 | `10.20.99.1` | Gi0/2.99 |
| HANOI-RND-SW01/02 | `10.20.99.113` / `.114` | Vlan99 SVI |
| DANANG-LOG-RTR01 | `10.30.99.1` | Gi0/2.99 |
| DANANG-LOG-SW01 | `10.30.99.116` | Vlan99 SVI |

Both lists live in `inventory.yaml` and `hosts.ini` — if the plan changes,
change both in one commit.

---

## Verification order for a fresh node

1. Console: apply the block above, `write memory`.
2. From SRV01: `ping <mgmt-ip>` — resolves any L2/VLAN problem first.
3. `ssh admin@<mgmt-ip>` — proves vty / SSH / key problem is fixed.
4. Only then run `python auto_provision.py --only <HOSTNAME> --dry-run`.
