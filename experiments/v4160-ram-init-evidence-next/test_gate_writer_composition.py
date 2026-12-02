"""Finite synthetic gate/writer composition; no runtime or device claims."""
import unittest

import gate_b2fe as gate
import writer_b364 as writer

MASK = 0xffffffff


def compose(gc, wc, memory, gp, a0, ra):
    gm, gt, pc, ret, gra = gate.run(gc, memory, gp, a0, ra)
    trace = [(op, addr, 1, value) for op, addr, value in gt]
    if pc != 0xb340 or ret is not None:
        return gm, trace, pc, ret, gra, None
    out = writer.run(wc, gm, a0, gra)
    return out['memory'], trace + out['trace'], out['pc'], ret, out['ra'], out['pc']


def oracle(memory, gp, a0, ra):
    # Formula-level oracle, independent of both modules' run and oracle functions.
    m = dict(memory)
    key, state, flag = ((a0 + 3) & MASK, (gp + 199) & MASK, (gp + 352) & MASK)
    raw, s = m[key], m[state]
    trace = [('read', key, 1, raw), ('read', state, 1, s),
             ('write', flag, 1, int(s == 4))]
    m[flag] = int(s == 4)
    k = raw & 7
    ret = None
    if k == 0 and s == 4:
        m[state] = 0
        trace.append(('write', state, 1, 0))
        ret = 0xb320
    elif k == 5 and s != 4:
        m[state] = (s + 1) & 255
        trace.append(('write', state, 1, m[state]))
        ret = 0xb334
    elif k == 5 or (k != 0 and not (k == 4 and s == 4)):
        ret = 0xb370
    if ret is not None:
        return m, trace, ra & ~1, ret, ra, None
    src = [(a0 + i) & MASK for i in (6, 7, 8)]
    x, y, z = [m[q] for q in src]
    trace.extend(('read', q, 1, m[q]) for q in src)
    value = x // 64 + y * 4 + (z % 2) * 1024
    old = m[writer.DEST] + 256 * m[writer.DEST + 1]
    trace.append(('read', writer.DEST, 2, old))
    if old == value:
        end = ra & ~1
    else:
        trace.append(('write', writer.DEST, 2, value))
        m[writer.DEST], m[writer.DEST + 1] = value & 255, value >> 8
        end = 0x13c4e
    return m, trace, end, None, ra, end


def fixture(a0, gp, key, state, sources, old):
    # Reject conflicting preloads rather than silently overwrite an alias.
    m = {}
    def put(addr, value):
        addr &= MASK
        if addr in m and m[addr] != value:
            raise ValueError('conflicting preload')
        m[addr] = value
    put(a0 + 3, key); put(gp + 199, state)
    for i, value in zip((6, 7, 8), sources): put(a0 + i, value)
    put(writer.DEST, old & 255); put(writer.DEST + 1, old >> 8)
    return m


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = gate.BIN.read_bytes()
        cls.gc, cls.wc = gate.inspect(data), writer.inspect(data)
        for module in (gate, writer):
            for bad in (data[:-1], data[:-1] + bytes([data[-1] ^ 1])):
                try:
                    module.inspect(bad)
                except ValueError:
                    pass
                else:
                    raise AssertionError('identity pin not enforced')

    def check_case(self, m, gp, a0, ra=0x1235):
        before = dict(m)
        actual = compose(self.gc, self.wc, m, gp, a0, ra)
        self.assertEqual(actual, oracle(m, gp, a0, ra))
        self.assertEqual(m, before)
        return actual

    def test_alias_counterexamples_and_same_pointer_controls(self):
        a0 = 0x1000
        for i in (6, 7, 8):
            gp = (a0 + i - 352) & MASK
            control_gp = 0x3000
            for state in (3, 4):
                sources = [0xc0, 0x55, 1 if state == 3 else 0]
                initial = sources[i - 6]
                # key 0/state 3 and key 4/state 4 both reach the writer.
                key = 0 if state == 3 else 4
                alias = fixture(a0, gp, key, state, sources, 0xffff)
                control = fixture(a0, control_gp, key, state, sources, 0xffff)
                with self.subTest(offset=i, state=state):
                    self.assertEqual(alias[a0+i], initial)
                    aa = self.check_case(alias, gp, a0)
                    cc = self.check_case(control, control_gp, a0)
                    self.assertEqual(aa[1][3 + i - 6], ('read', a0+i, 1, int(state == 4)))
                    self.assertEqual(cc[1][3 + i - 6], ('read', a0+i, 1, initial))
                    av = aa[0][writer.DEST] + 256 * aa[0][writer.DEST+1]
                    cv = cc[0][writer.DEST] + 256 * cc[0][writer.DEST+1]
                    self.assertNotEqual(av, cv)

    def test_gate_endpoints_and_writer_branches(self):
        a0, gp = 0x1000, 0x3000
        for k in range(8):
            for state in (0, 3, 4, 255):
                for old in (0x407, 0):
                    m = fixture(a0, gp, k, state, (0xc0, 1, 1), old)
                    with self.subTest(k=k, state=state, old=old):
                        result = self.check_case(m, gp, a0, 0xffffffff)
                        reaches = (k == 0 and state != 4) or (k == 4 and state == 4)
                        self.assertEqual(result[5] is not None, reaches)
                        if reaches:
                            self.assertEqual(result[2], 0xfffffffe if old == 0x407 else 0x13c4e)
                        else:
                            self.assertEqual(result[2], 0xfffffffe)
                            self.assertFalse(any(e[1] == writer.DEST for e in result[1]))

    def test_wrap_and_missing_reads(self):
        for a0, gp in ((0xfffffff9, 0xffffff00), (0xffffffff, 0xffffff50),
                       (0xfffffff8, 0xfffffea1)):
            m = fixture(a0, gp, 0, 3, (0xc0, 1, 1), 0)
            with self.subTest(a0=hex(a0), gp=hex(gp)):
                self.check_case(m, gp, a0, 1)
                for q in ((a0+3)&MASK, (gp+199)&MASK, (a0+6)&MASK,
                          (a0+7)&MASK, (a0+8)&MASK, writer.DEST, writer.DEST+1):
                    missing = dict(m); del missing[q]
                    with self.assertRaises(KeyError): compose(self.gc, self.wc, missing, gp, a0, 1)
        # Rejected gate does not need writer bytes at all.
        m = {0x1003: 1, 0x3000+199: 3}
        self.assertIsNone(self.check_case(m, 0x3000, 0x1000)[5])


if __name__ == '__main__':
    unittest.main()
