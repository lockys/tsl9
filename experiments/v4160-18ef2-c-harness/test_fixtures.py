"""Static fixture and input checks only; never compiles or runs C."""
import hashlib
import re
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    '../v4160-18ef2-candidate/candidate.c': '5db6dd08f40ee73470fd1475dbb2259dd747fae30450e01fd67b4e81d77c3e37',
    'fixtures.h': 'e8d2938fa4ff581f477f5d29cca0dd4b62c0aa1434e0474c8b4bc1228b6e43c7',
    'harness.c': '2b404560e2bfa89f697291d4081e518acd87515e2d1ff8e41661d358e17c3647',
}
CASES = [('normal', 0x200001ab, 0x20001000, 0x20000100, 201),
         ('wrap', 0x200002ff, 0xfffffff0, 0x20000200, 201),
         ('alias', 0x20000109, 0x200000fc, 0x20000100, 201),
         ('poll', 0x20000355, 0x20002000, 0x20000300, 209)]
EVENT = re.compile(r"\s*\{ '([RW])', UINT32_C\(0x([0-9a-f]{8})\), UINT32_C\(0x([0-9a-f]{8})\) \},")


def check_pin(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError('pin mismatch: ' + str(path))


def check_fixture(text):
    """Consume the entire deliberately narrow fixture grammar, then compare semantics."""
    pos = 0

    def take(pattern):
        nonlocal pos
        match = re.compile(pattern).match(text, pos)
        if not match:
            raise ValueError('invalid fixture syntax at offset %d' % pos)
        pos = match.end()
        return match

    take(r'\s*/\* Fixed independently prepared bus scripts; values are not generated at runtime\. \*/')
    for name, arg, src, dst, count in CASES:
        take(r'\s*static const event ' + name + r'_events\[\] = \{')
        events = []
        while True:
            match = EVENT.match(text, pos)
            if not match:
                break
            pos = match.end()
            events.append((match[1], int(match[2], 16), int(match[3], 16)))
        take(r'\s*\};')
        control, status = 0x40022010, 0x4002200c
        reads = (0x13579bdf, 0x2448ace0, 0xa5b3c4d6) if name == 'poll' else (0x12045678, 0x12055678, 0x12255678)
        expected = [('R', control, reads[0]), ('W', control, reads[0] | 0x10000)]
        expected += [('R', status, v) for v in ([1, 3, 2, 2, 3, 0] if name == 'poll' else [0, 0])]
        for i in range(64):
            value = 0xabc00000 + (0 if name == 'alias' else i)
            expected.extend([('R', (src + i * 4) & 0xffffffff, value),
                             ('W', (dst + i * 4) & 0xffffffff, value)])
            expected.extend(('R', status, v) for v in ([2, 2, 0] if name == 'poll' and i == 3 else [0]))
        expected.extend([('R', control, reads[1]), ('W', control, reads[1] | 0x200000)])
        expected.extend(('R', status, v) for v in ([1, 1, 0] if name == 'poll' else [0]))
        expected.extend([('R', control, reads[2]), ('W', control, reads[2] & 0xfffeffff)])
        if len(events) != count or events != expected:
            raise ValueError('event mismatch: ' + name)

    take(r'\s*static const fixture fixtures\[\] = \{')
    for name, arg, src, dst, count in CASES:
        # The sizeof expression must refer to the same exact event array twice.
        row = (f'    {{ "{name}", UINT32_C(0x{arg:08x}), UINT32_C(0x{src:08x}), '
               f'UINT32_C(0x{dst:08x}), {name}_events, sizeof {name}_events / sizeof {name}_events[0] }},')
        take(r'\s*' + re.escape(row.strip()))
    take(r'\s*\};\s*\Z')


class Fixtures(unittest.TestCase):
    def test_pins(self):
        for path, digest in PINS.items():
            with self.subTest(path=path):
                check_pin(HERE / path, digest)

    def test_fixed_event_semantics(self):
        check_fixture((HERE / 'fixtures.h').read_text(encoding='utf-8'))

    def test_reject_fixture_mutations_without_hash(self):
        text = (HERE / 'fixtures.h').read_text(encoding='utf-8')
        lines = text.splitlines(keepends=True)
        mutations = {
            'value': text.replace('0x12045678', '0x12045679', 1),
            'delete event': ''.join(lines[:2] + lines[3:]),
            'reorder events': ''.join(lines[:2] + [lines[3], lines[2]] + lines[4:]),
            'missing registration': re.sub(r'^    \{ "normal".*\n', '', text, count=1, flags=re.M),
            'wrong array': text.replace('normal_events, sizeof normal_events', 'wrap_events, sizeof normal_events', 1),
            'wrong parameter': text.replace('0x200001ab', '0x200001ac', 1),
            'wrong count': text.replace('sizeof normal_events[0]', 'sizeof normal_events[1]', 1),
            'noise in array': text.replace('static const event normal_events[] = {', 'static const event normal_events[] = {\n    garbage,', 1),
            'trailing noise': text + '\nextra\n',
        }
        for kind, value in [('R', '13579bdf'), ('W', '13579bdf'),
                            ('R', '2448ace0'), ('W', '2468ace0'),
                            ('R', 'a5b3c4d6'), ('W', 'a5b2c4d6')]:
            event = f"{{ '{kind}', UINT32_C(0x40022010), UINT32_C(0x{value}) }}"
            mutations[f'poll control {kind} {value}'] = text.replace(event, event.replace(value, f'{int(value, 16) ^ 1:08x}'), 1)
        for label, changed in mutations.items():
            with self.subTest(label=label):
                self.assertNotEqual(changed, text)
                with self.assertRaises(ValueError):
                    check_fixture(changed)

    def test_missing_input_paths_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ('candidate.c', 'fixtures.h'):
                with self.subTest(name=name):
                    with self.assertRaises(FileNotFoundError):
                        check_pin(Path(directory) / name, PINS['fixtures.h'])


if __name__ == '__main__':
    unittest.main()
