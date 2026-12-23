"""Static EVPN-VXLAN topology/configuration checks (not a network simulation).
Run at repository root: python EVPN_VXLAN_QoS/check_configs.py
"""
from __future__ import annotations
import ipaddress
import json
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent
ROOT = WORK_DIR.parent
TOPO = json.loads((WORK_DIR / 'topology.json').read_text(encoding='utf-8'))
NODES = TOPO['nodes']
CFG_DIR = ROOT / 'Configurations' / 'HQ_Startup_Configs'


def verify() -> None:
    assert len(NODES) == 4
    assert sorted(n['role'] for n in NODES.values()) == ['leaf', 'leaf', 'spine', 'spine']
    loopbacks = [ipaddress.ip_address(n['lo']) for n in NODES.values()]
    assert len(set(loopbacks)) == 4, 'Loopbacks overlap'
    links = {}
    for name, node in NODES.items():
        path = CFG_DIR / f'{name}.cfg'
        text = path.read_text(encoding='utf-8')
        assert f'hostname {name}' in text
        assert f'router-id {node["lo"]}' in text
        assert 'router bgp 65001' in text
        assert 'address-family evpn' in text
        assert 'service routing protocols model multi-agent' in text
        for peer in node['neighbors']:
            assert f'neighbor {peer} peer group EVPN_PEERS' in text
        if node['role'] == 'spine':
            for peer in node['neighbors']:
                assert f'neighbor {peer} route-reflector-client' in text
        else:
            assert 'vxlan vlan 100 vni 10100' in text
            assert 'route-target both 65001:10100' in text
            assert 'ip virtual-router address 10.10.100.1' in text
            assert 'ip virtual-router mac-address 02:00:00:00:01:00' in text
        for intf, neigh, ipv4, ipv6 in node['interfaces']:
            assert f'interface {intf}' in text, (name, intf)
            assert f'ip address {ipv4}' in text, (name, ipv4)
            assert f'ipv6 address {ipv6}' in text, (name, ipv6)
            a = ipaddress.ip_interface(ipv4)
            b = ipaddress.ip_interface(ipv6)
            assert a.network.prefixlen == 30
            assert b.network.prefixlen == 127
            links.setdefault(str(a.network), []).append((name,intf,str(a.ip)))
    for link, ends in links.items():
        if link in ('10.255.0.8/30', '10.255.0.12/30'):
            assert len(ends) == 1, (link,ends)
        else:
            assert len(ends) == 2 and len({e[2] for e in ends}) == 2, (link,ends)
    for name,ipv4 in [('HCMC-CORE-SW01','10.255.0.9/30'),('HCMC-CORE-SW02','10.255.0.13/30')]:
        text=(CFG_DIR/(name+'.cfg')).read_text(encoding='utf-8')
        assert f'ip address {ipv4}' in text, name
        assert 'no passive-interface Ethernet8' in text, name
    # no plaintext secrets: every 'secret' value must be a <PLACEHOLDER> or a hash
    for n in NODES:
        for line in (CFG_DIR / (n + '.cfg')).read_text().splitlines():
            if 'secret' in line.lower():
                value = line.split()[-1]
                assert value.startswith('<') or value.startswith('$') or value.lower().startswith('sha'), \
                    f'plaintext secret in {n}: {line.strip()}'
    print('PASS: 4 candidate configs / unique loopbacks / IPv4+IPv6 links / EVPN peering / VXLAN / campus core references')
    print('NOTE: Static only. No EOS CLI parsing, OSPF adjacencies, BGP EVPN sessions or VXLAN traffic tested.')

if __name__ == '__main__':
    verify()
