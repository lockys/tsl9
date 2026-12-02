"""Independent residual callback storage/control checks; no producer or target run."""
from collections import Counter, deque


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def locals_of(elf, absolute_index):
    return Counter((elf.sections[s['index']]['name'], s['name'], s['value'],
                    s['size'], s['type'], s['binding'], s['other'])
                   for s in elf.symbols
                   if not s['binding'] and s['index'] not in (0, absolute_index)
                   and elf.sections[s['index']]['flags'] & 2)


def module_gate(a, helper, elf, plan):
    """Reject actual mutated module ELFs using the same independent predicate."""
    alloc = {x['name']: dict(x, flags=6) for x in plan['sections']}
    definitions = {x['name']: x for x in plan['defined_symbols']}
    a.allocations(elf, alloc)
    a.providers(elf, definitions, alloc)
    need(plan['RO_bytes'] == 0 and not plan['relative32_expressions']
         and not plan['existing_code_views'], 'No-new-data-relative-words-or-codeviews')
    actual = {s['name'] for s in elf.symbols
              if s['name'] and s['binding'] and s['index'] != 0}
    need(actual == set(definitions), 'Only-private-real-module-definitions')
    need(not any(s['type'] == 2 for s in elf.symbols), 'No-invented-FUNC-or-C-ABI')
    for name, definition in definitions.items():
        symbol = elf.symbol(name)
        need(definition['elf_type'] == 0 and definition['size'] == 0
             and (symbol['type'], symbol['size'], symbol['binding'], symbol['other'])
             == (0, 0, 1, 0), 'Private-section-backed-default-visible-NOTYPE0')
    forbidden = set(plan['all_original_baseline_UND_required_to_remain_UND'])
    need(not any(s['name'] in forbidden for s in elf.symbols),
         'No-original-canonical-definition-declaration-or-local-alias')
    need(elf.und() == set(plan['expected_undefined_symbols']), 'Exact-module-UND')
    for name in elf.und():
        s = elf.symbol(name)
        need((s['index'], s['value'], s['type'], s['size'], s['binding'], s['other'])
             == (0, 0, 0, 0, 1, 0), 'Undefined-role-has-no-fabricated-signature')
    addresses = {n: x['originalVA'] for n, x in plan['expected_undefined_symbols'].items()}
    delta = Counter((x['section'], x['offset'], x['type_number'],
                     x['target_originalVA'] + x['addend']) for x in plan['relocations'])
    need(a.canonical(elf, alloc, addresses) == delta,
         'Complete-module-semantic-RELA-Counter')


def runtime(a, helper, elf, witness, allocations, addresses, snapshot, plan, cfg, oldalloc):
    expected = {x['va']: x for x in cfg['instructions']}
    need(len(expected) == len(cfg['instructions']), 'One-CFG-row-per-physical-instruction')
    rows = {}
    for section in plan['sections']:
        need(section['kind'] == 'code', 'Only-original-conditional-code-storage')
        data = elf.bysection[section['name']]['data']
        offset = 0
        while offset < len(data):
            width = 4 if int.from_bytes(data[offset:offset+2], 'little') & 3 == 3 else 2
            pc = section['originalVA'] + offset
            raw = data[offset:offset+width]
            need(len(raw) == width and raw == a.raw[pc-0x8000:pc-0x8000+width]
                 and pc in expected and expected[pc]['bytes'] == width
                 and expected[pc]['raw_hex'] == raw.hex() and pc not in rows,
                 'Actual-new-instruction-original-bytes-and-unique-CFG-partition')
            rows[pc] = raw
            offset += width
    need(set(rows) == set(expected) and len(rows) == 109
         and sum(map(len, rows.values())) == plan['code_bytes'] == 318,
         'Exact-318B-109-instruction-union-no-holes-filled')
    covered = set()
    old_stops = []
    for graph in cfg['graphs']:
        need(not any(graph.get(k, []) for k in
                     ('outside_edges', 'unsupported', 'r2_mismatches', 'instruction_conflicts')),
             'No-unrepresented-CFG-edge-or-distance-cutoff')
        seen = set()
        pending = deque([graph['entry']])
        while pending:
            pc = pending.popleft()
            if pc in seen:
                continue
            if pc not in rows:
                need(pc in snapshot['rows'] and any(x['kind'] == 'code'
                     and x['originalVA'] <= pc < x['originalVA'] + x['bytes']
                     for x in oldalloc.values()), 'Only-true-old-instruction-boundary-stop')
                old_stops.append({'entry': graph['entry'], 'target': pc})
                continue
            seen.add(pc)
            raw = rows[pc]
            value = int.from_bytes(raw, 'little')
            direct = helper.direct(pc, len(raw), value)
            indirect = helper.indirect(pc, len(raw), value)
            if direct:
                call = ((direct[0] == 17 and (value >> 7) & 31 != 0)
                        or (direct[0] == 45 and value & 0xe003 == 0x2001))
                flow = ('direct_call' if call else 'conditional_branch'
                        if direct[0] in (16, 44) else 'direct_jump')
                targets = ([pc+len(raw)] if call else [direct[1], pc+len(raw)]
                           if direct[0] in (16, 44) else [direct[1]])
            elif indirect:
                flow = {'indirect-call': 'indirect_call',
                        'non-return-indirect-jump': 'indirect_tail',
                        'return-via-ra': 'return'}[indirect['kind']]
                targets = [pc+len(raw)] if indirect['kind'] == 'indirect-call' else []
            else:
                flow, targets = 'linear', [pc+len(raw)]
            need((flow, targets) == (expected[pc]['flow'], expected[pc]['successors']),
                 'Raw-opcode-control-and-sequential-successors-match-CFG')
            pending.extend(targets)
        need(seen == {x['va'] for x in graph['instructions']},
             'Each-root-reachable-instruction-set-not-enclosing-span')
        covered |= seen
    need(covered == set(rows), 'Every-new-instruction-required-by-conditional-root-graph')
    controls, indirects = [], []
    for pc, raw in sorted(rows.items()):
        value = int.from_bytes(raw, 'little')
        direct = helper.direct(pc, len(raw), value)
        indirect = helper.indirect(pc, len(raw), value)
        if indirect:
            indirects.append(indirect)
        need(not (len(raw) == 4 and value & 127 == 0x17), 'No-new-AUIPC-or-hidden-materialization')
        if not direct:
            continue
        owner = next(x for x in plan['sections']
                     if x['originalVA'] <= pc < x['originalVA']+x['bytes'])
        matches = [r for r in elf.relocations if r['section'] == owner['name']
                   and (r['offset'], r['type']) == (pc-owner['originalVA'], direct[0])]
        need(len(matches) == 1 and a.normalize(elf, matches[0], allocations, addresses)
             == direct[1], 'One-exact-semantic-RELA-for-every-new-direct-opcode')
        s = matches[0]['symbol']
        need(s['index'] not in (0, helper.SHN_ABS)
             and elf.sections[s['index']]['flags'] & 4
             and direct[1] in snapshot['rows'], 'Direct-target-true-existing-code-provider')
        controls.append(dict(sourcePC=pc, type=direct[0], target=direct[1],
                             symbol=s['name'], addend=matches[0]['addend']))
    need(len(controls) == len(plan['relocations']) == 24
         and not cfg['normal_PCREL_pairs'] and not cfg['special_AUIPC'],
         'All-24-records-are-raw-direct-controls-no-new-materialized-domain')
    ingress = [x for x in snapshot['direct_edges']
               if x['target'] in rows and x['sourcePC'] not in rows]
    linear = []
    for pc, raw in snapshot['rows'].items():
        if pc in rows or pc+len(raw) not in rows:
            continue
        v = int.from_bytes(raw, 'little')
        d, j = helper.direct(pc, len(raw), v), helper.indirect(pc, len(raw), v)
        call = d and ((d[0] == 17 and (v >> 7) & 31 != 0)
                      or (d[0] == 45 and v & 0xe003 == 0x2001))
        if (d is None and j is None) or (d and d[0] in (16,44)) or call or (j and j['kind']=='indirect-call'):
            linear.append(dict(sourcePC=pc, target=pc+len(raw)))
    relative = [x for x in a.expressions if x['target_originalVA']+x['target_addend'] in rows]
    return dict(passed=True, new_code_bytes=318, instruction_starts=109,
                direct_controls=controls, indirect_transfers=indirects,
                old_instruction_boundary_stops=old_stops,
                current_known_external_direct_entries=ingress,
                current_known_external_linear_entries=linear,
                current_known_symbolic_relative_entries=relative,
                original_callback_consumption_or_ABI_proved=False,
                arbitrary_dynamic_ingress_excluded=False,
                canonical_contracts_closed=0)
