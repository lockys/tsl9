import hashlib
import unittest

import model


class ResponseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = model.BIN.read_bytes()

    def setUp(self):
        self.regs = dict(sp=0x1000, s3=0x2000, a0=1, a1=2, a2=3, a4=4, a5=5, ra=6)
        self.mem = {0x100e: 85, 0x204c: 0x35, 0x204d: 0x12, 0x204e: 0, 0x204f: 0}

    def test_pinned_window(self):
        self.assertEqual(hashlib.sha256(self.image).hexdigest(), model.SHA256)
        self.assertEqual(self.image[model.START-model.BASE:model.END-model.BASE], model.SELECTED)
        model.verify(self.image)

    def test_reject_no_call_or_stores(self):
        self.mem[0x100e] = 84
        def forbidden(*args):
            self.fail('provider called on rejection')
        out = model.run(self.image, self.regs, self.mem, forbidden)
        self.assertEqual(out['pc'], 0x12cee)
        self.assertEqual(out['writes'], [])
        self.assertIsNone(out['provider_call'])
        self.assertEqual(out['registers']['a4'], 84)
        self.assertEqual(out['registers']['a5'], 85)
        self.assertEqual(out['memory'], self.mem)

    def test_accept_and_ordered_writes(self):
        def provider(regs, mem):
            self.assertEqual((regs['a0'], regs['a1'], regs['a2'], regs['ra']), (0x1014, 0x1008, 12, 0x12d64))
            mem[0x101a] = 99
            mem[0x101f] = 88
        out = model.run(self.image, self.regs, self.mem, provider)
        self.assertEqual(out['provider_call']['target'], 0x1234)
        self.assertEqual(out['pc'], 0x12a08)
        self.assertEqual(out['registers']['ra'], 0x12d76)
        self.assertEqual(out['writes'], [(0x12d6a, 0x101a, 86), (0x12d6e, 0x101f, 0)])
        self.assertEqual((out['memory'][0x101a], out['memory'][0x101f]), (86, 0))
        self.assertNotIn(0x101a, self.mem)

    def test_post_call_sp_and_arguments(self):
        def provider(regs, mem):
            regs.update(sp=0x3000, a1=0xabcdef01, a2=0x12345678)
            mem[0x301a] = 17
            mem[0x301f] = 18
            mem[0x100e] = 7
        out = model.run(self.image, self.regs, self.mem, provider)
        self.assertEqual(out['writes'], [(0x12d6a, 0x301a, 86), (0x12d6e, 0x301f, 0)])
        self.assertEqual((out['registers']['a0'], out['registers']['a1'], out['registers']['a2']), (0x3014, 0xabcdef01, 0x12345678))
        self.assertEqual(out['memory'][0x100e], 7)
        self.assertNotIn(0x101a, out['memory'])

    def test_invalid_provider_state(self):
        def remove_required(r, m):
            del r['s3']
        def bad_register(r, m):
            r['extra'] = -1
        def bad_overwritten_register(r, m):
            r['a5'] = 0x100000000
        def bad_address(r, m):
            m[0x100000000] = 1
        def bad_byte(r, m):
            m[0x101a] = 256
        for callback, message in ((remove_required, 'missing register'),
                                  (bad_register, 'unsigned 32-bit'),
                                  (bad_overwritten_register, 'unsigned 32-bit'),
                                  (bad_address, 'unsigned 32-bit'),
                                  (bad_byte, 'memory values must be bytes')):
            with self.subTest(callback=callback.__name__):
                with self.assertRaisesRegex(ValueError, message):
                    model.run(self.image, self.regs, self.mem, callback)

    def test_callback_validation_and_untouched_registers(self):
        required = ('sp', 's3', 'a0', 'a1', 'a2', 'a4', 'a5', 'ra')
        for name in required:
            for invalid in (-1, 0x100000000, 'not an integer'):
                with self.subTest(register=name, invalid=invalid):
                    def bad_register(regs, mem):
                        regs[name] = invalid
                    with self.assertRaisesRegex(ValueError, 'unsigned 32-bit'):
                        model.run(self.image, self.regs, self.mem, bad_register)
        for address, value in (('invalid', 1), (0x7000, 'invalid'), (0x7000, 256)):
            with self.subTest(address=address, value=value):
                def bad_memory(regs, mem):
                    mem[address] = value
                with self.assertRaises(ValueError):
                    model.run(self.image, self.regs, self.mem, bad_memory)

        regs = dict(self.regs, s4=0x11223344)
        def valid_provider(regs, mem):
            regs.update(s3=0xabcdef12, s4=0x55667788, ra=0x87654321)
            mem[0x7000] = 0x81
        out = model.run(self.image, regs, self.mem, valid_provider)
        self.assertEqual(out['registers']['s3'], 0xabcdef12)
        self.assertEqual(out['registers']['s4'], 0x55667788)
        self.assertEqual(out['registers']['ra'], 0x12d76)  # JAL overwrites callback ra
        self.assertEqual(out['memory'][0x7000], 0x81)

    def test_wrapping_addresses_and_high_targets(self):
        for target in (0xfffffffe, 0xffffffff):
            with self.subTest(target=target):
                regs = dict(self.regs, sp=0xfffffff4, s3=0xffffffb1, extra=0x12345678)
                mem = {2: 85, 0xfffffffd: target & 255, 0xfffffffe: (target >> 8) & 255,
                       0xffffffff: (target >> 16) & 255, 0: (target >> 24) & 255}
                out = model.run(self.image, regs, mem, lambda *_: None)
                self.assertEqual(out['provider_call']['target'], 0xfffffffe)
                self.assertEqual(out['writes'], [(0x12d6a, 14, 86), (0x12d6e, 19, 0)])
                self.assertEqual(out['registers'], dict(regs, a4=85, a5=86, a0=8,
                                                       a1=0xfffffffc, a2=12, ra=0x12d76))

    def test_missing_each_read_byte(self):
        for addr in (0x100e, 0x204c, 0x204d, 0x204e, 0x204f):
            with self.subTest(addr=addr):
                mem = dict(self.mem)
                del mem[addr]
                with self.assertRaisesRegex(ValueError, 'unmapped memory read'):
                    model.run(self.image, self.regs, mem, lambda *_: self.fail('provider called'))

    def test_mutations_and_unmapped_read(self):
        for pc in (0x12d4c, 0x12d54, 0x12d62, 0x12d6a, 0x12d6e, 0x12d72):
            with self.subTest(pc=pc):
                data = bytearray(self.image)
                data[pc-model.BASE] ^= 1
                with self.assertRaisesRegex(ValueError, 'SHA-256'):
                    model.verify(data)
                with self.assertRaisesRegex(ValueError, 'instruction bytes'):
                    model.verify(data, hashlib.sha256(data).hexdigest())
        del self.mem[0x204f]
        with self.assertRaisesRegex(ValueError, 'unmapped'):
            model.run(self.image, self.regs, self.mem, lambda *_: None)


if __name__ == '__main__':
    unittest.main()
