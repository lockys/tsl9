#!/usr/bin/env python3
"""Static, narrowly scoped edge evidence; neither execution nor equivalence."""
import sys
if not sys.flags.isolated:
    if __name__ == '__main__':
        sys.stdout.write('{"passed":false,"errors":["requires python -I -B"]}\n')
        sys.exit(1)
    raise RuntimeError('requires python -I -B')

import hashlib
import json
import re
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
CANDIDATE = ROOT / 'experiments/v4160-ad-ae-composed-events-turn64/candidate.c'
PINS = {'bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        'candidate': 'b9df6458d635a1090c5153c7b0a27695c5403e8dfd59e218803f508e6fc27ba8'}
BASE = 0x8000  # Manual assumption: flat image, file offset = PC - BASE.

# Fixed independent observations: kind, width, rd, rs1, rs2, signed immediate, target, fallthrough.
EXPECTED = {
 0x140f2: ('jal',4,1,None,None,-44544,0x92f2,0x140f6),
 0x14180: ('jal',4,1,None,None,-44686,0x92f2,0x14184),
 0x140f6: ('c.bnez',2,None,10,0,-94,0x14098,0x140f8),
 0x14184: ('bne',4,None,10,0,-236,0x14098,0x14188),
 0x140f8: ('auipc',4,10,None,None,0,None,0x140fc),
 0x140fc: ('addi',4,10,10,None,-368,None,0x14100),
 0x14100: ('jal',4,1,None,None,-45136,0x90b0,0x14104),
 0x14188: ('auipc',4,10,None,None,0,None,0x1418c),
 0x1418c: ('addi',4,10,10,None,-512,None,0x14190),
 0x14190: ('jal',4,1,None,None,-45280,0x90b0,0x14194),
}

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def decode(data, pc):
    off = pc - BASE
    if off < 0 or off + 2 > len(data):
        raise ValueError('truncated instruction')
    h = int.from_bytes(data[off:off+2], 'little')
    if h & 3 != 3:
        if h & 0xe003 != 0xe001:
            raise ValueError('unsupported compressed opcode')
        imm = signed(((h>>12&1)<<8)|((h>>10&3)<<3)|((h>>5&3)<<6)|((h>>3&3)<<1)|((h>>2&1)<<5), 9)
        return ('c.bnez',2,None,8+(h>>7&7),0,imm,pc+imm,pc+2)
    if h & 0x1f == 0x1f or off + 4 > len(data):
        raise ValueError('unsupported or truncated width')
    w = int.from_bytes(data[off:off+4], 'little')
    op, rd, rs1, rs2 = w&127, (w>>7)&31, (w>>15)&31, (w>>20)&31
    if op == 0x6f:
        imm = signed(((w>>31&1)<<20)|((w>>12&255)<<12)|((w>>20&1)<<11)|((w>>21&1023)<<1),21)
        return ('jal',4,rd,None,None,imm,pc+imm,pc+4)
    if op == 0x63 and (w>>12&7) == 1:
        imm = signed(((w>>31&1)<<12)|((w>>7&1)<<11)|((w>>25&63)<<5)|((w>>8&15)<<1),13)
        return ('bne',4,None,rs1,rs2,imm,pc+imm,pc+4)
    if op == 0x17:
        return ('auipc',4,rd,None,None,signed(w>>12,20)<<12,None,pc+4)
    if op == 0x13 and (w>>12&7) == 0:
        return ('addi',4,rd,rs1,None,signed(w>>20,12),None,pc+4)
    raise ValueError('unsupported opcode')

def verify_bin(data):
    for pc, expected in EXPECTED.items():
        if decode(data, pc) != expected:
            raise ValueError('instruction mismatch at %#x' % pc)
    for pc in (0x140f8, 0x14188):
        u, i = decode(data, pc), decode(data, pc+4)
        if u[2] != 10 or i[2:4] != (10,10) or pc+u[5]+i[5] != 0x13f88:
            raise ValueError('argument pair mismatch')

# Closed token windows, not a C parser. Only these paths are interpreted manually.
WINDOWS = [
'''if (s->phase == READY) {
 if (s->command != UINT32_C(0xad) && s->command != UINT32_C(0xae)) {
 s->phase = DONE; *exit_pc = UINT32_C(0x140ba); return EXIT; }
 e->target = UINT32_C(0x92f2);
 e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14184) : UINT32_C(0x140f6);
 e->a0.known = 1u; e->a0.value = s->a2;
 e->a1.known = 1u; e->a1.value = s->a3 & UINT32_C(0xff);
 s->phase = WAIT_92F2;
 } else if (s->phase == READY_90B0) {
 e->target = UINT32_C(0x90b0);
 e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14194) : UINT32_C(0x14104);
 e->a0.known = 1u; e->a0.value = UINT32_C(0x13f88);
 s->phase = WAIT_90B0;
 } else if (s->phase == READY_81AA) {''',
'''if (s->phase == WAIT_92F2 && target == UINT32_C(0x92f2)) {
 if (returned_a0 != 0u) { s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT; }
 s->phase = READY_90B0;
 } else if (s->phase == WAIT_90B0 && target == UINT32_C(0x90b0)) {''']
TOKEN = re.compile(r'[A-Za-z_][A-Za-z_0-9]*|(?:0[xX][0-9a-fA-F]+|[0-9]+)[uU]?|->|==|!=|&&|[{}();,*&#<>=?.:]|/\*[^*]*\*+(?:[^/*][^*]*\*+)*/|//[^\r\n]*|\s+')

def tokens(source):
    if re.search(r'(?:\\|\?\?/)(?:\r\n|\r|\n)', source):
        raise ValueError('line splice')
    if not re.match(r'\A#include[ \t]+<stdint\.h>[ \t]*\r?\n', source) or source.count('#') != 1:
        raise ValueError('directive')
    out, pos = [], 0
    while pos < len(source):
        m = TOKEN.match(source, pos)
        if not m:
            raise ValueError('unsupported token')
        t = m.group(); pos = m.end()
        if not (t.isspace() or t.startswith('/*') or t.startswith('//')):
            out.append(t)
    return out

def verify_c(raw):
    source = raw.decode('ascii')
    actual = tokens(source)
    for window in WINDOWS:
        wanted = tokens('#include <stdint.h>\n' + window)[7:]
        if sum(actual[i:i+len(wanted)] == wanted for i in range(len(actual)-len(wanted)+1)) != 1:
            raise ValueError('candidate edge window mismatch')
    # Prevent a matched window from being embedded in an unrelated function.
    for header in ('uint32_t request(state *s, event *e, uint32_t *exit_pc)',
                   'uint32_t resume(state *s, uint32_t target, uint32_t returned_a0, uint32_t *exit_pc)'):
        if source.count(header) != 1:
            raise ValueError('function anchor mismatch')

def record(raw):
    return {'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def snapshot(path):
    try:
        return record(path.read_bytes())
    except Exception as exc:
        return {'error': str(exc)}

def run(paths=None, argv=None):
    paths = paths if paths is not None else {'bin': BIN, 'candidate': CANDIDATE}
    argv = sys.argv[1:] if argv is None else argv
    before = {k: snapshot(p) for k,p in paths.items()}
    analyzed, errors, checks = {}, [], {}
    try:
        raw = {}
        # Attempt every input, even after an individual read failure.
        for k,p in paths.items():
            try:
                raw[k] = p.read_bytes(); analyzed[k] = record(raw[k])
            except Exception as exc:
                analyzed[k] = {'error': str(exc)}; errors.append('%s read: %s' % (k, exc))
        if argv:
            errors.append('unexpected arguments')
        if set(raw) == {'bin', 'candidate'}:
            try:
                verify_bin(raw['bin']); verify_c(raw['candidate'])
                checks['fields_and_windows'] = True
                for k in PINS:
                    if analyzed[k]['sha256'] != PINS[k]:
                        raise ValueError(k + ' identity mismatch')
                if len(raw['bin']) != 76800:
                    raise ValueError('bin size mismatch')
                checks['identity'] = True
            except (ValueError, UnicodeError) as exc:
                errors.append(str(exc))
    finally:
        after = {k: snapshot(p) for k,p in paths.items()}
        stable = set(paths) == set(PINS) and before == analyzed == after and all('error' not in x for x in before.values())
        checks['inputs_unchanged'] = stable
        if not stable:
            errors.append('input snapshot unavailable or changed')
    local_checks_passed = not errors and all(checks.get(k) is True for k in ('fields_and_windows','identity','inputs_unchanged'))
    return {'passed': False, 'local_checks_passed': local_checks_passed, 'checks': checks, 'errors': errors,
            'input_before': before, 'input_analyzed': analyzed, 'input_after': after,
            'scope': 'manual flat PC=offset+0x8000; bounded token windows only, not semantic equivalence'}

if __name__ == '__main__':
    result = run()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result['passed'] else 1)
