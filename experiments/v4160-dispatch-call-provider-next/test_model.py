import unittest
import model


class CallProvider(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = model.IMAGE.read_bytes()

    def test_normal_return_can_modify_s0_and_shared_memory(self):
        regs = list(range(32))
        memory = {0x2001: 1, 0x3001: 0}
        seen = []
        def provider(r, mem, target):
            seen.append((target, r[1], r[8], dict(mem)))
            r[8] = 0x3000
            mem[0x3001] = 0x56
            return 0x14bac
        pc = model.run(self.image, regs, memory, provider)
        self.assertEqual(pc, 0x14bac)
        self.assertEqual(seen, [(0x17b92, 0x14bac, 8, {0x2001: 1, 0x3001: 0})])
        self.assertEqual((regs[8], memory[regs[8] + 1]), (0x3000, 0x56))
        self.assertEqual(regs[:8], [0, 0x14bac, 2, 3, 4, 5, 6, 7])

    def test_alternate_return_and_nonreturn_are_not_fallthrough(self):
        for next_pc in (0x1234, None):
            regs = [0] * 32
            def provider(r, _mem, _target):
                r[1] = 0xdeadbeef
                return next_pc
            self.assertEqual(model.run(self.image, regs, {}, provider), next_pc)
            self.assertEqual(regs[1], 0xdeadbeef)

    def test_preconditions_do_not_call_provider_or_modify_state(self):
        called = []
        def provider(*args):
            called.append(args)
            return None
        for invalid in ([0] * 31, [1] + [0] * 31,
                        [0] * 31 + [True], [0] * 31 + [0x100000000]):
            regs, memory = invalid[:], {3: 7}
            with self.subTest(regs=invalid):
                with self.assertRaisesRegex(ValueError, 'invalid registers'):
                    model.run(self.image, regs, memory, provider)
                self.assertEqual(regs, invalid)
                self.assertEqual(memory, {3: 7})
        regs = [0] * 32
        with self.assertRaisesRegex(ValueError, 'provider must be callable'):
            model.run(self.image, regs, {}, None)
        self.assertEqual(regs, [0] * 32)
        self.assertEqual(called, [])

    def test_invalid_provider_return_keeps_partial_side_effects(self):
        for next_pc in (True, -1, 0x100000000):
            regs, memory = [0] * 32, {}
            def provider(r, mem, _target):
                r[8] = 9
                mem[4] = 11
                return next_pc
            with self.subTest(next_pc=next_pc):
                with self.assertRaisesRegex(ValueError, 'invalid provider next PC'):
                    model.run(self.image, regs, memory, provider)
                self.assertEqual((regs[1], regs[8], memory), (0x14bac, 9, {4: 11}))

    def test_invalid_inputs_and_partial_side_effects(self):
        bad_image = bytearray(self.image)
        bad_image[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'image hash'):
            model.run(bad_image, [0] * 32, {}, lambda *_: 0)
        with self.assertRaisesRegex(ValueError, 'invalid registers'):
            model.run(self.image, [0] * 31, {}, lambda *_: 0)
        regs, memory = [0] * 32, {}
        def provider(r, mem, _target):
            mem[10] = 55
            r[8] = 3
            raise RuntimeError('synthetic fault')
        with self.assertRaisesRegex(RuntimeError, 'synthetic fault'):
            model.run(self.image, regs, memory, provider)
        self.assertEqual((regs[1], regs[8], memory), (0x14bac, 3, {10: 55}))
        def corrupt(r, _mem, _target):
            r[0] = 1
            return 0x14bac
        with self.assertRaisesRegex(ValueError, 'provider produced invalid registers'):
            model.run(self.image, [0] * 32, {}, corrupt)
        with self.assertRaisesRegex(ValueError, 'invalid provider next PC'):
            model.run(self.image, [0] * 32, {}, lambda *_: -1)


if __name__ == '__main__':
    unittest.main()
