"""Check the transcribed review ledger against the existing synthetic fixture."""
import importlib.util
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent
ROW = re.compile(r'^\s*(\d+)\s+([RW])\s+([0-9a-f]{8})\s+([124])\s+([0-9a-f]{8})\s*$')


def parse_ledger(text):
    lines = text.splitlines()
    openings = [i for i, line in enumerate(lines) if line == '```text']
    closings = [i for i, line in enumerate(lines) if line == '```']
    if len(openings) != 1 or len(closings) != 1 or closings[0] <= openings[0]:
        raise ValueError('missing or ambiguous ledger')
    body = lines[openings[0] + 1:closings[0]]
    if not body or body[0].strip() != '#  op address    width value':
        raise ValueError('bad ledger header')
    events = []
    for line in body[1:]:
        match = ROW.fullmatch(line)
        if match is None:
            raise ValueError('bad ledger row')
        number, op, address, width, value = match.groups()
        if int(number) != len(events):
            raise ValueError('nonconsecutive ledger index')
        events.append((op, int(address, 16), int(width), int(value, 16)))
    if len(events) != 41:
        raise ValueError('wrong event count')
    return events


def replay_memory(events):
    """Replay bytes for the documented case; the status read is injected."""
    memory = {}
    def store(address, width, value):
        for i in range(width):
            memory[(address + i) & 0xffffffff] = (value >> (8 * i)) & 255
    for address, width, value in ((0x2000, 2, 0x1234), (0x2002, 1, 0x56),
                                  (0x200b, 1, 0), (0x30a7, 1, 1),
                                  (0x3054, 4, 0x5000), (0x5004, 1, 0),
                                  (0x30c1, 1, 2), (0x4004c, 4, 0x12345679),
                                  (0x40006580, 4, 3)):
        store(address, width, value)
    for index, (op, address, width, value) in enumerate(events):
        if op == 'W':
            store(address, width, value)
        else:
            observed = (0x04000000 if (index, address, width) == (13, 0x40006408, 4)
                        else sum(memory.get((address + i) & 0xffffffff, 0) << (8 * i)
                                 for i in range(width)))
            if observed != value:
                raise ValueError('read mismatch at event %d' % index)
    return memory


class LedgerTest(unittest.TestCase):
    def test_transcription_matches_fixture(self):
        spec = importlib.util.spec_from_file_location('trace_fixtures', ROOT / 'trace_fixtures.py')
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        ledger = parse_ledger((ROOT / 'SAVEALIAS-LEDGER.md').read_text(encoding='utf-8'))
        self.assertEqual(ledger, fixture.SAVEALIAS)

    def test_ordered_reads_follow_prior_writes(self):
        ledger = parse_ledger((ROOT / 'SAVEALIAS-LEDGER.md').read_text(encoding='utf-8'))
        memory = replay_memory(ledger)
        self.assertEqual(bytes(memory.get(0x40006580 + i, 0) for i in range(8)).hex(),
                         '0100804686776655')
        for index in (0, 15, 20, 24, 26, 38):
            mutant = list(ledger)
            op, address, width, value = mutant[index]
            mutant[index] = (op, address, width, value ^ 1)
            with self.subTest(index=index):
                with self.assertRaisesRegex(ValueError, 'read mismatch'):
                    replay_memory(mutant)

    def test_corrupt_or_incomplete_ledger_rejected(self):
        text = (ROOT / 'SAVEALIAS-LEDGER.md').read_text(encoding='utf-8')
        for mutant in (text.replace(' 0  W  40006580', ' 1  W  40006580', 1),
                       text.replace('40  R  40006580   4     46800001\n', '', 1),
                       text.replace('```text\n', '```invalid\n', 1),
                       text.replace('\n```\n', '\n```invalid\n', 1)):
            with self.subTest(mutant=mutant[-100:]):
                self.assertNotEqual(text, mutant)
                with self.assertRaises(ValueError):
                    parse_ledger(mutant)


if __name__ == '__main__':
    unittest.main(verbosity=2)
