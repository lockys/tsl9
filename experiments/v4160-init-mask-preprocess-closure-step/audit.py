#!/usr/bin/env python3
"""Read-only fail-closed stdint investigation; no compiler or target execution."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PROOF = ROOT / 'experiments/v4160-init-mask-preprocess-proof/audit.py'
PIN = '88f831c1e097251bbee16ae65bcb13e4d6a322f22ac82339eaaa6a04b8eeec43'


def load_proof():
    raw = PROOF.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError('preprocess proof pin mismatch')
    ns = {'__name__': '_closure_proof_', '__file__': str(PROOF)}
    exec(compile(raw, str(PROOF), 'exec'), ns)
    return ns


def report(snapshot=None):
    result = {'passed': False, 'dependency_closure': False, 'compiler_invoked': False}
    try:
        proof = load_proof()
        # The normal path verifies the inventory and model once. An injected tree is
        # for negative testing only; it is not represented as inventory-verified.
        if snapshot is None:
            prior = proof['report']()
            if 'error' in prior:
                raise ValueError(prior['error'])
            subset = prior['snapshot_subset']
            observation = prior['observation_not_historical']
        else:
            pilot_path = proof['PILOT']
            raw = pilot_path.read_bytes()
            if proof['digest'](raw) != proof['PIN']:
                raise ValueError('pilot pin mismatch')
            pilot = {'__name__': '_closure_pilot_', '__file__': str(pilot_path)}
            exec(compile(raw, str(pilot_path), 'exec'), pilot)
            subset = pilot['inspect'](snapshot)
            observation = None
        result['snapshot_kind'] = 'inventory-verified' if snapshot is None else 'test-only unverified injection'
        result['snapshot_subset'] = subset
        result['local_observation'] = observation
        result['languages'] = {
            lang: {'profile_flags': subset['profile_flags'][lang],
                   'target_evidence': 'manifest flag only; driver effective target unverified',
                   'stdint_chain': None, 'predefined_macros': None,
                   'resource_dir': None, 'dependency_closure': False}
            for lang in ('c', 'cpp')}
        result['gaps'] = [
            'Local clang and candidate header hashes are observations, not independently pinned historical identities; resource directory is not driver-verified.',
            'Conditional and macro includes, effective target, builtin macros, implicit options and exact C/C++ search chains remain unverified.',
            'Full argv and environment whitelist, response/config file suppression, frozen include sandbox and concurrent replacement protection are not established.',
            'Without these preconditions no compiler or -E -dM is launched; no fallback, object, target execution or hardware access.'
        ]
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        result['error'] = str(exc)
    return result


def main():
    if len(sys.argv) != 1:
        print(json.dumps({'passed': False, 'dependency_closure': False,
                          'compiler_invoked': False, 'error': 'no arguments accepted'}))
        return 1
    print(json.dumps(report(), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
