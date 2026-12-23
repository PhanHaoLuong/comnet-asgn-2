# QoS plan and measurement procedure — what to put on the edge, and how to prove it

Owner: **B1** designs and runs the measurement; **B2** applies the config on
`HCMC-EDGE-RTR01` (B2's file — do not edit it unilaterally). C consumes the
outputs for evidence **E5.5** and the `[MEASURED]` cells in Ch.5 §5.4.

`QOS_WAN_CANDIDATE.txt` is the conceptual proposal. This file makes it concrete:
the exact vIOS block, a shaper so a queue actually forms, and a probe that
produces comparable numbers with and without QoS.

## 1. Why a shaper is mandatory

The virtual WAN links run at ~1 Gbps and the traffic generator cannot fill that,
so **no queue ever builds** and a policy-map would show zero effect. Put a
parent shaper on the WAN egress as the simulated "WAN contract" — 10 Mbps is
plenty to congest with the bulk flow, and small enough that the Python probe
can saturate it.

Both runs (with and without QoS) use the **same shaper**. The only variable is
whether the LLQ child policy is attached:

| Run | Config on Gi0/0 / Gi0/1 | What it models |
|---|---|---|
| **A — baseline** | `PM-WAN-SHAPE` only (shaper, single default FIFO) | congested WAN, no QoS |
| **B — with QoS** | `PM-WAN-SHAPE` with child `PM-WAN-QUEUE` (LLQ 30% voice, 30% video, rest fair-queue) | congested WAN with QoS |
| **C — marking check** | `PM-MARK-IN` on the LAN-facing interfaces | trust boundary marks EF from the approved source |

## 2. Config block (for B2 to review and apply)

```ios
! ============ HCMC-EDGE-RTR01 — QoS (B1 design, B2 applies) ============
! 1) Trust boundary: mark only the approved voice source at LAN ingress.
!    LAB: the probe runs on HCMC-SRV01 (10.10.99.10).
!    PRODUCTION: replace the host with the phone subnets (10.10.16.0/21 etc).
ip access-list extended ACL_VOICE_RTP_LAB
 permit udp host 10.10.99.10 range 16384 32767 any range 16384 32767
!
class-map match-all CM-VOICE-RTP-IN
 match access-group name ACL_VOICE_RTP_LAB
!
policy-map PM-MARK-IN
 class CM-VOICE-RTP-IN
  set dscp ef
!
interface GigabitEthernet0/2
 service-policy input PM-MARK-IN
interface GigabitEthernet0/3
 service-policy input PM-MARK-IN
!
! 2) Egress classification (trusted marking from step 1)
class-map match-any CM-VOICE
 match dscp ef
class-map match-any CM-VIDEO
 match dscp af41
!
policy-map PM-WAN-QUEUE
 class CM-VOICE
  priority percent 30
 class CM-VIDEO
  bandwidth remaining percent 30
 class class-default
  fair-queue
!
! 3) Parent shaper = the simulated WAN contract (10 Mbps). Child = LLQ policy.
policy-map PM-WAN-SHAPE
 class class-default
  shape average 10000000
  service-policy PM-WAN-QUEUE
!
interface GigabitEthernet0/0
 service-policy output PM-WAN-SHAPE
interface GigabitEthernet0/1
 service-policy output PM-WAN-SHAPE
! ========================================================================
```

Notes for B2:
- `10000000` = 10 Mbps in bits/s (`shape average`). Keep it identical for runs A and B.
- For **Run A** attach the same `PM-WAN-SHAPE` but without the nested
  `service-policy PM-WAN-QUEUE` line (or use a `PM-WAN-SHAPE-ONLY` copy).
  Do not skip the shaper in Run A, or there is no congestion to compare.
- If vIOS rejects the nested `service-policy` under the shaper class, report it
  and fall back to `service-policy output PM-WAN-QUEUE` without the shaper —
  but then the probe cannot congest the link and the measurement is not usable;
  tell C before spending time.
- The probe targets the internet side of the edge (not a tunnel), so outer
  DSCP/ESP copying is not in play. If you later test voice **through** the
  IPsec tunnel, verify what DSCP the outer packet carries and say so.
- The probe uses UDP 9000 (voice) and 9001 (bulk); `ACL_WAN_IN` is inbound and
  does not block outbound probe traffic. The return path is not needed (one-way UDP).
- Snapshot / `write memory` before applying; rollback is
  `no service-policy output PM-WAN-SHAPE` on Gi0/0 and Gi0/1.

## 3. Probe tool — `tools/qos_probe.py` (stdlib only, no install)

Packet: 12-byte header (`!Id`: sequence, send timestamp) + padding. In `recv`,
loss comes from sequence gaps, jitter is RFC 3550 (receive-interval minus
send-interval), and queueing delay is transit minus minimum transit — **no clock
synchronisation between sender and receiver is needed**.

Receiver (one host beyond the WAN edge — e.g. `REMOTE-WORKER01`):

```bash
python3 tools/qos_probe.py recv --port 9000 --duration 40   # voice stream stats
python3 tools/qos_probe.py recv --port 9001 --duration 40   # bulk stream stats
```

Sender (inside HQ — e.g. `HCMC-SRV01`, 10.10.99.10; replace DST with the
receiver's address and confirm reachability with a ping first):

```bash
python3 tools/qos_probe.py bulk  --dst DST --port 9001 --duration 30 &
python3 tools/qos_probe.py voice --dst DST --port 9000 --rate 50 --size 160 --dscp ef --duration 30
```

`voice` = 50 pps, 160 B, EF (46) → ~64 kbps, a VoIP-like G.711-ish stream.
`bulk` = 1200 B datagrams as fast as possible → fills the 10 Mbps shaper in
well under 1 ms per burst.
If the receiver is not reachable from SRV01 (e.g. it has no address in that
VLAN/ISP path), use any two hosts on opposite sides of a WAN interface; note
which in the evidence.

## 4. Procedure (≈30 minutes once the config is in)

1. Confirm sender → receiver reachability: `ping DST`.
2. Start the two `recv` sessions on the receiver (background / two terminals).
3. **Run A — shaper only** (no LLQ child). Start both `recv` streams, then on the
   sender start `bulk` in the background and `voice` in the foreground for 30 s.
   Save `recv` output for both ports (`A_voice.txt`, `A_bulk.txt`). Expect:
   voice loss > 0 % and/or queueing delay/jitter in the tens–hundreds of ms
   (the bulk flow is filling the 10 Mbps FIFO).
4. **Run B — shaper + LLQ child.** Restore `PM-WAN-QUEUE` under the shaper;
   repeat step 3 identically (`B_voice.txt`, `B_bulk.txt`). Expect: voice loss
   0 % and jitter/queueing delay close to the idle baseline.
5. While Run B's bulk flow is running, take:
   - `show policy-map interface GigabitEthernet0/0` — EF/priority class counters
     incrementing, default-class drops/queue showing congestion;
   - `show policy-map interface GigabitEthernet0/2` — input marking hits.
   Screenshot as **E5.5** (`E5.5_policy_map_Gi0/0_HCMC-EDGE-RTR01.png` etc.).
6. Optional idle baseline: voice alone (no bulk) → `idle_voice.txt`, to show the
   Run B numbers are near baseline.
7. Hand to C: the four/five `.txt` outputs + two screenshots + shaper value
   (10 Mbps) + config lines actually applied.

## 5. What C writes into Ch.5 §5.4 and Ch.6 T13

- Replace `[MEASURED: ...]` in §5.4 with: voice loss %, jitter (ms), mean/p95
  queueing delay — Run A vs Run B (from the `recv` summaries), shaper rate, packet
  profile (50 pps × 160 B = 64 kbps, EF; bulk 1200 B).
- T13 in Table 6.1: expected = EF sits in the priority queue, voice loss/jitter
  unchanged vs idle; observed from the same outputs.
- Caption: "EF voice in the LLQ; bulk in the default fair-queue; shaper 10 Mbps
  stands in for the WAN contract."

## 6. Scope / limitations to keep honest

- The marking ACL targets the probe host (lab); production would mark the voice
  subnets and trust DSCP from the phones only. Guest/IoT marking stays lower.
- QoS is enforced only at the HQ edge egress in this lab; the branch routers
  and EVPN fabric are not part of this measurement.
- Video class (AF41) is configured but not measured — say so, or mark a second
  probe with `--dscp af41` if time allows.
