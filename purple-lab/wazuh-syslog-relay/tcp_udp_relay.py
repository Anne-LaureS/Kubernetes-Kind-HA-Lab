#!/usr/bin/env python3
# Relais TCP->UDP interne au pod wazuh-manager-master-0 (lab purple team, voir section 15 du
# README). kubectl port-forward ne gère pas l'UDP ; ce script écoute en TCP (exposé côté Windows
# via kubectl port-forward, fiable) et retransmet chaque payload reçu en UDP vers le listener
# syslog local de wazuh-remoted (127.0.0.1:514, d'où allowed-ips=127.0.0.1/32 dans master.conf).
#
# Déploiement (à refaire après chaque redémarrage du pod, ce script vit en /tmp donc non persistant) :
#   kubectl -n wazuh cp purple-lab/wazuh-syslog-relay/tcp_udp_relay.py \
#     wazuh-manager-master-0:/tmp/tcp_udp_relay.py
#   kubectl -n wazuh exec wazuh-manager-master-0 -- \
#     sh -c 'nohup python3 /tmp/tcp_udp_relay.py > /tmp/relay.log 2>&1 &'
import socket
import threading

LISTEN_PORT = 6514
UDP_TARGET = ("127.0.0.1", 514)


def handle_client(conn):
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    with conn:
        while True:
            data = conn.recv(65536)
            if not data:
                break
            udp_sock.sendto(data, UDP_TARGET)
    udp_sock.close()


srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", LISTEN_PORT))
srv.listen(5)
print(f"TCP->UDP relay listening on {LISTEN_PORT}, forwarding to {UDP_TARGET}")

while True:
    conn, addr = srv.accept()
    print("connection from", addr)
    threading.Thread(target=handle_client, args=(conn,), daemon=True).start()
