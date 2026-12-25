#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Réduit le journal d'audit ModSecurity (JSON, une transaction par ligne) avant lecture par l'agent
Wazuh de la VM cible : seul un sous-ensemble fixe de champs, tous textuels, est transmis.

Même précaution que pour le journal système Okta (wazuh_managers/okta/okta-system-log.py, voir
README section 12) : l'évènement ModSecurity brut a des champs dont le type varie selon la règle
déclenchée (ex: "details" tantôt objet, tantôt liste) — l'indexer fige le type au premier document
reçu et rejette les suivants. On ne garde que des chaînes.

Champs transmis par requête : client_ip, uri, method, http_code, rule_id, message, severity
(CRITICAL/WARNING/NOTICE...), action (blocked/detected). Décodés par local_rules.xml (groupe
« modsecurity »), champ "integration": "waf".

⚠️ Format de ligne du journal ModSecurity non encore validé sur un déploiement réel (voir le plan
du lab purple team) — à ajuster une fois les premières requêtes bloquées observées, comme cela a
été nécessaire pour le collecteur Okta (414 alertes rejetées au premier essai, voir README).
"""
import json
import os
import time

SEVERITY_LABELS = {
    '0': 'EMERGENCY', '1': 'ALERT', '2': 'CRITICAL',
    '3': 'ERROR', '4': 'WARNING', '5': 'NOTICE',
}

AUDIT_LOG = os.environ.get('MODSEC_AUDIT_LOG', '/var/log/modsecurity/audit.json')
OUTPUT_FILE = os.environ.get('OUTPUT_FILE', '/output/modsec-events.json')
STATE_FILE = os.environ.get('STATE_FILE', '/output/.modsec-forwarder-offset')
POLL_SECONDS = 2


def load_offset():
    try:
        with open(STATE_FILE, encoding='utf-8') as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_offset(offset):
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        f.write(str(offset))


def worst_message(messages):
    """La règle CRS la plus sévère déclenchée par la transaction (severity la plus basse = plus grave)."""
    best = None
    for m in messages or []:
        details = m.get('details') or {}
        severity = str(details.get('severity', '5'))
        if best is None or severity < best[0]:
            best = (severity, details.get('ruleId', ''), m.get('message', ''))
    return best or ('5', '', '')


def reduce_event(raw):
    tx = raw.get('transaction') or {}
    request = tx.get('request') or {}
    response = tx.get('response') or {}
    severity, rule_id, message = worst_message(tx.get('messages'))
    http_code = str(response.get('http_code', ''))
    return {
        'integration': 'waf',
        'waf': {
            'client_ip': str(tx.get('client_ip', '')),
            'uri': str(request.get('uri', '')),
            'method': str(request.get('method', '')),
            'http_code': http_code,
            'rule_id': str(rule_id),
            'message': str(message)[:500],
            'severity': SEVERITY_LABELS.get(severity, 'NOTICE'),
            'action': 'blocked' if http_code == '403' else 'detected',
        },
    }


def main():
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    offset = load_offset()
    while True:
        if os.path.exists(AUDIT_LOG):
            with open(AUDIT_LOG, encoding='utf-8') as f:
                f.seek(offset)
                lines = f.readlines()
                offset = f.tell()
            if lines:
                with open(OUTPUT_FILE, 'a', encoding='utf-8') as out:
                    for line in lines:
                        line = line.strip()
                        if not line.startswith('{'):
                            continue
                        try:
                            reduced = reduce_event(json.loads(line))
                        except json.JSONDecodeError:
                            continue
                        out.write(json.dumps(reduced) + '\n')
                save_offset(offset)
        time.sleep(POLL_SECONDS)


if __name__ == '__main__':
    main()
