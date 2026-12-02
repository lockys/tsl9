"""Static table-case CFG inventory. Never executes firmware or models a CPU."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
W = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
FW = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT = W / 'experiments/tsl9-v4160-startup/build/extension-21c482fa6a114710b2f38cb4d082fa10/verification.json'
PRIOR = W / 'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/materialization-review/review.json'
ELFP = PRIOR.parent / 'hostchecker.py'
DECODER = W / 'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA = lambda b: hashlib.sha256(b).hexdigest()


def main():
    image = FW.read_bytes()
    assert SHA(image) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert SHA(RECEIPT.read_bytes()) == 'f9ffe27c3a912b44695c093cf53bb1034db2850d02cb4f5ecea2cafd20f4e912'
    assert SHA(PRIOR.read_bytes()) == '0abb1bd0f026ee6a0a545d1b12c95167520c7beb45276db0e269f2a2706dcb3d'
    receipt = json.loads(RECEIPT.read_text())
    prior = json.loads(PRIOR.read_text(encoding='utf-8'))
    alloc = receipt['allocations']
    spec = importlib.util.spec_from_file_location('sealed_elf_parser', ELFP)
    ep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ep)
    objpath = RECEIPT.parent / 'c/native-extension.o'
    obj = ep.elf(objpath)
    assert obj['sha256'] == receipt['modes']['c']['integrated_sha256']
    assert obj['sha256'] == ep.elf(RECEIPT.parent / 'cpp/native-extension.o')['sha256']
    assert len(alloc) == 220 and len(obj['relocations']) == 1293
    ss = {s['name']: s for s in obj['sections']}
    assert {s['name'] for s in obj['sections'] if s['flags'] & 2 and s['size']} == set(alloc)
    oldstarts, oldbytes = {}, {}
    for name, a in alloc.items():
        s = ss[name]
        assert s['size'] == a['bytes'] and s['flags'] == a['flags']
        if a['kind'] != 'code':
            continue
        pc, end = a['originalVA'], a['originalVA'] + a['bytes']
        assert s['data'] == image[pc-0x8000:end-0x8000]
        while pc < end:
            width = 4 if int.from_bytes(image[pc-0x8000:pc-0x8000+2], 'little') & 3 == 3 else 2
            oldstarts[pc] = dict(section=name, offset=pc-a['originalVA'], bytes=width)
            for at in range(pc, pc + width):
                oldbytes[at] = pc
            pc += width
        assert pc == end
    publics = []
    for s in obj['symbols']:
        if s['info'] >> 4 != 1 or not 0 < s['shndx'] < len(obj['sections']):
            continue
        name = obj['sections'][s['shndx']]['name']
        if name in alloc and alloc[name]['kind'] == 'code':
            publics.append(dict(name=s['name'], originalVA=alloc[name]['originalVA']+s['value'],
                                section=name, section_offset=s['value'],
                                ELF_type=s['info'] & 15, size=s['size']))
    ns = {'B': image, 'BASE': 0x8000, 'struct': struct,
          'S': lambda v, n: v-(1 << n) if v & (1 << (n-1)) else v}
    tree = ast.parse(DECODER.read_text())
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('cj', 'flow')]
    exec(compile(ast.Module(body=funcs, type_ignores=[]), str(DECODER), 'exec'), ns)
    flow = ns['flow']

    def b(pc, n):
        return image[pc-0x8000:pc-0x8000+n]

    # Additional finite dispatch reached from the outer 14D5E case.
    # Decode exact operands, without stepping their execution or a memory device.
    def word(pc):
        return int.from_bytes(b(pc, 4), 'little')

    v = word(0x1534A)
    assert v & 127 == 3 and v >> 12 & 7 == 4 and v >> 15 & 31 == 8
    assert v >> 7 & 31 == 15 and ns['S'](v >> 20, 12) == 5
    high, low = word(0x1534E), word(0x15352)
    assert high & 127 == 0x17 and high >> 7 & 31 == 14
    assert low & 0x707F == 0x13 and low >> 7 & 31 == low >> 15 & 31 == 14
    base = (0x1534E + (high & 0xFFFFF000) + ns['S'](low >> 20, 12)) & 0xFFFFFFFF
    assert base == 0x1A6D4
    assert b(0x15356, 2).hex() == '8983'  # C.SRLI a5,2
    assert b(0x15358, 2).hex() == '9d8b'  # C.ANDI a5,7
    assert b(0x1535A, 2).hex() == '8a07'  # C.SLLI a5,2
    assert b(0x1535C, 2).hex() == 'ba97'  # C.ADD a5,a4
    assert b(0x1535E, 2).hex() == '9c43'  # C.LW a5,0(a5)
    assert b(0x15360, 2).hex() == 'ba97' and b(0x15362, 2).hex() == '8287'
    assert {(x >> 2) & 7 for x in range(256)} == set(range(8))
    nested_entries = []
    for i in range(8):
        w = word(base + 4*i)
        before = (base+w) & 0xFFFFFFFF
        assert before & 1 == 0
        nested_entries.append(dict(index=i, wordVA=base+4*i, raw_u32=w,
                                   signed_printing=ns['S'](w, 32), target=before))
    nested_targets = sorted({r['target'] for r in nested_entries})
    assert nested_targets == [0x15364, 0x1536C, 0x15370, 0x15394, 0x153B0, 0x153B4]
    nested = dict(table=base, bytes=32, sha256=SHA(b(base, 32)), raw_hex=b(base, 32).hex(),
                  source_LBU_PC=0x1534A, consumer_JR_PC=0x15362,
                  source_u8_domain=[0, 255], index_formula='(u8[initial_s0+5] >> 2) & 7',
                  finite_index_domain=[0, 7], entries=nested_entries,
                  formula='(table_base+u32[table_base+4*index]) modulo2^32; JR clears bit0',
                  relative_fixup_obligation='Each stored word is target-minus-table-base, not an arbitrary-placement constant.')

    roots = sorted({r['target'] for t in prior['table_proofs'] for r in t['entries']})
    assert len(roots) == 13
    tables = [dict(t, certificate_path=str(PRIOR), certificate_sha256=SHA(PRIOR.read_bytes()))
              for t in prior['table_proofs']] + [nested]
    allnodes, owners, graphs = {}, {}, []
    # Inventory families are explicit selection policies, not recovered original
    # function bounds. Linear fallthrough never stops merely at either limit.
    for entry in roots:
        lower, upper = (0x12B24, 0x12BC8) if entry < 0x14000 else (0x14D2E, 0x154A6)
        pending = [entry]
        nodes, transfers, calls, limits = {}, [], [], []
        while pending:
            pc = pending.pop()
            if pc in nodes:
                continue
            if pc in oldstarts:
                transfers.append(dict(target=pc, kind='old_existing_entry', **oldstarts[pc]))
                continue
            if not 0x8000 <= pc < 0x1AC00:
                limits.append(dict(PC=pc, reason='outside supplied image'))
                continue
            assert pc not in oldbytes, 'New entry inside an old instruction'
            if len(nodes) >= 4096:
                limits.append(dict(PC=pc, reason='explicit4096-node limit, not completion'))
                break
            width, kind, edges, call = flow(pc)
            if kind == 'unsupported_or_invalid' or pc+width > 0x1AC00:
                limits.append(dict(PC=pc, reason='invalid/unsupported/truncated raw instruction'))
                continue
            for a in range(pc, pc+width):
                assert a not in oldbytes, 'New storage overlaps old code'
                assert not any(x['kind'] != 'code' and x['originalVA'] <= a < x['originalVA']+x['bytes'] for x in alloc.values())
            if pc == 0x15362:
                assert kind == 'indirect_tail'
                kind = 'certified_finite_local_table_dispatch'
                edges = nested_targets
            row = dict(va=pc, bytes=width, raw_hex=b(pc, width).hex(), flow=kind, successors=edges)
            nodes[pc] = row
            if call:
                calls.append(dict(site=pc, **call))
            for target in edges:
                if target in oldstarts:
                    transfers.append(dict(sourcePC=pc, target=target, kind='existing_code_edge',
                                           source_flow=kind, **oldstarts[target]))
                elif not lower <= target < upper and kind != 'linear':
                    transfers.append(dict(sourcePC=pc, target=target, kind='external_direct_control',
                                           source_flow=kind, preserve_original_no_link_jump=kind == 'direct_jump'))
                else:
                    pending.append(target)
        assert not limits, limits
        for pc, row in nodes.items():
            if pc in allnodes:
                assert allnodes[pc] == row
            allnodes[pc] = row
            owners.setdefault(pc, []).append(entry)
        graphs.append(dict(entry=entry, family_inventory_policy=[lower, upper],
                           inventory_policy_is_not_original_function_extent=True,
                           linear_fallthrough_not_cut_at_policy_boundary=True,
                           instructions=[nodes[x] for x in sorted(nodes)],
                           calls=calls, outgoing=transfers, limits=limits,
                           callee_return_assumed_for_local_continuation=True,
                           no_return_or_external_ABI_not_proved=True))
    occupied = {}
    for pc, row in sorted(allnodes.items()):
        for a in range(pc, pc+row['bytes']):
            assert a not in occupied or occupied[a] == pc
            occupied[a] = pc
    ranges = []
    for pc, row in sorted(allnodes.items()):
        if not ranges or ranges[-1]['end_exclusive'] != pc:
            ranges.append(dict(originalVA=pc, end_exclusive=pc+row['bytes'], instruction_starts=[pc]))
        else:
            ranges[-1]['end_exclusive'] = pc+row['bytes']
            ranges[-1]['instruction_starts'].append(pc)
    replay = []
    for r in ranges:
        start, end = r['originalVA'], r['end_exclusive']
        r.update(bytes=end-start, sha256=SHA(b(start, end-start)), raw_hex=b(start, end-start).hex(),
                 top_level_case_entries=[x for x in roots if start <= x < end],
                 nested_case_entries=[x for x in nested_targets if start <= x < end])
        cmd = [str(R2), '-a', 'riscv', '-b', '32', '-m', '0x8000', '-q', '-c',
               f'e scr.color=0; pDj {end-start} @ 0x{start:X}; q', str(FW)]
        replay.append(cmd)
        proc = subprocess.run(cmd, capture_output=True, check=True)
        decoded = json.loads(proc.stdout)
        assert len(decoded) == len(r['instruction_starts'])
        for op in decoded:
            pc = op['addr']
            row = allnodes[pc]
            assert op['size'] == row['bytes'] and op['bytes'] == row['raw_hex']
            assert 'invalid' not in op['disasm'] and 'illegal' not in op['disasm']
            row['disassembly'] = op['disasm']
    for g in graphs:
        g['reachable_ranges'] = []
        for row in g['instructions']:
            row['disassembly'] = allnodes[row['va']]['disassembly']
            rs = g['reachable_ranges']
            if not rs or rs[-1][1] != row['va']:
                rs.append([row['va'], row['va']+row['bytes']])
            else:
                rs[-1][1] += row['bytes']
        g['reachable_bytes'] = sum(z-a for a, z in g['reachable_ranges'])
    # Existing section-backed public identities/offsets, never numeric ABS aliases.
    def existing_identity(target):
        if target not in oldstarts:
            return None
        at = oldstarts[target]
        exact = [s for s in publics if s['originalVA'] == target]
        earlier = [s for s in publics if s['section'] == at['section'] and s['section_offset'] <= at['offset']]
        earlier.sort(key=lambda s: s['section_offset'], reverse=True)
        return dict(originalVA=target, **at, exact_public_symbols=exact,
                    public_symbol_plus_offset_options=[dict(symbol=s['name'], addend=target-s['originalVA'],
                                                           section=s['section']) for s in earlier],
                    new_existing_code_view_required_if_no_public_identity=not exact,
                    view_contract='NOTYPE,size0,section-relative to this exact existing section; no new storage or ABS provider')
    existing_targets = sorted({e['target'] for g in graphs for e in g['outgoing'] if e['target'] in oldstarts})
    callsites = {c['site']: c for g in graphs for c in g['calls']}
    existing_targets += [c['target'] for c in callsites.values() if 'target' in c and c['target'] in oldstarts]
    existing_targets = sorted(set(existing_targets))
    outgoing = {(e.get('sourcePC'), e['target'], e['kind']): e for g in graphs for e in g['outgoing']}
    external = [e for e in outgoing.values() if e['kind'] == 'external_direct_control']
    new_direct_calls = [c for c in callsites.values() if 'target' in c and c['target'] not in oldstarts and c['target'] not in allnodes]
    pcrel = []
    for pc, row in sorted(allnodes.items()):
        if row['bytes'] != 4 or word(pc) & 127 != 0x17 or pc+4 not in allnodes:
            continue
        a, lo = word(pc), word(pc+4)
        rd = a >> 7 & 31
        if lo & 0x707F == 0x13 and lo >> 7 & 31 == rd == lo >> 15 & 31:
            target = (pc+(a & 0xFFFFF000)+ns['S'](lo >> 20, 12)) & 0xFFFFFFFF
            pcrel.append(dict(highPC=pc, lowPC=pc+4, target=target, destination_register=rd,
                             raw_hex=b(pc, 8).hex(), semantics='Address materialization only unless separately proved consumer'))
    table_objects = []
    for table in tables:
        base = table.get('table', table.get('base'))
        if base is None:
            base = table['table']
        size = table.get('bytes', table.get('minimum_observed_read_bytes'))
        entries = table['entries']
        table_objects.append(dict(originalVA=base, bytes=size, raw_hex=b(base, size).hex(),
                                  sha256=SHA(b(base, size)), address_symbol=f'__tsl9v4160_address_{base:x}',
                                  address_view_type='NOTYPE', address_view_size=0,
                                  observed_carrier_type='OBJECT', observed_carrier_size=size,
                                  entries=entries, full_original_object_extent_proved=False,
                                  relocation_contract='Each word stores target-table_base; preserve exact target and base identities with semantic relocation/fixed-layout checks.'))
    triage = dict(schema='ID2966-table-case-finite-local-CFG-triage-v1', passed=True,
                  source=dict(path=str(FW), sha256=SHA(image), bytes=len(image)), model_base=0x8000,
                  baseline_receipt=dict(path=str(RECEIPT), sha256=SHA(RECEIPT.read_bytes())),
                  baseline_actual_object=dict(path=str(objpath), sha256=obj['sha256']),
                  baseline_allocations=alloc, prior_table_proof=dict(path=str(PRIOR), sha256=SHA(PRIOR.read_bytes())),
                  raw_decoder=dict(path=str(DECODER), sha256=SHA(DECODER.read_bytes())),
                  inspect_script=dict(path=str(Path(__file__)), sha256=SHA(Path(__file__).read_bytes())),
                  top_level_case_roots=roots, nested_dispatch_proof=nested,
                  graphs=graphs, instructions=[allnodes[x] for x in sorted(allnodes)],
                  physical_ranges=ranges, new_union_bytes=len(occupied), instruction_count=len(allnodes),
                  new_shared_nodes=[dict(PC=pc, owner_entries=es) for pc, es in sorted(owners.items()) if len(es) > 1],
                  unique_calls=list(callsites.values()), unique_outgoing=list(outgoing.values()),
                  materialized_addresses=pcrel, unresolved_indirect_sites=[dict(PC=pc, flow=x['flow']) for pc, x in allnodes.items() if x['flow'] in ('indirect_call', 'indirect_tail')],
                  limits=[], old_storage_overlap=[], original_complete_function_extent_proved=False,
                  external_direct_edges_are_unprovided_obligations=True,
                  r2=dict(path=str(R2), sha256=SHA(R2.read_bytes()), replay_commands=replay),
                  network=False, firmware_executed=False, CPU_emulation=False, hardware=False, native_provider_generated=False)
    relationships = dict(schema='ID2966-table-case-link-relationships-v1',
                         baseline_receipt=triage['baseline_receipt'], baseline_actual_object=triage['baseline_actual_object'],
                         tables=table_objects, physical_ranges=ranges,
                         existing_code_target_identities=[existing_identity(t) for t in existing_targets],
                         external_direct_control_edges=external, new_external_direct_call_sites=new_direct_calls,
                         all_direct_call_sites=list(callsites.values()), materialized_address_sites=pcrel,
                         source_C_ABI_proved=False, symbol_type_guidance='Case/fragment labels do not prove original C function ABI. Old code views must remain size0 section-backed NOTYPE with no storage.',
                         inventory_boundary_policy='Family bounds only classify explicit outward control as external obligations. Linear fallthrough is always extended or reaches actual old storage; no hardcut PASS.',
                         relative_table_movement_safe_without_fixup=False)
    boundary_path = W / 'experiments/tsl9-v4160-startup/evidence/direct-expansion-cfg.json'
    boundary = json.loads(boundary_path.read_text())
    boundary_graph = next(g for g in boundary['graphs'] if g['entry'] == 0x12B24)
    boundary_row = next(i for i in boundary_graph['instructions'] if i['va'] == 0x12B7A)
    old_name = '.text.tsl9v4160.direct_expansion_12b7a'
    assert oldstarts[0x12B7A] == dict(section=old_name, offset=0, bytes=2)
    assert alloc[old_name]['bytes'] == 8 and not [s for s in publics if s['originalVA'] == 0x12B7A]
    relationships['existing_code_views'] = [dict(
        suggested_symbol='__tsl9v4160_case_existing_12b7a', originalVA=0x12B7A,
        existing_section=old_name, section_offset=0, existing_section_bytes=8,
        existing_section_sha256=SHA(b(0x12B7A, 8)), existing_section_raw_hex=b(0x12B7A, 8).hex(),
        ELF_type='NOTYPE', size=0, section_relative=True, ABS_allowed=False,
        allocate_new_bytes=False, original_function_ABI_proved=False,
        boundary_CFG=dict(path=str(boundary_path), sha256=SHA(boundary_path.read_bytes()),
                          owner_root=0x12B24, raw_instruction=boundary_row,
                          prior_reachable_ranges=boundary_graph['reachable_ranges']))]
    (OUT/'triage.json').write_text(json.dumps(triage, indent=2)+'\n', encoding='utf-8')
    (OUT/'relationships.json').write_text(json.dumps(relationships, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(roots=len(roots), new_bytes=len(occupied), instructions=len(allnodes),
                          ranges=[(hex(r['originalVA']), hex(r['end_exclusive']), r['bytes']) for r in ranges],
                          outside_control_edges=len(external), new_external_call_sites=len(new_direct_calls),
                          existing_targets=existing_targets, unresolved_indirect=triage['unresolved_indirect_sites'])))


if __name__ == '__main__':
    main()
