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

## Management addressing (provisional, until A1 signs off)

| Range | Site | Notes |
|---|---|---|
| `10.10.99.0/24` | HCMC | gateway `10.10.99.1` (VRRP on CORE-SW01/02) |
| `10.20.99.0/24` | Hanoi | reached over OSPF from HQ |
| `10.30.99.0/24` | Da Nang | reached over OSPF from HQ |
| `10.10.99.10` | HCMC-SRV01 | automation / DHCP / DNS / NTP |
| `10.10.99.11` | HCMC-ZTNA-GW01 | WireGuard gateway |

Device management IPs are in `inventory.yaml`. If A1 changes the management
plan, change `inventory.yaml` and `hosts.ini` — two files, one commit.

---

## Verification order for a fresh node

1. Console: apply the block above, `write memory`.
2. From SRV01: `ping <mgmt-ip>` — resolves any L2/VLAN problem first.
3. `ssh admin@<mgmt-ip>` — proves vty / SSH / key problem is fixed.
4. Only then run `python auto_provision.py --only <HOSTNAME> --dry-run`.
