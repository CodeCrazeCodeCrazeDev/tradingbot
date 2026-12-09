import concurrent.futures
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from auth02_execution_gate import (AuthorizationDenied, PaperAuthorizationGate,
                                  order_digest, provision_ledger, signing_bytes)


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'permits.sqlite'
        provision_ledger(self.path)
        self.risk = Ed25519PrivateKey.generate()
        self.gov = Ed25519PrivateKey.generate()
        self.order = {'client_order_id': 'order-1', 'decision_id': 'decision-1', 'quantity': 2, 'price': 100}
        now = int(time.time())
        self.claims = dict(version=1, audience='alphaalgo-paper-execution', mode='paper', account='paper-1',
                           order_hash=order_digest(self.order), order_id='order-1', decision_id='decision-1',
                           risk_id='risk-1', governance_id='gov-1', nonce='a'*32, issued_at=now, expires_at=now+40)

    def gate(self, path=None):
        return PaperAuthorizationGate(account='paper-1', risk_public_key=self.risk.public_key().public_bytes_raw(),
                                      governance_public_key=self.gov.public_key().public_bytes_raw(), ledger=path or self.path)

    def signatures(self, claims):
        return self.risk.sign(signing_bytes('risk', claims)), self.gov.sign(signing_bytes('governance', claims))

    def consume(self, claims=None, order=None, signatures=None, gate=None):
        claims = self.claims if claims is None else claims
        r, g = signatures if signatures is not None else self.signatures(claims)
        return (gate or self.gate()).consume(order=self.order if order is None else order, claims=claims,
                                             risk_signature=r, governance_signature=g)

    def test_valid_and_restart_replay(self):
        self.assertEqual(self.consume(), order_digest(self.order))
        with self.assertRaises(AuthorizationDenied):
            self.consume(gate=self.gate())

    def test_forged_and_swapped_signatures(self):
        r, g = self.signatures(self.claims)
        for pair in ((b'x'*64,g),(r,b'x'*64),(g,r),(r,r),(b'',g)):
            with self.assertRaises(AuthorizationDenied):
                self.consume(signatures=pair)
        self.assertEqual(self.consume(), order_digest(self.order))

    def test_order_mutation(self):
        for k, v in [('quantity', 3), ('price', 101), ('client_order_id','order-2'), ('decision_id','decision-2')]:
            with self.assertRaises(AuthorizationDenied):
                self.consume(order=dict(self.order, **{k:v}))

    def test_unsigned_claim_mutations(self):
        sig = self.signatures(self.claims)
        for k, v in [('nonce','b'*32),('risk_id','risk-2'),('governance_id','gov-2'),('expires_at',self.claims['expires_at']+1)]:
            with self.assertRaises(AuthorizationDenied):
                self.consume(claims=dict(self.claims, **{k:v}), signatures=sig)

    def test_even_signed_wrong_scope_is_denied(self):
        for k, v in [('mode','live'),('account','real-1'),('audience','other'),('version',True),('version',2)]:
            with self.assertRaises(AuthorizationDenied):
                self.consume(claims=dict(self.claims, **{k:v}))

    def test_expired_future_and_excess_ttl(self):
        t = self.claims['issued_at']
        with patch('auth02_execution_gate.time.time', return_value=t+40):
            with self.assertRaises(AuthorizationDenied):
                self.consume()
        with patch('auth02_execution_gate.time.time', return_value=t-1):
            with self.assertRaises(AuthorizationDenied):
                self.consume()
        with self.assertRaises(AuthorizationDenied):
            self.consume(claims=dict(self.claims, expires_at=t+61))

    def test_missing_extra_invalid_claims(self):
        for c in (dict(self.claims, admin=True), {k:v for k,v in self.claims.items() if k!='nonce'}, dict(self.claims, nonce='invalid'), dict(self.claims, issued_at=True)):
            with self.assertRaises(AuthorizationDenied):
                self.consume(claims=c)

    def test_fresh_nonce_same_order_rejected(self):
        self.consume()
        with self.assertRaises(AuthorizationDenied):
            self.consume(claims=dict(self.claims, nonce='b'*32))

    def test_same_nonce_different_order_rejected(self):
        self.consume()
        order = dict(self.order, client_order_id='order-2')
        with self.assertRaises(AuthorizationDenied):
            self.consume(order=order, claims=dict(self.claims, order_id='order-2', order_hash=order_digest(order)))

    def test_concurrent_replay_exactly_one_winner(self):
        def attempt(_):
            try:
                self.consume()
                return True
            except AuthorizationDenied:
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(24))), 1)

    def test_missing_and_corrupt_ledger_fail_closed(self):
        missing = self.path.parent / 'missing.sqlite'
        with self.assertRaises(AuthorizationDenied):
            self.consume(gate=self.gate(missing))
        self.assertFalse(missing.exists())
        corrupt = self.path.parent / 'corrupt.sqlite'
        corrupt.write_bytes(b'not sqlite')
        with self.assertRaises(AuthorizationDenied):
            self.consume(gate=self.gate(corrupt))

    def test_same_key_and_reprovision_rejected(self):
        key = self.risk.public_key().public_bytes_raw()
        with self.assertRaises(ValueError):
            PaperAuthorizationGate(account='paper-1', risk_public_key=key, governance_public_key=key, ledger=self.path)
        with self.assertRaises(FileExistsError):
            provision_ledger(self.path)

    def test_nonfinite_order_denied(self):
        with self.assertRaises(AuthorizationDenied):
            self.consume(order=dict(self.order, quantity=float('nan')))


if __name__ == '__main__':
    unittest.main()
