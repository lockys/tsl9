import copy
import hashlib
import unittest

from selected_spans import RANGES, collect, compare


class FakeELF:
    def __init__(self, sections):
        self.byname = sections

    def data(self, section):
        return section['data']


def fixtures():
    source, output, mapping = {}, {}, {}
    for i, (start, end) in enumerate(RANGES):
        name, out = 'in' + str(i), 'out' + str(i)
        size = end - start
        source[name] = {'size': size}
        output[out] = {'address': start, 'size': size, 'type': 1, 'flags': 2, 'data': bytes([i]) * size}
        mapping[name] = (out, start)
    return FakeELF(output), FakeELF(source), mapping


class SelectedSpansTest(unittest.TestCase):
    def test_exact_and_artifact(self):
        elf, source, mapping = fixtures()
        data = collect(elf, source, dict(reversed(list(mapping.items()))))
        self.assertEqual(len(data), 73672)
        compare(data, data, hashlib.sha256(data).hexdigest(), data)
        with self.assertRaises(ValueError):
            compare(data, data, hashlib.sha256(data).hexdigest(), data[:-1])
        with self.assertRaises(ValueError):
            compare(bytes([data[0] ^ 1]) + data[1:], data, hashlib.sha256(data).hexdigest())

    def test_missing_and_coverage(self):
        elf, source, mapping = fixtures()
        missing = dict(mapping); missing.pop('in0')
        with self.assertRaises(ValueError):
            collect(elf, source, missing)
        del elf.byname['out0']
        with self.assertRaises(ValueError):
            collect(elf, source, mapping)

    def test_overlap(self):
        elf, source, mapping = fixtures()
        section = copy.deepcopy(elf.byname['out0'])
        section['size'] = 1; section['data'] = b'x'
        elf.byname['extra'] = section
        source.byname['extra'] = {'size': 1}
        mapping['extra'] = ('extra', RANGES[0][0])
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            collect(elf, source, mapping)


if __name__ == '__main__':
    unittest.main()
