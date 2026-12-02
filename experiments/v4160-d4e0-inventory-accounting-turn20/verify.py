"""Fail closed: no verified historical D4E0 objects are available here."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OBJECT = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/c/unit.o'
PIN = 'f777d0ba792de8c8c20767a2940bd3d16ecf03bbe47da8b1c1cdc95841eb1f07'


def run():
    result = {'passed': False, 'local_checks_passed': False,
              'error': 'no verified historical D4E0 object; inventory unavailable',
              'candidate_path': str(OBJECT.relative_to(ROOT)), 'candidate_pin': PIN}
    try:
        data = OBJECT.read_bytes()
        result['candidate_sha256'] = hashlib.sha256(data).hexdigest()
        result['candidate_pin_matches'] = result['candidate_sha256'] == PIN
        result['candidate_contains_d4e0_name_bytes'] = b'tsl9_state_leaf_entry_d4e0\0' in data
    except OSError as exc:
        result['candidate_error'] = str(exc)
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
