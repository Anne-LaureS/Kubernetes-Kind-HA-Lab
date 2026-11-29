# Exécuté dans le manager Wazuh (master) par scripts/test-wazuh-rules.sh.
# Envoie chaque évènement Windows au moteur d'analyse, comme un agent (file « f », source
# EventChannel, évènement au format XML de Windows), puis lit l'alerte produite dans alerts.json.
import json, socket, sys, time

ALERTS = '/var/ossec/logs/alerts/alerts.json'
OURS = {'100200', '100201', '100202'}

def count_lines():
    with open(ALERTS, encoding='utf-8') as f:
        return sum(1 for _ in f)

def new_alerts(start):
    with open(ALERTS, encoding='utf-8') as f:
        lines = f.readlines()[start:]
    return [json.loads(l) for l in lines if l.startswith('{')]

sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
sock.connect('/var/ossec/queue/sockets/queue')
failures = 0
for raw in open(sys.argv[1], encoding='utf-8'):
    if not raw.strip():
        continue
    expected, event = raw.rstrip('\n').split('\t', 1)
    user = event.split("TargetUserName'>")[1].split('<')[0]
    logon_type = event.split("LogonType'>")[1].split('<')[0]
    start = count_lines()
    sock.send(('f:EventChannel:' + event).encode('utf-8'))
    time.sleep(2)
    got = [a['rule']['id'] for a in new_alerts(start) if a['rule']['id'] in OURS]
    actual = got[0] if got else 'aucune'
    ok = actual == expected
    failures += not ok
    print('%-4s %-15s type %-2s attendu %-7s obtenu %s' % ('OK' if ok else 'ÉCHEC', user, logon_type, expected, actual))
print('%d échec(s)' % failures)
sys.exit(1 if failures else 0)