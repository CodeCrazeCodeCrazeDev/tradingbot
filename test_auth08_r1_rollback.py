"""Reproduce AUTH-08 client rollback attacks on configured gates, synthetic Linux only."""
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from auth08_state import provision
from auth02_execution_gate import provision_ledger, order_digest, signing_bytes
from auth05_identity import provision_registry, SignedInterAgentMessage, payload_digest
from auth07_recovery import provision_lease
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

AUTH, BROKER, INGRESS, OPERATOR = 61200, 61201, 61202, 61203
ROLES = {'broker': BROKER, 'ingress': INGRESS, 'operator': OPERATOR}


@unittest.skipUnless(sys.platform == 'linux' and os.geteuid() == 0, 'disposable root Linux lab required')
class RollbackTests(unittest.TestCase):
    def test_restored_client_snapshots_are_denied(self):
        for uid in (AUTH, BROKER, INGRESS, OPERATOR):
            try:
                pwd.getpwuid(uid)
            except KeyError:
                continue
            self.fail('Synthetic UID already assigned')
        with tempfile.TemporaryDirectory(prefix='auth08r1-rollback-', dir='/tmp') as td:
            root = Path(td)
            root.chmod(0o755)
            for name in ('auth08_state.py','auth02_execution_gate.py','auth05_identity.py','auth07_recovery.py'):
                shutil.copyfile(Path(__file__).with_name(name), root/name)
                (root/name).chmod(0o444)
            for name, uid, mode in [('private',AUTH,0o700),('ipc',AUTH,0o755),('broker',BROKER,0o700),('ingress',INGRESS,0o700),('operator',OPERATOR,0o755)]:
                p = root/name
                p.mkdir(mode=mode)
                os.chown(p,uid,uid)
            db, sock = root/'private/state.sqlite', root/'ipc/state.sock'
            provision(db,'paper-session'); os.chown(db,AUTH,AUTH)
            ledger, registry, state = root/'broker/ledger.sqlite', root/'ingress/registry.sqlite', root/'operator/state'
            risk, gov, agent, operator = [Ed25519PrivateKey.generate() for _ in range(4)]
            pub = lambda k: k.public_key().public_bytes_raw()
            provision_ledger(ledger); os.chown(ledger,BROKER,BROKER)
            provision_registry(registry,[('research','v1',pub(agent),['RESEARCH'])]); os.chown(registry,INGRESS,INGRESS)
            provision_lease(state,operator,'paper-session'); os.chown(state,OPERATOR,OPERATOR)
            keyfile = root/'operator/key'; keyfile.write_bytes(operator.private_bytes_raw()); keyfile.chmod(0o600); os.chown(keyfile,OPERATOR,OPERATOR)
            snapshots = {p: p.read_bytes() for p in (ledger,registry,state)}
            now = int(time.time())
            order = {'client_order_id':'order-1','decision_id':'decision-1','quantity':1,'price':90}
            claims = dict(version=1,audience='alphaalgo-paper-execution',mode='paper',account='paper',order_hash=order_digest(order),order_id='order-1',decision_id='decision-1',risk_id='risk-1',governance_id='gov-1',nonce='a'*32,issued_at=now,expires_at=now+60)
            message = dict(sender_id='research',sender_version='v1',task_id='task',message_id='m1',timestamp=now,expiration=now+60,causal_parent=None,provenance={},payload={'x':1},payload_hash=payload_digest({'x':1}),capabilities=['RESEARCH'],message_type='RESEARCH_REPORT',audience='alphaalgo-agent-observation')
            data = dict(order=order,claims=claims,risk=pub(risk).hex(),gov=pub(gov).hex(),rs=risk.sign(signing_bytes('risk',claims)).hex(),gs=gov.sign(signing_bytes('governance',claims)).hex(),op=pub(operator).hex(),msg=SignedInterAgentMessage.sign(message,agent).wire.hex(),fresh=SignedInterAgentMessage.sign(dict(message,message_id='m2'),agent).wire.hex())
            (root/'fixtures.json').write_text(json.dumps(data)); (root/'fixtures.json').chmod(0o444)
            def run(uid, code, launch=False):
                opts = dict(args=[sys.executable,'-I','-B','-c','import sys;sys.path.insert(0,sys.argv[1]);'+code,str(root)],user=uid,group=uid,extra_groups=[],env={'PATH':'/usr/bin:/bin'},stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                if launch:
                    return subprocess.Popen(**opts)
                result = subprocess.run(**opts,timeout=10)
                self.assertEqual(result.returncode,0,result.stderr)
            shared = '''\nimport json
from pathlib import Path
from auth08_state import AuthorityClient
r=Path(sys.argv[1]); f=json.loads((r/'fixtures.json').read_text()); a=AuthorityClient(r/'ipc/state.sock',authority_uid=61200,session='paper-session')
def denied(fn, error):
    try: fn()
    except error: return
    raise AssertionError('unexpected acceptance')
'''
            broker = shared+'''from auth02_execution_gate import PaperAuthorizationGate, AuthorizationDenied
from auth07_recovery import EmergencyGate, EmergencyDenied
p=PaperAuthorizationGate(account='paper',risk_public_key=bytes.fromhex(f['risk']),governance_public_key=bytes.fromhex(f['gov']),ledger=r/'broker/ledger.sqlite',authority=a)
e=EmergencyGate(r/'operator/state',session='paper-session',operator_uid=61203,public_key=bytes.fromhex(f['op']),authority=a)
def consume(): p.consume(order=f['order'],claims=f['claims'],risk_signature=bytes.fromhex(f['rs']),governance_signature=bytes.fromhex(f['gs']))
'''
            ingress = shared+'''from auth05_identity import AgentIngress, AgentDenied, SignedInterAgentMessage
i=AgentIngress(r/'ingress/registry.sqlite',authority=a)
def accept(name): i.accept(SignedInterAgentMessage(bytes.fromhex(f[name])))
'''
            server = run(AUTH,'from auth08_state import serve;from pathlib import Path;r=Path(sys.argv[1]);serve(r/"private/state.sqlite",r/"ipc/state.sock","paper-session",'+repr(ROLES)+')',launch=True)
            try:
                for _ in range(100):
                    if sock.exists() and sock.stat().st_mode&0o777==0o666: break
                    if server.poll() is not None: self.fail(server.communicate()[1])
                    time.sleep(.02)
                else: self.fail('authority startup timed out')
                run(BROKER,broker+'e.require_ready(); consume()')
                ledger.write_bytes(snapshots[ledger])
                run(BROKER,broker+'e.require_ready(); denied(consume, AuthorizationDenied)')
                run(INGRESS,ingress+'accept("msg")')
                registry.write_bytes(snapshots[registry])
                run(INGRESS,ingress+'denied(lambda: accept("msg"),AgentDenied)')
                run(OPERATOR,shared+'a.call("revoke",sender="research")')
                registry.write_bytes(snapshots[registry])
                run(INGRESS,ingress+'denied(lambda: accept("fresh"),AgentDenied)')
                run(OPERATOR,shared+'''from auth07_recovery import halt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
halt(r/'operator/state',Ed25519PrivateKey.from_private_bytes((r/'operator/key').read_bytes()),'paper-session',authority=a)
''')
                state.write_bytes(snapshots[state])
                run(BROKER,broker+'denied(e.require_ready,EmergencyDenied)')
            finally:
                server.terminate(); server.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main()
