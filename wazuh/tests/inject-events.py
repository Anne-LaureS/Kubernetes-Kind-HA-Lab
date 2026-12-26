# Exécuté dans le manager Wazuh (master) par scripts/test-wazuh-rules.sh.
# Envoie chaque évènement au moteur d'analyse, puis lit l'alerte produite dans alerts.json :
#   - évènement Windows (JSON de l'agent, évènement en XML) : comme un agent (file « f », EventChannel) ;
#   - ligne JSON (journal système Okta ou WAF/ModSecurity) : comme le fichier lu par le manager
#     (file « 1 », localfile) ;
#   - ligne de syslog brute (alerte Suricata, lab purple team) : file « 1 » également ; le
#     pré-décodeur syslog de Wazuh y lit en réalité « suricata[pid]: » comme hostname, pas comme
#     program_name (voir le <prematch> de wazuh_conf/local_decoder.xml, validé sur un déploiement réel).
# Format des fichiers : une ligne par cas, « règle attendue (ou aucune) <tabulation> évènement ».
import json, re, socket, sys, time

ALERTS = '/var/ossec/logs/alerts/alerts.json'
OURS = re.compile(r'^100[2345]\d\d$')   # règles locales du lab (local_rules.xml)
OKTA_LOG = '/var/ossec/logs/okta/okta-system-log.json'
WAF_LOG = '/var/ossec/logs/waf/modsec-events.json'

def count_lines():
    with open(ALERTS, encoding='utf-8') as f:
        return sum(1 for _ in f)

def new_alerts(start):
    with open(ALERTS, encoding='utf-8') as f:
        lines = f.readlines()[start:]
    return [json.loads(l) for l in lines if l.startswith('{')]

def ours(alert, okta_uuid):
    """Alerte produite par l'évènement injecté : le journal Okta réel arrive en même temps sur le
    même manager, ses alertes ne doivent pas être prises pour celles du test."""
    if not OURS.match(alert['rule']['id']):
        return False
    d = alert.get('data') or {}
    if alert.get('location') == OKTA_LOG:
        if okta_uuid:
            return (d.get('okta') or {}).get('uuid') == okta_uuid
        return 'okta_collector' in d and okta_uuid == ''
    return okta_uuid is None


def data(event, name):
    m = re.search(r"<Data Name='%s'>([^<]*)<" % name, event)
    return m.group(1) if m else ''

sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
sock.connect('/var/ossec/queue/sockets/queue')
failures = 0
for path in sys.argv[1:]:
    print('== %s' % path.rsplit('/', 1)[-1])
    for raw in open(path, encoding='utf-8'):
        if not raw.strip():
            continue
        expected, event = raw.rstrip('\n').split('\t', 1)
        # Ligne JSON avec « integration » (Okta ou WAF). Sinon, XML Windows, ou syslog brut (Suricata).
        j = json.loads(event) if event.startswith('{') else {}
        if j.get('integration') == 'okta':
            o = j.get('okta') or {}
            event_id = o.get('eventType') or 'collecteur'
            label = (o.get('actor') or {}).get('alternateId') or (j.get('okta_collector') or {}).get('status', '')
            message = '1:%s:%s' % (OKTA_LOG, event)
            okta_uuid = o.get('uuid', '')
        elif j.get('integration') == 'waf':
            w = j.get('waf') or {}
            event_id = w.get('rule_id') or 'waf'
            label = '%s %s depuis %s' % (w.get('method', ''), w.get('uri', ''), w.get('client_ip', ''))
            message = '1:%s:%s' % (WAF_LOG, event)
            okta_uuid = None
        elif event.lstrip().startswith('<'):
            event_id = re.search(r'<EventID>(\d+)<', event).group(1)
            message = 'f:EventChannel:' + event
            okta_uuid = None
            if data(event, 'LogonType'):
                label = '%s, ouverture de session type %s' % (data(event, 'TargetUserName'), data(event, 'LogonType'))
            else:
                label = '%s -> %s' % (data(event, 'SubjectUserName'), data(event, 'TargetUserName'))
        else:
            # Alerte Suricata relayée en syslog par pfSense (format réel, sans hostname ni
            # marqueurs [**], voir wazuh_conf/local_decoder.xml).
            event_id = re.search(r'\[\d+:(\d+):\d+\]', event)
            event_id = event_id.group(1) if event_id else 'suricata'
            label = event.split('] ', 1)[-1].split(' [Classification')[0][:42]
            message = '1:127.0.0.1:' + event
            okta_uuid = None
        start = count_lines()
        sock.send(message.encode('utf-8'))
        # Attente active : l'alerte peut mettre plusieurs secondes quand le manager est chargé. Sans
        # alerte attendue, on laisse le même délai pour qu'une alerte tardive ne passe pas inaperçue.
        deadline = time.time() + 10
        while True:
            time.sleep(0.5)
            got = [a['rule']['id'] for a in new_alerts(start) if ours(a, okta_uuid)]
            if got or time.time() > deadline:
                break
        actual = got[0] if got else 'aucune'
        ok = actual == expected
        failures += not ok
        print('%-5s %-32s %-42s attendu %-7s obtenu %s' % ('OK' if ok else 'ÉCHEC', event_id, label, expected, actual))
print('%d échec(s)' % failures)
sys.exit(1 if failures else 0)