#!/usr/bin/env python3
"""Post-link mutation controls on copies of the actual four graph ELFs."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
import dispatcher_closure_link as integration

BASELINE = os.environ.get('TSL9_AGGREGATE_BASELINE', r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')


class DispatcherClosureMutations(unittest.TestCase):
    def test_real_link_elf_mutations(self):
        selected = integration.bridge.selected
        full = integration.full
        original_graph = full.graph_observer
        original_run = subprocess.run
        reached = set()
        controls = set()
        context = {}
        providers = (
            ('aggregate', selected.counter.DATA, selected.counter.ALIAS, selected.check_provider, 'provider'),
            ('dual', selected.DATA, selected.ALIAS, selected.check_dual_provider, 'dual provider'),
            ('triple', selected.TRIPLE_DATA, selected.TRIPLE_ALIAS, selected.check_triple_provider, 'triple provider'),
        )

        def factory(mode, fragments, internal, external, fragment_work, elf_class):
            graph = original_graph(mode, fragments, internal, external, fragment_work, elf_class)

            def run_graph(language, old, new, work, reader, linker, mapping):
                context.update(mode=mode, language=language, old=old, new=new, work=work,
                               reader=reader, mapping=mapping, fragments=fragments)
                try:
                    return graph(language, old, new, work, reader, linker, mapping)
                finally:
                    context.clear()
            return run_graph

        def run_link(cmd, *args, **kwargs):
            proc = original_run(cmd, *args, **kwargs)
            if not context or context['mode'] != context['language'] or proc.returncode:
                return proc
            texts = list(map(str, cmd))
            work = context['work']
            for label in ('baseline', 'candidate'):
                obj = context['old' if label == 'baseline' else 'new']
                script = str(work / ('full-graph-' + label + '.ld'))
                if (script not in texts or str(obj) not in texts or
                    not all(str(f['obj']) in texts for f in context['fragments']) or
                    '--defsym=tsl9_boot_resident_40000=0x40000' not in texts):
                    continue
                key = (context['mode'], label)
                self.assertNotIn(key, reached)
                reached.add(key)
                output = Path(texts[texts.index('-o') + 1])
                reader = context['reader']
                original = reader(output)
                selection = selected.inventory.plan(reader(context['old']).sections, context['mapping'])['selected']
                selection += [{'name': '.selected_default', 'start': 0x1a69c, 'size': 4}]
                selection += [{'name': f['section'], 'start': f['start'], 'size': f['size']}
                              for f in context['fragments']]
                selection.sort(key=lambda row: (row['start'], row['name']))
                reference = integration.bridge.aggregate.survey.load_helper().snapshot()['bin']
                raw = output.read_bytes()
                symtab = next(s for s in original.sections if s['type'] == 2)
                section_headers = struct.unpack_from('<I', raw, 32)[0]
                entry_size = struct.unpack_from('<I', raw, section_headers + symtab['index'] * 40 + 36)[0]
                self.assertEqual(entry_size, 16)
                with tempfile.TemporaryDirectory() as temp:
                    for provider, section_name, symbol_name, check, message in providers:
                        section_index = next(i for i, row in enumerate(selection) if row['name'] == section_name)
                        section = original.byname['.graph%d' % section_index]
                        symbols = [i for i, s in enumerate(original.symbols) if s['name'] == symbol_name]
                        self.assertEqual(len(symbols), 1)
                        for kind in ('symbol', 'bytes'):
                            mutated = bytearray(raw)
                            if kind == 'symbol':
                                offset = symtab['offset'] + symbols[0] * 16 + 4
                                value = struct.unpack_from('<I', mutated, offset)[0]
                                struct.pack_into('<I', mutated, offset, value + 1)
                                expected = message + ' binding'
                            else:
                                offset = section['offset']
                                mutated[offset] ^= 1
                                expected = message + ' BIN mismatch'
                            self.assertEqual(sum(a != b for a, b in zip(raw, mutated)), 1)
                            copied = Path(temp) / (provider + '-' + kind + '.elf')
                            copied.write_bytes(mutated)
                            elf = reader(copied)
                            class OutputView:
                                def __init__(self):
                                    self.symbols = elf.symbols
                                    self.byname = dict(elf.byname)
                                    for i in range(len(selection)):
                                        self.byname['.output_%d' % i] = elf.byname['.graph%d' % i]
                                    self.data = elf.data
                            snaps = [(s['type'], s['flags'], s['address'], s['size'], elf.data(s))
                                     for s in (elf.byname['.graph%d' % i] for i in range(len(selection)))]
                            with self.assertRaises(Exception) as caught:
                                check(OutputView(), selection, snaps, reference)
                            self.assertEqual(str(caught.exception), expected)
                            controls.add((*key, provider, kind))
                self.assertEqual(output.read_bytes(), raw)
            return proc

        with patch.object(full, 'graph_observer', side_effect=factory), \
             patch.object(subprocess, 'run', side_effect=run_link):
            integration.run(BASELINE)
        graphs = {(mode, label) for mode in ('c', 'cpp') for label in ('baseline', 'candidate')}
        self.assertEqual(reached, graphs)
        self.assertEqual(controls, {(mode, label, provider, kind)
                                    for mode, label in graphs
                                    for provider, *_ in providers for kind in ('symbol', 'bytes')})


if __name__ == '__main__':
    unittest.main()
