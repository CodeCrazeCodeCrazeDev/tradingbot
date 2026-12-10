"""Disposable root Linux lab, synthetic UIDs only; no actual broker connections."""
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

ROLES = {'broker':61201, 'ingress':61202, 'operator':61203}
AUTH, UNKNOWN = 61200, 61204


@unittest.skipUnless(sys.platform=='linux' and os.geteuid()==0, 'disposable root Linux lab required')
class StateTests(unittest.TestCase):
    def test_independent_peer_and_durable_state(self):
        for uid in [AUTH, UNKNOWN, *ROLES.values()]:
            try:
                pwd.getpwuid(uid)
            except KeyError:
                continue
            self.fail('Synthetic identity already assigned')
        with tempfile.TemporaryDirectory(prefix='auth08r1-',dir='/tmp') as td:
            root=Path(td)
            root.chmod(0o755)
            source=root/'auth08_state.py'
            shutil.copyfile(Path(__file__).with_name('auth08_state.py'),source)
            source.chmod(0o444)
            private=root/'private'; private.mkdir(mode=0o700); os.chown(private,AUTH,AUTH)
            db=private/'state.sqlite'; provision(db,'paper-session'); os.chown(db,AUTH,AUTH)
            ipc=root/'ipc'; ipc.mkdir(mode=0o755); os.chown(ipc,AUTH,AUTH)
            sock=ipc/'state.sock'
            def run(uid,code,*args,launch=False):
                opts=dict(args=[sys.executable,'-I','-B','-c','import sys;sys.path.insert(0,sys.argv[1]);'+code,str(root),*args],user=uid,group=uid,extra_groups=[],env={'PATH':'/usr/bin:/bin'},stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                if launch:
                    return subprocess.Popen(**opts)
                result=subprocess.run(**opts,timeout=10)
                self.assertEqual(result.returncode,0,result.stderr)
                return result.stdout.strip()
            def start():
                sock.unlink(missing_ok=True)
                p=run(AUTH,'from auth08_state import serve;serve(sys.argv[2],sys.argv[3],"paper-session",'+repr(ROLES)+')',str(db),str(sock),launch=True)
                for _ in range(100):
                    if sock.exists() and sock.stat().st_mode&0o777==0o666:
                        return p
                    if p.poll() is not None:
                        self.fail(p.communicate()[1])
                    time.sleep(.02)
                p.kill();p.communicate();self.fail('Startup timed out')
            def stop(p):
                p.terminate();p.communicate(timeout=5)
            def request(uid,op,expected,**fields):
                code='''from auth08_state import AuthorityClient,StateDenied
import json
c=AuthorityClient(sys.argv[2],authority_uid=int(sys.argv[3]),session=sys.argv[4])
try:
    c.call(sys.argv[5],**json.loads(sys.argv[6])); print('allow')
except StateDenied:
    print('deny')
'''
                import json
                self.assertEqual(run(uid,code,str(sock),str(AUTH),'paper-session',op,json.dumps(fields)),expected,op)
            permit=dict(account='paper',order='order1',nonce='a'*32,digest='b'*64)
            p=start()
            try:
                request(ROLES['broker'],'ready','allow')
                request(UNKNOWN,'ready','deny')
                request(ROLES['ingress'],'halt','deny')
                request(ROLES['broker'],'revoke','deny',sender='research')
                request(ROLES['broker'],'consume','allow',**permit)
                request(ROLES['broker'],'consume','deny',**permit)
                request(ROLES['broker'],'consume','deny',**dict(permit,nonce='c'*32))
                request(ROLES['ingress'],'accept','allow',sender='research',message='m1')
                request(ROLES['ingress'],'accept','deny',sender='research',message='m1')
                request(ROLES['operator'],'revoke','allow',sender='research')
                request(ROLES['ingress'],'accept','deny',sender='research',message='m2')
                request(ROLES['operator'],'halt','allow')
                request(ROLES['broker'],'ready','deny')
                request(ROLES['broker'],'consume','deny',**dict(permit,order='order2',nonce='d'*32))
                request(ROLES['operator'],'resume','deny')
                # Protected data cannot be opened by broker, ingress, operator or unknown.
                for uid in [UNKNOWN,*ROLES.values()]:
                    run(uid,'import os\ntry:\n os.open(sys.argv[2],os.O_RDWR)\nexcept PermissionError:\n pass\nelse:\n raise AssertionError("authority DB writable")',str(db))
            finally:
                stop(p)
            request(ROLES['broker'],'ready','deny')
            p=start()
            try:
                request(ROLES['broker'],'ready','deny')
                request(ROLES['broker'],'consume','deny',**permit)
                request(ROLES['ingress'],'accept','deny',sender='research',message='new')
                request(ROLES['operator'],'resume','deny')
            finally:
                stop(p)


if __name__=='__main__':
    unittest.main()
