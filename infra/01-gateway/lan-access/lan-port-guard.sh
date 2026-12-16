#!/usr/bin/env bash
# Restrict the LAN-bound direct host ports to server A and its k3d networks.
#
# POL-0111 classifies Loki, Tempo, Alloy OTLP and mng-valkey host ports as
# restricted-direct: hy-home.k8s on server A reaches them by host address, and
# no LAN host needs them. Docker publishes them through DNAT, so the guard sits
# in DOCKER-USER and matches the original destination through conntrack
# (Docker "Docker with iptables"). Traffic from Docker bridges, including the
# k3d nodes, never enters on the LAN interface and is not matched.
#
# Usage: lan-port-guard.sh [plan|apply|verify|rollback]
#   plan      print the iptables commands (default, no root needed)
#   apply     create or refresh the guard chain and its DOCKER-USER jump (root)
#   verify    show the chain and fail if the jump or a port rule is missing (root)
#   rollback  remove the jump and the chain (root)
set -euo pipefail

LAN_IFACE="${LAN_IFACE:-enp4s0}"
LAN_ADDR="${LAN_ADDR:-192.168.0.13}"
CHAIN="HYHOME-LAN-GUARD"
# Keep in step with the restricted-direct LAN rows in
# infra/09-platform-ops/service-integration/interface-policy.json; the test
# tests/validation/test_lan_access.py fails when they drift.
PORTS=(3100 3200 4317 4318 4322 26379)
IPT="${IPTABLES:-iptables}"

rules() {
  echo "$IPT -N $CHAIN"
  echo "$IPT -F $CHAIN"
  for port in "${PORTS[@]}"; do
    echo "$IPT -A $CHAIN -p tcp -m conntrack --ctstate NEW --ctorigdst $LAN_ADDR --ctorigdstport $port -j DROP"
  done
  echo "$IPT -A $CHAIN -j RETURN"
  echo "$IPT -I DOCKER-USER 1 -i $LAN_IFACE -j $CHAIN"
}

need_root() {
  if [ "$(id -u)" -ne 0 ]; then
    echo "lan-port-guard: $1 needs root" >&2
    exit 2
  fi
}

apply() {
  need_root apply
  "$IPT" -n -L DOCKER-USER >/dev/null # Docker must have created DOCKER-USER
  "$IPT" -N "$CHAIN" 2>/dev/null || true
  "$IPT" -F "$CHAIN"
  for port in "${PORTS[@]}"; do
    "$IPT" -A "$CHAIN" -p tcp -m conntrack --ctstate NEW \
      --ctorigdst "$LAN_ADDR" --ctorigdstport "$port" -j DROP
  done
  "$IPT" -A "$CHAIN" -j RETURN
  if ! "$IPT" -C DOCKER-USER -i "$LAN_IFACE" -j "$CHAIN" 2>/dev/null; then
    "$IPT" -I DOCKER-USER 1 -i "$LAN_IFACE" -j "$CHAIN"
  fi
  verify
}

verify() {
  need_root verify
  "$IPT" -S "$CHAIN"
  "$IPT" -C DOCKER-USER -i "$LAN_IFACE" -j "$CHAIN"
  for port in "${PORTS[@]}"; do
    "$IPT" -C "$CHAIN" -p tcp -m conntrack --ctstate NEW \
      --ctorigdst "$LAN_ADDR" --ctorigdstport "$port" -j DROP
  done
  echo "lan-port-guard: chain $CHAIN active on $LAN_IFACE for ports ${PORTS[*]}"
}

rollback() {
  need_root rollback
  while "$IPT" -C DOCKER-USER -i "$LAN_IFACE" -j "$CHAIN" 2>/dev/null; do
    "$IPT" -D DOCKER-USER -i "$LAN_IFACE" -j "$CHAIN"
  done
  "$IPT" -F "$CHAIN" 2>/dev/null || true
  "$IPT" -X "$CHAIN" 2>/dev/null || true
  echo "lan-port-guard: removed $CHAIN"
}

case "${1:-plan}" in
  plan) rules ;;
  apply) apply ;;
  verify) verify ;;
  rollback) rollback ;;
  *)
    echo "usage: $0 [plan|apply|verify|rollback]" >&2
    exit 64
    ;;
esac
