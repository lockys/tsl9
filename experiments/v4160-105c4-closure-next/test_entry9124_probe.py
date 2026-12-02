import hashlib
import unittest
import entry9124_probe as p


class EntryProbeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = p.image()

    def regs(self, sp=0x20001000):
        r = [0] * 32
        r[1], r[2], r[10:14] = 0x10866, sp, [0x107c0, 0, 2000, 0]
        r[8], r[9], r[18], r[19], r[20] = 0x11, 0x22, 0x33, 0x44, 0x55
        return r

    def memory(self, sp):
        m = {((sp - 32 + i) & p.MASK): 0xaa for i in range(32)}
        for i in range(15 * 12): m.setdefault(0x2000be08 + i, 0)
        return m

    def putword(self, m, addr, value):
        for i in range(4): m[(addr + i) & p.MASK] = (value >> (8 * i)) & 255

    def test_entry_and_order(self):
        r = self.regs()
        out = p.run(self.raw, r, self.memory(r[2]))
        self.assertEqual(out['pc'], 0x9206)
        self.assertEqual(out['boundary'], 'not-found')
        expected = [(0x9126, 'write', r[2]-16, 4, r[18]),
                    (0x9128, 'write', r[2]-4, 4, r[1]),
                    (0x912a, 'write', r[2]-8, 4, r[8]),
                    (0x912c, 'write', r[2]-12, 4, r[9]),
                    (0x912e, 'write', r[2]-20, 4, r[19]),
                    (0x9130, 'write', r[2]-24, 4, r[20])]
        self.assertEqual(out['events'][:6], expected)
        for _, _, addr, _, value in expected:
            self.assertEqual(bytes(out['memory'][(addr+i) & p.MASK] for i in range(4)), value.to_bytes(4, 'little'))
        self.assertEqual([x[2] for x in out['events'][6:]], [0x2000be0c + 12*i for i in range(15)])
        self.assertEqual(out['registers'][18], 0x2000be08)
        self.assertEqual(out['registers'][14], 0x2000be08 + 15*12)
        self.assertEqual(out['registers'][19], 2000)
        self.assertEqual(out['registers'][8], 0)
        self.assertEqual(out['registers'][13], 15)

    def test_wrap_and_store_alias(self):
        r = self.regs(0x10)
        r[18] = 0x12345678
        m = self.memory(r[2])
        out = p.run(self.raw, r, m)
        self.assertEqual(out['registers'][2], 0xfffffff0)
        self.assertEqual(out['events'][:6], [(0x9126, 'write', 0, 4, 0x12345678),
                         (0x9128, 'write', 12, 4, 0x10866),
                         (0x912a, 'write', 8, 4, 0x11),
                         (0x912c, 'write', 4, 4, 0x22),
                         (0x912e, 'write', 0xfffffffc, 4, 0x44),
                         (0x9130, 'write', 0xfffffff8, 4, 0x55)])
        for _, _, addr, _, value in out['events'][:6]:
            self.assertEqual(bytes(out['memory'][(addr+i) & p.MASK] for i in range(4)), value.to_bytes(4, 'little'))
        self.assertEqual(m[0], 0xaa)  # input snapshot is not modified
        # Alias table with stack: writes are visible in the returned shared byte map.
        r = self.regs(0x2000be18)
        out = p.run(self.raw, r, self.memory(r[2]))
        self.assertEqual(out['events'][0][2], 0x2000be08)
        self.assertEqual(out['memory'][0x2000be08], 0x33)

    def test_operand_mutations_and_rejections(self):
        raw = bytearray(self.raw)
        off = 0x918c - 0x8000
        w = int.from_bytes(raw[off:off+4], 'little')
        w = (w & 0x000fffff) | (0x123 << 20)
        raw[off:off+4] = w.to_bytes(4, 'little')
        self.assertEqual(p.decode(raw, 0x918c)[3], 0x123)
        with self.assertRaises(ValueError): p.run(raw, self.regs(), self.memory(0x20001000))
        raw[off:off+4] = b'\x7f\x00\x00\x00'
        with self.assertRaisesRegex(ValueError, '^unsupported encoding$'): p.decode(raw, 0x918c)
        with self.assertRaises(ValueError): p.run(self.raw, self.regs(), {})
        with self.assertRaises(ValueError): p.decode(self.raw, 0x919d)

    def test_match_each_slot_and_first_match(self):
        for slot in range(15):
            with self.subTest(slot=slot):
                r = self.regs()
                m = self.memory(r[2])
                self.putword(m, 0x2000be0c + slot * 12, 0x107c0)
                if slot < 14:
                    self.putword(m, 0x2000be0c + (slot + 1) * 12, 0x107c0)
                out = p.run(self.raw, r, m)
                self.assertEqual(out['boundary'], 'match')
                self.assertEqual(out['registers'][9], slot)
                reads = [e for e in out['events'] if e[1] == 'read']
                self.assertEqual(len(reads), slot + 1)
                self.assertEqual(reads[-1][2:], (0x2000be0c + slot * 12, 4, 0x107c0))

    def test_scan_alias_store_changes_later_read(self):
        r = self.regs(0x2000be18)
        r[1] = 0x10866
        m = self.memory(r[2])
        self.putword(m, 0x2000be0c, 0x107c0)
        # Prologue's s1 store overwrites slot 0's pre-existing match.
        out = p.run(self.raw, r, m)
        self.assertEqual(out['boundary'], 'not-found')
        self.assertEqual([e for e in out['events'] if e[1] == 'read'][0][4], r[9])

    def test_branch_and_load_mutations(self):
        raw = bytearray(self.raw)
        off = 0x919e - 0x8000
        w = int.from_bytes(raw[off:off+4], 'little')
        raw[off:off+4] = ((w & ~(31 << 20)) | (11 << 20)).to_bytes(4, 'little')
        self.assertEqual(p.decode(raw, 0x919e)[2], 11)
        off = 0x919c - 0x8000
        h = int.from_bytes(raw[off:off+2], 'little')
        raw[off:off+2] = (h ^ (1 << 6)).to_bytes(2, 'little')
        self.assertEqual(p.decode(raw, 0x919c)[3], 0)

    def test_provider_match_old_nonzero(self):
        for slot in (0, 7, 14):
            with self.subTest(slot=slot):
                r = self.regs()
                m = self.memory(r[2])
                self.putword(m, 0x2000be0c + slot*12, 0x107c0)
                self.putword(m, 0x2000be10 + slot*12, 0xabcdef01)
                self.putword(m, 0x40068, 0x12345679)
                out = p.run(self.raw, r, m, follow=True)
                self.assertEqual((out['pc'], out['boundary'], out['target']), (0x91b4, 'provider', 0x12345678))
                self.assertEqual(out['instruction'], ('jalr', 1, 15, 0, 2))
                self.assertEqual(out['registers'][10:14], [0xabcdef01, 0, 0x107c0, 15])
                self.assertEqual(out['registers'][1], 0x10866)
                self.assertEqual(out['events'][-2:], [(0x91aa, 'read', 0x2000be10 + slot*12, 4, 0xabcdef01), (0x91b2, 'read', 0x40068, 4, 0x12345679)])
                self.assertEqual(len([e for e in out['events'] if e[1] == 'write']), 6)

    def assert_match_zero_arguments(self, out, slot, byte):
        self.assertEqual(out['registers'][10:14], [byte, 1 << slot, 3200, 15],
                         'zero-match provider arguments')

    def test_match_zero_to_provider_and_order(self):
        for slot in range(15):
            with self.subTest(slot=slot):
                r = self.regs(); r[3] = 0x20002000
                m = self.memory(r[2]); base = 0x2000be08 + 12*slot
                self.putword(m, base+4, 0x107c0)
                m[base] = 0x78; m[0x200020a6] = 0x53
                self.putword(m, 0x40058, 0x12345679)
                out = p.run(self.raw, r, m, follow=True)
                self.assertEqual((out['pc'], out['boundary'], out['target']), (0x922e, 'provider', 0x12345678))
                self.assert_match_zero_arguments(out, slot, 0x53)
                self.assertEqual(out['registers'][1], 0x10866)
                self.assertEqual(out['events'][-5:], [(0x91aa, 'read', base+8, 4, 0),
                    (0x91be, 'read', 0x200020a6, 1, 0x53), (0x91c8, 'write', base, 1, 0),
                    (0x91cc, 'write', base+8, 4, 0), (0x922c, 'read', 0x40058, 4, 0x12345679)])
                self.assertEqual([pc for pc, _ in out['trace'] if 0x91b6 <= pc <= 0x91cc],
                                 [0x91b6, 0x91b8, 0x91bc, 0x91be, 0x91c2, 0x91c6, 0x91c8, 0x91cc])

    def test_match_zero_gp_alias_read_before_write(self):
        r = self.regs(); r[3] = 0x2000be08 - 166
        m = self.memory(r[2]); m[0x2000be08] = 0x77
        self.putword(m, 0x2000be0c, 0x107c0); self.putword(m, 0x40058, 0x11111111)
        out = p.run(self.raw, r, m, follow=True)
        self.assertEqual(out['registers'][10], 0x77)
        self.assertEqual(out['events'][-4:-1], [(0x91be, 'read', 0x2000be08, 1, 0x77),
                         (0x91c8, 'write', 0x2000be08, 1, 0), (0x91cc, 'write', 0x2000be10, 4, 0)])
        self.assertEqual(out['memory'][0x2000be08], 0)

    def test_match_zero_stack_alias_and_provider_alias(self):
        base = 0x2000be08
        r = self.regs(base + 24); r[18] = 0; r[19] = 0x107c0; r[3] = base - 166
        m = self.memory(r[2]); self.putword(m, 0x40058, 0x1021)
        out = p.run(self.raw, r, m, True)
        self.assertEqual((out['pc'], out['target'], out['registers'][10]), (0x922e, 0x1020, 0x55))
        self.assertIn((0x912e, 'write', base+4, 4, 0x107c0), out['events'])
        self.assertIn((0x9126, 'write', base+8, 4, 0), out['events'])
        self.assertIn((0x91be, 'read', base, 1, 0x55), out['events'])
        r = self.regs(0x40070); r[20] = 0x12345679; r[3] = 0x20002000
        m = self.memory(r[2]); self.putword(m, base+4, 0x107c0); m[0x200020a6] = 3
        out = p.run(self.raw, r, m, True)
        self.assertEqual(out['target'], 0x12345678)
        self.assertIn((0x9130, 'write', 0x40058, 4, 0x12345679), out['events'])
        self.assertEqual(out['events'][-1], (0x922c, 'read', 0x40058, 4, 0x12345679))

    def test_match_zero_mutants_and_errors(self):
        r = self.regs(); r[3] = 0x20002000
        m = self.memory(r[2]); self.putword(m, 0x2000be0c, 0x107c0)
        m[0x200020a6] = 0x42; self.putword(m, 0x40058, 0x12345679)
        raw = bytearray(self.raw); off = 0x91bc - 0x8000
        raw[off:off+2] = (0x4589).to_bytes(2, 'little')  # c.li a1,2
        self.assertEqual(p.decode(raw, 0x91bc), ('addi', 11, 0, 2, 2))
        with self.assertRaisesRegex(ValueError, '^image identity$'): p.run(raw, r, m, True)
        self.assert_match_zero_arguments(p.run(self.raw, r, m, True), 0, 0x42)
        out = p._execute(raw, r, m, hashlib.sha256(raw).hexdigest(), True)
        self.assertEqual(out['registers'][11], 2)
        with self.assertRaisesRegex(AssertionError, 'zero-match provider arguments'):
            self.assert_match_zero_arguments(out, 0, 0x42)
        raw = bytearray(self.raw); off = 0x91be - 0x8000
        raw[off:off+4] = b'\x7f\x00\x00\x00'
        with self.assertRaisesRegex(ValueError, '^unsupported encoding$'):
            p._execute(raw, r, m, hashlib.sha256(raw).hexdigest(), True)
        del m[0x200020a6]
        with self.assertRaisesRegex(ValueError, '^unmapped load$'): p.run(self.raw, r, m, True)

    def test_empty_slot_to_provider(self):
        for slot in (0, 7, 14):
            with self.subTest(slot=slot):
                r = self.regs(); r[3] = 0x20002000
                m = self.memory(r[2])
                for i in range(slot): self.putword(m, 0x2000be0c + 12*i, 0x80+i)
                m[0x200020a6] = 0x42
                self.putword(m, 0x40058, 0x12345679)
                out = p.run(self.raw, r, m, follow=True)
                self.assertEqual((out['pc'], out['boundary'], out['target']), (0x922e, 'provider', 0x12345678))
                self.assertEqual(out['registers'][10:14], [0x42, 1 << slot, 3200, 15])
                writes = [e for e in out['events'] if e[1] == 'write'][6:]
                base = 0x2000be08 + slot*12
                self.assertEqual(writes, [(0x921c, 'write', base+4, 4, 0x107c0), (0x921e, 'write', base, 1, 0), (0x9222, 'write', base+8, 4, 0)])
                self.assertEqual(out['events'][-1], (0x922c, 'read', 0x40058, 4, 0x12345679))
                self.assertEqual(out['registers'][1], 0x10866)

    def test_empty_slot_gp_alias_reads_after_write(self):
        r = self.regs(); r[3] = 0x2000be08 - 166
        m = self.memory(r[2]); m[0x2000be08] = 0x77
        self.putword(m, 0x40058, 0x12345678)
        out = p.run(self.raw, r, m, follow=True)
        self.assertEqual(out['registers'][10], 0)
        self.assertIn((0x9226, 'read', 0x2000be08, 1, 0), out['events'])
        self.assertLess(out['events'].index((0x921e, 'write', 0x2000be08, 1, 0)), out['events'].index((0x9226, 'read', 0x2000be08, 1, 0)))

    def test_image_data_read_and_rom_write_rejection(self):
        r = self.regs(); r[3] = 0x1071a
        m = self.memory(r[2]); self.putword(m, 0x40058, 0x12345678)
        out = p.run(self.raw, r, m, follow=True)
        byte = self.raw[0x107c0 - 0x8000]
        self.assertEqual(out['registers'][10], byte)
        self.assertIn((0x9226, 'read', 0x107c0, 1, byte), out['events'])
        self.assertNotIn(0x107c0, out['memory'])
        r = self.regs(0x10800)
        with self.assertRaisesRegex(ValueError, '^ROM write$'):
            p.run(self.raw, r, {})
        with self.assertRaisesRegex(ValueError, '^memory$'):
            p.run(self.raw, self.regs(), {0x107c0: 0})

    def test_rehashed_unsupported_executes_to_instruction(self):
        raw = bytearray(self.raw)
        off = 0x919e - 0x8000
        raw[off:off+4] = b'\x7f\x00\x00\x00'
        r = self.regs(); m = self.memory(r[2])
        with self.assertRaisesRegex(ValueError, '^image identity$'):
            p.run(raw, r, m)
        with self.assertRaisesRegex(ValueError, '^unsupported encoding$'):
            p._execute(raw, r, m, hashlib.sha256(raw).hexdigest(), follow=True)

    def test_full_table_return(self):
        r = self.regs(); m = self.memory(r[2])
        for i in range(15): self.putword(m, 0x2000be0c + i*12, i+1)
        out = p.run(self.raw, r, m, follow=True)
        self.assertEqual((out['pc'], out['boundary'], out['target']), (0x9242, 'return', 0x10866))
        self.assertEqual(out['registers'][10], 1)
        self.assertEqual(out['registers'][2], r[2])
        self.assertEqual([e[2] for e in out['events'] if e[0] == 0x920a], [0x2000be0c + 12*i for i in range(15)])
        self.assertEqual(len([e for e in out['events'] if e[1] == 'write']), 6)

    def test_rehashed_mutation_changes_execution(self):
        raw = bytearray(self.raw)
        off = 0x919a - 0x8000
        h = int.from_bytes(raw[off:off+2], 'little')
        raw[off:off+2] = (h ^ (1 << 2)).to_bytes(2, 'little')
        self.assertEqual(p.decode(raw, 0x919a)[3], 14)
        r = self.regs()
        m = self.memory(r[2])
        self.putword(m, 0x2000be0c + 14 * 12, 0x107c0)
        original = p.run(self.raw, r, m)
        with self.assertRaisesRegex(ValueError, 'image identity'):
            p.run(raw, r, m)
        changed = p._execute(raw, r, m, hashlib.sha256(raw).hexdigest())
        self.assertEqual(original['boundary'], 'match')
        self.assertEqual(changed['boundary'], 'not-found')
        self.assertEqual(len([e for e in changed['events'] if e[1] == 'read']), 14)


if __name__ == '__main__': unittest.main()
