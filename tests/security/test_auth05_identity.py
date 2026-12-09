import concurrent.futures
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from auth05_identity import (AgentDenied, AgentIngress, SignedInterAgentMessage, canonical,
                             payload_digest, provision_registry)


class IdentityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'registry.sqlite'
        self.research = Ed25519PrivateKey.generate()
        self.gov = Ed25519PrivateKey.generate()
        self.rows = [('research', 'v1', self.research.public_key().public_bytes_raw(), ['RESEARCH']),
                     ('governance', 'v2', self.gov.public_key().public_bytes_raw(), ['GOVERNANCE'])]
        provision_registry(self.path, self.rows)
        self.gate = AgentIngress(self.path)
        now = int(time.time())
        self.claims = dict(sender_id='research', sender_version='v1', task_id='task-1', message_id='msg-1',
                           timestamp=now, expiration=now+40, causal_parent=None, provenance={'source':'synthetic'},
                           payload={'result':1}, payload_hash=payload_digest({'result':1}), capabilities=['RESEARCH'],
                           message_type='RESEARCH_REPORT', audience='alphaalgo-agent-observation')

    def signed(self, claims=None, key=None):
        return SignedInterAgentMessage.sign(self.claims if claims is None else claims, self.research if key is None else key)

    def deny(self, message):
        with self.assertRaises(AgentDenied):
            self.gate.accept(message)

    def test_valid_and_replay_after_restart(self):
        message = self.signed()
        self.assertEqual(self.gate.accept(message), self.claims)
        with self.assertRaises(AgentDenied):
            AgentIngress(self.path).accept(message)

    def test_wrong_key(self):
        self.deny(self.signed(key=self.gov))
        self.assertEqual(self.gate.accept(self.signed()), self.claims)

    def test_registered_capability_not_self_assigned(self):
        self.deny(self.signed(dict(self.claims, capabilities=['GOVERNANCE'], message_type='GOVERNANCE_OBSERVATION')))

    def test_identity_impersonation(self):
        c = dict(self.claims, sender_id='governance', sender_version='v2', capabilities=['GOVERNANCE'], message_type='GOVERNANCE_OBSERVATION')
        self.deny(self.signed(c))
        self.assertEqual(self.gate.accept(self.signed(c, self.gov)), c)

    def test_every_signed_field_bound(self):
        message = self.signed()
        envelope = json.loads(message.wire)
        mutations = dict(sender_id='unknown', sender_version='v2', task_id='other', message_id='other',
                         timestamp=self.claims['timestamp']-1, expiration=self.claims['expiration']+1,
                         causal_parent='parent', provenance={'source':'other'}, payload={'result':2},
                         payload_hash='0'*64, capabilities=['RISK'], message_type='RISK_OBSERVATION', audience='other')
        for field, value in mutations.items():
            with self.subTest(field=field):
                self.deny(SignedInterAgentMessage(canonical(dict(envelope, claims=dict(self.claims, **{field:value})))))
        self.assertEqual(self.gate.accept(message), self.claims)

    def test_financial_scope_denied_even_when_signed(self):
        for topic in ('TRADE_PROPOSAL','ORDER','EXECUTE','TRADE_EXECUTION','DEPLOYMENT','APPROVE'):
            self.deny(self.signed(dict(self.claims, message_type=topic)))
        self.deny(self.signed(dict(self.claims, audience='alphaalgo-paper-execution')))

    def test_unregistered_and_version(self):
        self.deny(self.signed(dict(self.claims, sender_id='unknown')))
        self.deny(self.signed(dict(self.claims, sender_version='wrong')))

    def test_expiry_future_and_ttl(self):
        with patch('auth05_identity.time.time', return_value=self.claims['expiration']):
            self.deny(self.signed())
        with patch('auth05_identity.time.time', return_value=self.claims['timestamp']-1):
            self.deny(self.signed())
        self.deny(self.signed(dict(self.claims, expiration=self.claims['timestamp']+61)))
        self.deny(self.signed(dict(self.claims, timestamp=True)))

    def test_revocation_persistent(self):
        self.gate.disable('research')
        self.gate = AgentIngress(self.path)
        self.deny(self.signed())
        with self.assertRaises(AgentDenied):
            self.gate.disable('research')

    def test_quarantine_persistent(self):
        self.gate.disable('research', quarantine=True)
        self.gate = AgentIngress(self.path)
        self.deny(self.signed())

    def test_concurrent_replay(self):
        message = self.signed()
        def attempt(_):
            try:
                AgentIngress(self.path).accept(message)
                return 1
            except AgentDenied:
                return 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(24))), 1)

    def test_missing_corrupt_registry(self):
        missing = self.path.parent / 'missing.sqlite'
        self.gate = AgentIngress(missing)
        self.deny(self.signed())
        self.assertFalse(missing.exists())
        missing.write_bytes(b'broken')
        self.deny(self.signed())

    def test_bad_envelopes(self):
        for raw in (b'{}', b'[]', b'not json', b'{"claims":{},"claims":{}}', b' '*65537, b'{"claims":NaN}', b'\xff'):
            self.deny(SignedInterAgentMessage(raw))
        self.deny({'claims': self.claims})
        self.deny(self.signed(dict(self.claims, extra=True)))
        self.deny(self.signed({k:v for k,v in self.claims.items() if k!='provenance'}))

    def test_provision_rejects_duplicate_keys_and_exec_capability(self):
        with self.assertRaises(FileExistsError):
            provision_registry(self.path, self.rows)
        with self.assertRaises(ValueError):
            provision_registry(self.path.parent/'bad', [('other','v1',self.rows[0][2],['EXECUTION'])])
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            provision_registry(self.path.parent/'duplicate', [self.rows[0], ('other','v1',self.rows[0][2],['RESEARCH'])])

    def test_mutation_after_sign_does_not_change_wire(self):
        message = self.signed()
        self.claims['payload']['result'] = 99
        self.assertEqual(self.gate.accept(message)['payload'], {'result':1})


if __name__ == '__main__':
    unittest.main()
