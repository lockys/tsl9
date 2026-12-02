"""Literal outer-path traces, byte ledger, fault and decoder controls."""
import hashlib
import oracle


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    image = oracle.BIN.read_bytes()
    check(hashlib.sha256(image).hexdigest() == oracle.SHA, 'firmware SHA')
    # Manually transcribed from expiry-c-next/OUTER-PATH-STATIC.md; this is
    # a byte ledger, not a fresh independent disassembly.
    ledger = {0xc832:'5000', 0xc834:'a145', 0xc836:'0545', 0xc838:'efb01fa7',
              0xc83c:'83476100', 0xc840:'89cb', 0xc842:'33358000',
              0xc846:'0505', 0xc848:'ef30002b', 0xc84c:'4800', 0xc84e:'ef30e022'}
    for pc, encoded in ledger.items():
        b = bytes.fromhex(encoded)
        check(image[pc-0x8000:pc-0x8000+len(b)] == b, 'ledger %#x' % pc)
    o = bytes.fromhex('112201445566778899aabbcc')
    n = bytes.fromhex('31420164758697a8b9cadbec')
    p, q = oracle.SP-28, oracle.SP-60
    start = [('index', 0), ('synthetic 8202', oracle.OUT),
             ('synthetic 82a8', (1, 8, p, o)), ('faf8', 1), ('gp284', 1),
             ('synthetic fa7c', (p, o))]
    end = [('count', 0), ('c7aa', 0), ('enable', 0), ('faf8', 0), ('gp284', 0),
           ('synthetic 82a8', (1, 8, q, n)), ('synthetic 12a08', (q, n)), ('out', 1)]
    case = (1, 0, 4, 1, 1, 165)
    got = oracle.run(image, case, n, outer_record=o, ret8202=0)
    check(got == (1, 0, 4, 0, 0, 1, 0, start+end), 'full trace')
    changed = start[:2] + [('synthetic config', 0)] + start[2:] + end[:5] + [('out', 1)]
    check(oracle.run(image, case, n, 0, outer_record=o, ret8202=0) ==
          (1, 0, 0, 0, 0, 1, 0, changed), 'fresh config trace')
    zero = o[:2] + b'\x00' + o[3:]
    check(oracle.run(image, (1,0,4,1,2,165), n, outer_record=zero, ret8202=0) ==
          (1,1,4,0,1,1,119,[('index',0),('synthetic 8202',oracle.OUT),
           ('synthetic 82a8',(1,8,p,zero)),('count',1),('out',1)]), 'zero gate trace')
    backing = {p: 7}
    frozen = oracle.AccessFault('write', p, 1, 0x82a8, 'synthetic copy', [], backing)
    backing[p] = 8
    check(frozen.ram[p] == 7, 'fault RAM snapshot aliases live RAM')
    faults = [(('write',p),0x82a8,'synthetic copy',start[:3], bytes([0xa5])*12),
              (('write',p+5,1),0x82a8,'synthetic copy',start[:3], o[:5]+bytes([0xa5])*7),
              (('read',p+2),0xc83c,'interpreted',start[:3], o),
              (('write',oracle.GP+284),0xfaf8,'interpreted',start[:4], o),
              (('read',p),0xfa7c,'synthetic consumer',start[:5], o),
              (('read',p+5),0xfa7c,'synthetic consumer',start[:5], o)]

    def observe(e, expected, buffer, gp):
        check((e.kind,e.addr,e.occurrence,e.pc,e.source,e.events) == expected,
              'fault metadata/events: %s' % e)
        check(bytes(e.ram[p+i] for i in range(12)) == buffer, 'fault RAM buffer')
        check((e.ram[oracle.INDEX], e.ram[oracle.COUNT], e.ram[oracle.OUT]) ==
              (0, 1, 165), 'fault RAM state')
        check(e.ram[oracle.GP+284] == gp, 'fault GP byte')

    for fault, pc, source, events, buffer in faults:
        try:
            oracle.run(image, case, n, fault=fault, outer_record=o, ret8202=0)
        except oracle.AccessFault as e:
            expected = (fault[0],fault[1],1,pc,source,events)
            gp = 1 if source == 'synthetic consumer' else 0x77
            observe(e, expected, buffer, gp)
            if fault in (('write',oracle.GP+284), ('read',p+5)):
                for bad_expected, bad_gp in ((expected, 0x77 if gp == 1 else 1),
                                              (expected[:-1] + (events[:-1],), gp),
                                              ((expected[0],expected[1],2,pc,source,events), gp)):
                    try:
                        observe(e, bad_expected, buffer, bad_gp)
                    except RuntimeError:
                        pass
                    else:
                        raise RuntimeError('fault observer accepted negative control')
            if fault == ('write',p+5,1):
                # These must fail through the same observer, not merely differ.
                negatives = [(expected, o), (expected, bytes([0xa5])*12),
                             (expected[:-1] + (events[:-1],), buffer),
                             ((expected[0],expected[1],2,pc,source,events), buffer)]
                for bad_expected, bad_buffer in negatives:
                    try:
                        observe(e, bad_expected, bad_buffer, gp)
                    except RuntimeError:
                        pass
                    else:
                        raise RuntimeError('fault observer accepted negative control')
                try:
                    e.ram[p] = 0
                except TypeError:
                    pass
                else:
                    raise RuntimeError('fault RAM snapshot is mutable')
        else:
            raise RuntimeError('missing fault %r' % (fault,))
    # Two interpreted word accesses to the same stack word. An interior-byte
    # second occurrence must fault before the second access; a store's first
    # occurrence has already committed, while its second has not.
    for kind, ins in (('read', 0x4082), ('write', 0xc006)):
        code = bytearray(image)
        # Change x1 between stores so an erroneously committed second store
        # cannot be mistaken for the first one. C.MV x1, x3 is 0x808e.
        sequence = [ins, 0x808e, ins] if kind == 'write' else [ins, ins]
        code[0xc7e8-0x8000:0xc7e8-0x8000+2*len(sequence)] = b''.join(
            word.to_bytes(2, 'little') for word in sequence)
        regs = [0] * 32
        regs[1], regs[2], regs[3] = 0x44332211, oracle.SP - 16, 0x88776655
        memory = {regs[2]+i: 0xa5 for i in range(4)}
        for occurrence in (1, 2):
            try:
                oracle.run(code, case, n, fault=(kind, regs[2]+2, occurrence),
                           replay=(0xc7e8, regs, memory))
            except oracle.AccessFault as e:
                check((e.kind, e.addr, e.occurrence, e.pc, e.source, e.events) ==
                      (kind, regs[2]+2, occurrence,
                       0xc7e8+(4 if kind == 'write' else 2)*(occurrence-1), 'interpreted', []),
                      'interior word fault metadata')
                expected_word = b'\x11\x22\x33\x44' if kind == 'write' and occurrence == 2 else b'\xa5'*4
                def observe_word(ram):
                    check(bytes(ram[regs[2]+i] for i in range(4)) == expected_word,
                          'interior word fault snapshot')
                observe_word(e.ram)
                if kind == 'write' and occurrence == 2:
                    committed = dict(e.ram)
                    committed.update({regs[2]+i: b for i, b in enumerate(b'\x55\x66\x77\x88')})
                    try:
                        observe_word(committed)
                    except RuntimeError:
                        pass
                    else:
                        raise RuntimeError('word observer accepted committed second store')
            else:
                raise RuntimeError('missing interior word fault')
    # Reject wrapping before fault matching or memory/permission checks.
    for kind, ins in (('read', 0x4082), ('write', 0xc006)):
        code = bytearray(image)
        code[0xc7e8-0x8000:0xc7ea-0x8000] = ins.to_bytes(2, 'little')
        regs = [0] * 32
        regs[2] = 0xfffffffe
        memory = {addr: 0xa5 for addr in (0xfffffffe, 0xffffffff, 0, 1)}
        try:
            oracle.run(code, case, n, fault=(kind, 0xffffffff),
                       replay=(0xc7e8, regs, memory))
        except oracle.AccessFault:
            raise RuntimeError('wrapping access matched fault')
        except RuntimeError as e:
            check('access outside 32-bit address space' in str(e), 'wrong wrapping error')
        else:
            raise RuntimeError('wrapping access accepted')
        regs[2] = 0xfffffffc
        try:
            oracle.run(code, case, n, fault=(kind, 0xffffffff),
                       replay=(0xc7e8, regs, memory))
        except oracle.AccessFault as e:
            check(e.addr == 0xffffffff and e.occurrence == 1, 'boundary fault')
        else:
            raise RuntimeError('non-wrapping boundary access rejected')
    print('PASS: outer byte ledger, 3 hand-derived traces, 6 fault boundaries, word faults and observer negative controls')


if __name__ == '__main__':
    main()
