#!/usr/bin/env python3
"""Hand-encoded RV32 fixtures, without assembler or target execution."""
import hashlib
import scan


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def run():
    data = scan.BIN.read_bytes()
    check(len(data) == 76800 and hashlib.sha256(data).hexdigest() == scan.SHA, 'pin')
    # Independent positional sample: LUI a5,0x40; LW t1,76(a5),
    # not SW. It must terminate the deliberately restricted recognizer.
    sample = bytes.fromhex('b707040003a3c704')
    check(data[0x82a8-scan.BASE:0x82b0-scan.BASE] == sample, 'raw sample')
    check(scan.scan(sample)['patterns']['LUI'] == {'starts': 1, 'sw_endpoints': 0, 'hits': 0}, 'sample interpretation')
    # b7070400 = LUI x15,0x40; 9387c704 = ADDI x15,x15,76;
    # 23a00700 = SW x0,0(x15). AUIPC x15,0 at PC 0x40000
    # produces the same base. Expected address is independently 0x40000+76.
    lui = bytes.fromhex('b7070400')
    auipc = bytes.fromhex('97070000')
    add = bytes.fromhex('9387c704')
    sw = bytes.fromhex('23a00700')
    for prefix, base, kind in ((lui, 0x8000, 'LUI'), (auipc, 0x40000, 'AUIPC')):
        result = scan.scan(prefix + add + sw, base)
        check(result['patterns'][kind]['hits'] == 1, kind + ' positive')
        check(result['candidates'][0]['raw'] == (prefix+add+sw).hex(), 'raw hit')
        for middle in (bytes.fromhex('93870000'),  # ADDI x15,x1,0: unknown clobber
                       bytes.fromhex('63000000'),  # branch barrier
                       bytes.fromhex('0100')):     # compressed barrier
            check(not scan.scan(prefix + add + middle + sw, base)['candidates'], 'barrier/clobber')
        check(not scan.scan(prefix + add + bytes.fromhex('13000000')*6 + sw, base)['candidates'], 'window limit')
        check(len(scan.scan(prefix + add + bytes.fromhex('13000000')*5 + sw, base)['candidates']) == 1, 'window boundary')
        check(not scan.scan(prefix + add + bytes.fromhex('23a20700'), base)['candidates'], 'sw offset mutation')
    # Direct SW x0,76(x15) also needs no intermediate ADDI.
    check(len(scan.scan(lui + bytes.fromhex('23a60704'))['candidates']) == 1, 'direct SW')
    # Negative signed SW displacement must not be mistaken for +76.
    check(not scan.scan(lui + bytes.fromhex('23a60780'))['candidates'], 'signed offset')
    # AUIPC is at base+4, not base: 0x40004 + 72 = 0x4004c.
    # The adjacent SW displacement mutation writes 0x40050 instead.
    pc_fixture = bytes.fromhex('13000000 97070000 93878704 23a00700')
    pc_expected = {
        'halfword_start_positions': 7, 'max_instructions': 8,
        'patterns': {'LUI': {'starts': 0, 'sw_endpoints': 0, 'hits': 0},
                     'AUIPC': {'starts': 1, 'sw_endpoints': 1, 'hits': 1}},
        'candidates': [{'pattern': 'AUIPC', 'start': '0x40004', 'sw': '0x4000c',
                        'instructions': 3, 'base_register': 15,
                        'raw': '970700009387870423a00700'}],
    }
    check(scan.scan(pc_fixture, 0x40000) == pc_expected, 'nonzero AUIPC PC')
    check(scan.scan(bytes.fromhex('13000000 97070000 93878704 23a20700'), 0x40000) == {
        'halfword_start_positions': 7, 'max_instructions': 8,
        'patterns': {'LUI': {'starts': 0, 'sw_endpoints': 0, 'hits': 0},
                     'AUIPC': {'starts': 1, 'sw_endpoints': 1, 'hits': 0}},
        'candidates': [],
    }, 'adjacent AUIPC non-hit')
    # LUI x15,0x40; ADDI x15,x15,256; SW x0,-180(x15):
    # 0x40100 - 180 = 0x4004c, unlike unsigned 0xf4c.
    check(scan.scan(bytes.fromhex('b7070400 93870710 23a607f4')) == {
        'halfword_start_positions': 5, 'max_instructions': 8,
        'patterns': {'LUI': {'starts': 1, 'sw_endpoints': 1, 'hits': 1},
                     'AUIPC': {'starts': 0, 'sw_endpoints': 0, 'hits': 0}},
        'candidates': [{'pattern': 'LUI', 'start': '0x8000', 'sw': '0x8008',
                        'instructions': 3, 'base_register': 15,
                        'raw': 'b70704009387071023a607f4'}],
    }, 'negative SW hit')
    # LUI x15,0x3f; ADDI +256 gives 0x3f100; SW -180 writes
    # 0x3f04c. Treating -180 as unsigned 0xf4c would falsely hit 0x4004c.
    check(scan.scan(bytes.fromhex('b7f70300 93870710 23a607f4')) == {
        'halfword_start_positions': 5, 'max_instructions': 8,
        'patterns': {'LUI': {'starts': 1, 'sw_endpoints': 1, 'hits': 0},
                     'AUIPC': {'starts': 0, 'sw_endpoints': 0, 'hits': 0}},
        'candidates': [],
    }, 'negative SW unsigned false positive')
    # ADDI -4 gives 0x3fffc; SW +80 reaches 0x4004c.
    check(scan.scan(bytes.fromhex('b7070400 9387c7ff 23a80704')) == {
        'halfword_start_positions': 5, 'max_instructions': 8,
        'patterns': {'LUI': {'starts': 1, 'sw_endpoints': 1, 'hits': 1},
                     'AUIPC': {'starts': 0, 'sw_endpoints': 0, 'hits': 0}},
        'candidates': [{'pattern': 'LUI', 'start': '0x8000', 'sw': '0x8008',
                        'instructions': 3, 'base_register': 15,
                        'raw': 'b70704009387c7ff23a80704'}],
    }, 'negative ADDI hit')
    # Synthetic PC: (0xffff0000 + 0x50000) modulo 2^32 = 0x40000.
    check(scan.scan(bytes.fromhex('97070500 9387c704 23a00700'), 0xffff0000) == {
        'halfword_start_positions': 5, 'max_instructions': 8,
        'patterns': {'LUI': {'starts': 0, 'sw_endpoints': 0, 'hits': 0},
                     'AUIPC': {'starts': 1, 'sw_endpoints': 1, 'hits': 1}},
        'candidates': [{'pattern': 'AUIPC', 'start': '0xffff0000', 'sw': '0xffff0008',
                        'instructions': 3, 'base_register': 15,
                        'raw': '970705009387c70423a00700'}],
    }, 'uint32 wrap hit')
    result = scan.survey(data)
    check(result['overall'] is False, 'overall must remain false')
    check(result['search']['patterns'] == {'LUI': {'starts': 593, 'sw_endpoints': 6, 'hits': 0},
          'AUIPC': {'starts': 1168, 'sw_endpoints': 38, 'hits': 0}}, 'inventory drift')
    try:
        scan.survey(data[:-1])
    except ValueError:
        pass
    else:
        raise RuntimeError('truncation accepted')
    mutated = bytearray(data)
    mutated[0] ^= 1
    try:
        scan.survey(mutated)
    except ValueError:
        pass
    else:
        raise RuntimeError('mutation accepted')
    print('offline checks passed; overall remains false')


if __name__ == '__main__':
    run()
