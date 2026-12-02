#!/usr/bin/env python3
"""Read-only, bounded publication identity investigation; never prints file content or paths."""
import collections
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REV = 'b68672237cd1fd58ff6509b3b0f34506a55ce38d'
REDACT = 'f23f6bd2b943da416e3e595cefe407fe52554505'
MAX_COMMITS = 600
MAX_PER_PATH = 600
MAX_BLOB = 50_000_000
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1', GIT_TERMINAL_PROMPT='0')


def git(*args):
    return subprocess.run(['git', '-C', ROOT, *args], env=ENV, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if int(git('rev-list', '--count', REV)) > MAX_COMMITS:
        raise ValueError('history limit')
    manifest = json.loads(git('show', REV + ':publication-manifest.json'))
    entries = manifest['files']
    if len(entries) != 3080 or len({e['path'] for e in entries}) != len(entries):
        raise ValueError('manifest inventory')
    tree = {}
    for record in git('ls-tree', '-r', '-z', '--full-tree', REV).split(b'\0'):
        if record:
            meta, path = record.split(b'\t', 1)
            mode, typ, oid = meta.split()
            tree[path.decode('utf-8')] = (mode, typ, oid.decode())
    # One streaming git batch keeps historical data in memory only, never in files.
    proc = subprocess.Popen(['git', '-C', ROOT, 'cat-file', '--batch'], env=ENV,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    def blob(oid):
        proc.stdin.write((oid + '\n').encode()); proc.stdin.flush()
        header = proc.stdout.readline().split()
        if len(header) != 3 or header[1] != b'blob' or int(header[2]) > MAX_BLOB:
            raise ValueError('blob missing, not blob, or exceeds limit')
        data = proc.stdout.read(int(header[2]))
        if len(data) != int(header[2]) or proc.stdout.read(1) != b'\n':
            raise ValueError('incomplete blob')
        return data
    counts = collections.Counter()
    mismatches = []
    for e in entries:
        item = tree.get(e['path'])
        if not item or item[0] not in (b'100644', b'100755') or item[1] != b'blob':
            counts['missing_or_nonregular'] += 1
            continue
        data = blob(item[2])
        same_hash = sha(data) == e['sha256']
        same_size = len(data) == e['bytes']
        counts['exact' if same_hash and same_size else 'size_only' if same_hash else 'hash_only' if same_size else 'both'] += 1
        if not same_hash:
            mismatches.append((e, data))
    results = collections.Counter()
    redact = collections.Counter()
    for e, current in mismatches:
        path = e['path']
        # Literal pathspec prevents pathspec magic; no rename following or other refs.
        commits = git('log', '--full-history', '--format=%H', '-n', str(MAX_PER_PATH + 1), REV, '--', ':(literal)' + path).splitlines()
        if len(commits) > MAX_PER_PATH:
            results['history_limit'] += 1
            continue
        match = None
        for commit in commits:
            c = commit.decode()
            try:
                oid = git('rev-parse', '--verify', c + ':' + path).strip().decode()
                data = blob(oid)
            except (subprocess.CalledProcessError, ValueError):
                # Deleted paths are expected in path history, but other errors are not negatives.
                results['history_error'] += 1
                match = False
                break
            if sha(data) == e['sha256']:
                match = (c, data)
                break
        if match is False:
            continue
        if match is None:
            results['not_found_same_path_bounded'] += 1
            continue
        commit, old = match
        results['pin_hash_found'] += 1
        results['pin_hash_and_size_found' if len(old) == e['bytes'] else 'pin_hash_found_size_inconsistent'] += 1
        # Establish whether the anonymization commit changed this exact path, and
        # whether its parent or result is the pinned/current byte sequence.
        try:
            before = git('show', REDACT + '^:' + path)
            after = git('show', REDACT + ':' + path)
        except subprocess.CalledProcessError:
            continue
        if before != after:
            redact['changed_at_anonymization_commit'] += 1
            if before == old and after == current:
                redact['exact_pin_to_snapshot_at_anonymization'] += 1
            elif before == old:
                redact['pin_is_anonymization_parent'] += 1
            elif after == old:
                redact['pin_is_anonymization_result'] += 1
    # Independent, previously documented anonymization/metadata case (not one
    # of the 96): compare bytes and manifest metadata across the exact commit.
    example = 'analysis/v4160-adc-caller-2026-10-22/abi-review/actual-c.json'
    before = git('show', REDACT + '^:' + example)
    after = git('show', REDACT + ':' + example)
    old_manifest = json.loads(git('show', REDACT + '^:publication-manifest.json'))
    new_manifest = json.loads(git('show', REDACT + ':publication-manifest.json'))
    old_entry = next(x for x in old_manifest['files'] if x['path'] == example)
    new_entry = next(x for x in new_manifest['files'] if x['path'] == example)
    example_result = {'content_changed': before != after,
                      'parent_hash_and_size_match': sha(before) == old_entry['sha256'] and len(before) == old_entry['bytes'],
                      'new_hash_matches': sha(after) == new_entry['sha256'],
                      'new_size_is_stale_parent_size': new_entry['bytes'] == len(before) and new_entry['bytes'] != len(after),
                      'snapshot_equals_anonymized_content': blob(tree[example][2]) == after}
    proc.stdin.close()
    if proc.wait() != 0:
        raise ValueError('git batch failed')
    print(json.dumps({'snapshot': REV, 'manifest_blob': 'ed0358069d56c43d04b46485e2feaca5f65ba53b',
                      'snapshot_counts': dict(counts), 'history': dict(results),
                      'anonymization_commit': REDACT, 'anonymization': dict(redact),
                      'independent_size_only_anonymization_case': example_result,
                      'scope': 'snapshot ancestry; exact manifest path; no rename following; max 600 commits and 600 path revisions; blob limit 50MB',
                      'contents_and_paths_printed': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print('FAIL: bounded diagnostic incomplete; no negative result can be inferred', file=sys.stderr)
        sys.exit(1)
