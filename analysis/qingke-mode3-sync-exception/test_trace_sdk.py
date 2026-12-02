import unittest
import trace_sdk as t

class TraceTest(unittest.TestCase):
    def setUp(self):
        self.names = ('wch-startup-D8W.S', 'wch-ch32v20x.h', 'wch-core_riscv.h', 'wch-ble-interrupt.c')
        self.sources = [(t.ROOT / n).read_text(encoding='utf-8') for n in self.names]

    def test_original(self):
        t.trace(*self.sources)

    def test_tampered_hash(self):
        data = (t.ROOT / self.names[0]).read_bytes()
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            t.verify_hash(self.names[0], data + b'X')

    def test_slot_five_not_load_cause_five(self):
        self.sources[0] = self.sources[0].replace('.word   Ecall_M_Mode_Handler', '.word   HardFault_Handler', 1)
        with self.assertRaisesRegex(ValueError, 'vector slots'):
            t.trace(*self.sources)

    def test_override_removed(self):
        self.sources[3] = self.sources[3].replace('NVIC_SystemReset();', 'OtherReset();')
        with self.assertRaisesRegex(ValueError, 'example hardfault body'):
            t.trace(*self.sources)

    def test_alias_changed(self):
        self.sources[0] = self.sources[0].replace('HardFault_Handler:\nEcall_M_Mode_Handler:', 'HardFault_Handler:\n nop\nEcall_M_Mode_Handler:')
        with self.assertRaisesRegex(ValueError, 'default aliases'):
            t.trace(*self.sources)

if __name__ == '__main__':
    unittest.main()
