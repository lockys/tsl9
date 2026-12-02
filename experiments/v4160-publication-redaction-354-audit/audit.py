#!/usr/bin/env python3
"""Read-only local Git object comparison; never print blob content or paths."""
raise SystemExit('DISABLED: replay interrupted; unreviewed implementation and coverage remain unverified')
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[2]
BASE = 'd6e2391030eee86cc73426c206c47c7750e00c57'
RED = 'f23f6bd2b943da416e3e595cefe407fe52554505'
PARENT = 'e3406c69dc76db553eec685f4b9fa2fafa344646'
RP = 'analysis/public-path-redaction-2026-10-23/manifest.json'
ENV = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP') if k in os.environ}
ENV.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', LC_ALL='C')

class Stop(Exception): pass

def need(condition, message):
    if not condition: raise Stop(message)

def git(*args, cap=16_000_000):
    # Fixed commands only. No shell, checkout, refresh, update-ref or object writes.
    p = subprocess.Popen(['git', '--no-lazy-fetch', '--no-replace-objects', *args], cwd=ROOT, env=ENV,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    chunks = []
    def consume():
        remaining = cap + 1
        while remaining:
            part = p.stdout.read(min(65536, remaining))
            if not part: break
            chunks.append(part)
            remaining -= len(part)
        if not remaining: p.kill()
    reader = threading.Thread(target=consume, daemon=True)
    reader.start()
    try:
        p.wait(timeout=120)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait(); reader.join()
        raise
    reader.join()
    output = b''.join(chunks)
    need(len(output) <= cap, 'git output limit exceeded')
    need(p.returncode == 0, 'git command failed or object unavailable')
    return output

def preflight():
    need(git('rev-parse', '--show-toplevel').decode().strip().replace('\\','/').lower() == str(ROOT).replace('\\','/').lower(), 'unexpected repository root')
    need(git('rev-parse', '--is-shallow-repository').strip() == b'false', 'shallow repository')
    cfg = git('config', '--local', '--no-includes', '--null', '--list').lower()
    # Promisor configuration is permitted only with no-lazy-fetch on every Git invocation.
    keys = [v.split(b'\n', 1)[0] for v in cfg.split(b'\0') if v]
    need(not any(k.startswith((b'include.', b'includeif.')) for k in keys), 'indeterminate Git configuration (include)')
    need(git('rev-parse', '--show-object-format').strip() == b'sha1', 'unsupported object format')
    gd = Path(git('rev-parse', '--absolute-git-dir').decode().strip())
    common = Path(git('rev-parse', '--git-common-dir').decode().strip())
    if not common.is_absolute(): common = ROOT / common
    need(gd.resolve() == common.resolve(), 'linked worktree not supported')
    for name in ('shallow', 'info/grafts', 'objects/info/alternates'):
        need(not (gd / name).exists(), 'history/object indirection present')
    need(not git('for-each-ref', '--format=%(refname)', 'refs/replace/').strip(), 'replace refs present')
    for commit in (BASE, RED, PARENT):
        object_bytes('commit', commit, 10_000_000)
    need(git('rev-parse', RED + '^').decode().strip() == PARENT, 'redaction parent changed')

VERIFIED_TREES = set()

def tree(commit):
    commit_data = object_bytes('commit', commit, 10_000_000)
    first = commit_data.split(b'\n', 1)[0]
    need(first.startswith(b'tree '), 'invalid commit tree')
    root = first[5:].decode('ascii')
    raw = git('ls-tree', '-rzt', '-l', '--full-tree', commit)
    out = {}
    tree_ids = {root}
    for entry in raw.split(b'\0'):
        if not entry: continue
        meta, path = entry.split(b'\t', 1)
        mode, typ, oid, size = meta.split()
        if typ == b'tree':
            tree_ids.add(oid.decode('ascii'))
        elif typ == b'blob':
            path = path.decode('utf-8')
            need(path not in out, 'duplicate tree path')
            out[path] = (oid.decode(), int(size), mode)
        else:
            raise Stop('unsupported tree entry type')
    need(len(tree_ids) <= 20000, 'tree count limit exceeded')
    for oid in tree_ids - VERIFIED_TREES:
        object_bytes('tree', oid, 16_000_000)
        VERIFIED_TREES.add(oid)
    return out

def object_integrity(kind, oid, data):
    header = (kind + ' ' + str(len(data)) + '\0').encode('ascii')
    return hashlib.sha1(header + data).hexdigest() == oid

def object_bytes(kind, oid, cap):
    need(re.fullmatch(r'[0-9a-f]{40}', oid) is not None, 'invalid object identifier')
    data = git('cat-file', kind, oid, cap=cap)
    need(object_integrity(kind, oid, data), 'Git object integrity mismatch')
    return data

def blob(entry):
    oid, size, mode = entry
    need(mode in (b'100644', b'100755') and size <= 100_000_000, 'unsupported or oversized blob')
    data = object_bytes('blob', oid, size + 1)
    need(len(data) == size, 'blob size mismatch')
    return data

def decode(data):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            need(k not in d, 'duplicate JSON key')
            d[k] = v
        return d
    return json.loads(data, object_pairs_hook=unique)

def identity(data): return (len(data), hashlib.sha256(data).hexdigest())

def check_record(pub, rec, old, current):
    """Return precise independent relation checks; old/current are (bytes, SHA256)."""
    return {
        'old_size': old[0] == pub['bytes'] == rec['original_bytes'],
        'old_hash': old[1] == pub['sha256'] == rec['original_sha256'],
        'parent_hash_redaction': old[1] == rec['original_sha256'],
        'parent_hash_publication': old[1] == pub['sha256'],
        'redaction_hash_publication': rec['original_sha256'] == pub['sha256'],
        'public_size': current[0] == rec['public_bytes'],
        'public_hash': current[1] == rec['public_sha256'],
    }

def negatives():
    p = {'bytes': 3, 'sha256': 'a'}
    r = {'original_bytes': 3, 'original_sha256': 'a', 'public_bytes': 4, 'public_sha256': 'b'}
    good = check_record(p, r, (3, 'a'), (4, 'b'))
    need(all(good.values()), 'positive control failed')
    for field, value, guard in [('original_bytes', 9, 'old_size'), ('original_sha256', 'x', 'old_hash'), ('public_bytes', 9, 'public_size'), ('public_sha256', 'x', 'public_hash')]:
        bad = dict(r); bad[field] = value
        result = check_record(p, bad, (3, 'a'), (4, 'b'))
        expected = {guard}
        if field == 'original_sha256': expected |= {'parent_hash_redaction', 'redaction_hash_publication'}
        need({k for k, v in result.items() if not v} == expected, 'negative control failed')
    need(not check_record(p, r, (3, 'x'), (4, 'b'))['old_hash'], 'parent mutation not detected')
    need(not check_record(p, r, (3, 'a'), (4, 'x'))['public_hash'], 'current mutation not detected')
    need(not check_record(dict(p, bytes=8), r, (3, 'a'), (4, 'b'))['old_size'], 'publication mutation not detected')
    sample = b'test'
    oid = hashlib.sha1(b'blob 4\0' + sample).hexdigest()
    need(object_integrity('blob', oid, sample), 'object positive control failed')
    need(not object_integrity('blob', oid, b'tesu'), 'object corruption not detected')
    need(not object_integrity('tree', oid, sample), 'object type mutation not detected')

def run():
    negatives()
    preflight()
    baseline, redtree, parent = tree(BASE), tree(RED), tree(PARENT)
    pub = decode(blob(baseline['publication-manifest.json']))['files']
    red = decode(blob(redtree[RP]))['files']
    need(len(pub) == 3080 and len({r['path'] for r in pub}) == len(pub), 'publication count or uniqueness mismatch')
    classes = collections.Counter(); relations = collections.Counter(); subset = collections.Counter(); covered = 0
    for row in pub:
        path = row['path']
        need(path in baseline, 'baseline path missing')
        current = identity(blob(baseline[path]))
        old = (row['bytes'], row['sha256'])
        state = ('exact' if current == old else 'length_only' if current[0] == old[0] else 'both')
        classes[state] += 1
        if state == 'exact': continue
        if path not in parent:
            relations['parent_missing'] += 1; continue
        parent_id = identity(blob(parent[path]))
        relations['parent_size_' + ('match' if parent_id[0] == old[0] else 'mismatch')] += 1
        relations['parent_hash_' + ('match' if parent_id[1] == old[1] else 'mismatch')] += 1
        if path not in red:
            relations['uncovered'] += 1; continue
        covered += 1
        if path not in redtree:
            relations['redaction_blob_missing'] += 1; continue
        try:
            checks = check_record(row, red[path], parent_id, current)
            red_public = identity(blob(redtree[path]))
            checks['redaction_blob_size'] = red_public[0] == red[path]['public_bytes']
            checks['redaction_blob_hash'] = red_public[1] == red[path]['public_sha256']
        except (KeyError, TypeError):
            raise Stop('invalid redaction record')
        for k, v in checks.items(): relations[k + ('_match' if v else '_mismatch')] += 1
        relations['all_six_match' if all(checks.values()) else 'some_mismatch'] += 1
        if checks['old_size']:
            subset['count'] += 1
            for k, v in checks.items(): subset[k + ('_match' if v else '_mismatch')] += 1
    need(dict(classes) == {'exact': 2630, 'both': 450}, 'classification count mismatch')
    need(len(red) == 816 and subset['count'] == 354, 'redaction subset count mismatch')
    print(json.dumps({'baseline': BASE, 'redaction': RED, 'parent': PARENT, 'classes': dict(classes), 'redaction_manifest_records': len(red), 'mismatches_covered': covered, 'relations': dict(relations), 'covered_old_size_matching_subset': dict(subset), 'negative_controls': 9, 'local_audit_pass': True, 'global_publication_pass': False}, sort_keys=True))

if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--self-test']:
            negatives()
            print('nine in-memory negative controls passed; global_publication_pass=false')
        else:
            need(not sys.argv[1:], 'unsupported arguments')
            run()
    except Stop as e:
        print('FAIL CLOSED: ' + str(e) + '; global_publication_pass=false', file=sys.stderr)
        sys.exit(1)
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired, UnicodeError):
        # Never print Git stderr, exception content, paths or historical bytes.
        print('FAIL CLOSED: evidence unavailable, invalid, or bounded limit exceeded; global_publication_pass=false', file=sys.stderr)
        sys.exit(1)
