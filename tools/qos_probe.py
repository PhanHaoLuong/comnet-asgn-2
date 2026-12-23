#!/usr/bin/env python3
"""Tiny UDP QoS probe for the TVI lab (stdlib only, no install).

Three modes:

  voice   constant-rate small packets, DSCP-marked (default EF=46) - a stand-in
          for a VoIP RTP stream (50 pps = 20 ms packets).
  bulk    as-fast-as-possible large UDP datagrams, DSCP 0 - background load that
          fills the WAN shaper so a queue forms.
  recv    listens for either stream and prints loss, RFC 3550 jitter and
          relative queueing delay.

Packet format: struct '!Id' = seq (uint32), send time (float64 seconds),
followed by zero padding to the requested size.

No clock synchronisation is needed: jitter and the relative delay are computed
from differences (send interval vs receive interval, and transit minus minimum
transit), so any constant clock offset cancels out.

Example (receiver on REMOTE-WORKER01; senders on HCMC-SRV01):

    # receiver, two terminals
    python3 qos_probe.py recv --port 9000 --duration 40           # voice
    python3 qos_probe.py recv --port 9001 --duration 40           # bulk

    # sender, while both receivers are running
    python3 qos_probe.py bulk  --dst <remote-ip> --port 9001 --duration 30 &
    python3 qos_probe.py voice --dst <remote-ip> --port 9000 --duration 30 --dscp ef
"""
from __future__ import annotations

import argparse
import socket
import struct
import sys
import time

HEADER = struct.Struct("!Id")
DSCP_NAMES = {"ef": 46, "af41": 34, "cs3": 24, "cs2": 16, "af11": 10, "default": 0}


def _packet(seq: int, size: int) -> bytes:
    payload = HEADER.pack(seq, time.time())
    if size > len(payload):
        payload += b"\x00" * (size - len(payload))
    return payload


def _dscp_value(text: str) -> int:
    key = text.strip().lower()
    if key in DSCP_NAMES:
        return DSCP_NAMES[key]
    value = int(key)
    if not 0 <= value <= 63:
        raise SystemExit(f"DSCP out of range 0-63: {value}")
    return value


def cmd_voice(args: argparse.Namespace) -> int:
    dscp = _dscp_value(args.dscp)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if dscp:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_TOS, dscp << 2)
    interval = 1.0 / args.rate
    next_t = time.time()
    end = next_t + args.duration
    seq = sent = 0
    while time.time() < end:
        seq += 1
        sock.sendto(_packet(seq, args.size), (args.dst, args.port))
        sent += 1
        next_t += interval
        delay = next_t - time.time()
        if delay > 0:
            time.sleep(delay)
    sock.close()
    print(
        f"voice: sent {sent} packets ({args.size} B each) to {args.dst}:{args.port} "
        f"at {args.rate:.0f} pps, DSCP {dscp} ({args.dscp}), {args.duration:.0f} s"
    )
    return 0


def cmd_bulk(args: argparse.Namespace) -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 1 << 20)
    except OSError:
        pass
    end = time.time() + args.duration
    seq = sent = 0
    while time.time() < end:
        seq += 1
        sock.sendto(_packet(seq, args.size), (args.dst, args.port))
        sent += 1
    sock.close()
    print(
        f"bulk: sent {sent} datagrams ({args.size} B each) to {args.dst}:{args.port} "
        f"in {args.duration:.0f} s (~{sent / max(args.duration, 1):.0f} pps), DSCP 0"
    )
    return 0


def cmd_recv(args: argparse.Namespace) -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", args.port))
    sock.settimeout(0.25)

    start = time.time()
    first_recv = None
    total_rx = bytes_rx = duplicates = out_of_order = 0
    received: dict[int, float] = {}          # seq -> send time
    arrival: list[tuple[float, float]] = []  # (recv_t, send_t) in arrival order
    max_seq_seen = 0

    while time.time() - start < args.duration:
        try:
            data, _addr = sock.recvfrom(65535)
        except socket.timeout:
            continue
        now = time.time()
        if first_recv is None:
            first_recv = now
        total_rx += 1
        bytes_rx += len(data)
        if len(data) < HEADER.size:
            continue
        seq, send_t = HEADER.unpack(data[: HEADER.size])
        if seq in received:
            duplicates += 1
            continue
        if seq < max_seq_seen:
            out_of_order += 1
        max_seq_seen = max(max_seq_seen, seq)
        received[seq] = send_t
        arrival.append((now, send_t))
    sock.close()

    print(f"-- qos_probe receiver on port {args.port}, window {args.duration:.0f} s --")
    if not received:
        print("no packets received (check routing/firewall and the sender's --dst)")
        return 1

    seqs = sorted(received)
    expected = seqs[-1] - seqs[0] + 1
    lost = expected - len(seqs)
    span = max(arrival[-1][0] - first_recv, 1e-6)
    print(f"packets received : {total_rx}  distinct seq {len(seqs)}  (duplicates {duplicates}, out-of-order {out_of_order})")
    print(f"loss             : {lost} of {expected}  ({100.0 * lost / expected:.1f} %)")
    print(f"receive rate     : {total_rx / span:.1f} pps, {8.0 * bytes_rx / span / 1e3:.0f} kbps")

    # RFC 3550 jitter, in arrival order: J += (|D| - J) / 16 with D the difference
    # between receive interval and send interval of consecutive packets.
    jitter = 0.0
    prev = None
    for recv_t, send_t in arrival:
        if prev is not None:
            d = (recv_t - prev[0]) - (send_t - prev[1])
            jitter += (abs(d) - jitter) / 16.0
        prev = (recv_t, send_t)
    print(f"jitter (RFC 3550): {jitter * 1000.0:.2f} ms")

    # Relative one-way delay = transit minus minimum transit (clock offset cancels).
    transits = [recv_t - send_t for recv_t, send_t in arrival]
    base = min(transits)
    rel = sorted(t - base for t in transits)
    avg = sum(rel) / len(rel)
    p95 = rel[min(len(rel) - 1, int(0.95 * len(rel)))]
    print(
        f"queueing delay   : mean {avg * 1000.0:.1f} ms, p95 {p95 * 1000.0:.1f} ms, "
        f"max {rel[-1] * 1000.0:.1f} ms (relative to minimum transit)"
    )
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Tiny UDP QoS probe (voice / bulk / recv)")
    sub = parser.add_subparsers(dest="mode", required=True)

    voice = sub.add_parser("voice", help="constant-rate DSCP-marked stream (voip stand-in)")
    voice.add_argument("--dst", required=True)
    voice.add_argument("--port", type=int, default=9000)
    voice.add_argument("--rate", type=float, default=50.0, help="packets per second (default 50)")
    voice.add_argument("--size", type=int, default=160, help="payload bytes incl. 12 B header")
    voice.add_argument("--dscp", default="ef", help="EF (46), AF41 (34), CS3 (24) or a number")
    voice.add_argument("--duration", type=float, default=30.0)
    voice.set_defaults(func=cmd_voice)

    bulk = sub.add_parser("bulk", help="as-fast-as-possible background load")
    bulk.add_argument("--dst", required=True)
    bulk.add_argument("--port", type=int, default=9001)
    bulk.add_argument("--size", type=int, default=1200)
    bulk.add_argument("--duration", type=float, default=30.0)
    bulk.set_defaults(func=cmd_bulk)

    recv = sub.add_parser("recv", help="receive a stream and print loss / jitter / delay")
    recv.add_argument("--port", type=int, default=9000)
    recv.add_argument("--duration", type=float, default=40.0)
    recv.set_defaults(func=cmd_recv)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
