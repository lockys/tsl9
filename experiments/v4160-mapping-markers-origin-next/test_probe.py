import copy
import json
import unittest
from collections import Counter
import probe


LINKS = {'one': ['base'], 'two': ['base', 'tiny'], 'reverse': ['tiny', 'base'],
         'mixed_one': ['mixed'], 'mixed_two': ['mixed', 'tiny'],
         'asm_one': ['base_asm'], 'asm_two': ['base_asm', 'tiny_asm'],
         'mixed_attributes': ['base_asm', 'tiny'], 'different_arch': ['base_asm', 'tiny_rv32i']}
FIELDS = ('name', 'value', 'size', 'info', 'other', 'binding', 'type')


def markers(obj, owner):
    return [r for r in obj['mapping'] if r['owner'] == owner and
            (r['name'] == '$d' or r['name'].startswith('$d.'))]


def check(result):
    inputs, outputs = result['inputs'], result['outputs']
    def metadata(obj, owner, count):
        rows = markers(obj, owner)
        if len(rows) != count:
            raise ValueError('marker count: ' + owner)
        index = 0xfff1 if owner == 'ABS' else obj['sections'][owner]['index']
        if any((r['section'], r['value'], r['size'], r['info'], r['other'],
                r['binding'], r['type'], r['relocation_references']) !=
               (index, 0, 0, 0, 0, 0, 0, []) for r in rows):
            raise ValueError('marker fields: ' + owner)
        return rows
    def projection(rows):
        return Counter(tuple(r[k] for k in FIELDS) for r in rows)
    for obj in inputs.values():
        metadata(obj, '.riscv.attributes', 1)
    for name, members in LINKS.items():
        rows = metadata(outputs[name], 'ABS', len(members))
        source = [r for member in members for r in markers(inputs[member], '.riscv.attributes')]
        if projection(rows) != projection(source):
            raise ValueError('input/output marker projection')
        c_members = [member for member in members if '.comment' in inputs[member]['sections']]
        if c_members:
            comments = metadata(outputs[name], '.comment', len(c_members))
            source_comments = [r for member in c_members for r in metadata(inputs[member], '.comment', 1)]
            if projection(comments) != projection(source_comments):
                raise ValueError('comment marker projection')
            out = outputs[name]['sections']['.comment']
            for member in c_members:
                section = inputs[member]['sections']['.comment']
                if section['size'] != 159 or out['size'] != 159 or section['hex'] != out['hex'] or len(bytes.fromhex(section['hex'])) != 159:
                    raise ValueError('comment bytes')
        elif '.comment' in outputs[name]['sections']:
            raise ValueError('assembly comment control')
    for name in ('base_asm', 'tiny_asm', 'tiny_rv32i'):
        if '.comment' in inputs[name]['sections']:
            raise ValueError('assembly comment control')
    a = inputs['tiny_asm']['sections']['.riscv.attributes']
    b = inputs['tiny_rv32i']['sections']['.riscv.attributes']
    if (a['size'], b['size']) != (41, 26) or a['hex'] == b['hex']:
        raise ValueError('architecture control')
    for obj in (inputs['mixed'], outputs['mixed_one']):
        rows = markers(obj, '.text.mixed')
        if len(rows) != 1 or rows[0]['name'] != '$d.1' or rows[0]['value'] != 2:
            raise ValueError('in-text marker control')


def receipt_projection(result):
    # Historical paths, object hashes and newly added control metadata are not comparable.
    return {key: result[key] for key in ('tools', 'flags', 'source_sha256')} | {
        group: {name: {k: obj[k] for k in ('sections', 'mapping', 'abs')}
                for name, obj in result[group].items()} for group in ('inputs', 'outputs')}


class Experiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = probe.run()
        cls.receipt = json.loads((probe.HERE / 'receipt.json').read_text(encoding='utf-8'))

    def test_actual_objects_and_historical_receipt(self):
        check(self.result)
        check(self.receipt)
        self.assertEqual(receipt_projection(self.receipt), receipt_projection(self.result))
        self.assertEqual(self.result['decoder_sha256'], probe.DECODER_SHA256)
        control = self.result['failed_control']
        self.assertNotEqual(control['returncode'], 0)
        self.assertIn('-mno-riscv-attribute', control['args'])
        self.assertIn('unknown argument', control['stderr'])
        recorded = json.loads((probe.HERE / 'compiler-control.json').read_text(encoding='utf-8'))
        self.assertEqual(recorded['tools'], self.result['tools'])
        self.assertEqual(recorded['decoder_sha256'], self.result['decoder_sha256'])
        previous = recorded['failed_control']
        self.assertEqual(previous['args'][:-3], control['args'][:-3])
        self.assertEqual((previous['returncode'], previous['stdout'], previous['stderr']),
                         (control['returncode'], control['stdout'], control['stderr']))

    def test_negative_mutations(self):
        def row(result, group, name, owner):
            return markers(result[group][name], owner)[0]
        def mutate(kind, bad):
            if kind == 'missing': bad['outputs']['two']['mapping'] = [r for r in bad['outputs']['two']['mapping'] if r['owner'] != 'ABS']
            elif kind == 'owner': row(bad, 'inputs', 'base', '.riscv.attributes')['owner'] = '.comment'
            elif kind == 'name': row(bad, 'outputs', 'one', 'ABS')['name'] = '$d.changed'
            elif kind == 'section': row(bad, 'inputs', 'base', '.riscv.attributes')['section'] = 1
            elif kind == 'fields': row(bad, 'inputs', 'base', '.riscv.attributes')['info'] = 1
            elif kind == 'relocation': row(bad, 'inputs', 'base', '.riscv.attributes')['relocation_references'] = [{'symbol': 1}]
            elif kind == 'comment_bytes': bad['outputs']['two']['sections']['.comment']['hex'] = '00' * 159
            elif kind == 'comment_size': bad['outputs']['two']['sections']['.comment']['size'] = 158
            elif kind == 'comment_value': row(bad, 'outputs', 'reverse', '.comment')['value'] = 1
            elif kind == 'mixed': row(bad, 'outputs', 'mixed_one', '.text.mixed')['value'] = 0
            elif kind == 'arch': bad['inputs']['tiny_rv32i']['sections']['.riscv.attributes']['size'] = 41
        for kind in ('missing', 'owner', 'name', 'section', 'fields', 'relocation', 'comment_bytes', 'comment_size', 'comment_value', 'mixed', 'arch'):
            with self.subTest(kind=kind):
                bad = copy.deepcopy(self.result)
                mutate(kind, bad)
                with self.assertRaises(ValueError):
                    check(bad)
        bad = copy.deepcopy(self.receipt)
        bad['outputs']['one']['mapping'][0]['value'] += 1
        self.assertNotEqual(receipt_projection(bad), receipt_projection(self.result))


if __name__ == '__main__':
    unittest.main()
