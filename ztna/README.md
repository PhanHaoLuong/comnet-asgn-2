# ZTNA proof-of-principle — WireGuard gateway

Owner: **C**. Referenced by `Report/REPORT.md` §5.3 and evidence **E5.4**.

> This is a lab proof of the *identity-first, least-privilege* idea. It is not a
> production SASE/ZTNA deployment. Say that explicitly in §5.3.

## What it demonstrates

A remote worker on the simulated internet connects to **HCMC-ZTNA-GW01** and
can reach only the subnets their role allows. Same key material, same gateway,
three outcomes:

| Role | Tunnel IP | May reach | Must NOT reach |
|---|---|---|---|
| `exec` | 10.250.0.2 | `10.10.10.0/23` (EXEC_FINANCE), DNS `10.10.99.10` | Hanoi R&D `10.20.20.0/21` |
| `rnd` | 10.250.0.3 | `10.20.20.0/21` (RND_ENGINEERING), DNS | HQ finance `10.10.10.0/23` |
| `contractor` | 10.250.0.4 | DNS `10.10.99.10` only | both corporate subnets |

## Topology

```
REMOTE-WORKER01 (Ubuntu, 203.0.113.6/29)
        │  WireGuard UDP 51820
        ▼
HCMC-ZTNA-GW01
  ens4 = 203.0.113.5/29  (public /29, same internet segment as HCMC-EDGE-RTR01)
  ens3 = 10.10.99.11/24  (management VLAN 99, inside)
        │  routed + MASQUERADE on ens3
        ▼
HQ core (10.10.99.1 VRRP) ──► corporate / branch subnets over OSPF
```

`REMOTE-WORKER01` is node **19** in the lab (Ubuntu, 512 MB). It attaches to the
ISP-A internet segment alongside the edge router. Management IPs and the public
/29 are provisional until A1 signs the IP plan.

## How the control works

1. **Identity = key pair.** One WireGuard key per role; no shared PSK, no
   "connect and you're inside".
2. **Server-side peer binding.** In `/etc/wireguard/wg0.conf`, each `[Peer]`
   has `AllowedIPs = <tunnel_ip>/32` — WireGuard's cryptokey routing only
   accepts packets sourced from that peer's tunnel address.
3. **Server-side least privilege.** `PostUp` rules accept forwarding from
   `wg0` only from the peer's tunnel IP to that role's destinations, then a
   final `-i wg0 -j DROP`. This is the actual enforcement point; a client
   editing its own config cannot widen it.
4. **Client-side routing (convenience only).** The client `AllowedIPs` list
   determines which destinations the *client* sends into the tunnel. It is not
   a security control — the gateway rules are.
5. **No L2 exposure.** The client is routed into a separate `/24` (10.250.0.0),
   not bridged into a corporate VLAN; no ARP visibility of corporate hosts.
6. **SNAT on the inside.** Tunnel traffic is masqueraded to `10.10.99.11`
   leaving ens3, so no return route for `10.250.0.0/24` has to be added to
   OSPF. Trade-off: destination ACLs see the gateway, not the user — in
   production you would route the overlay and preserve identity, or use a
   per-app proxy.

## Files

| File | Purpose |
|---|---|
| `roles.conf` | Role → tunnel IP → allowed destinations (edit here, single source) |
| `setup_ztna.sh` | Runs on HCMC-ZTNA-GW01 as root: keys (kept on re-run), `wg0.conf`, iptables, brings `wg0` up, emits client configs |
| `verify.sh` | Runs on REMOTE-WORKER01 as root: per role, one ping that must succeed and one that must fail |

Private keys are generated on the gateway and **never committed** (`ztna-keys/`
lives in `/etc/wireguard/`, client configs in `/root/ztna-clients/`).

## Run

On **HCMC-ZTNA-GW01**:

```bash
# reconcile the two NIC names with `ip -br link` first
sudo WG_ENDPOINT=203.0.113.5 WAN_IF=ens4 LAN_IF=ens3 ./setup_ztna.sh
```

On **REMOTE-WORKER01**:

```bash
# copy the three client configs from the gateway to /etc/wireguard/ on this box
sudo cp exec.conf rnd.conf contractor.conf /etc/wireguard/
sudo ./verify.sh
```

Expected: 8 PASS / 0 FAIL. Screenshot the output for **E5.4**.

Manual demo for the live presentation:

```bash
sudo wg-quick up exec
ping -c 3 10.10.10.1        # succeeds
ping -c 3 10.20.20.1        # fails
sudo wg show                # handshake + transfer counters
sudo wg-quick down exec
```

## Edge router dependency (B2)

- `HCMC-EDGE-RTR01` must not NAT the gateway's public /29 as if it were inside;
  the /29 is on the ISP-A-facing transit subnet. `REMOTE-WORKER01` reaches
  `203.0.113.5` directly, not through the edge.
- Aim to keep the edge's existing "deny RFC1918 inbound" ACL from blocking
  UDP 51820 to the gateway, and confirm the MGMT zone is allowed to reach the
  corporate subnets the roles list (this is the same permission the automation
  host SRV01 has).

## Production gap (write this in §5.3)

This lab has no IdP/MFA, no device posture check, no per-application tunnel,
no HA gateway pair and no central logging of who reached what. A production
ZTNA/SASE adds an identity provider, device posture and continuous verification,
per-app access instead of subnet access, and CASB/DLP at the cloud edge.
