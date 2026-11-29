#!/bin/bash
# Vérifie les règles locales (wazuh/wazuh_managers/wazuh_conf/local_rules.xml) sur le manager déployé :
# chaque évènement des fichiers wazuh/tests/*.txt doit déclencher la règle attendue. Puis les tests
# du collecteur du journal système Okta (wazuh/tests/test_okta_collector.py), sans réseau.
# wazuh-logtest ne convient pas ici : il ne passe pas par le décodeur interne des journaux Windows.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
POD=wazuh-manager-master-0
PY=/var/ossec/framework/python/bin/python3
kubectl -n wazuh exec "$POD" -- mkdir -p /tmp/wazuh-tests
for f in wazuh/tests/*.txt wazuh/tests/*.py wazuh/wazuh_managers/okta/okta-system-log.py; do
  kubectl -n wazuh cp "$f" "$POD:/tmp/wazuh-tests/$(basename "$f")"
done
kubectl -n wazuh exec "$POD" -- bash -c "$PY /tmp/wazuh-tests/inject-events.py /tmp/wazuh-tests/*.txt"
echo "== collecteur du journal système Okta"
kubectl -n wazuh exec "$POD" -- $PY /tmp/wazuh-tests/test_okta_collector.py