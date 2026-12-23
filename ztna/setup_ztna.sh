#!/usr/bin/env bash
# TVI ZTNA proof-of-principle: WireGuard gateway provisioning.
#
# Runs on HCMC-ZTNA-GW01 (Ubuntu) as root. Re-runnable: existing keys are kept,
# wg0.conf is regenerated from roles.conf and the gateway is restarted.
#
# The gateway has ONE NIC: ens3 on the DMZ segment (10.10.70.11/28, gw 10.10.70.1).
# HCMC-EDGE-RTR01 publishes 203.0.113.2:51820 -> 10.10.70.11:51820 via static NAT.
#
# Requires: wireguard-tools, iptables (installed automatically if missing).
#
# Usage:
#   sudo LAN_IF=ens3 ./setup_ztna.sh
#
# Environment overrides:
#   LAN_IF        inside NIC (DMZ segment)       (default: ens3)
#   WG_PORT       WireGuard listen port          (default: 51820)
#   WG_ADDR       gateway tunnel address         (default: 10.10.200.1/24)
#   WG_NET        tunnel subnet                  (default: 10.10.200.0/24)
#   WG_ENDPOINT   public IP clients dial         (default: 203.0.113.2)
#   OUT_DIR       where client configs are written (default: /root/ztna-clients)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROLES_FILE="${ROLES_FILE:-$SCRIPT_DIR/roles.conf}"

LAN_IF="${LAN_IF:-ens3}"
WG_IF="${WG_IF:-wg0}"
WG_PORT="${WG_PORT:-51820}"
WG_ADDR="${WG_ADDR:-10.10.200.1/24}"
WG_NET="${WG_NET:-10.10.200.0/24}"
WG_ENDPOINT="${WG_ENDPOINT:-203.0.113.2}"

WG_DIR="/etc/wireguard"
KEY_DIR="$WG_DIR/ztna-keys"
OUT_DIR="${OUT_DIR:-/root/ztna-clients}"

[[ $EUID -eq 0 ]] || { echo "Run as root" >&2; exit 1; }
[[ -f "$ROLES_FILE" ]] || { echo "Missing roles file: $ROLES_FILE" >&2; exit 1; }

if ! command -v wg >/dev/null 2>&1; then
  echo "[*] Installing wireguard-tools and iptables..."
  apt-get update -qq
  apt-get install -y -qq wireguard-tools iptables
fi

install -d -m 700 "$WG_DIR" "$KEY_DIR" "$OUT_DIR"

# --- 1. keys (generated once, kept across re-runs) -------------------------
keypair() {
  local prefix="$KEY_DIR/$1"
  if [[ ! -s "$prefix.key" ]]; then
    ( umask 077; wg genkey | tee "$prefix.key" | wg pubkey > "$prefix.pub" )
  fi
}

# --- 2. parse roles.conf ----------------------------------------------------
ROLE_NAMES=()
ROLE_IPS=()
ROLE_ALLOWED=()

while read -r role ip rest || [[ -n "${role:-}" ]]; do
  [[ -z "${role:-}" ]] && continue
  [[ "$role" == \#* ]] && continue
  if [[ -z "${ip:-}" || -z "${rest:-}" ]]; then
    echo "Bad roles.conf line: $role ${ip:-} ${rest:-}" >&2
    exit 1
  fi
  keypair "$role"
  ROLE_NAMES+=("$role")
  ROLE_IPS+=("$ip")
  ROLE_ALLOWED+=("$rest")
done < "$ROLES_FILE"

[[ ${#ROLE_NAMES[@]} -gt 0 ]] || { echo "No roles in $ROLES_FILE" >&2; exit 1; }

keypair server
SERVER_PRIV="$(cat "$KEY_DIR/server.key")"
SERVER_PUB="$(cat "$KEY_DIR/server.pub")"

# --- 3. write /etc/wireguard/wg0.conf --------------------------------------
WG_CONF="$WG_DIR/$WG_IF.conf"
{
  echo "[Interface]"
  echo "Address = $WG_ADDR"
  echo "ListenPort = $WG_PORT"
  echo "PrivateKey = $SERVER_PRIV"
  echo "PostUp = sysctl -w net.ipv4.ip_forward=1"
  echo "PostUp = iptables -A FORWARD -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT"

  for i in "${!ROLE_NAMES[@]}"; do
    for net in ${ROLE_ALLOWED[$i]}; do
      echo "PostUp = iptables -A FORWARD -i %i -s ${ROLE_IPS[$i]} -d $net -j ACCEPT"
    done
  done

  echo "PostUp = iptables -A FORWARD -i %i -j DROP"
  echo "PostUp = iptables -t nat -A POSTROUTING -s $WG_NET -o $LAN_IF -j MASQUERADE"
  echo "PostDown = iptables -D FORWARD -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT"

  for i in "${!ROLE_NAMES[@]}"; do
    for net in ${ROLE_ALLOWED[$i]}; do
      echo "PostDown = iptables -D FORWARD -i %i -s ${ROLE_IPS[$i]} -d $net -j ACCEPT"
    done
  done

  echo "PostDown = iptables -D FORWARD -i %i -j DROP"
  echo "PostDown = iptables -t nat -D POSTROUTING -s $WG_NET -o $LAN_IF -j MASQUERADE"

  for i in "${!ROLE_NAMES[@]}"; do
    role="${ROLE_NAMES[$i]}"
    echo ""
    echo "# role: $role  allowed: ${ROLE_ALLOWED[$i]}"
    echo "[Peer]"
    echo "PublicKey = $(cat "$KEY_DIR/$role.pub")"
    echo "AllowedIPs = ${ROLE_IPS[$i]}/32"
  done
} > "$WG_CONF"
chmod 600 "$WG_CONF"

systemctl enable "wg-quick@$WG_IF" >/dev/null 2>&1 || true
wg-quick down "$WG_IF" >/dev/null 2>&1 || true
wg-quick up "$WG_IF"

# --- 4. client configs ------------------------------------------------------
for i in "${!ROLE_NAMES[@]}"; do
  role="${ROLE_NAMES[$i]}"
  client_conf="$OUT_DIR/$role.conf"
  cat > "$client_conf" <<EOF
[Interface]
PrivateKey = $(cat "$KEY_DIR/$role.key")
Address = ${ROLE_IPS[$i]}/32

[Peer]
PublicKey = $SERVER_PUB
Endpoint = $WG_ENDPOINT:$WG_PORT
AllowedIPs = ${ROLE_ALLOWED[$i]// /, }
PersistentKeepalive = 25
EOF
  chmod 600 "$client_conf"
done

# --- 5. summary -------------------------------------------------------------
echo
echo "[+] Gateway up: interface $WG_IF, listen ${WG_ENDPOINT}:${WG_PORT}"
echo "[+] Public key: $SERVER_PUB"
echo "[+] Client configs (copy to the remote worker, then 'wg-quick up <role>'):"
for i in "${!ROLE_NAMES[@]}"; do
  role="${ROLE_NAMES[$i]}"
  printf '    %-12s -> %s  (allows: %s)\n' "$role" "$OUT_DIR/$role.conf" "${ROLE_ALLOWED[$i]}"
done
echo
echo "[+] Verify with: wg show $WG_IF"
