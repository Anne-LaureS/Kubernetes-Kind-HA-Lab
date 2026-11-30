#!/var/ossec/framework/python/bin/python3
# -*- coding: utf-8 -*-
"""
Collecteur du journal système Okta (System Log API) pour Wazuh.

Lancé chaque minute dans le manager Wazuh (master) par le module « command » (master.conf). Il lit
les évènements Okta parus depuis le dernier passage et les ajoute, un objet JSON par ligne, à
/var/ossec/logs/okta/okta-system-log.json, que Wazuh lit comme un journal JSON (localfile) ; les
règles 100300 à 100313 (local_rules.xml) les analysent.

Authentification : application de service OAuth 2.0 dédiée (« wazuh-okta-logs »), autorisation
okta.logs.read seulement, client_credentials avec private_key_jwt (assertion RS256 signée par une
clé privée qui ne quitte pas le Secret Kubernetes « okta-system-log »). Jeton d'accès d'une heure,
redemandé à chaque passage. Aucun secret n'est écrit ni affiché.

Reprise : Okta recommande, pour lire le journal au fil de l'eau, de suivre le lien « next » de la
dernière page lue. Ce lien est conservé dans state.json ; au premier passage, la lecture commence
FIRST_RUN_DAYS jours en arrière.

Python de Wazuh : bibliothèque standard + cryptography (fournie avec le manager).
"""
import base64
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

SECRET_DIR = os.environ.get('OKTA_SECRET_DIR', '/okta-system-log/secret')
OUT_DIR = os.environ.get('OKTA_OUT_DIR', '/var/ossec/logs/okta')
OUT = os.path.join(OUT_DIR, 'okta-system-log.json')
STATE = os.path.join(OUT_DIR, 'state.json')
SCOPE = 'okta.logs.read'
FIRST_RUN_DAYS = 7
PAGE_LIMIT = 1000
MAX_PAGES = 50            # au plus 50 000 évènements par passage ; la suite au passage suivant
MAX_FILE_BYTES = 20 * 1024 * 1024
# Le Python de Wazuh ne connaît pas les autorités de certification du système : on lui donne celles
# de l'image (Amazon Linux), sinon celles de certifi. La vérification TLS reste complète.
CA_FILES = ('/etc/pki/tls/certs/ca-bundle.crt', '/etc/ssl/certs/ca-certificates.crt')


def tls_context():
    for path in CA_FILES:
        if os.path.exists(path):
            return ssl.create_default_context(cafile=path)
    import certifi
    return ssl.create_default_context(cafile=certifi.where())


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def compact(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False)


def client_assertion(client_id, token_url, kid, key, now=None):
    """JWT RS256 (RFC 7523) : iss = sub = client_id, aud = point de jeton, valable 5 minutes."""
    iat = int(now if now is not None else time.time())
    header = {'alg': 'RS256', 'kid': kid, 'typ': 'JWT'}
    claims = {'iss': client_id, 'sub': client_id, 'aud': token_url, 'iat': iat, 'exp': iat + 300,
              'jti': str(uuid.uuid4())}
    unsigned = b64url(compact(header).encode()) + '.' + b64url(compact(claims).encode())
    signature = key.sign(unsigned.encode('ascii'), padding.PKCS1v15(), hashes.SHA256())
    return unsigned + '.' + b64url(signature)


def http_json(req):
    with urllib.request.urlopen(req, timeout=30, context=tls_context()) as r:
        return json.load(r), r.headers


def access_token(domain, client_id, kid, key):
    token_url = 'https://%s/oauth2/v1/token' % domain
    body = urllib.parse.urlencode({
        'grant_type': 'client_credentials',
        'scope': SCOPE,
        'client_assertion_type': 'urn:ietf:params:oauth:client-assertion-type:jwt-bearer',
        'client_assertion': client_assertion(client_id, token_url, kid, key),
    }).encode('ascii')
    req = urllib.request.Request(token_url, data=body, method='POST', headers={
        'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded'})
    data, _ = http_json(req)
    return data['access_token']


def next_link(link_headers):
    """Lien rel="next" des en-têtes Link d'Okta, ou None. Okta envoie « self » et « next » dans
    deux en-têtes Link distincts : il faut les lire tous, pas seulement le premier."""
    if isinstance(link_headers, str):
        link_headers = [link_headers]
    for part in ','.join(link_headers or []).split(','):
        m = re.match(r'\s*<([^>]+)>\s*;\s*rel="next"', part)
        if m:
            return m.group(1)
    return None


def targets(event):
    """Cibles de l'évènement à plat (Wazuh ne lit pas les champs d'une liste d'objets)."""
    out = []
    for t in event.get('target') or []:
        # Okta met « unknown » quand la cible n'a pas d'identifiant lisible (rôle, application).
        alt = t.get('alternateId') if t.get('alternateId') not in (None, '', 'unknown') else None
        name = alt or t.get('displayName') or t.get('id') or ''
        if t.get('displayName') and t.get('displayName') != name:
            name = '%s (%s)' % (t['displayName'], name)
        out.append('%s:%s' % (t.get('type', ''), name))
    return ' | '.join(out)


def text(value):
    """Valeur toujours textuelle : l'indexer fixe le type d'un champ au premier document reçu."""
    return '' if value is None else str(value)


def curate(event):
    """Sous-ensemble fixe de l'évènement Okta, aux types stables.

    L'évènement brut ne convient pas à l'indexer : selon le type d'évènement, un même champ y est tantôt
    un objet, tantôt une valeur (device, actor.detailEntry, client.userAgent…). L'indexer fixe le type au
    premier document reçu et rejette ensuite les autres (mapper_parsing_exception) : les alertes existaient
    dans le manager mais n'arrivaient jamais au dashboard. On ne garde que les champs utiles aux règles et
    à l'enquête, tous textuels. L'évènement complet reste lisible dans Okta, par son uuid.
    """
    actor = event.get('actor') or {}
    client = event.get('client') or {}
    outcome = event.get('outcome') or {}
    geo = client.get('geographicalContext') or {}
    agent = client.get('userAgent') or {}
    return {
        'uuid': text(event.get('uuid')),
        'published': text(event.get('published')),
        'eventType': text(event.get('eventType')),
        'displayMessage': text(event.get('displayMessage')),
        'severity': text(event.get('severity')),
        'actor': {k: text(actor.get(k)) for k in ('id', 'type', 'alternateId', 'displayName')},
        'client': {
            'ipAddress': text(client.get('ipAddress')),
            'rawUserAgent': text(agent.get('rawUserAgent') if isinstance(agent, dict) else agent),
            'city': text(geo.get('city') if isinstance(geo, dict) else ''),
            'country': text(geo.get('country') if isinstance(geo, dict) else ''),
        },
        'outcome': {'result': text(outcome.get('result')), 'reason': text(outcome.get('reason'))},
    }


def wrap(event):
    """Ligne écrite pour Wazuh : l'évènement Okta réduit sous « okta », ses cibles à plat."""
    return {'integration': 'okta', 'okta_targets': targets(event), 'okta': curate(event)}


def load_state():
    try:
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(state, f)
    os.replace(tmp, STATE)


def rotate():
    if os.path.exists(OUT) and os.path.getsize(OUT) > MAX_FILE_BYTES:
        os.replace(OUT, OUT + '.1')


def write_lines(objs):
    rotate()
    with open(OUT, 'a', encoding='utf-8') as f:
        for o in objs:
            f.write(compact(o) + '\n')


def collector_status(status, message, count=0):
    """État du collecteur, lu par Wazuh comme les évènements (règle 100311)."""
    return {'integration': 'okta', 'okta_collector': {'status': status, 'message': message, 'events': count}}


def report_error(state, message, count):
    """Une alerte par panne, pas une par minute : rappel au bout d'une heure si elle dure."""
    now = time.time()
    if state.get('error') != message or now - state.get('error_at', 0) >= 3600:
        write_lines([collector_status('error', message, count)])
        state.update({'error': message, 'error_at': now})
        save_state(state)


def read_secret(name):
    with open(os.path.join(SECRET_DIR, name), encoding='utf-8') as f:
        return f.read().strip()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    # Fichier créé d'emblée : Wazuh le surveille dès son démarrage, même avant le premier évènement.
    open(OUT, 'a', encoding='utf-8').close()
    try:
        domain = read_secret('domain')
        client_id = read_secret('client_id')
        kid = read_secret('kid')
        if not (domain and client_id and kid):
            raise ValueError('organisation, ID client ou kid absent')
        with open(os.path.join(SECRET_DIR, 'key.pem'), 'rb') as f:
            key = serialization.load_pem_private_key(f.read(), password=None)
    except (OSError, ValueError) as e:
        # Secret absent ou incomplet : le collecteur n'est pas configuré, rien à signaler à chaque minute.
        print('Collecteur Okta non configuré (%s)' % type(e).__name__, file=sys.stderr)
        return 0

    state = load_state()
    url = state.get('next')
    if not url:
        since = (datetime.now(timezone.utc) - timedelta(days=FIRST_RUN_DAYS)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
        url = 'https://%s/api/v1/logs?%s' % (domain, urllib.parse.urlencode(
            {'since': since, 'sortOrder': 'ASCENDING', 'limit': PAGE_LIMIT}))

    total = 0
    try:
        token = access_token(domain, client_id, kid, key)
        for _ in range(MAX_PAGES):
            req = urllib.request.Request(url, headers={'Accept': 'application/json',
                                                        'Authorization': 'Bearer ' + token})
            events, headers = http_json(req)
            following = next_link(headers.get_all('Link'))
            if events:
                write_lines(wrap(e) for e in events)
                total += len(events)
            if not following:
                # Sans lien « next », reprendre à la même adresse relirait les mêmes évènements.
                raise ValueError('réponse Okta sans lien next : curseur conservé, rien de relu')
            # Le lien « next » est le curseur : on le garde même quand la page est vide.
            url = following
            state = {'next': url, 'updated': datetime.now(timezone.utc).isoformat()}
            save_state(state)
            if not events:
                break
    except urllib.error.HTTPError as e:
        # Message d'Okta (code d'erreur, résumé) ; jamais l'assertion ni le jeton.
        try:
            detail = json.loads(e.read().decode('utf-8', 'replace'))
            detail = detail.get('error_description') or detail.get('errorSummary') or detail.get('error') or ''
        except ValueError:
            detail = ''
        report_error(state, 'HTTP %s %s' % (e.code, detail), total)
        return 1
    except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
        report_error(state, '%s : %s' % (type(e).__name__, e), total)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
