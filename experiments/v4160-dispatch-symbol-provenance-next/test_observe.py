import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('observer', Path(__file__).with_name('observe.py'))
o = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)


def fixture():
    digest = {'before': 'a' * 64, 'after': 'a' * 64}
    tx = {'section_index': 3, 'value': 0, 'size': 8, 'binding': 1, 'type': 2}
    final = {'section': '.graph1', 'value': 0x8a56, 'size': 8, 'binding': 1, 'type': 2}
    alias = {'section': '.graph1', 'value': 0x8a56, 'size': 0, 'binding': 1, 'type': 0}
    return {'hashes': {k: copy.copy(digest) for k in ('final', 'tx', 'dispatcher')},
            'dispatcher_section': '.dispatch',
            'relocations': [{'target_section': '.dispatch', 'offset': 0x1e, 'type': 17, 'addend': 0, 'symbol': {'name': o.D, 'section_index': 0}}],
            'tx_section': {'name': '.text.tx', 'index': 3, 'size': 280},
            'tx_placement': {'section': '.graph1', 'address': 0x8a56, 'size': 280},
            'tx_symbols': {o.D: [], o.T: [tx]},
            'final_symbols': {o.D: [alias], o.T: [final]}, 'alias_assignment_inferred': True}


class Tests(unittest.TestCase):
    def test_valid(self):
        o.validate(fixture())

    def test_event_inventory_and_hash_association(self):
        events = []
        jal = []
        for mode in ('c', 'cpp'):
            for label in ('baseline', 'candidate'):
                e = fixture()
                e.update(profile=mode, label=label)
                events.append(e)
                jal.append({'profile': mode, 'label': label, 'sha256': 'a' * 64})
        o.check_events(events, jal)
        for bad_events, bad_jal in ((events[:-1], jal),
                                    (events[:-1] + [events[0]], jal),
                                    (events, jal[:-1]),
                                    (events, [dict(jal[0], sha256='b' * 64)] + jal[1:])):
            with self.assertRaises(ValueError):
                o.check_events(bad_events, bad_jal)

    def test_rejections(self):
        for mutation in ('wrong_symbol', 'wrong_reloc', 'wrong_section', 'missing', 'duplicate', 'changed_hash'):
            with self.subTest(mutation=mutation):
                e = fixture()
                if mutation == 'wrong_symbol':
                    e['relocations'][0]['symbol']['name'] = o.T
                elif mutation == 'wrong_reloc':
                    e['relocations'][0]['type'] = 18
                elif mutation == 'wrong_section':
                    e['final_symbols'][o.T][0]['section'] = '.wrong'
                elif mutation == 'missing':
                    e['final_symbols'][o.D].clear()
                elif mutation == 'duplicate':
                    e['relocations'].append(copy.deepcopy(e['relocations'][0]))
                else:
                    e['hashes']['tx']['after'] = 'b' * 64
                with self.assertRaises(ValueError):
                    o.validate(e)


if __name__ == '__main__':
    unittest.main()
