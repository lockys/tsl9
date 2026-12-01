#!/usr/bin/env python3
"""Unified entry point for the scripts/ directory.

Thin wrapper: every script keeps its own file, path and arguments (SHA pins and
historical seals stay valid). This tool only discovers scripts, groups them by
the verb at the start of the file name, and runs them in a child process so
exit codes and __main__ semantics are unchanged.

  tsl9.py list [VERB]            list verbs, or the scripts of one verb
  tsl9.py VERB NAME [ARGS...]    run scripts/VERB-NAME.py (NAME may be a unique prefix/substring)
  tsl9.py run FILE [ARGS...]     run any file under scripts/ by exact name (incl. libraries)
  tsl9.py find TEXT              search script names
  tsl9.py doctor                 check name collisions and unreachable scripts
"""
from pathlib import Path
import os
import subprocess
import sys

SCRIPTS = Path(__file__).resolve().parent
SELF = Path(__file__).name

# Modules imported by other scripts; not meant to be invoked directly.
LIBRARIES = {
    'project_paths.py', 'ota_artifacts_offline.py', 'ota_verified_bytes_offline.py',
    'relative_table_owner.py', 'rf_tx_connected_interpreter.py', 'rf_tx_copy_model.py',
    'rf_tx_header_steps.py', 'rf_tx_window_interpreter.py', 'source-build-support.py',
    'sparse_resident_evidence.py', 'v131_sparse_startup_copy.py', 'portable_verify.py',
    SELF,
}
# Files whose name has no verb prefix, or an odd one: explicit mapping verb -> name.
ALIASES = {
    'download-tsl-firmware.ps1': ('download', 'tsl-firmware'),
    'extract_v131_sparse.py': ('extract', 'v131-sparse'),
    'search_unmapped_elf.py': ('search', 'unmapped-elf'),
    'search_v131_gap.py': ('search', 'v131-gap'),
    'test_project_paths.py': ('test', 'project-paths'),
    'test_rf_pointer_forward.py': ('test', 'rf-pointer-forward'),
    'verify_v131_elf_candidates.py': ('verify', 'v131-elf-candidates'),
    'audit_sparse_resident_integrity.py': ('audit', 'sparse-resident-integrity'),
    'test-download-firmware.py': ('test', 'download-firmware'),
}
VERBS = {'analyze', 'anonymize', 'attribute', 'audit', 'build', 'check', 'compare',
         'compile', 'diagnose', 'generate', 'inventory', 'scan', 'search', 'verify',
         'extract', 'download', 'test', 'source', 'rf'}


def split_name(path):
    rel = path.relative_to(SCRIPTS).as_posix()
    if rel in ALIASES:
        return ALIASES[rel]
    stem = path.stem.replace('_', '-')
    verb, _, rest = stem.partition('-')
    return (verb, rest) if verb in VERBS and rest else ('other', stem)


def discover():
    files = [p for p in SCRIPTS.iterdir() if p.suffix in ('.py', '.ps1') and p.name not in LIBRARIES]
    files += [p for p in (SCRIPTS / 'tests').glob('*.py')] if (SCRIPTS / 'tests').is_dir() else []
    table = {}
    for p in sorted(files):
        table.setdefault(split_name(p), []).append(p)
    return table


def command_for(path, args):
    if path.suffix == '.ps1':
        return ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(path), *args]
    return [sys.executable, str(path), *args]


def execute(path, args):
    return subprocess.call(command_for(path, args), cwd=os.getcwd())


def resolve(table, verb, name):
    exact = table.get((verb, name))
    if exact:
        return exact[0] if len(exact) == 1 else None, exact
    cands = [p for (v, n), ps in table.items() if v == verb and name in n for p in ps]
    return (cands[0] if len(cands) == 1 else None), cands


def cmd_list(table, verb=None):
    if verb is None:
        counts = {}
        for (v, _), ps in table.items():
            counts[v] = counts.get(v, 0) + len(ps)
        for v in sorted(counts):
            print(f'{v:<10} {counts[v]}')
        return 0
    rows = sorted(n for (v, n) in table if v == verb)
    if not rows:
        print(f'unknown verb: {verb}', file=sys.stderr)
        return 2
    print('\n'.join(rows))
    return 0


def cmd_find(table, text):
    hits = [f'{v} {n}' for (v, n) in sorted(table) if text.lower() in f'{v}-{n}'.lower()]
    print('\n'.join(hits) or 'no match')
    return 0 if hits else 1


def cmd_doctor(table):
    bad = 0
    for key, ps in table.items():
        if len(ps) > 1:
            bad += 1
            print('collision', key, [p.name for p in ps])
    others = sorted(n for (v, n) in table if v == 'other')
    if others:
        print('no verb (reachable as "other NAME"):', ', '.join(others))
    print('ok' if not bad else f'{bad} problem(s)')
    return 1 if bad else 0


def main(argv):
    if not argv or argv[0] in ('-h', '--help', 'help'):
        print(__doc__)
        return 0
    table = discover()
    head, rest = argv[0], argv[1:]
    if head == 'list':
        return cmd_list(table, rest[0] if rest else None)
    if head == 'find':
        return cmd_find(table, rest[0]) if rest else 2
    if head == 'doctor':
        return cmd_doctor(table)
    if head == 'run':
        if not rest:
            print('run needs a file name', file=sys.stderr)
            return 2
        target = (SCRIPTS / rest[0]).resolve()
        if target.parent not in (SCRIPTS, SCRIPTS / 'tests') or not target.is_file():
            print(f'not a script under scripts/: {rest[0]}', file=sys.stderr)
            return 2
        return execute(target, rest[1:])
    if len(argv) < 2:
        return cmd_list(table, head)
    path, cands = resolve(table, head, rest[0])
    if path is None:
        if cands:
            print('ambiguous, candidates:\n  ' + '\n  '.join(p.name for p in cands), file=sys.stderr)
        else:
            print(f'no script for: {head} {rest[0]} (try: tsl9.py find {rest[0]})', file=sys.stderr)
        return 2
    return execute(path, rest[1:])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
