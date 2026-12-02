"""Static callee-write/ASM declaration and SSA lifetime proof; never execution."""
import hashlib
import re

QUARTER = 'tsl9_flash_quarter_9c0a'
CALLEES = ['tsl9_flash_' + n for n in ('unlock_18e98', 'status_18e90', 'erase_18ec4', 'program_18ef2', 'lock_18eb6')]


def need(v, why):
    if not v:
        raise ValueError(why)


def bodies(ir):
    return {m[1]: (m[2], m[3]) for m in re.finditer(r'^define[^\n]*?@([A-Za-z0-9_]+)\(([^\n]*)\)[^\n]*\{\n(.*?)^}', ir, re.M | re.S)}


def calls(ir):
    params, body = bodies(ir)[QUARTER]
    need(params == 'i32 noundef %0, i32 noundef %1', 'Actual quarter has only two scalar inputs')
    pattern = r'(%\d+) = (?:tail )?call (?:noundef )?i32 asm sideeffect "jal ra, ([A-Za-z0-9_]+)", "([^"]+)"\(([^\n]*)\) #\d+'
    result = []
    for m in re.finditer(pattern, body):
        tokens = m[3].split(',')
        outputs, inputs, clobbers = [], [], []
        memory = False
        for token in tokens:
            if token == '~{memory}':
                memory = True
                continue
            q = re.fullmatch(r'(=|~)?\{x(\d+)\}', token)
            need(q is not None, 'Every ASM call constraint is an explicit physical integer register or memory')
            reg = int(q[2])
            need(0 < reg < 32, 'Bounded writable/input GPR')
            (outputs if q[1] == '=' else clobbers if q[1] == '~' else inputs).append(reg)
        arguments = re.findall(r'i32(?: noundef)? (%\d+|-?\d+)', m[4])
        need(len(arguments) == len(inputs) and m[4] == ', '.join('i32 ' + a for a in arguments), 'Each physical input has one ordinary scalar SSA argument')
        need(outputs == [10] and len(set(inputs)) == len(inputs) and len(set(clobbers)) == len(clobbers), 'One actual A0 output and unambiguous input/clobber register declarations')
        result.append(dict(callee=m[2], output=m[1], outputs=outputs, inputs=dict(zip(inputs, arguments)),
                           clobbers=clobbers, memory=memory, start=m.start(), end=m.end(), matched=m[0], constraints=m[3]))
    need([x['callee'] for x in result] == CALLEES and body.count('"jal ra, ') == 5,
         'Five genuine side-effecting quarter ASM call boundaries in source order')
    return body, result


def coverage(ir, machine, require_complete=True):
    body, sites = calls(ir)
    gaps = []
    contracts = []
    for site in sites:
        name = site['callee']
        rows = machine[name]
        need(not any(x['op'] in ('jal', 'jalr') and x['rd'] == 1 for x in rows), 'Every actual admitted ASM callee is a closed machine leaf')
        written = {x['rd'] for x in rows if x['rd'] not in (None, 0)}
        declared = set(site['outputs']) | set(site['clobbers'])
        absent = sorted(written - declared)
        for reg in absent:
            gaps.append(dict(callee=name, register=reg))
        need(1 in site['clobbers'], 'Actual JAL writes RA, which must be declared independently of the leaf')
        need(site['memory'], 'Every genuine memory-touching callee has a declared ASM memory effect')
        input_only = set(site['inputs']) - set(site['outputs']) - set(site['clobbers'])
        need(not (written & input_only), 'Any modified input register must also be an output or clobber')
        need(10 in site['inputs'], 'A0 ordinary incoming value supplied as well as captured result')
        need(any(x['memory_width'] for x in rows), 'Real actual callee memory effects are present, no empty provider')
        contracts.append(dict(callee=name, actual_own_written_GPRs=sorted(written), outputs=site['outputs'],
                              input_register_values={str(k): v for k, v in site['inputs'].items()},
                              input_only_preserved=sorted(input_only), clobbers=site['clobbers'],
                              memory_effect_declared=site['memory'], missing=absent))
    if require_complete:
        need(not gaps, 'Actual machine callee writes missing from ASM declarations: ' + str(gaps))
    return dict(calls=contracts, missing=gaps, complete=not gaps, actual_machine_writes_used=True)


def lifetimes(ir, machine):
    body, sites = calls(ir)
    byname = {x['callee']: x for x in sites}
    # The pointer and loaded value are derived from actual SSA definitions,
    # rather than substituting the source parameter for a fresh frame reload.
    allocation = re.search(r'(%\d+) = alloca %struct\.anon, align 4', body)
    need(allocation is not None and body.count('alloca ') == 1, 'Exactly the genuine private frame object')
    frame = allocation[1]
    pointer = re.search(r'(%\d+) = getelementptr inbounds %struct\.anon, ptr ' + re.escape(frame) + r', i32 0, i32 1', body)
    need(pointer is not None, 'Actual frame source field SSA pointer')
    ptr = pointer[1]
    store = re.search(r'store volatile i32 %1, ptr ' + re.escape(ptr) + r', align 4', body)
    load = re.search(r'(%\d+) = load volatile i32, ptr ' + re.escape(ptr) + r', align 4', body)
    need(store is not None and load is not None, 'Incoming source saved and fresh volatile source field reloaded')
    unlock, status, erase, program, lock = sites
    need(store.start() < unlock['start'] < erase['end'] < load.start() < program['start'],
         'Saved source lifetime spans calls and is freshly loaded after erase before program')
    need(unlock['inputs'] == {10: '%0'} and status['inputs'] == {10: '49'}
         and erase['inputs'] == {10: '%0'} and program['inputs'] == {11: load[1], 10: '%0'}
         and lock['inputs'] == {10: program['output']}, 'Actual ordinary input origins: destination/status/source/program A0')
    need(re.findall(r'^\s*ret i32 ([^\n]+)', body, re.M) == [lock['output']], 'Quarter returns the actual lock A0 result')
    mask = re.search(r'(%\d+) = (?:tail )?call (?:noundef )?i32 asm sideeffect "li \$0,136", "=\{x8\},~\{memory\}"\(\)', body)
    need(mask is not None, 'Real fixed S0 CSR mask scalar definition')
    csr = re.findall(r'asm sideeffect "(csrc|csrs) 0x800, \$0", "\{x8\},~\{memory\}"\(i32 ' + re.escape(mask[1]) + r'\)', body)
    need(csr == ['csrc', 'csrs'], 'Same actual S0 mask across matching CSR operations')
    need(body.index('"csrc 0x800') < unlock['start'] and lock['end'] < body.index('"csrs 0x800'), 'CSR boundaries surround five actual calls')
    need('"{x9},~{memory}"(i32 %0)' in body, 'Destination genuinely anchored in S1')
    written = {x['rd'] for name in CALLEES for x in machine[name] if x['rd'] not in (None, 0)}
    need(not (written & {2, 3, 4, 8, 9}), 'Actual leaf providers preserve SP/GP/TP and live S0/S1')
    for name in CALLEES:
        _, callee = bodies(ir)[name]
        need(not re.search(r'\b(?:load|store) (?!volatile)', callee), 'Callee ordinary memory effect is not hidden nonvolatile access')
        need(not re.search(r'\bcall[^\n]*@[A-Za-z_]', callee), 'Callee has no hidden runtime provider call')
    return dict(fresh_frame_source_reload=True, source_reload_after_erase=True,
                destination_origin='entry A0 anchored in S1', source_origin='fresh frame source field after erase',
                status_argument=49, lock_input_origin='actual program A0 output', return_origin='actual lock A0 output',
                live_S0_CSR_and_S1_destination_preserved_by_actual_callees=True,
                input_only_program_A1_preserved=True, all_memory_effects_declared=True,
                private_frame_and_no_async_premises_required=True)


def negatives(ir, machine):
    _, sites = calls(ir)
    byname = {x['callee']: x for x in sites}
    trials = []
    for name, reg, label in [('unlock_18e98', 11, 'remove_unlock_A1'), ('erase_18ec4', 11, 'remove_erase_A1'),
                             ('status_18e90', 15, 'remove_status_A5'), ('program_18ef2', 16, 'remove_program_A6'),
                             ('unlock_18e98', 1, 'remove_call_RA')]:
        site = byname['tsl9_flash_' + name]
        needle = ',~{x' + str(reg) + '}'
        need(site['matched'].count(needle) == 1, 'One actual register declaration mutation')
        replacement = site['matched'].replace(needle, '', 1)
        trials.append((label, ir.replace(site['matched'], replacement, 1), 'coverage'))
    site = byname['tsl9_flash_program_18ef2']
    need(site['matched'].count(',~{memory}') == 1, 'One genuine memory-clobber site')
    trials.append(('remove_program_memory', ir.replace(site['matched'], site['matched'].replace(',~{memory}', '', 1), 1), 'coverage'))
    source_value = site['inputs'][11]
    needle = '(i32 ' + source_value + ', i32 %0)'
    need(needle in site['matched'], 'Actual program source-origin mutation site')
    trials.append(('replace_fresh_source_with_entry_source', ir.replace(site['matched'], site['matched'].replace(needle, '(i32 %1, i32 %0)', 1), 1), 'lifetimes'))
    site = byname['tsl9_flash_lock_18eb6']
    needle = '(i32 ' + site['inputs'][10] + ')'
    trials.append(('replace_program_A0_with_destination', ir.replace(site['matched'], site['matched'].replace(needle, '(i32 %0)', 1), 1), 'lifetimes'))
    result = []
    for label, changed, gate in trials:
        need(changed != ir, 'Actual emitted-IR bytes changed')
        try:
            (coverage if gate == 'coverage' else lifetimes)(changed, machine)
        except ValueError as error:
            result.append(dict(case=label, gate=gate, rejected=True, reason=str(error),
                               changed_IR_sha256=hashlib.sha256(changed.encode()).hexdigest()))
        else:
            raise ValueError('Accepted incorrect actual compiler contract ' + label)
    return result


def raw_negatives(ir, machine, blobs, fields, ctx):
    out = []
    cases = [('tsl9_flash_status_18e90', 'lui', 15, 'callee_status_new_A4_write'),
             ('tsl9_flash_program_18ef2', 'lw', 16, 'callee_program_new_A7_write')]
    for name, opcode, destination, label in cases:
        row = next(x for x in machine[name] if x['op'] == opcode and x['rd'] == destination)
        need(row['bytes'] == 4, 'Actual 32-bit raw register-field control')
        raw = bytearray(blobs[name])
        raw[row['PC']] ^= 0x80
        changed = fields['rows'](bytes(raw), 0, ctx)
        newrow = next(x for x in changed if x['PC'] == row['PC'])
        need(newrow['rd'] == destination ^ 1 and all(newrow[k] == row[k] for k in row if k not in ('rd', 'raw_hex')),
             'Exactly one actual destination-register field changed')
        altered = dict(machine)
        altered[name] = changed
        try:
            coverage(ir, altered)
        except ValueError as error:
            out.append(dict(case=label, gate='actual_raw_callee_writes_vs_unchanged_IR_constraints',
                            callee=name, PC=row['PC'], old_RD=destination, new_RD=newrow['rd'],
                            changed_machine_sha256=hashlib.sha256(raw).hexdigest(), rejected=True, reason=str(error)))
        else:
            raise ValueError('Accepted new undeclared actual callee write ' + label)
    return out
