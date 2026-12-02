#!/usr/bin/env python3
"""Offline, fail-closed, bounded view of the existing split metadata diagnostic."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path(os.environ.get('LOCALAPPDATA', '')) / 'Temp' / 'tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'
SOURCE = ROOT / 'experiments/v4160-symbolic-direct-full-next/split_metadata_diagnostic.py'


def load():
    spec = importlib.util.spec_from_file_location('split_metadata_diagnostic', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def summarize(result):
    if result['status'] != 'STRICT_MISMATCH_FAIL_CLOSED' or result['passed'] is not False:
        raise ValueError('diagnostic did not complete fail-closed')
    cases = {}
    expected_delta = [{'row': ['$d', '.comment', 0, 0, 0, 0], 'count': 1},
                      {'row': ['$d', '<SPECIAL:fff1>', 0, 0, 0, 0], 'count': 1}]
    labels = {'unaliased mapping value mutation', 'aliased mapping value mutation',
              'wrong ordinal', 'truncated ULEB', 'unlinked input', 'missing entry', 'duplicate entry'}
    for mode in ('c', 'cpp'):
        case = result['cases'][mode]
        strict = case['strict_comparisons']
        if any(strict[k] is not False for k in ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf')):
            raise ValueError('strict mismatch missing')
        obs = case['observation']
        inputs = obs['inputs']
        entries = [inputs[n]['entries'] for n in ('owner', 'split', 'leaf')]
        identity = load_identity(entries)
        targets = [[{'index': e['index'], 'encoding': e['encoding']} for e in group if e['name'] == 'tsl9_feature_state_records_provider_105c4'] for group in entries]
        stages = {}
        for stage in ('unaliased', 'aliased'):
            delta = obs['stages'][stage]
            if delta['baseline_only'] != [] or delta['candidate_only'] != expected_delta:
                raise ValueError('unexpected projection delta')
            stages[stage] = {'baseline_only': [], 'candidate_only': expected_delta}
        lengths = [inputs[n]['addrsig_bytes'] for n in ('owner', 'split', 'leaf')]
        controls = obs['negative_controls']
        if (lengths != [224, 222, 1] or [len(group) for group in entries] != [112, 111, 1]
                or targets != [[{'index': 145, 'encoding': '9101'}], [], [{'index': 5, 'encoding': '05'}]]
                or len(controls) != 7 or set(controls) != labels):
            raise ValueError('unexpected observation')
        cases[mode] = {
            'strict_comparisons': {k: False for k in ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf')},
            'stages': stages,
            'input_addrsig_lengths': [inputs[n]['addrsig_bytes'] for n in ('owner', 'split', 'leaf')],
            'input_entry_counts': [len(group) for group in entries],
            'target_indices_and_encodings': targets,
            'input_identity_multiset_equal': identity,
            'aggregate_addrsig_identity': 'UNRESOLVED',
            'negative_controls_detected': len(obs['negative_controls']),
        }
        if not identity or [len(group) for group in targets] != [1, 0, 1] or cases[mode]['negative_controls_detected'] != 7:
            raise ValueError('missing identity or negative controls')
    return {'status': 'STRICT_MISMATCH_FAIL_CLOSED', 'passed': False, 'cases': cases}


def load_identity(entries):
    from collections import Counter
    def identity(group):
        def row(e):
            section = '.target-105c4' if e['section'] in ('.leaf', '.text.tsl9_feature_state_records_provider_105c4') else e['section']
            return (e['name'], section, e['value'], e['size'], e['info'], e['other'])
        return Counter(map(row, group))
    return identity(entries[0]) == identity(entries[1]) + identity(entries[2])


def run(execute=None):
    try:
        if not BASELINE.is_dir():
            raise ValueError('baseline unavailable')
        # No subprocess inherits a repository cwd or temp location. All generated
        # files and tool scratch space live inside this exclusively-created tree.
        system_temp = (Path(os.environ['LOCALAPPDATA']) / 'Temp').resolve(strict=True)
        baseline = BASELINE.resolve(strict=True)
        if (system_temp == ROOT or ROOT in system_temp.parents or
                system_temp not in baseline.parents or baseline.parent != system_temp):
            raise ValueError('unsafe system temp or baseline')
        # Refuse links/junctions in the baseline rather than following them to
        # files outside the selected read-only tree.
        for folder, dirs, files in os.walk(baseline, followlinks=False):
            for name in dirs + files:
                item = Path(folder) / name
                stat = item.lstat()
                if item.is_symlink() or getattr(stat, 'st_file_attributes', 0) & 0x400:
                    raise ValueError('baseline contains a reparse point')
        with tempfile.TemporaryDirectory(prefix='v4160-current-split-', dir=system_temp) as temp:
            old_cwd = Path.cwd()
            old_tempdir = tempfile.tempdir
            old_env = {key: os.environ.get(key) for key in ('TEMP', 'TMP', 'TMPDIR')}
            try:
                os.chdir(temp)
                tempfile.tempdir = temp
                for key in old_env:
                    os.environ[key] = temp
                module = load()
                return summarize((execute or module.execute)(BASELINE))
            finally:
                os.chdir(old_cwd)
                tempfile.tempdir = old_tempdir
                for key, value in old_env.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
    except Exception:
        return {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
