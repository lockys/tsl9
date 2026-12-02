"""Finite offline instruction execution and independent ordered transition checks."""
import hashlib
import itertools
import oracle


class TransitionMismatch(RuntimeError):
    pass


def check(image, config, byte2, change=None, count=1):
    record = bytes([0x31, 0x42, byte2, 0x64, 0x75, 0x86, 0x97, 0xa8, 0xb9, 0xca, 0xdb, 0xec])
    case = (1, 0, config, 1, count, 0xa5)
    result = oracle.run(image, case, record, change)
    events = [('index', 0)]
    if config & 4:
        events.append(('synthetic 8202', oracle.OUT))
        if change is not None:
            events.append(('synthetic config', change))
    events.append(('count', count - 1))
    enabled, gp = 1, 0x77
    final_config = config if change is None else change
    if count == 1:
        enabled, gp = 0, 0
        events += [('c7aa', 0), ('enable', 0), ('faf8', 0), ('gp284', 0)]
        if final_config & 4:
            ptr = oracle.SP - 60
            events.append(('synthetic 82a8', (1, 8, ptr, record)))
            if byte2:
                events.append(('synthetic 12a08', (ptr, record)))
    events.append(('out', 1))
    expected = (1, enabled, final_config, 0, count - 1, 1, gp, events)
    if result != expected:
        raise TransitionMismatch('transition mismatch: %r != %r' % (result, expected))


def main():
    image = oracle.BIN.read_bytes()
    oracle.require(hashlib.sha256(image).hexdigest() == oracle.SHA, 'firmware SHA-256 mismatch')
    anchors = {0xc7ae: '230ea776', 0xc7b2: '15e9', 0xc7c8: '81cf',
               0xc7d8: '81c7', 0xfaf8: '238ea110', 0xfafc: '8280'}
    for addr, hexbytes in anchors.items():
        expected = bytes.fromhex(hexbytes)
        oracle.require(image[addr-0x8000:addr-0x8000+len(expected)] == expected, 'instruction bytes %#x' % addr)
    for config, byte2 in itertools.product((0, 4), (0, 1, 255)):
        check(image, config, byte2)
        check(image, config, byte2, count=2)
    # Earlier synthetic provider changes bit 2 after the outer config read.
    for new in (0, 4):
        for byte2 in (0, 1):
            check(image, 4, byte2, change=new)
    record = bytes(range(12))
    case = (1, 0, 4, 1, 1, 165)
    prefix = [('index', 0), ('synthetic 8202', oracle.OUT)]
    expiry = prefix + [('count', 0), ('c7aa', 0)]
    cleared = expiry + [('enable', 0), ('faf8', 0), ('gp284', 0)]
    copied = cleared + [('synthetic 82a8', (1, 8, oracle.SP - 60, record))]
    consumed = copied + [('synthetic 12a08', (oracle.SP - 60, record))]
    faults = [
        (('read', oracle.CFG + 1), 1, 0xc7fc, 'interpreted', []),
        (('read', oracle.CFG + 1, 2), 2, 0xc7c2, 'interpreted', cleared),
        (('read', oracle.GP + 0x54, 2), 2, 0xc7c0, 'interpreted', cleared),
        (('write', oracle.COUNT), 1, 0xc87e, 'interpreted', prefix),
        (('write', 0x2000bf26), 1, 0xc7ae, 'interpreted', expiry),
        (('write', oracle.GP + 284), 1, 0xfaf8, 'interpreted', expiry + [('enable', 0), ('faf8', 0)]),
        (('write', oracle.SP - 60), 1, 0x82a8, 'synthetic copy', copied),
        (('write', oracle.OUT), 1, 0xc868, 'interpreted', consumed),
    ]
    for fault, occurrence, pc, source, events in faults:
        try:
            oracle.run(image, case, record, fault=fault)
        except oracle.AccessFault as exc:
            actual = (exc.kind, exc.addr, exc.occurrence, exc.pc, exc.source, exc.events)
            expected = (fault[0], fault[1], occurrence, pc, source, events)
            oracle.require(actual == expected, 'wrong fault: %r != %r' % (actual, expected))
        else:
            raise RuntimeError('fault not detected: %r' % (fault,))
    # Mutation only in memory, never the pinned file. NOP stores and flip branches.
    mutations = [(0xc7ae, '13000000', 0, 1), (0xfaf8, '13000000', 0, 1),
                 (0xc7b2, '15c9', 0, 1), (0xc7c8, '81ef', 0, 1),
                 (0xc7d8, '81e7', 4, 1), (0xc87e, '13000000', 0, 1),
                 (0xc868, '13000000', 0, 1)]
    for addr, replacement, config, byte2 in mutations:
        patched = bytearray(image)
        patch = bytes.fromhex(replacement)
        patched[addr-0x8000:addr-0x8000+len(patch)] = patch
        try:
            check(bytes(patched), config, byte2)
        except TransitionMismatch:
            pass
        else:
            raise RuntimeError('mutation escaped at %#x' % addr)
    print('PASS: SHA-256, instruction anchors, 16 ordered scenarios, 8 faults, 7 instruction mutations')


if __name__ == '__main__':
    main()
