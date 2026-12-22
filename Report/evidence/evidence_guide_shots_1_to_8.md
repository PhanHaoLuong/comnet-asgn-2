# TechViet Innovations — Screenshot Evidence Guide (Shots 1–8)

Reference guide for writing the Assignment 2 report using the consolidated 8-shot evidence set captured from the EVE-NG lab. Each shot bundles multiple CLI commands via `terminal length 0` on a representative node to keep the report concise.

## Quick Overview (Shots 1–8)

| Shot | Node | What It Proves |
| :--- | :--- | :--- |
| **Shot 1** | Full Lab Topology | Physical cabling, node layout, and active HQ-to-Hanoi path |
| **Shot 2** | `HCMC-CORE-SW01` | Core LACP port-channels, MSTP config, VRRP gateways, LLDP links |
| **Shot 3** | `HCMC-ACC-SW01` | VLANs, blackhole ports, 802.1Q trunks, LACP EtherChannel, MSTP match |
| **Shot 4** | `HCMC-ACC-SW01` | L2 security: Port Security, DHCP Snooping, and DAI |
| **Shot 5** | `HCMC-ACC-SW01` | Management hardening: SSH v2, `MGMT-SSH-ONLY` ACL, 2048-bit RSA key |
| **Shot 6** | `HCMC-SRV01` | Static IP, default gateway, and live SSH login into `HCMC-ACC-SW01` |
| **Shot 7** | `HCMC-EDGE-RTR01` | OSPF neighbors, eBGP/iBGP peers, and learned BGP routes |
| **Shot 8** | `HCMC-EDGE-RTR01` | IKEv2 SA and IPsec SA protecting GRE `Tunnel1` |

---

## Detailed Breakdown

### Shot 1 — Lab Topology & Cabling

* **Node:** Full EVE-NG Canvas
* **What to write in the report:** Shows the complete TechViet Innovations multi-site network layout and wiring (HQ core/access/edge/server, dual ISPs, Hanoi and Da Nang branches, DC spine-leaf, ZTNA gateway, and remote worker).
* **Powered-on nodes visible in the capture:** `HCMC-SRV01`, `HCMC-ACC-SW01`, `HCMC-CORE-SW01`, `HCMC-CORE-SW02`, `HCMC-EDGE-RTR01`, `ISP-A-RTR01`, `ISP-B-RTR01`, `HANOI-RND-RTR01`, `HANOI-RND-SW01`, and `hn-pc-v20` (HQ-to-Hanoi test path).
* **Powered-off nodes in the capture:** `HCMC-ACC-SW02`, `HCMC-TEST-PC01`, `HANOI-RND-SW02`, `DANANG-LOG-RTR01`, `DANANG-LOG-SW01`, `dn-pc-v30`, `dn-pc-v50`, `REMOTE-WORKER01`, `HCMC-ZTNA-GW01`, `HCMC-DC-SPINE01/02`, and `HCMC-DC-LEAF01/02` (kept off to conserve RAM).

### Shot 2 — Core Switching (LACP, MSTP, VRRP, LLDP)

* **Node:** `HCMC-CORE-SW01` (Arista vEOS)
* **Commands run:** `terminal length 0`, `show port-channel dense`, `show spanning-tree mst configuration`, `show vrrp brief`, `show lldp neighbors`
* **Key verified outputs:**
  * **LACP Port-Channels:** `Po10(U)` LACP(a) bundled with `Et1(PG+)` and `Et2(PG+)` (inter-core to SW02); `Po11(U)` LACP(a) bundled with `Et3(PG+)` and `Et4(PG+)` (to `HCMC-ACC-SW01`); `Po12(D)` LACP(a) on `Et5(G-)` and `Et6(G-)` (down only because `HCMC-ACC-SW02` was powered off). *(Note: this EOS release deprecates `show port-channel summary` in favor of `show port-channel dense`.)*
  * **MSTP:** Region name `TVI-MST`, Revision `1`, 3 instances configured — Instance 0 (`1-9,11-19,21-29,31-39,41-49,51-59,61-89,91-98,101-4094`), Instance 1 (`10,20,30,40,90,99`), Instance 2 (`50,60,100`).
  * **VRRP (v2, priority 110, state Master):** `Vl10` (VIP `10.10.10.1`), `Vl40` (VIP `10.10.40.1`), `Vl60` (VIP `10.10.16.1`), `Vl99` (VIP `10.10.99.1`).
  * **LLDP Neighbors:** `Et1` connects to `HCMC-CORE-SW02` `Ethernet1` (TTL 120), and `Et2` connects to `HCMC-CORE-SW02` `Ethernet2` (TTL 120).
* **Caveat for report writer:** `Vl60` shows `Master` on `HCMC-CORE-SW01` instead of `Backup`, and `Vl90` is not present in `show vrrp brief` / `show ip interface brief`. Verify with the team before describing `Vl60` as `Backup` or referencing a `Vl90` inter-core SVI.

### Shot 3 — Access Switching (VLANs, Blackhole, Trunks, LACP, MSTP)

* **Node:** `HCMC-ACC-SW01` (Cisco vIOS-L2)
* **Commands run:** `terminal length 0`, `show vlan brief`, `show interfaces trunk`, `show etherchannel summary`, `show spanning-tree mst configuration`
* **Key verified outputs:**
  * **VLANs:** `10` (`EXEC_FINANCE`), `40` (`GUEST`), `60` (`HQ_STAFF`), `99` (`MANAGEMENT`, port `Gi1/0`), and `999` (`BLACKHOLE`, unused ports `Gi1/1`, `Gi1/2`, `Gi1/3`).
  * **Trunks:** `Po1` and `Po2` running `802.1q` (trunking, mode `on`), native VLAN `999`, carrying and forwarding VLANs `10,40,60,99`.
  * **LACP EtherChannel:** Group 1 `Po1(SU)` with `Gi0/0(P)` and `Gi0/1(P)`; Group 2 `Po2(SU)` with `Gi0/2(P)` and `Gi0/3(P)`.
  * **MSTP:** Region `TVI-MST`, Revision `1`, Instances 0, 1, and 2 — exact VLAN mapping match with `HCMC-CORE-SW01` (Shot 2).

### Shot 4 — Layer 2 Security (Port Security, DHCP Snooping, DAI)

* **Node:** `HCMC-ACC-SW01` (Cisco vIOS-L2)
* **Commands run:** `terminal length 0`, `show port-security`, `show ip dhcp snooping`, `show ip arp inspection`
* **Key verified outputs:**
  * **Port Security:** `Gi1/0` (facing `HCMC-SRV01`) configured with MaxSecureAddr `1`, CurrentAddr `1`, SecurityViolation `0`, action `Restrict`.
  * **DHCP Snooping:** Enabled globally, gleaning disabled, configured and operational on VLANs `10,40,60,99`. Option 82 insertion disabled, untrusted Option 82 disallowed, `hwaddr` and `giaddr` verification enabled. Trusted ports (allow option: yes, unlimited pps): `Gi0/0`, `Gi0/1`, `Gi0/2`, `Gi0/3`, `Gi1/0`, `Po1`, and `Po2`.
  * **Dynamic ARP Inspection (DAI):** Enabled and Active on VLANs `10`, `40`, `60`, and `99`, with ACL/DHCP logging set to `Deny`. Forwarded ARP counts: `14` (VLAN 10), `14` (VLAN 40), `14` (VLAN 60), `23` (VLAN 99); `0` drops and `0` validation failures. *(Note: extra Source Mac, Destination Mac, and IP Address validation checks remain Disabled — IOS default.)*

### Shot 5 — Management Plane Hardening (SSH v2, ACL, RSA Key)

* **Node:** `HCMC-ACC-SW01` (Cisco vIOS-L2)
* **Commands run:** `terminal length 0`, `show ip ssh`, `show ip access-lists`, `show crypto key mypubkey rsa`
* **Key verified outputs:**
  * **SSH Status:** SSH Enabled - version `2.0`; encryption `aes128-ctr`, `aes192-ctr`, `aes256-ctr`; timeout `120` secs; retries `3`.
  * **Management ACL:** Standard IP access list `MGMT-SSH-ONLY` shows `10 permit 10.10.99.10 (4 matches)` and `20 deny any log`, proving only `HCMC-SRV01` (`10.10.99.10`) is permitted and hits matched during SSH testing.
  * **RSA Key Pair:** Key `HCMC-ACC-SW01.tvi.local` (generated 16:43:05 UTC Dec 21 2026), non-exportable General Purpose Key, 2048-bit modulus (a secondary `TP-self-signed-4294967295` key below it is partially clipped at the bottom edge, which does not affect the SSH key).

### Shot 6 — Server Static Network Config & Live SSH Verification

* **Node:** `HCMC-SRV01` (Linux server)
* **Commands run:** `ip a`, `ip route`, `ssh -o kexalgorithms=diffie-hellman-group14-sha1 -o hostkeyalgorithms=ssh-rsa -l admin 10.10.99.103`
* **Key verified outputs:**
  * **IP & Gateway:** `eth0` is `UP` with static IP `10.10.99.10/24` (`eth1` is `DOWN`); default route points via `10.10.99.1` dev `eth0` proto static.
  * **Live SSH Login:** Successfully negotiated SSH with `HCMC-ACC-SW01` (`10.10.99.103`), passed password prompt, displayed the IOSv banner, and landed directly on the `HCMC-ACC-SW01#` privileged prompt.
  * **Note on SSH flags:** Ubuntu's newer OpenSSH client rejects legacy SHA-1 key exchange and `ssh-rsa` host keys by default, so `-o kexalgorithms=diffie-hellman-group14-sha1 -o hostkeyalgorithms=ssh-rsa` was used to connect to Cisco IOSv.

### Shot 7 — Edge Routing (OSPF, eBGP/iBGP, BGP Table)

* **Node:** `HCMC-EDGE-RTR01` (Cisco IOSv)
* **Commands run:** `terminal length 0`, `show ip ospf neighbor`, `show ip bgp summary`, `show ip route bgp`
* **Key verified outputs:**
  * **OSPF Neighbors:** `10.10.255.1` (`FULL/BDR`, `10.255.0.1`, `Gi0/2` — `HCMC-CORE-SW01`) and `10.10.255.2` (`FULL/BDR`, `10.255.0.5`, `Gi0/3` — `HCMC-CORE-SW02`).
  * **BGP Summary (Router ID `10.10.255.5`, Local AS `65000`):**
    * `10.255.0.130` (AS `65000`, iBGP Hanoi): Up `00:11:57`, `1` prefix received.
    * `10.255.0.134` (AS `65000`, iBGP Da Nang): `Idle` (Da Nang router powered off during capture).
    * `192.0.2.2` (AS `65200`, ISP-B): Up `00:13:55`, `9` prefixes received.
    * `198.51.100.2` (AS `65100`, ISP-A): Up `00:14:12`, `9` prefixes received.
  * **Learned BGP Routes:** `10.20.0.0/16 [200/0]` via `10.255.0.130` (Hanoi internal); `8.8.8.8`, `198.51.100.4/30`, `198.51.100.8/30`, `198.51.100.252/30`, and `203.0.113.8/29` via `198.51.100.2`; `192.0.2.4/30` and `192.0.2.8/30` via `192.0.2.2`.

### Shot 8 — Site-to-Site IPsec VPN (IKEv2 & IPsec SAs)

* **Node:** `HCMC-EDGE-RTR01` (Cisco IOSv)
* **Commands run:** `terminal length 0`, `show crypto ikev2 sa`, `show crypto ipsec sa`
* **Key verified outputs:**
  * **IKEv2 SA:**
    * Tunnel-id 1 (Hanoi): Local `203.0.113.3/500` to Remote `203.0.113.10/500`, Status `READY` (AES-CBC 256-bit, PRF SHA256, Hash SHA256, DH Group 14, Auth PSK, Life/Active `86400/755` sec).
    * Tunnel-id 2 (Da Nang): Local `203.0.113.3/500` to Remote `203.0.113.18/500`, Status `IN-NEG` (Da Nang router powered off during capture).
  * **IPsec SA (`Tunnel1`):** GRE protocol `47` protected in Transport mode between `203.0.113.3` and `203.0.113.10`; `#pkts encaps: 56`, `encrypt: 56`, `digest: 56`, `#pkts decaps: 55`, `decrypt: 55`, `verify: 55`, `0` send/receive errors; inbound ESP `esp-256-aes esp-sha256-hmac`, Status: `ACTIVE(ACTIVE)`. *(The outbound ESP section is cut off below the frame edge, but encaps/encrypt counters and inbound active status confirm bidirectional traffic.)*

---

## Companion Capture & Notes for Report Sync

* **Supplementary DHCP Leases Proof (on `HCMC-SRV01`):** Outside Shots 1–8, keep the saved `/var/lib/dhcp/dhcpd.leases` capture handy for the branch DHCP section — it proves all three branch VPCS clients received active leases on December 22, 2026:
  * Da Nang VLAN 30: `10.30.28.100`, MAC `00:50:79:66:68:16` (`17:50:00 – 18:00:00`, binding state `active`)
  * Da Nang VLAN 50: `10.30.128.100`, MAC `00:50:79:66:68:17` (`17:50:03 – 18:00:03`, binding state `active`)
  * Hanoi VLAN 20: `10.20.16.100`, MAC `00:50:79:66:68:15` (`17:54:49 – 18:04:49`, binding state `active`)
* **Caption reminder for Shots 7 & 8:** Add a brief one-line caption explaining that `DANANG-LOG-RTR01` was powered off during Shots 7 and 8 to save RAM (explaining `10.255.0.134` `Idle` and `Tunnel2` `IN-NEG`), and pair with the `dhcpd.leases` proof to show Da Nang previously pulled active leases over `Tunnel2`.
* **Config changes layered on top of the base lab (to keep report & topology aligned):**
  * `HCMC-CORE-SW01` / `SW02`: `ip routing`, `Loopback0` (`10.10.255.1/32`, `10.10.255.2/32`), routed `Ethernet7` uplinks (`10.255.0.1/30`, `10.255.0.5/30`), and OSPF Area 0. `Po10` is already configured and up on `HCMC-CORE-SW01`.
  * `HCMC-EDGE-RTR01`: `bgp redistribute-internal` added under `router bgp 65000`.
  * `HCMC-ACC-SW01`: `ip dhcp snooping vlan 10,40,60,99` and `ip arp inspection vlan 10,40,60,99` re-applied and saved (`%GRUB-5-CONFIG_WRITTEN`).
  * Branch test access ports & VPCS clients: `HANOI-RND-SW01` `Gi0/3` (VLAN 20, `hn-pc-v20`), `DANANG-LOG-SW01` `Gi0/1` (VLAN 30, `dn-pc-v30`) and `Gi0/2` (VLAN 50, `dn-pc-v50`).
* **Saving reminder (for future lab edits):** Always run `write memory`, plus `bash sync` on Arista vEOS cores, wait 15–20 seconds before clicking **Stop**, and only then close the lab/VM.