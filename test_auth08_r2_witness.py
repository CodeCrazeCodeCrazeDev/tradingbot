"""Synthetic Linux test: independent witness, authority-owner rollback and crash gap."""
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

A,W,B,I,O=61300,61301,61302,61303,61304
ROLES={'broker':B,'ingress':I,'operator':O}

@unittest.skipUnless(sys.platform=='linux' and os.geteuid()==0,'disposable root lab only')
class WitnessTests(unittest.TestCase):
    def test_authority_rollback_and_commit_gap(self):
        for uid in (A,W,B,I,O):
            try: pwd.getpwuid(uid)
            except KeyError: continue
            self.fail('Synthetic UID already assigned')
        with tempfile.TemporaryDirectory(prefix='auth08r2-',dir='/tmp') as td:
            root=Path(td); root.chmod(0o755)
            shutil.copyfile(Path(__file__).with_name('auth08_state.py'),root/'auth08_state.py')
            (root/'auth08_state.py').chmod(0o444)
            for name,uid,mode in [('a',A,0o700),('w',W,0o700),('as',A,0o755),('ws',W,0o755)]:
                p=root/name;p.mkdir(mode=mode);os.chown(p,uid,uid)
            for name,uid in [('a',A),('w',W)]:
                p=root/name/'db';provision(p,'paper');os.chown(p,uid,uid)
            initial=(root/'a/db').read_bytes()
            def run(uid,code,*args,launch=False):
                opts=dict(args=[sys.executable,'-I','-B','-c','import sys;sys.path.insert(0,sys.argv[1]);from pathlib import Path;r=Path(sys.argv[1]);'+code,str(root),*args],user=uid,group=uid,extra_groups=[],env={'PATH':'/usr/bin:/bin'},stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                if launch:return subprocess.Popen(**opts)
                p=subprocess.run(**opts,timeout=12);self.assertEqual(p.returncode,0,p.stderr);return p.stdout.strip()
            def start(uid,sock,code):
                sock.unlink(missing_ok=True);p=run(uid,code,launch=True)
                for _ in range(150):
                    if sock.exists() and sock.stat().st_mode&0o777==0o666:return p
                    if p.poll() is not None:self.fail(p.communicate()[1])
                    time.sleep(.02)
                p.kill();p.communicate();self.fail('startup timeout')
            def stop(p):p.terminate();p.communicate(timeout=5)
            wc='from auth08_state import serve_witness;serve_witness(r/"w/db",r/"ws/sock","paper",61300)'
            ac='from auth08_state import serve,WitnessClient;serve(r/"a/db",r/"as/sock","paper",'+repr(ROLES)+',witness=WitnessClient(r/"ws/sock",61301))'
            request='''from auth08_state import AuthorityClient,StateDenied
import json
c=AuthorityClient(r/'as/sock',authority_uid=61300,session='paper',require_anchor=True)
for op,fields,expected in json.loads(sys.argv[2]):
    try:c.call(op,**fields); actual=True
    except StateDenied:actual=False
    assert actual==expected,(op,actual,expected)
'''
            def req(uid,*ops):run(uid,request,json.dumps(ops))
            def restore(blob):
                (root/'snapshot').write_bytes(blob);(root/'snapshot').chmod(0o444)
                run(A,'(r/"a/db").write_bytes((r/"snapshot").read_bytes())')
            permit=dict(account='paper',order='o1',nonce='a'*32,digest='b'*64)
            w=start(W,root/'ws/sock',wc); a=None
            try:
                a=start(A,root/'as/sock',ac)
                req(B,('ready',{},True),('consume',permit,True),('consume',permit,False))
                self.assertEqual(run(W,'from auth08_state import unresolved_snapshot;print(len(unresolved_snapshot(r/"w/db")))'),'1')
                receipt=dict(account='paper',order='o1',digest='b'*64,status='FILLED')
                req(B,('receipt',dict(receipt,digest='f'*64),False),('receipt',dict(receipt,status='UNKNOWN'),False),('receipt',receipt,True),('receipt',receipt,False))
                self.assertEqual(run(W,'from auth08_state import unresolved_snapshot;print(len(unresolved_snapshot(r/"w/db")))'),'0')
                stop(a);a=None; current=(root/'a/db').read_bytes();restore(initial)
                a=start(A,root/'as/sock',ac);req(B,('ready',{},False),('consume',permit,False))
                stop(a);a=None;restore(current)
                a=start(A,root/'as/sock',ac);req(I,('accept',dict(sender='research',message='m1'),True))
                stop(a);a=None;before_revoke=(root/'a/db').read_bytes()
                a=start(A,root/'as/sock',ac);req(O,('revoke',dict(sender='research'),True));stop(a);a=None
                after_revoke=(root/'a/db').read_bytes();restore(before_revoke)
                a=start(A,root/'as/sock',ac);req(I,('accept',dict(sender='research',message='m2'),False));stop(a);a=None;restore(after_revoke)
                a=start(A,root/'as/sock',ac);req(B,('ready',{},True));req(O,('halt',{},True));stop(a);a=None
                after_halt=(root/'a/db').read_bytes();restore(after_revoke)
                a=start(A,root/'as/sock',ac);req(B,('ready',{},False));stop(a);a=None;restore(after_halt)
                run(A,'import os\ntry: os.open(r/"w/db",os.O_RDWR)\nexcept PermissionError: pass\nelse: raise AssertionError("witness writable")')
                # A committed witness transition followed by process death before local commit.
                crash='''from auth08_state import apply,WitnessClient
import os
class Crash:
    def transition(self,*args):
        WitnessClient(r/'ws/sock',61301).transition(*args)
        os._exit(71)
apply(r/'a/db','paper','operator',dict(op='revoke',session='paper',sender='other'),witness=Crash())
'''
                p=run(A,crash,launch=True);p.communicate(timeout=12);self.assertEqual(p.returncode,71)
                a=start(A,root/'as/sock',ac);req(I,('accept',dict(sender='third',message='m3'),False));req(O,('revoke',dict(sender='other'),False))
                stop(w);w=None;req(I,('accept',dict(sender='third',message='m4'),False))
            finally:
                if a is not None:stop(a)
                if w is not None:stop(w)

if __name__=='__main__':unittest.main()
