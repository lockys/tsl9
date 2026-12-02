import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('rf_flow', ROOT / 'scripts/verify-rf-tx-handler-flow.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class HandlerFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = m.APP.read_bytes()

    def test_source_and_each_window_byte(self):
        m.verify(self.app)
        for address, encoded in m.WINDOWS.items():
            for i in range(len(bytes.fromhex(encoded))):
                data = bytearray(self.app)
                data[address - 0x8000 + i] ^= 1
                with self.assertRaises(ValueError):
                    m.check_windows(data)
        with self.assertRaises(ValueError):
            m.verify(self.app[:-1])
        data = bytearray(self.app)
        data[0] ^= 1
        m.check_windows(data)
        with self.assertRaises(ValueError):
            m.verify(data)

    def test_conditional_retry_sequence(self):
        route = m.retry_route
        self.assertEqual(route(17, 0, None, 4, 5, 2), ('event1', 1))
        self.assertEqual(route(18, 0, None, 4, 5, 1), ('completion', 0))
        self.assertEqual(route(17, 0, None, 4, 5, 0), ('event1', 255))
        self.assertEqual(route(2, 1, None, 4, 5, 2), ('event1', 1))
        self.assertEqual(route(2, 0, bytes([0, 2, 4, 5]), 4, 5, 2), ('completion', 2))
        for packet in (bytes([0, 3, 4, 5]), bytes([0, 2, 3, 5]), bytes([0, 2, 4, 3])):
            self.assertEqual(route(2, 0, packet, 4, 5, 2), ('event1', 1))
        for status in (0, 1, 3, 16, 19):
            self.assertEqual(route(status, 0, None, 4, 5, 2), ('return', 2))
        self.assertEqual(route(273, 0, None, 4, 5, 2), ('event1', 1))
        with self.assertRaises(ValueError):
            route(2, 0, b'123', 4, 5, 2)
        self.assertEqual(m.handler(1), ('0x171de then 0xa2ee', 0))
        self.assertEqual(m.handler(2), ('0x13d48', 0))
        self.assertEqual(m.handler(3), ('0x171de then 0xa2ee', 2))

    def test_retry_packet_safety_and_counter_boundaries(self):
        route = m.retry_route
        # Reject before inspecting even a mismatching prefix: this is a host
        # precondition, not an assertion that the APP has a length guard.
        for length in range(4):
            for fill in (0, 2):
                with self.subTest(length=length, fill=fill):
                    with self.assertRaises(ValueError):
                        route(2, 0, bytes([fill] * length), 4, 5, 0)
        with self.assertRaises(ValueError):
            route(2, 0, None, 4, 5, 0)
        for status, a1, packet in (
            (2, 1, None), (2, 0, b'\x00\x03\x04\x05'),
            (2, 0, b'\x00\x02\x03\x05'), (2, 0, b'\x00\x02\x04\x03'),
            (17, 0, None), (18, 0, None), (273, 0, None),
        ):
            with self.subTest(status=status, a1=a1, packet=packet):
                self.assertEqual(route(status, a1, packet, 4, 5, 0), ('event1', 255))
                self.assertEqual(route(status, a1, packet, 4, 5, 1), ('completion', 0))
        for status in range(256):
            if status == 2:
                continue
            expected = ('event1', 1) if status in (17, 18) else ('return', 2)
            self.assertEqual(route(status, 0, None, 4, 5, 2), expected)
        # Matching packets and non-retry statuses do not decrement.
        for counter in (0, 1):
            self.assertEqual(route(2, 0, b'\x00\x02\x04\x05', 4, 5, counter),
                             ('completion', counter))
            self.assertEqual(route(1, 0, None, 4, 5, counter), ('return', counter))

    def test_exhaustive_priority_and_return(self):
        for events in range(65536):
            name, result = m.handler(events)
            if events & 1:
                self.assertEqual((name, result), ('0x171de then 0xa2ee', events ^ 1))
            elif events & 2:
                self.assertEqual((name, result), ('0x13d48', events ^ 2))
            else:
                self.assertEqual((name, result), ('none', 0))
        self.assertEqual(m.handler(3)[1], 2)
        for invalid in (-1, 65536):
            with self.assertRaises(ValueError):
                m.handler(invalid)


if __name__ == '__main__':
    unittest.main()
