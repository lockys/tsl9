#!/usr/bin/env python3
"""Read-only, fail-closed prerequisite snapshot; this is not an ET_REL proof."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1'
NDK = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64')
# Exact pin from baseline-receipt-audit/audit.py, not a corrected guess.
RECEIPT_PIN = '60ad17d54a1a91682c3a8145d29eb79363db703709a350b4d4178b5757efc26'
FILES = {
    'receipt': BASE / 'measurement.json',
    'formal': ROOT / 'src/native/receive/feature_state_records.c',
    'baseline': ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c',
    'c_dep': BASE / 'c/unit.d', 'cpp_dep': BASE / 'cpp/unit.d',
    'c_object': BASE / 'c/unit.o', 'cpp_object': BASE / 'cpp/unit.o',
    'stdint': NDK / 'lib/clang/18/include/stdint.h',
    'clang': NDK / 'bin/clang.exe',
    'prior_candidate': ROOT / 'experiments/v4160-105c4-formal-split-candidate/README.md',
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    snapshot, observations = {}, {}
    for name, path in FILES.items():
        try:
            data = path.read_bytes()
            snapshot[name] = data
            observations[name] = {'path': str(path), 'bytes': len(data), 'sha256': sha(data)}
        except OSError as exc:
            observations[name] = {'path': str(path), 'error': str(exc)}
    actual = sha(snapshot['receipt']) if 'receipt' in snapshot else None
    result = {
        'passed': False, 'compile_executed': False, 'link_executed': False,
        'receipt_pin': {'expected': RECEIPT_PIN, 'expected_length': len(RECEIPT_PIN),
                        'actual': actual, 'match': actual == RECEIPT_PIN},
        'snapshot': observations,
        'formal_equals_baseline': snapshot.get('formal') is not None and snapshot.get('formal') == snapshot.get('baseline'),
        'blockers': [
            'The inherited receipt pin is 63 hexadecimal characters, not a SHA-256 digest; it cannot match the 64-character actual digest. An authoritative corrected pin is required; do not silently infer one.',
            'The receipt is therefore not authenticated; its argv, dependency and artifact claims cannot be used as pinned build inputs.',
            'Static include closure and observed compatibility of the extra -nostdinc/-isystem flags have not been independently established. The recorded depfiles alone do not establish historical compiler inputs.',
            'No fresh baseline/original/split C11 or C++17 objects, normalized non-target ELF comparison, linked leaf, or true ELF mutation controls have been produced.'
        ],
        'limitations': ['Files are read once into memory sequentially, not atomically; concurrent file changes and tool execution TOCTOU are not excluded.',
                        'Prior candidate is a proposal in README, not a separately built leaf source.',
                        'No prior scripts, compiler, linker, opaque executable, target or hardware were executed.']
    }
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
