"""Bounded literal-reference inventory; no installed scripts are executed."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path(r'C:\Users\locky\.agents\reverse-skill')
PATCH = HERE.parent / 'v4160-tool-index-crlf-proposal-turn55' / 'proposal.patch'
EXPECTED_MANIFEST = '580b88e6c71a387b25e14b136d35bac9ba34a5d1b9ce48ba5ff270804d7d6152'
EXPECTED_PATCH = 'bd8165c4cd22c09318f5ccaff030278c24736d26a2e16d292ed6575c4827596a'
EXPECTED_MATCHES = {'kali/scripts/refresh-tool-index.sh', 'skills/scripts/refresh-tool-index.ps1', 'skills/scripts/refresh-tool-index.sh'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*')
            if p.is_file() and 'scripts' in p.relative_to(root).parts}


def audit(before, after, pins, patch):
    if digest(patch) != EXPECTED_PATCH or pins.get('patch_sha256') != EXPECTED_PATCH:
        raise ValueError('patch')
    expected = pins['files']
    if set(before) != set(expected) or before != after:
        raise ValueError('inventory or drift')
    if any(digest(before[k]) != v for k, v in expected.items()):
        raise ValueError('input pin')
    matches = {k: [i for i, line in enumerate(v.splitlines(), 1)
                   if b'tool-index.json' in line.lower()] for k, v in before.items()}
    matches = {k: v for k, v in matches.items() if v}
    if set(matches) != EXPECTED_MATCHES:
        raise ValueError('reference set')
    return matches


def main():
    sources = [HERE / 'survey.py', HERE / 'manifest.json', PATCH]
    errors = []

    def snapshot():
        values = []
        for source in sources:
            try:
                values.append(source.read_bytes())
            except Exception as exc:
                errors.append(exc)
                values.append(None)
        try:
            files = inventory(ROOT)
        except Exception as exc:
            errors.append(exc)
            files = None
        return values, files

    try:
        first, a = snapshot()
        if len(sys.argv) != 1:
            raise ValueError('arguments')
    except Exception as exc:
        errors.append(exc)
    finally:
        last, b = snapshot()

    try:
        if errors:
            raise ValueError('snapshot or arguments')
        if first != last:
            raise ValueError('drift')
        if digest(first[1]) != EXPECTED_MANIFEST:
            raise ValueError('manifest')
        pins = json.loads(first[1])
        matches = audit(a, b, pins, first[2])
        result = {'local_inventory': True, 'references': matches, 'file_count': len(a),
                  'passed': False, 'global_passed': False}
    except Exception:
        result = {'local_inventory': False, 'passed': False, 'global_passed': False}
    print(json.dumps(result, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
