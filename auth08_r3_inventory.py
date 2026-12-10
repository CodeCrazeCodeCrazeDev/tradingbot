"""Read-only pinned-tree capital-path triage; not a reachability proof."""
import argparse
import ast
import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path

CAPITAL = frozenset('order_send place_order placeOrder submit_order submitOrder create_order createOrder send_order execute_trade close_position close_all_positions cancel_order cancelOrder modify_order modify_position create_market_order create_limit_order AddOrder add_order'.split())
DYNAMIC = frozenset('getattr setattr __import__ import_module run_module run_path spec_from_file_location exec eval Popen system'.split())
TRANSPORT = frozenset('post request send sendall connect websocket create_connection'.split())
ALL = {**{x: 'capital' for x in CAPITAL}, **{x: 'dynamic' for x in DYNAMIC}, **{x: 'transport' for x in TRANSPORT}}
PATTERN = re.compile(rb'\b(?:' + b'|'.join(x.encode() for x in sorted(ALL)) + rb')\b')
TEXT_EXT = {'.py','.pyw','.ps1','.bat','.cmd','.sh','.bash','.yaml','.yml','.toml','.ini','.cfg','.json','.jsonl','.js','.ts','.tsx','.jsx','.ipynb','.sql','.service','.xml','.conf','.env','.template'}
MAX = 64 * 1024 * 1024


def terminal(node):
    if isinstance(node, ast.Attribute): return node.attr
    if isinstance(node, ast.Name): return node.id
    return None


def inspect_python(data):
    tree = ast.parse(data)
    aliases = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            for a in n.names:
                if a.name in ALL: aliases[a.asname or a.name] = a.name
        elif isinstance(n, ast.Assign):
            name = terminal(n.value)
            if name in ALL:
                for target in n.targets:
                    if isinstance(target, ast.Name): aliases[target.id] = name
    hits = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            name = terminal(n.func)
            name = aliases.get(name, name)
            if name in ALL: hits.add((n.lineno, ALL[name], name))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in CAPITAL:
            hits.add((n.lineno, 'capital_string', n.value))
    return sorted(hits)


def scan(ref):
    commit = subprocess.check_output(['git','rev-parse','--verify','--end-of-options',ref+'^{commit}']).decode().strip()
    tree = subprocess.check_output(['git','rev-parse',commit+'^{tree}']).decode().strip()
    entries = subprocess.check_output(['git','ls-tree','-r','-z',commit]).split(b'\0')
    counts = collections.Counter(); findings=[]; gaps=[]
    with subprocess.Popen(['git','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
        try:
            for entry in filter(None,entries):
                header,rawpath=entry.split(b'\t',1); mode,kind,oid=header.split(); path=rawpath.decode('utf-8','backslashreplace')
                counts['entries']+=1
                if kind!=b'blob' or mode==b'120000':
                    gaps.append(dict(path=path,reason='submodule_or_symlink')); continue
                counts['regular_blobs']+=1
                suffix=Path(path).suffix.lower()
                if suffix not in TEXT_EXT and Path(path).name not in ('Dockerfile','Makefile','Procfile'):
                    counts['other_format_not_inspected']+=1; continue
                p.stdin.write(oid+b'\n');p.stdin.flush();head=p.stdout.readline().split()
                if len(head)!=3 or head[:2]!=[oid,b'blob']: raise RuntimeError('Missing Git blob')
                size=int(head[2]); h=hashlib.sha1(b'blob '+str(size).encode()+b'\0'); chunks=[];left=size
                while left:
                    chunk=p.stdout.read(min(left,1024*1024))
                    if not chunk: raise RuntimeError('Truncated Git blob')
                    left-=len(chunk);h.update(chunk)
                    if size<=MAX: chunks.append(chunk)
                if p.stdout.read(1)!=b'\n' or h.hexdigest().encode()!=oid: raise RuntimeError('Git blob identity mismatch')
                if size>MAX: gaps.append(dict(path=path,reason='oversize'));continue
                data=b''.join(chunks);counts['verified_source_blobs']+=1
                if b'\0' in data or data.startswith(b'version https://git-lfs.github.com/spec/v1\n'):
                    gaps.append(dict(path=path,reason='binary_or_lfs'));continue
                # Lexical matches catch aliases/embedded shell/config mentions; not all are calls.
                lex=set()
                for i,line in enumerate(data.splitlines(),1):
                    for m in PATTERN.finditer(line):
                        name=m.group().decode('ascii');lex.add((i,'lexical_'+ALL[name],name))
                hits=set(lex)
                if suffix in ('.py','.pyw'):
                    try: hits.update(inspect_python(data));counts['python_parsed']+=1
                    except (SyntaxError,ValueError,UnicodeError,RecursionError): gaps.append(dict(path=path,reason='python_parse_failed'))
                if hits:
                    findings.append(dict(path=path,sha=oid.decode(),matches=[dict(line=i,kind=k,symbol=n) for i,k,n in sorted(hits)]))
        finally: p.stdin.close()
        if p.wait()!=0: raise RuntimeError('Git object read failed')
    return dict(commit=commit,tree=tree,counts=dict(counts),findings=findings,gaps=gaps,qualification='NOT_QUALIFIED_STATIC_TRIAGE_ONLY')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--ref',required=True);parser.add_argument('--out',required=True);args=parser.parse_args()
    report=scan(args.ref)
    with open(args.out,'x',encoding='utf-8') as out:json.dump(report,out,sort_keys=True,indent=2)
    print(json.dumps(dict(commit=report['commit'],tree=report['tree'],counts=report['counts'],candidate_files=len(report['findings']),gaps=len(report['gaps']),qualification=report['qualification']),sort_keys=True))
    return 2 if report['gaps'] else 0


if __name__=='__main__':raise SystemExit(main())
