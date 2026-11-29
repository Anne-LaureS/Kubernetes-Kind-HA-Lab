#!/bin/bash
# Vérifie les règles locales (wazuh/wazuh_managers/wazuh_conf/local_rules.xml) sur le manager déployé :
# chaque évènement des fichiers wazuh/tests/*.txt doit déclencher la règle attendue.
# wazuh-logtest ne convient pas ici : il ne passe pas par le décodeur interne des journaux Windows.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
POD=wazuh-manager-master-0
kubectl -n wazuh exec "$POD" -- mkdir -p /tmp/wazuh-tests
for f in wazuh/tests/*.txt wazuh/tests/inject-events.py; do
  kubectl -n wazuh cp "$f" "$POD:/tmp/wazuh-tests/$(basename "$f")"
done
kubectl -n wazuh exec "$POD" -- bash -c '/var/ossec/framework/python/bin/python3 /tmp/wazuh-tests/inject-events.py /tmp/wazuh-tests/*.txt'