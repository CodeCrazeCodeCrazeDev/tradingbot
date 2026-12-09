"""Redacting, heuristic Git snapshot scan. Never prints matched text."""
import argparse
import json
import re
import subprocess

RULES = {
    'private-key': re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----'),
    'provider-token': re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{24,})'),
    'literal-credential': re.compile(rb'''(?i)\b(?:MT5_PASSWORD|MT5_INVESTOR|SMTP_PASSWORD|JWT_SECRET(?:_KEY)?|API_KEY|client_secret|password|secret_key)["']?\s*[:=]\s*["']([^"'\r\n]{4,256})["']'''),
    'env-credential': re.compile(rb'(?im)^\s*(?:export\s+)?(?:MT5_PASSWORD|MT5_INVESTOR|SMTP_PASSWORD|JWT_SECRET(?:_KEY)?|API_KEY)\s*=\s*([^\s#"\']{4,256})'),
}
PLACEHOLDER = re.compile(rb'(?i)^(?:\$|<|\{\{|YOUR_|REPLACE_|CHANGE_ME|CHANGEME|EXAMPLE_|PLACEHOLDER|REDACTED|\[REDACTED\])')
MAX_BLOB = 16 * 1024 * 1024


def scan_blob(blob):
    findings = []
    for rule, regex in RULES.items():
        for match in regex.finditer(blob):
            if rule in ('literal-credential', 'env-credential') and PLACEHOLDER.match(match.group(1)):
                continue
            findings.append({'rule': rule, 'line': blob.count(b'\n', 0, match.start()) + 1})
    return findings


def scan(ref):
    entries = subprocess.check_output(['git', 'ls-tree', '-r', '-z', ref]).split(b'\0')
    findings, incomplete, count = [], [], 0
    with subprocess.Popen(['git', 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            for entry in entries:
                if not entry:
                    continue
                header, path = entry.split(b'\t', 1)
                mode, kind, oid = header.split()
                name = path.decode('utf-8', 'backslashreplace')
                if kind != b'blob':
                    incomplete.append({'path': name, 'reason': 'non-blob entry'})
                    continue
                proc.stdin.write(oid + b'\n')
                proc.stdin.flush()
                response = proc.stdout.readline().split()
                if len(response) != 3 or response[0] != oid or response[1] != b'blob':
                    raise RuntimeError('Git blob unavailable')
                size = int(response[2])
                if size > MAX_BLOB:
                    remaining = size
                    while remaining:
                        data = proc.stdout.read(min(remaining, 1048576))
                        if not data:
                            raise RuntimeError('Incomplete blob')
                        remaining -= len(data)
                    incomplete.append({'path': name, 'reason': 'oversize blob'})
                else:
                    blob = proc.stdout.read(size)
                    if len(blob) != size:
                        raise RuntimeError('Incomplete blob')
                    count += 1
                    if blob.startswith(b'version https://git-lfs.github.com/spec/v1\n'):
                        incomplete.append({'path': name, 'reason': 'LFS payload unavailable'})
                    if b'\0' in blob or blob.startswith((b'PK\x03\x04', b'\x1f\x8b', b'%PDF')):
                        incomplete.append({'path': name, 'reason': 'binary or archive not decoded'})
                    for finding in scan_blob(blob):
                        findings.append({'path': name, **finding})
                if proc.stdout.read(1) != b'\n':
                    raise RuntimeError('Invalid Git framing')
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError('Git scan failed')
    return {'scanned_blobs': count, 'findings': findings, 'incomplete': incomplete}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ref', default='HEAD')
    args = parser.parse_args()
    try:
        ref = subprocess.check_output(['git', 'rev-parse', '--verify', '--end-of-options', args.ref + '^{commit}']).decode().strip()
        result = scan(ref)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError):
        print(json.dumps({'status': 'SCAN_FAILED'}))
        return 2
    print(json.dumps(result, ensure_ascii=True))
    return 2 if result['incomplete'] else 1 if result['findings'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
