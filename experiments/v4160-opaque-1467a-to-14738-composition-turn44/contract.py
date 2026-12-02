"""Static wiring contract; does not run, import, compile or simulate any candidate."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {
 BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 'src/native/receive/ota_dispatch_1467a.inc': '74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35',
 'src/native/receive/ota_dispatch_146ac.inc': '99e9dda0e4dcbc1717ef6b850dd006c588d3116d967f74ec87a560a3525ff466',
 'src/native/receive/ota_dispatch_146e8.inc': '81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3',
 'src/native/receive/ota_dispatch_1471a.inc': '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1',
 'experiments/v4160-opaque-1467a-to-146a8-candidate-turn36/candidate.c': '8912770af7dffd222f452c8fdf0c9d52b04713251b8be0edf8d99336513bec70',
 'experiments/v4160-opaque-146ac-candidate-turn37/candidate.c': 'af206ed4e3ba10a6a3b247cc284ceed797150671a7c597b53d1940d0c8f80ca1',
 'experiments/v4160-opaque-146c6-candidate-turn38/candidate.c': 'dbfdc5686f52d25bd8e95e5d0df76d095c915a62ec37603a46906f3c46cfce01',
 'experiments/v4160-opaque-146e8-candidate-turn39/candidate.c': '70662360ce92bbde8a6a848e88b6dcdf122ca93f245bd57df323e3a17ab316c4',
 'experiments/v4160-opaque-14700-candidate-turn40/candidate.c': '21cf0a2c56c0ba269ef569c43fd6fe393d687264952049a092bb79e93773c658',
 'experiments/v4160-opaque-1471a-candidate-turn42/candidate.c': '5dc1e7ea54a3a9c20a998d6bd3d96d6199f1babb0f50ea62bfb6e43ce15d49d5',
}
# pc, raw bytes, opcode, rd, target: independently fixed expectations.
EDGES = ((0x146a8,'ef803fe4','jal',1,0xd4ea), (0x146c2,'ef801fdb','jal',1,0xd472),
 (0x146e4,'ef80ffc3','jal',1,0xd322), (0x146fc,'ef805fde','jal',1,0xd4e0),
 (0x14716,'efb05f97','jal',1,0x1008a), (0x14738,'ef40efb1','jal',1,0x8a56),
 (0x1473c,'b1ba','cj',0,0x14098))
# Every call's returned memory/register snapshot is a distinct external input.
STAGES = (
 ('1467a','entry.frame, entry.x2/x13/x14/x15','frame[68:72], x13/x14/x15','146a8'),
 ('146ac','after_146a8.frame, after_146a8.x10','frame[68:72], x10/x14/x15','146c2'),
 ('146c6','after_146c2.frame, after_146c2.x10','frame[68:76], x10/x14/x15','146e4'),
 ('146e8','after_146e4.frame[68:72], after_146e4.x10','frame[68:72], x10/x14/x15','146fc'),
 ('14700','after_146fc.frame[72:76], after_146fc.x10','frame[72:76], x10/x14/x15','14716'),
 ('1471a','after_14716.frame, after_14716.x10/x9/x2','frame[72:77], x10..x15','14738'),
)
SEAMS = tuple((format(pc,'x'), format(target,'x'), 'unknown_memory', 'unknown_registers', 'sp_restored') for pc, _, op, _, target in EDGES if op == 'jal')

def need(ok, text):
    if not ok: raise ValueError(text)

def signed(n, width):
    return n - (1 << width) if n & (1 << (width - 1)) else n

def decode(raw, pc):
    if len(raw) == 4:
        w = int.from_bytes(raw, 'little')
        need(w & 127 == 0x6f, 'not JAL')
        v = ((w >> 31 & 1) << 20 | (w >> 12 & 255) << 12 | (w >> 20 & 1) << 11 | (w >> 21 & 1023) << 1)
        return ('jal', (w >> 7) & 31, (pc + signed(v,21)) & 0xffffffff)
    need(len(raw) == 2, 'width')
    h = int.from_bytes(raw, 'little')
    need(h & 0xe003 == 0xa001, 'not C.J')
    v = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 | (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 | (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
    return ('cj', 0, (pc + signed(v,12)) & 0xffffffff)

def check_edges(image):
    for pc, raw, op, rd, dest in EDGES:
        actual = image[pc-0x8000:pc-0x8000+len(bytes.fromhex(raw))]
        need(actual == bytes.fromhex(raw), 'raw mismatch at %x' % pc)
        need(decode(actual, pc) == (op, rd, dest), 'operand mismatch at %x' % pc)

def check_wiring(stages, seams, aliases):
    need(tuple(stages) == STAGES, 'stage order or wiring mismatch')
    need(tuple(seams) == SEAMS, 'seam order or contract mismatch')
    need(aliases == {'frame_result_disjoint': True, 'ordinary_memory': True, 'no_concurrency': True, 'aligned_no_wrap': True, 'sp_restored': True}, 'alias or precondition mismatch')

ASSUMPTIONS = {'frame_result_disjoint': True, 'ordinary_memory': True, 'no_concurrency': True, 'aligned_no_wrap': True, 'sp_restored': True}

def snapshots():
    data, errors = {}, {}
    for path in PINS:
        try: data[path] = (ROOT / path).read_bytes()
        except Exception as exc: errors[path] = str(exc)
    return data, errors

def hashes(data): return {p: hashlib.sha256(b).hexdigest() for p,b in data.items()}

def analyze(data):
    need(set(data) == set(PINS), 'missing input')
    for p, pin in PINS.items(): need(hashlib.sha256(data[p]).hexdigest() == pin, 'pin mismatch: '+p)
    check_edges(data[BIN])
    check_wiring(STAGES, SEAMS, ASSUMPTIONS)

def main():
    result = {'passed': False, 'bounded_passed': False}
    before, pre_errors = snapshots()
    try:
        need(not pre_errors, 'pre-read errors')
        need(not sys.argv[1:], 'unknown arguments')
        analyze(before)
        result['bounded_passed'] = True
        result['stages'] = STAGES
        result['seams'] = SEAMS
        result['edges'] = EDGES
    except Exception as exc:
        result['error'] = type(exc).__name__ + ': ' + str(exc)
    finally:
        after, post_errors = snapshots()
        result['prepost'] = {'before': hashes(before), 'before_errors': pre_errors, 'after': hashes(after), 'after_errors': post_errors, 'identical': not pre_errors and not post_errors and before == after and set(before) == set(PINS)}
        if not result['prepost']['identical']:
            result = {'passed': False, 'bounded_passed': False,
                      'error': 'input missing or changed during analysis',
                      'prepost': result['prepost']}
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__': sys.exit(main())
