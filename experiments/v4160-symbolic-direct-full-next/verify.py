#!/usr/bin/env python3
"""Offline dispatcher graph using the exact closure-captured owner objects."""
import argparse
import json
import subprocess
from pathlib import Path
import sys
import struct
import runpy
import ast
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v4160-105c4-closure-next'))
import entry_owner_link as bridge
import dispatcher_full_selected as full


def check_input_providers(obj, reference, label):
    selected = bridge.selected
    for name, section_name, address, size, description in (
        (selected.counter.OWNER, selected.counter.DATA, 0x1ab48, 8, 'aggregate'),
        (selected.OWNER, selected.DATA, 0x1a638, 48, 'dual aggregate'),
        (selected.TRIPLE_OWNER, selected.TRIPLE_DATA, 0x19ed8, 432, 'triple aggregate'),
    ):
        sections = [s for s in obj.sections if s['name'] == section_name]
        owners = [s for s in obj.symbols if s['name'] == name]
        bridge.require(len(sections) == len(owners) == 1, description + ' owner inventory ' + label)
        sec, sym = sections[0], owners[0]
        bridge.require((sym['index'], sym['value'], sym['size'], sym['info'], sym['other']) ==
                       (sec['index'], 0, size, 0x11, 0) and sec['size'] == size,
                       description + ' owner attributes ' + label)
        bridge.require(obj.data(sec) == reference[address-0x8000:address-0x8000+size],
                       description + ' owner BIN mismatch ' + label)


def prepare(mode, work, reader, path, mapping, original_run):
    """Build independent TX/RAM objects and remove the aggregate TX owner."""
    symbolic = runpy.run_path(str(ROOT / 'experiments/v4160-symbolic-selected-ram-next/verify.py'))
    tool_dir = full.pair.CLANG.parent
    def tool(name):
        return tool_dir / (name + '.exe')
    def invoke(cmd):
        proc = original_run(list(map(str, cmd)), capture_output=True, text=True)
        bridge.require(proc.returncode == 0, 'preparation failed: ' + proc.stderr[-3000:])
    tree = ast.parse((ROOT / 'src/native/tx_candidate/verify.py').read_text(encoding='utf-8'))
    assigns = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assigns['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assigns['common']), '<profile>', 'eval'), env)
    obj = reader(path)
    owner = symbolic['OWNER']
    if owner not in obj.byname or obj.byname[owner]['size'] != 280:
        rows = full.inventory.plan(obj.sections, mapping)['selected']
        overlap = [(r['name'], hex(r['start']), r['size']) for r in rows
                   if r['start'] < 0x8b6e and r['start'] + r['size'] > 0x8a56]
        raise ValueError('incompatible TX ownership: composite owner absent; overlapping selection ' + repr(overlap))
    bridge.require(symbolic['entry_relocations'](obj) == symbolic['EXPECTED_ENTRY_RELOCATIONS'], 'TX input relocations')
    tables = [s for s in obj.sections if s['type'] == 2]
    bridge.require(len(tables) == 1, 'TX symbol table')
    tab = tables[0]
    indices = [i for i, s in enumerate(obj.symbol_tables[tab['index']]) if s['name'] == symbolic['NAMES'][0] and s['index'] == obj.byname[owner]['index']]
    bridge.require(len(indices) == 1, 'TX entry definition')
    raw = bytearray(obj.raw)
    offset = tab['offset'] + 16 * indices[0]
    struct.pack_into('<I', raw, offset + 4, 0)
    struct.pack_into('<H', raw, offset + 14, 0)
    editable, stripped = work / (path.stem + '-tx-undef.o'), work / (path.stem + '-tx-stripped.o')
    editable.write_bytes(raw)
    invoke([tool('llvm-objcopy'), '--remove-section=' + owner, editable, stripped])
    symbolic['check_stripped_relocations'](reader(stripped), symbolic['EXPECTED_ENTRY_RELOCATIONS'])
    language, standard = ('c', 'c11') if mode == 'c' else ('c++', 'c++17')
    flags = [tool('clang'), *common, '-x', language, '-std=' + standard, *(['-fno-exceptions'] if mode == 'cpp' else []), '-c']
    tx, ram = work / (path.stem + '-symbolic-tx.o'), work / (path.stem + '-ram.o')
    invoke([*flags, ROOT / 'experiments/v4160-tx-symbolic-overlay-next/tx.c', '-o', tx])
    invoke([*flags, ROOT / 'src/native/tx_candidate/conditional_storage.c', '-o', ram])
    symbolic['check_tx_relocations'](reader(tx))
    ram_elf = reader(ram)
    ram_sec = ram_elf.byname['.bss.tsl9_tx_storage']
    bridge.require((ram_sec['type'], ram_sec['size'], ram_sec['alignment']) == (8, 2124, 4), 'RAM input section')
    symbolic['check_ram_symbol'](ram_elf, ram_sec, 0)
    return stripped, tx, ram, symbolic


def run(baseline):
    captured = {}
    original_observe = bridge.selected.observe

    def one_mode(mode, fragments, internal, external, fragment_work, ELF):
        graph = full.graph_observer(mode, fragments, internal, external, fragment_work, ELF)

        def observe(language, old, new, work, reader, linker, mapping):
            # The bridge validates both languages on each invocation. Only the
            # matching fragment profile is integrated; retain its other check.
            if language != mode:
                return original_observe(language, old, new, work, reader, linker, mapping)
            selected = bridge.selected
            reference = bridge.aggregate.survey.load_helper().snapshot()['bin']
            for label, path in (('baseline', old), ('candidate', new)):
                obj = reader(path)
                check_input_providers(obj, reference, label)
                selected.verify_prelink_pairs(obj, selected.inventory.TARGET if label == 'baseline'
                                              else selected.inventory.LEAF)
                rows = [r for r in obj.relocations if r['owner'] == selected.ENTRY_CALLER
                        and r['offset'] == 0x12]
                bridge.require(len(rows) == 1 and rows[0]['type'] == 17 and rows[0]['addend'] == 0
                               and rows[0]['symbol']['name'] == selected.ENTRY_ALIAS
                               and rows[0]['symbol']['index'] == 0, 'entry caller relocation')
            entry = reader(fragments[0]['obj'])
            refs = [r for r in entry.relocations if r['owner'] == selected.ENTRY
                    and r['symbol']['name'] == 'tsl9_ota_entry_9c4a']
            bridge.require(len(refs) == 1 and refs[0]['offset'] == 0x3e and refs[0]['type'] == 17
                           and refs[0]['addend'] == 0, 'entry dependency relocation')
            for pc, target in ((0x8a48, 0x14056), (0x14094, 0x9c4a)):
                _, actual = selected.decode_jal(reference[pc-0x8000:pc-0x8000+4], pc)
                bridge.require(actual == target, 'reference JAL target')
            checks = {}
            original_run = subprocess.run
            prepared = {}

            def inspect_link(cmd, *args, **kwargs):
                texts = [str(x) for x in cmd]
                for label, path in (('baseline', old), ('candidate', new)):
                    script = str(work / ('full-graph-' + label + '.ld'))
                    if script not in texts or str(path) not in texts:
                        continue
                    if label not in prepared:
                        prepared[label] = prepare(mode, work, reader, path, mapping, original_run)
                    stripped, tx, ram, symbolic = prepared[label]
                    script_path = Path(script)
                    text = script_path.read_text(encoding='ascii')
                    if 'KEEP(*(' + symbolic['OWNER'] + '))' in text:
                        text = text.replace('KEEP(*(' + symbolic['OWNER'] + '))', 'KEEP(*(.text.tx))')
                        text = text.replace(' /DISCARD/', ' .ram 0x2000b18c (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) } :NONE\n ASSERT(SIZEOF(.ram) == 2124, "RAM size")\n /DISCARD/')
                        script_path.write_text(text, encoding='ascii')
                    cmd = [str(stripped) if str(x) == str(path) else x for x in cmd]
                    insert = list(map(str, (tx, ram)))
                    cmd = list(cmd)
                    cmd[cmd.index('-o'):cmd.index('-o')] = insert
                    break
                proc = original_run(cmd, *args, **kwargs)
                texts = [str(x) for x in cmd]
                for label, path in (('baseline', old), ('candidate', new)):
                    script = str(work / ('full-graph-' + label + '.ld'))
                    if (script not in texts or label not in prepared or str(prepared[label][0]) not in texts or
                            not all(str(f['obj']) in texts for f in fragments) or
                            '--defsym=tsl9_boot_resident_40000=0x40000' not in texts):
                        continue
                    bridge.require(proc.returncode == 0, 'integrated provider link ' + label)
                    bridge.require(label not in checks, 'duplicate integrated provider link ' + label)
                    elf = reader(Path(texts[texts.index('-o') + 1]))
                    symbolic = prepared[label][3]
                    ram_section = symbolic['check_ram_section'](elf)
                    symbolic['check_ram_symbol'](elf, ram_section, 0x2000b18c)
                    selection = selected.inventory.plan(reader(old).sections, mapping)['selected']
                    selection += [{'name': '.selected_default', 'start': 0x1a69c, 'size': 4}]
                    selection += [{'name': f['section'], 'start': f['start'], 'size': f['size']} for f in fragments]
                    selection.sort(key=lambda r: (r['start'], r['name']))
                    tx_index = next(i for i, row in enumerate(selection) if row['name'] == symbolic['OWNER'])
                    class TxView:
                        def __init__(self, original):
                            self.byname = dict(original.byname)
                            self.byname['.tx_replacement'] = original.byname['.graph%d' % tx_index]
                            self.data = original.data
                    symbolic['check_ram_address'](TxView(elf))
                    # Adapt graph output section names to the observer's contract.
                    class OutputView:
                        def __init__(self, original):
                            self.symbols = original.symbols
                            self.byname = dict(original.byname)
                            for i in range(len(selection)):
                                self.byname['.output_%d' % i] = original.byname['.graph%d' % i]
                            self.data = original.data
                    view = OutputView(elf)
                    snaps = [(s['type'], s['flags'], s['address'], s['size'], elf.data(s))
                             for s in (elf.byname['.graph%d' % i] for i in range(len(selection)))]
                    checks[label] = {
                        'aggregate': selected.check_provider(view, selection, snaps, reference),
                        'dual': selected.check_dual_provider(view, selection, snaps, reference),
                        'triple': selected.check_triple_provider(view, selection, snaps, reference)}
                return proc

            with patch.object(full.subprocess, 'run', side_effect=inspect_link):
                result = graph(language, old, new, work, reader, linker, mapping)
            bridge.require(set(checks) == {'baseline', 'candidate'}, 'integrated provider checks missing')
            result['integrated_provider_checks'] = checks
            result['missing_fragment_control_scope'] = 'inherited: nonzero link exit or missing/incorrect section; undefined diagnostic not checked'
            bridge.require(result['bin_different_bytes'] == 0 and result['paired_sections_equal'],
                           'integrated graph comparison')
            result['entry_jal'] = {'caller_pc': 0x8a48, 'caller_target': 0x14056,
                                   'dependency_pc': 0x14094, 'dependency_target': 0x9c4a,
                                   'prelink_relocations_checked': True,
                                   'postlink_bytes_checked_against_bin': True}
            result['independent_helper_link_witnesses'] = {'internal': internal, 'external': external}
            result['bin_derived_default'] = {'address': 0x1a69c, 'size': 4,
                                             'bytes': reference[0x1a69c-0x8000:0x1a6a0-0x8000].hex()}
            return {'bin_comparison': {'different_bytes': result['bin_different_bytes']},
                    'linker_sha256': bridge.sha(Path(linker).read_bytes()), 'graph': result}

        with patch.object(bridge.selected, 'observe', side_effect=observe):
            receipt = bridge.run(baseline)
        bridge.require(mode not in captured, 'duplicate profile')
        receipt['limitations'] = [
            ('Isolated fragment link only: ' + item if item.startswith('Three numeric witnesses') else item)
            for item in receipt['limitations']]
        captured[mode] = receipt
        return receipt['selected_link']['cases'][mode]['placed_observation']['graph']

    report = full.dispatcher.experiment(placed_observer=one_mode)
    report['limitations'] = [
        ('isolated fragment link only: not integrated into selected full-image graph'
         if item == 'not integrated into selected full-image graph' else item)
        for item in report['limitations']]
    bridge.require(set(captured) == {'c', 'cpp'}, 'integrated profiles missing')
    return {'status': 'CONDITIONAL_SELECTED_LINK_PASS', 'passed': False, 'flashable': False,
            'dispatcher': report, 'closure_receipts': captured,
            'limitations': ['Diagnostic selected link only; not firmware, runtime, ABI or flash approval.',
                'The default provider is copied from BIN; section-backed address aliases do not prove semantic identity.',
                'The numerical resident witness and GP are assumptions; strict undefined control is required.',
                'Independent helper-link numerical witnesses are not independently established provider semantics.',
                'Saved non-owner baseline inputs and tool/source provenance are not fully closure-verified.',
                'Fixed local-offset branches can cross objects without symbolic ownership.']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = run(args.baseline)
        code = 0
    except Exception as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'flashable': False,
                  'error_type': type(exc).__name__, 'error': str(exc)}
        code = 1
    print(json.dumps(result, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
