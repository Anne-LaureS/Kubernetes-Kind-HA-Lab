#!/bin/bash
# Vérifie les règles du bastion (wazuh/wazuh_managers/wazuh_conf/local_rules.xml) sur le manager
# déployé : chaque évènement de wazuh/tests/bastion-rdp-events.txt doit déclencher la règle attendue.
# wazuh-logtest ne convient pas ici : il ne passe pas par le décodeur interne des journaux Windows.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
POD=wazuh-manager-master-0
kubectl -n wazuh cp wazuh/tests/bastion-rdp-events.txt "$POD:/tmp/bastion-rdp-events.txt"
kubectl -n wazuh cp wazuh/tests/inject-events.py "$POD:/tmp/inject-events.py"
kubectl -n wazuh exec "$POD" -- /var/ossec/framework/python/bin/python3 /tmp/inject-events.py /tmp/bastion-rdp-events.txt