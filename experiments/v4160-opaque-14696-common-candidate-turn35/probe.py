"""Static identity and exact-byte guard; never executes candidate or target."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = 'src/native/receive/ota_dispatch_1467a.inc'
CANDIDATE = 'experiments/v4160-opaque-14696-common-candidate-turn35/candidate.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SOURCE: '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35',
        CANDIDATE: 'a18aea3b7b803e1c719310202302c3a68b21087496cf5bed3766c574094cb953'}
WINDOW = bytes.fromhex('1647b706fcff9386f60f758fa207d98fbec2')
CALL = bytes.fromhex('ef803fe4')
SOURCE_LINES = ('c.lwsp a4, 68(sp)', 'lui a3, 0xfffc0', 'addi a3, a3, 255',
                'c.and a4, a3', 'c.slli a5, 8', 'c.or a5, a4',
                'c.swsp a5, 68(sp)', 'jal ra, tsl9_dispatch20_leaf_d4ea')

def require(condition, message):
    if not condition:
        raise ValueError(message)

def guard(raw):
    require(raw == WINDOW + CALL, 'exact instruction or call bytes changed')

def structure(data):
    text = data.decode('ascii')
    clean = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    code = re.sub(r'^\s*#.*$', '', clean, flags=re.M)
    require(not re.search(r'\b(?:asm|__asm__|__attribute__|__builtin\w*|volatile|goto|if|while|for|switch)\b', code), 'forbidden token')
    require(clean.count('void candidate_14696(') == 1 and clean.count('{') == 2 and clean.count('}') == 2, 'structure')
    require('#if CHAR_BIT != 8' in clean and '#error' in clean, 'byte requirement')
    require('frame[static 72]' in clean and clean.count('uint32_t') >= 7, 'interface or arithmetic type')
    statements = re.findall(r'\bs\s*->\s*a5\s*=[^;]*;', code)
    require(len(statements) == 1 and re.fullmatch(
        r's\s*->\s*a5\s*=\s*\(\s*uint32_t\s*\)\s*\(\s*\(\s*uintmax_t\s*\)\s*s\s*->\s*a5\s*<<\s*8\s*\)\s*\|\s*s\s*->\s*a4\s*;',
        statements[0]), 'a5 shift must cast to uintmax_t before shifting and truncate to uint32_t')

def evaluate(root=ROOT):
    before, errors = {}, []
    for name, pin in PINS.items():
        try:
            before[name] = (root / name).read_bytes()
            require(hashlib.sha256(before[name]).hexdigest() == pin, 'pre pin mismatch: ' + name)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    mutations = 0
    try:
        require(not errors, 'pre snapshot incomplete')
        b = before[BIN]
        raw = b[0x14696-0x8000:0x146ac-0x8000]
        guard(raw)
        text = before[SOURCE].decode('ascii')
        source = ''.join('        "' + line + r'\n"' + '\n' for line in SOURCE_LINES)
        require(text.count(source) == 1, 'source sequence mismatch')
        structure(before[CANDIDATE])
        candidate = before[CANDIDATE]
        cast = b'(uintmax_t)'
        require(candidate.count(cast) == 1, 'candidate cast mutation fixture')
        try:
            structure(candidate.replace(cast, b'', 1))
        except ValueError:
            pass
        else:
            raise ValueError('removing uintmax_t cast escaped source guard')
        for pos in range(len(raw)):
            for bit in range(8):
                changed = bytearray(raw)
                changed[pos] ^= 1 << bit
                try:
                    guard(changed)
                except ValueError:
                    mutations += 1
                else:
                    raise ValueError('mutation escaped at %d bit %d' % (pos, bit))
        require(mutations == 22 * 8, 'mutation count')
    except (ValueError, UnicodeError) as exc:
        errors.append(str(exc))
    after = {}
    for name, pin in PINS.items():
        try:
            data = (root / name).read_bytes()
            after[name] = hashlib.sha256(data).hexdigest()
            require(after[name] == pin and data == before.get(name), 'post pin mismatch: ' + name)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    return {'passed': False, 'bounded_static_checks_passed': not errors,
            'pre_sha256': {name: hashlib.sha256(data).hexdigest() for name, data in before.items()},
            'post_sha256': after, 'bit_mutations_rejected': mutations, 'errors': errors}

if __name__ == '__main__':
    print(json.dumps(evaluate(), indent=2))
    sys.exit(1)
