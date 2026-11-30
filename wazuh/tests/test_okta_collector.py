# Tests du collecteur du journal système Okta (wazuh_managers/okta/okta-system-log.py), sans réseau.
# Exécutés dans le manager Wazuh, avec son Python, par scripts/test-wazuh-rules.sh.
import base64
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.environ.get('OKTA_COLLECTOR', os.path.join(HERE, 'okta-system-log.py'))
spec = importlib.util.spec_from_file_location('collector', PATH)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


def b64url_decode(text):
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


class Assertion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.jwt = collector.client_assertion('0oaTEST', 'https://lab.okta.com/oauth2/v1/token', 'kid-test', cls.key, now=1795982400)
        cls.parts = cls.jwt.split('.')

    def test_entete(self):
        self.assertEqual(json.loads(b64url_decode(self.parts[0])), {'alg': 'RS256', 'kid': 'kid-test', 'typ': 'JWT'})

    def test_claims_rfc7523(self):
        c = json.loads(b64url_decode(self.parts[1]))
        self.assertEqual((c['iss'], c['sub'], c['aud']), ('0oaTEST', '0oaTEST', 'https://lab.okta.com/oauth2/v1/token'))
        self.assertEqual(c['exp'] - c['iat'], 300)
        self.assertTrue(c['jti'])

    def test_signature_verifiee_par_la_cle_publique(self):
        signed = ('%s.%s' % (self.parts[0], self.parts[1])).encode()
        self.key.public_key().verify(b64url_decode(self.parts[2]), signed, padding.PKCS1v15(), hashes.SHA256())
        with self.assertRaises(InvalidSignature):
            self.key.public_key().verify(b64url_decode(self.parts[2]), signed + b'x', padding.PKCS1v15(), hashes.SHA256())

    def test_jti_unique(self):
        other = collector.client_assertion('0oaTEST', 'aud', 'kid', self.key, now=1795982400)
        self.assertNotEqual(json.loads(b64url_decode(other.split('.')[1]))['jti'],
                            json.loads(b64url_decode(self.parts[1]))['jti'])


class Pagination(unittest.TestCase):
    def test_lien_next(self):
        h = '<https://lab.okta.com/api/v1/logs?since=x>; rel="self", <https://lab.okta.com/api/v1/logs?after=abc>; rel="next"'
        self.assertEqual(collector.next_link(h), 'https://lab.okta.com/api/v1/logs?after=abc')

    def test_lien_next_dans_un_second_en_tete(self):
        # Ce que renvoie Okta : un en-tête Link par lien.
        h = ['<https://lab.okta.com/api/v1/logs?since=x>; rel="self"', '<https://lab.okta.com/api/v1/logs?after=abc>; rel="next"']
        self.assertEqual(collector.next_link(h), 'https://lab.okta.com/api/v1/logs?after=abc')

    def test_sans_lien_next(self):
        self.assertIsNone(collector.next_link('<https://lab.okta.com/api/v1/logs>; rel="self"'))
        self.assertIsNone(collector.next_link(None))


class Ligne(unittest.TestCase):
    def test_cibles_a_plat_et_evenement_intact(self):
        e = {'eventType': 'user.account.privilege.grant',
             'target': [{'type': 'User', 'alternateId': 'zoe.petit@society.local', 'displayName': 'Zoe Petit'},
                        {'type': 'ROLE', 'displayName': 'Super Administrator'}]}
        w = collector.wrap(e)
        self.assertEqual(w['integration'], 'okta')
        self.assertEqual(w['okta_targets'], 'User:Zoe Petit (zoe.petit@society.local) | ROLE:Super Administrator')
        self.assertEqual(w['okta']['eventType'], 'user.account.privilege.grant')

    def test_types_stables_pour_l_indexer(self):
        # Ce qui faisait rejeter les vrais évènements : un champ objet ici, valeur ailleurs, ou null.
        e = {'uuid': 'u1', 'eventType': 'user.session.start', 'device': None,
             'actor': {'id': '00u1', 'type': 'User', 'alternateId': 'a@society.local', 'displayName': 'A', 'detailEntry': None},
             'client': {'userAgent': {'rawUserAgent': 'Mozilla/5.0', 'os': 'Windows'}, 'ipAddress': None,
                        'geographicalContext': {'city': 'Paris', 'country': 'France', 'geolocation': {'lat': 48.8}}},
             'outcome': {'result': 'FAILURE', 'reason': None}, 'debugContext': {'debugData': {'x': 1}}}
        o = collector.curate(e)
        def leaves(d):
            for v in d.values():
                if isinstance(v, dict):
                    yield from leaves(v)
                else:
                    yield v
        self.assertTrue(all(isinstance(v, str) for v in leaves(o)))
        self.assertNotIn('device', o)
        self.assertNotIn('debugContext', o)
        self.assertEqual(o['client']['rawUserAgent'], 'Mozilla/5.0')
        self.assertEqual(o['client']['ipAddress'], '')
        self.assertEqual(sorted(o['actor']), ['alternateId', 'displayName', 'id', 'type'])
    def test_identifiant_unknown_remplace_par_le_nom(self):
        e = {'target': [{'type': 'PublicClientAppEntity', 'alternateId': 'unknown', 'displayName': 'wazuh-okta-logs'},
                        {'type': 'ROLE', 'alternateId': 'unknown', 'displayName': 'Read-only Admin'}]}
        self.assertEqual(collector.wrap(e)['okta_targets'], 'PublicClientAppEntity:wazuh-okta-logs | ROLE:Read-only Admin')

class Tls(unittest.TestCase):
    def test_certificat_et_nom_verifies(self):
        ctx = collector.tls_context()
        self.assertEqual(ctx.verify_mode, collector.ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        self.assertGreater(len(ctx.get_ca_certs()), 10)


class Erreurs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.patches = [mock.patch.object(collector, 'OUT_DIR', self.dir),
                        mock.patch.object(collector, 'OUT', os.path.join(self.dir, 'out.json')),
                        mock.patch.object(collector, 'STATE', os.path.join(self.dir, 'state.json'))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def lines(self):
        with open(collector.OUT, encoding='utf-8') as f:
            return [json.loads(l) for l in f]

    def test_une_alerte_par_panne_pas_une_par_minute(self):
        state = {}
        collector.report_error(state, 'HTTP 401 invalid_client', 0)
        collector.report_error(state, 'HTTP 401 invalid_client', 0)
        self.assertEqual(len(self.lines()), 1)
        collector.report_error(state, 'URLError : timed out', 0)
        self.assertEqual(len(self.lines()), 2)

    def test_non_configure_rien_a_signaler(self):
        with mock.patch.object(collector, 'SECRET_DIR', os.path.join(self.dir, 'absent')):
            self.assertEqual(collector.main(), 0)
        self.assertEqual(self.lines(), [])


if __name__ == '__main__':
    result = unittest.main(argv=[sys.argv[0], '-v'], exit=False).result
    sys.exit(0 if result.wasSuccessful() else 1)
