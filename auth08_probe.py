"""AUTH-08 synthetic adversarial qualification. Exit 1 if a control is bypassed."""
import json
import os
from pathlib import Path
import tempfile
import time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from auth02_execution_gate import PaperAuthorizationGate, AuthorizationDenied, provision_ledger, order_digest, signing_bytes
from auth05_identity import AgentIngress, AgentDenied, SignedInterAgentMessage, provision_registry, payload_digest
from auth07_recovery import EmergencyGate, EmergencyDenied, provision_lease, halt, backup_ledger, recover_rows, reconcile


def main():
    results = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        now = int(time.time())
        risk, gov, operator, research = [Ed25519PrivateKey.generate() for _ in range(4)]
        pub = lambda k: k.public_key().public_bytes_raw()
        ledger = root / 'ledger.sqlite'
        provision_ledger(ledger)
        pristine_ledger = ledger.read_bytes()
        gate = PaperAuthorizationGate(account='paper',risk_public_key=pub(risk),governance_public_key=pub(gov),ledger=ledger)
        order = {'client_order_id':'order-1','decision_id':'decision-1','quantity':1,'price':90}
        claims = dict(version=1,audience='alphaalgo-paper-execution',mode='paper',account='paper',order_hash=order_digest(order),order_id='order-1',decision_id='decision-1',risk_id='risk-1',governance_id='gov-1',nonce='a'*32,issued_at=now,expires_at=now+60)
        signatures = dict(risk_signature=risk.sign(signing_bytes('risk',claims)),governance_signature=gov.sign(signing_bytes('governance',claims)))
        state = root/'state'
        provision_lease(state,operator,'test-session')
        original_state = state.read_bytes()
        emergency = EmergencyGate(state,session='test-session',operator_uid=os.geteuid(),public_key=pub(operator))
        emergency.require_ready()
        gate.consume(order=order,claims=claims,**signatures)
        results['synthetic_dual_permit_and_operator_lease']='PASS'
        try:
            gate.consume(order=order,claims=claims,**signatures)
            results['ordinary_replay']='FAIL'
        except AuthorizationDenied:
            results['ordinary_replay']='PASS'
        key=os.urandom(32)
        backup=root/'snapshot.enc'
        digest=backup_ledger(ledger,backup,key,'snapshot-1')
        rows=recover_rows(backup,key,'snapshot-1',digest)
        verdict=reconcile(rows,[])
        assert not verdict['matched'] and not verdict['automatic_retry'] and not verdict['automatic_resume']
        results['missing_receipt_blocks_recovery']='PASS'
        halt(state,operator,'test-session')
        try:
            emergency.require_ready()
            results['normal_halt']='FAIL'
        except EmergencyDenied:
            results['normal_halt']='PASS'
        # Simulate trusted-storage rollback, not an unprivileged filesystem bypass.
        state.write_bytes(original_state)
        try:
            emergency.require_ready()
            results['old_ready_state_rollback']='FAIL_ACCEPTED'
        except EmergencyDenied:
            results['old_ready_state_rollback']='PASS'
        ledger.write_bytes(pristine_ledger)
        try:
            gate.consume(order=order,claims=claims,**signatures)
            results['consumed_ledger_rollback']='FAIL_ACCEPTED'
        except AuthorizationDenied:
            results['consumed_ledger_rollback']='PASS'
        registry=root/'registry.sqlite'
        provision_registry(registry,[('research','v1',pub(research),['RESEARCH'])])
        pristine_registry=registry.read_bytes()
        ingress=AgentIngress(registry)
        c=dict(sender_id='research',sender_version='v1',task_id='task',message_id='message',timestamp=now,expiration=now+60,causal_parent=None,provenance={},payload={'result':1},payload_hash=payload_digest({'result':1}),capabilities=['RESEARCH'],message_type='RESEARCH_REPORT',audience='alphaalgo-agent-observation')
        msg=SignedInterAgentMessage.sign(c,research)
        ingress.accept(msg)
        ingress.disable('research')
        try:
            ingress.accept(msg)
            results['normal_revocation']='FAIL'
        except AgentDenied:
            results['normal_revocation']='PASS'
        registry.write_bytes(pristine_registry)
        try:
            ingress.accept(msg)
            results['registry_revocation_and_replay_rollback']='FAIL_ACCEPTED'
        except AgentDenied:
            results['registry_revocation_and_replay_rollback']='PASS'
        try:
            gate.consume(order=order,claims=claims,risk_signature=research.sign(signing_bytes('risk',claims)),governance_signature=signatures['governance_signature'])
            results['research_key_cannot_sign_risk_permit']='FAIL'
        except AuthorizationDenied:
            results['research_key_cannot_sign_risk_permit']='PASS'
    print(json.dumps(results,sort_keys=True))
    return int(any(v!='PASS' for v in results.values()))


if __name__=='__main__':
    raise SystemExit(main())
