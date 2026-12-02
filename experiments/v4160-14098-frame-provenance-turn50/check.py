"""Bounded static RV32C frame evidence; no target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATHS = {
    'bin': (ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', 76800, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
    'source': (ROOT / 'src/native/receive/ota_epilogue_14098.inc', 522, '040e230d43f963706f6717399a6f62e2678a93ac8c6f3315f338c1c7ad38fe5f'),
}
BASE = 0x8000
# Independently transcribed expected instruction fields, not produced by decode().
ENTRY = [(0x14056,'addi16sp',2,-192), (0x14058,'swsp',8,184), (0x1405a,'swsp',9,180), (0x1405c,'swsp',18,176), (0x1405e,'swsp',1,188), (0x14060,'swsp',19,172)]
EXIT = [(0x14098,'lwsp',1,188), (0x1409a,'lwsp',8,184), (0x1409c,'lwsp',9,180), (0x1409e,'lwsp',18,176), (0x140a0,'lwsp',19,172), (0x140a2,'addi16sp',2,192), (0x140a4,'jr',1,0)]
MARKERS = ['lw ra, 188(sp)', 'lw s0, 184(sp)', 'lw s1, 180(sp)', 'lw s2, 176(sp)', 'lw s3, 172(sp)', 'addi sp, sp, 192', 'ret']


def decode(pc, w):
    """Decode only the RV32C formats relevant to this bounded experiment."""
    q, f = w & 3, w >> 13
    if q == 2 and f == 6:  # C.SWSP: uimm[5:2|7:6]
        return (pc, 'swsp', (w >> 2) & 31, ((w >> 9) & 15) * 4 + ((w >> 7) & 3) * 64)
    if q == 2 and f == 2:  # C.LWSP: uimm[5|4:2|7:6]
        rd = (w >> 7) & 31
        if not rd:
            raise ValueError('reserved lwsp')
        return (pc, 'lwsp', rd, ((w >> 12) & 1) * 32 + ((w >> 4) & 7) * 4 + ((w >> 2) & 3) * 64)
    if q == 1 and f == 3 and ((w >> 7) & 31) == 2:
        imm = ((w >> 12) & 1) * 512 + ((w >> 6) & 1) * 16 + ((w >> 5) & 1) * 64 + ((w >> 3) & 3) * 128 + ((w >> 2) & 1) * 32
        if not imm:
            raise ValueError('reserved addi16sp')
        return (pc, 'addi16sp', 2, imm - 1024 if imm & 512 else imm)
    if q == 2 and (w & 0xf07f) == 0x8002 and ((w >> 7) & 31):
        return (pc, 'jr', (w >> 7) & 31, 0)
    raise ValueError('unsupported instruction at %#x: %#06x' % (pc, w))


def window(data, start, count):
    return [decode(start + i * 2, int.from_bytes(data[start-BASE+i*2:start-BASE+i*2+2], 'little')) for i in range(count)]


def snapshot():
    result = {}
    for name, (path, size, digest) in PATHS.items():
        data = path.read_bytes()
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(name + ' full snapshot mismatch')
        result[name] = data
    return result


def verify(data):
    entry, end = window(data['bin'], 0x14056, 6), window(data['bin'], 0x14098, 7)
    if entry != ENTRY or end != EXIT:
        raise ValueError('decoded frame fields differ')
    text = data['source'].decode('utf-8')
    lines = [line.strip() for line in text.splitlines()]
    quoted = ['"' + marker + r'\n"' for marker in MARKERS]
    positions = [lines.index(marker) for marker in quoted]
    if positions != list(range(positions[0], positions[0] + len(quoted))) or any(lines.count(m) != 1 for m in quoted):
        raise ValueError('quoted source instructions mismatch')
    return {'entry': entry, 'epilogue': end}


def main(argv=None):
    result = {'passed': False, 'bounded_passed': False, 'target_executed': False}
    if argv is None:
        argv = sys.argv[1:]
    if argv:
        result['error'] = 'unsupported arguments'
        print(json.dumps(result))
        return 1
    before = None
    evidence = None
    try:
        before = snapshot()
        evidence = verify(before)
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        try:
            after = snapshot()
            if before is None or after != before:
                raise ValueError('pre/post snapshots differ or pre-snapshot failed')
            result['snapshots_match'] = True
        except Exception as exc:
            result['snapshot_error'] = str(exc)
    result['bounded_passed'] = 'error' not in result and result.get('snapshots_match', False)
    if result['bounded_passed']:
        result.update(evidence)
    print(json.dumps(result))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
