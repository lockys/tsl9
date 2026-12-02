"""Differential test of the synthetic optional-provider boundary."""
import hashlib
import itertools
from pathlib import Path
import subprocess
import sys
import test


def main():
    exe = Path(sys.argv[1]).resolve()
    image = test.BIN.read_bytes()
    test.require(hashlib.sha256(image).hexdigest() == test.SHA, 'firmware SHA-256 mismatch')
    code = image[0xc7e8 - 0x8000:0xc8a2 - 0x8000]
    # Replace the pinned C.MV at 0xc820 with C.LI a0,1 in a copy only.
    # This exercises the guest ABI guard against an actual instruction-byte change.
    offset = 0xc820 - 0xc7e8
    test.require(code[offset:offset + 2] == bytes.fromhex('aa84'), 'guest mutation anchor')
    mutated = code[:offset] + bytes.fromhex('0545') + code[offset + 2:]
    try:
        test.run(mutated, (1, 0, 4, 1, 1, 165), (1, 0, 0))
    except RuntimeError as exc:
        test.require(str(exc) == '8202 input ABI: expected output pointer', 'wrong guest mutation failure: %s' % exc)
    else:
        raise RuntimeError('guest wrong-argument mutation escaped ABI check')
    # Independent event-order anchors for both provider gates and the countdown hook.
    for synthetic, kinds in [((1, 1, 0), [1, 5, 2, 3, 4]),
                             ((0, 0, 0), [1, 5, 6, 2, 3, 4]),
                             ((0, 1, 0), [1, 5, 6, 7, 8, 2, 3, 4])]:
        result = test.run(code, (1, 0, 4, 1, 1, 165), synthetic)
        test.require([event[0] for event in result[-1]] == kinds, 'provider order anchor')
        test.require(result[-1][1][1] == test.OUT, '8202 output pointer anchor')
    cases = list(itertools.product((1, 2, 255), (0, 255),
        (4, 5, 6, 7, 252, 253, 254, 255), (0, 1, 2, 254, 255),
        (0, 1, 2, 255), (1, 165), (0, 1, 255), (0, 1, 255), (0, 1)))
    data = ''.join(' '.join(map(str, c)) + '\n' for c in cases)
    p = subprocess.run([str(exe)], input=data, text=True, capture_output=True, check=True)
    lines = p.stdout.splitlines()
    test.require(len(lines) == len(cases), 'result count')
    for case, line in zip(cases, lines):
        ev, result = line.split('|')
        actual = tuple(map(int, result.split())) + ([tuple(map(int, x.split(':'))) for x in ev.split()],)
        expected = test.run(code, case[:6], case[6:])
        test.require(actual == expected, 'case %r: host %r != guest %r' % (case, actual, expected))
    print('PASS: %d optional-provider differentials' % len(cases))


if __name__ == '__main__':
    main()
