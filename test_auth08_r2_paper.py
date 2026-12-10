"""Synthetic canonical paper path, using an isolated copy of the needed modules."""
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
from auth02_execution_gate import provision_ledger, order_digest

A,W,B,I,O,R,G=61400,61401,61402,61403,61404,61405,61406
ROLES={'broker':B,'ingress':I,'operator':O}

@unittest.skipUnless(sys.platform=='linux' and os.geteuid()==0,'disposable root lab required')
class PaperTests(unittest.TestCase):
    def test_dual_signed_fill_and_interrupted_receipt(self):
        for uid in (A,W,B,I,O,R,G):
            try: pwd.getpwuid(uid)
            except KeyError: continue
            self.fail('Synthetic UID already assigned')
        with tempfile.TemporaryDirectory(prefix='auth08paper-',dir='/tmp') as td:
            root=Path(td);root.chmod(0o755)
            source=Path(__file__).resolve().parent
            for name in ('auth08_state.py','auth02_execution_gate.py','auth07_recovery.py','trading_bot/foundation/contracts.py','trading_bot/foundation/ports.py','trading_bot/execution/service.py'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source/name,target);target.chmod(0o444)
            for name,uid,mode in [('a',A,0o700),('w',W,0o700),('as',A,0o755),('ws',W,0o755),('broker',B,0o700),('operator',O,0o755),('risk',R,0o700),('governance',G,0o700)]:
                p=root/name;p.mkdir(mode=mode);os.chown(p,uid,uid)
            for name,uid in [('a',A),('w',W)]:
                p=root/name/'db';provision(p,'paper');os.chown(p,uid,uid)
            ledger=root/'broker/ledger';provision_ledger(ledger);os.chown(ledger,B,B)
            def run(uid,code,*args,launch=False):
                opts=dict(args=[sys.executable,'-I','-B','-c','import sys;sys.path.insert(0,sys.argv[1]);from pathlib import Path;r=Path(sys.argv[1]);'+code,str(root),*args],user=uid,group=uid,extra_groups=[],env={'PATH':'/usr/bin:/bin'},stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                if launch:return subprocess.Popen(**opts)
                p=subprocess.run(**opts,timeout=15);self.assertEqual(p.returncode,0,p.stderr);return p.stdout.strip()
            def start(uid,sock,code):
                p=run(uid,code,launch=True)
                for _ in range(150):
                    if sock.exists() and sock.stat().st_mode&0o777==0o666:return p
                    if p.poll() is not None:self.fail(p.communicate()[1])
                    time.sleep(.02)
                p.kill();p.communicate();self.fail('startup timeout')
            def stop(p):p.terminate();p.communicate(timeout=5)
            wc='from auth08_state import serve_witness;serve_witness(r/"w/db",r/"ws/sock","paper",61400)'
            ac='from auth08_state import serve,WitnessClient;serve(r/"a/db",r/"as/sock","paper",'+repr(ROLES)+',witness=WitnessClient(r/"ws/sock",61401))'
            orders='''\nfrom trading_bot.foundation.contracts import Instrument,InstrumentType,OrderRequest,OrderSide,OrderType,OrderStatus
from dataclasses import asdict
import json
def make(name):
    return OrderRequest(Instrument('SYNTHETIC',InstrumentType.SYNTHETIC,'paper'),OrderSide.BUY,OrderType.LIMIT,1,name,'decision-'+name,price=90,correlation_id='corr-'+name)
'''
            names=['filled','ambiguous','after-halt']
            data=json.loads(run(B,orders+'print(json.dumps([asdict(make(n)) for n in '+repr(names)+']))'))
            now=int(time.time());fixtures=[]
            for idx,order in enumerate(data):
                name=order['client_order_id']
                claims=dict(version=1,audience='alphaalgo-paper-execution',mode='paper',account='paper',order_hash=order_digest(order),order_id=name,decision_id=order['decision_id'],risk_id='risk-'+name,governance_id='gov-'+name,nonce=f'{idx+1:032x}',issued_at=now,expires_at=now+60)
                fixtures.append(dict(order=order,claims=claims))
            (root/'fixtures.json').write_text(json.dumps(fixtures));(root/'fixtures.json').chmod(0o444)
            signer='''\nimport json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from auth02_execution_gate import order_digest,signing_bytes
role=sys.argv[2]; key=Ed25519PrivateKey.generate();out=[]
for f in json.loads((r/'fixtures.json').read_text()):
    c,o=f['claims'],f['order']
    assert c['mode']=='paper' and c['account']=='paper' and c['order_hash']==order_digest(o)
    if role=='risk': assert 0<o['quantity']<=1 and 0<o['price']<=100
    else: assert o['client_order_id'] in ('filled','ambiguous','after-halt') and c['governance_id']=='gov-'+o['client_order_id']
    out.append(key.sign(signing_bytes(role,c)).hex())
print(json.dumps(dict(public=key.public_key().public_bytes_raw().hex(),signatures=out)))
'''
            signatures={role:json.loads(run(uid,signer,role)) for role,uid in [('risk',R),('governance',G)]}
            op=run(O,'''\nfrom cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from auth07_recovery import provision_lease
import os
key=Ed25519PrivateKey.generate(); fd=os.open(r/'operator/key',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'wb') as f:f.write(key.private_bytes_raw())
provision_lease(r/'operator/state',key,'paper'); print(key.public_key().public_bytes_raw().hex())
''')
            (root/'signatures.json').write_text(json.dumps(dict(**signatures,operator=op)));(root/'signatures.json').chmod(0o444)
            w=start(W,root/'ws/sock',wc);a=None
            broker=orders+'''\nimport asyncio
from auth08_state import AuthorityClient,StateDenied
from auth02_execution_gate import PaperAuthorizationGate,AuthorizationDenied
from auth07_recovery import EmergencyGate,EmergencyDenied
from trading_bot.execution.service import CanonicalExecutionService
f=json.loads((r/'fixtures.json').read_text());s=json.loads((r/'signatures.json').read_text());client=AuthorityClient(r/'as/sock',authority_uid=61400,session='paper',require_anchor=True)
g=PaperAuthorizationGate(account='paper',risk_public_key=bytes.fromhex(s['risk']['public']),governance_public_key=bytes.fromhex(s['governance']['public']),ledger=r/'broker/ledger',authority=client)
e=EmergencyGate(r/'operator/state',session='paper',operator_uid=61404,public_key=bytes.fromhex(s['operator']),authority=client)
async def submit(service,i,wrong=False):
    return await service.submit_authorized(make(f[i]['order']['client_order_id']),claims=f[i]['claims'],risk_signature=bytes.fromhex(s['risk']['signatures'][i]) if not wrong else b'x'*64,governance_signature=bytes.fromhex(s['governance']['signatures'][i]))
async def deny(coro,error=PermissionError):
    try: await coro
    except error: return
    raise AssertionError('unexpected acceptance')
'''
            try:
                a=start(A,root/'as/sock',ac)
                result=run(B,broker+'''\nclass BrokenRepository:
    async def record_order(self,*args):pass
    async def record_execution(self,*args):raise RuntimeError('synthetic receipt persistence failure')
async def main():
    service=CanonicalExecutionService(authorization_gate=g,emergency_gate=e)
    await deny(service.submit(make('filled')))
    await deny(submit(service,0,True),AuthorizationDenied)
    report=await submit(service,0)
    assert report.status is OrderStatus.FILLED and len(report.fills)==1 and report.fills[0].quantity==1
    await deny(submit(service,0),AuthorizationDenied)
    service.repository=BrokenRepository()
    await deny(submit(service,1),RuntimeError)
    assert (await service.status('ambiguous')) is OrderStatus.FILLED
    await deny(submit(service,1),AuthorizationDenied)
    print(json.dumps(dict(status=report.status.name,quantity=report.fills[0].quantity,interrupted='unresolved',retry='denied')))
asyncio.run(main())
''')
                self.assertEqual(json.loads(result),dict(status='FILLED',quantity=1,interrupted='unresolved',retry='denied'))
                self.assertEqual(json.loads(run(W,'from auth08_state import unresolved_snapshot;import json;print(json.dumps(unresolved_snapshot(r/"w/db")))')),[['paper','ambiguous',fixtures[1]['claims']['order_hash']]])
                run(O,'''\nfrom auth08_state import AuthorityClient
from auth07_recovery import halt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
halt(r/'operator/state',Ed25519PrivateKey.from_private_bytes((r/'operator/key').read_bytes()),'paper',authority=AuthorityClient(r/'as/sock',authority_uid=61400,session='paper',require_anchor=True))
''')
                run(B,broker+'asyncio.run(deny(submit(CanonicalExecutionService(authorization_gate=g,emergency_gate=e),2),EmergencyDenied))')
            finally:
                if a is not None:stop(a)
                stop(w)

if __name__=='__main__':unittest.main()
