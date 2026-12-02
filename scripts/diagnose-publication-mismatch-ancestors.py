#!/usr/bin/env python3
"""Find exact same-path manifest preimages in bounded ancestor trees; aggregates only."""
import collections
import hashlib
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('common', os.path.join(ROOT, 'scripts', 'diagnose-publication-common-history.py'))
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
MAX_COMMITS = 600


def investigate(root, candidate, expected_mismatches=None):
    commits = common.git(root, 'rev-list', '--topo-order', '--max-count=' + str(MAX_COMMITS + 1), candidate).decode().splitlines()
    if not commits or len(commits) > MAX_COMMITS:
        raise ValueError('history limit')
    candidate_tree = common.tree(root, candidate)
    entries = common.manifest(common.git(root, 'show', candidate + ':publication-manifest.json'))
    proc = subprocess.Popen(['git', '-C', root, 'cat-file', '--batch'], env=common.ENV,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    cache = {}
    def blob(item):
        if not item or item[0] not in (b'100644', b'100755') or item[1] != b'blob':
            return None
        oid = item[2]
        if oid not in cache:
            proc.stdin.write((oid + '\n').encode()); proc.stdin.flush()
            header = proc.stdout.readline().split()
            if len(header) != 3 or header[1] != b'blob' or int(header[2]) > common.MAX_BLOB:
                raise ValueError('invalid blob')
            size = int(header[2]); data = proc.stdout.read(size)
            if len(data) != size or proc.stdout.read(1) != b'\n':
                raise ValueError('incomplete blob')
            cache[oid] = (size, hashlib.sha256(data).hexdigest())
        return cache[oid]
    try:
        selected = {p: (e['bytes'], e['sha256']) for p, e in entries.items()
                    if blob(candidate_tree.get(p)) != (e['bytes'], e['sha256'])}
        if expected_mismatches is not None and len(selected) != expected_mismatches:
            raise ValueError('mismatch inventory')
        found = set()
        coverage = collections.Counter()
        common_commits = []
        for commit in commits:
            tree = common.tree(root, commit)
            matches = {p for p, target in selected.items() if blob(tree.get(p)) == target}
            found.update(matches)
            coverage[len(matches)] += 1
            if selected and len(matches) == len(selected):
                item = tree.get('publication-manifest.json')
                if item and item[0] in (b'100644', b'100755') and item[1] == b'blob':
                    raw = common.git(root, 'show', commit + ':publication-manifest.json')
                    if len(raw) > common.MAX_BLOB:
                        raise ValueError('manifest limit')
                    historical = common.manifest(raw)
                    metadata_matches = sum(p in historical and
                                           (historical[p]['bytes'], historical[p]['sha256']) == target
                                           for p, target in selected.items())
                else:
                    metadata_matches = None
                common_commits.append({'commit': commit, 'matching_manifest_entries': metadata_matches})
        return {'ancestor_commits_including_candidate': len(commits), 'mismatches': len(selected),
                'found_at_same_path': len(found), 'not_found_bounded': len(selected) - len(found),
                'common_commit_count': len(common_commits), 'common_commits': common_commits,
                'maximum_per_commit': max(coverage, default=0),
                'commit_coverage_histogram': dict(sorted(coverage.items()))}
    finally:
        proc.stdin.close()
        status = proc.wait()
        proc.stdout.close()
        if status:
            raise ValueError('batch failed')


def main():
    counts = investigate(ROOT, common.CANDIDATE, 92)
    print(json.dumps({'candidate': common.CANDIDATE, 'counts': counts,
                      'scope': 'all reachable ancestor trees including candidate; exact path, regular blobs, SHA-256 and length; max 600 commits, 50 MB per blob',
                      'paths_contents_and_blob_hashes_printed': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, subprocess.SubprocessError):
        print('FAIL: incomplete bounded investigation; no negative inference', file=sys.stderr)
        sys.exit(1)
