import unittest
from model import run

class Tests(unittest.TestCase):
    def setUp(self):
        self.state = bytearray(25)
        self.state[0] = 7
        self.state[4:8] = (0x12345678).to_bytes(4, 'little')
        self.records = [bytearray([i, 200-i, 0, 0, 0, 0]) for i in range(42)]
        self.events = []
    def get(self, i, state):
        self.events.append(('read', i))
        return self.records[i]
    def send(self, value, state):
        self.events.append(('send', value))
        return 123
    def reset(self, state):
        self.events.append(('reset', state[1], state[24]))
    def slot(self, a, b, c, state):
        self.events.append(('slot', a, b, c))
        return 0xabcdef01
    def invoke(self):
        return run(self.state, self.get, self.send, self.reset, self.slot)
    def match(self, i):
        self.records[i][2:6] = self.state[4:8]
    def test_zero_word(self):
        self.state[4:8] = bytes(4)
        self.state[1] = 1
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(self.events, [])
    def test_flag_all_values(self):
        for flag in range(1, 256):
            self.setUp()
            self.state[1] = flag
            self.state[10] = 99
            self.state[24] = 88
            self.assertEqual(self.invoke(), 0xabcdef01)
            self.assertEqual(self.events, [('reset', 0, 0), ('slot', 7, 8, 32)])
            self.assertEqual(self.state[10], 99)
    def test_no_match(self):
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(self.events, [('read', i) for i in range(42)])
    def test_every_position_and_selector(self):
        for i in range(42):
            for selector in (0, 1, 255):
                self.setUp()
                self.state[10] = selector
                self.match(i)
                self.assertEqual(self.invoke(), 0xabcdef01)
                self.assertEqual([e for e in self.events if e[0] == 'send'], [('send', (200-i if selector else i))])
                self.assertEqual([e for e in self.events if e[0] == 'slot'], [('slot', 7, 16, 160)])
                self.assertEqual(len([e for e in self.events if e[0] == 'read']), 42)
    def test_all_matches_not_first_only(self):
        for i in range(42): self.match(i)
        self.assertEqual(self.invoke(), 0xabcdef01)
        self.assertEqual([e[1] for e in self.events if e[0] == 'send'], list(range(42)))
    def test_key_loaded_before_record_read(self):
        self.match(0)
        def get(i, state):
            if i == 0:
                state[4:8] = (42).to_bytes(4, 'little')
            return self.records[i]
        self.assertEqual(run(self.state, get, self.send, self.reset, self.slot), 0xabcdef01)
        self.assertEqual([e for e in self.events if e[0] == 'send'], [('send', 0)])

    def test_hook_changes_next_key_and_selector(self):
        self.match(0)
        self.records[1][2:6] = (42).to_bytes(4, 'little')
        def slot(a, b, c, state):
            self.events.append(('slot', a, b, c))
            state[4:8] = (42).to_bytes(4, 'little')
            state[10] = 1
            return 17
        self.assertEqual(run(self.state, self.get, self.send, self.reset, slot), 17)
        self.assertEqual([e for e in self.events if e[0] == 'send'], [('send', 0), ('send', 199)])

if __name__ == '__main__': unittest.main()
