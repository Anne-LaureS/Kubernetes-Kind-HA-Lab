# Exécuté dans le manager Wazuh (master) par scripts/test-wazuh-rules.sh.
# Envoie chaque évènement Windows au moteur d'analyse, comme un agent (file « f », source
# EventChannel, évènement au format XML de Windows), puis lit l'alerte produite dans alerts.json.
# Format des fichiers : une ligne par cas, « règle attendue (ou aucune) <tabulation> évènement ».
import json, re, socket, sys, time

ALERTS = '/var/ossec/logs/alerts/alerts.json'
OURS = re.compile(r'^1002\d\d$')   # règles locales du lab (local_rules.xml)

def count_lines():
    with open(ALERTS, encoding='utf-8') as f:
        return sum(1 for _ in f)

def new_alerts(start):
    with open(ALERTS, encoding='utf-8') as f:
        lines = f.readlines()[start:]
    return [json.loads(l) for l in lines if l.startswith('{')]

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
        event_id = re.search(r'<EventID>(\d+)<', event).group(1)
        if data(event, 'LogonType'):
            label = '%s, ouverture de session type %s' % (data(event, 'TargetUserName'), data(event, 'LogonType'))
        else:
            label = '%s -> %s' % (data(event, 'SubjectUserName'), data(event, 'TargetUserName'))
        start = count_lines()
        sock.send(('f:EventChannel:' + event).encode('utf-8'))
        time.sleep(2)
        got = [a['rule']['id'] for a in new_alerts(start) if OURS.match(a['rule']['id'])]
        actual = got[0] if got else 'aucune'
        ok = actual == expected
        failures += not ok
        print('%-5s %s %-42s attendu %-7s obtenu %s' % ('OK' if ok else 'ÉCHEC', event_id, label, expected, actual))
print('%d échec(s)' % failures)
sys.exit(1 if failures else 0)