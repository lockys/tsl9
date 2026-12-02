"""Bounded source/actual-ELF data-address review. No compiler, linker or target."""
import argparse
import collections
import hashlib
import json
import runpy
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
FW = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
STAGE = W / 'exports/v4160-callback-address-stage.json'
READER = W / 'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
DECODER = W / 'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/gap-code/check-gap.py'
PRIOR = {
    'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/local-read-proof.json': '02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d',
    'apk-analysis/tsl9-v4160-data-frontier-2026-10-21/parameter-data/report.json': 'dd9953932b478fc97d6dd0ac31199a70d950bdaab2c34fc2978d68a6e33caa8d',
    'apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/code/proposal.json': 'e350d7fd3a7b97ea55bbc026d702832127e4f0bba34bd9f6e411e4299024aa61',
}
SITES = {
    0x19DE0: 0x887A, 0x19DFC: 0x8FBC, 0x1A078: 0xCF4E, 0x1A0D8: 0xD2CC,
    0x1A430: 0xEFAC, 0x1A454: 0xEFEE, 0x1A478: 0xEFF8, 0x1AAE8: 0x1783A,
    0x1AB48: 0xA14E, 0x1A638: 0x12036, 0x1A668: 0x1237A, 0x1A674: 0x12372,
}
CONDITIONAL = {0x1A638, 0x1A668, 0x1A674}
RECORDS = {
    0x19DE0: (0x8B90, 0, 0x85C8), 0x19DFC: (0, 0x888C, 0),
    0x1A668: (0x10D30, 0x10D2E, 0), 0x1A674: (0x10C36, 0x11544, 0x10C34),
}
EXPECTED_GAPS = [
    (0x1A088, 0x1A0DC), (0x1A452, 0x1A454), (0x1A476, 0x1A478),
    (0x1A4E2, 0x1A4E4), (0x1A606, 0x1A608), (0x1A611, 0x1A614),
    (0x1A61B, 0x1A61C), (0x1A627, 0x1A628), (0x1A62B, 0x1A62C),
    (0x1A636, 0x1A680), (0x1A6A1, 0x1A6A4), (0x1AAE8, 0x1AB04),
    (0x1AB32, 0x1AB34), (0x1AB37, 0x1AB44), (0x1AB46, 0x1AB50),
    (0x1AB58, 0x1AB59), (0x1ABE0, 0x1AC00),
]
CRITICAL = {
    0xCF0A: '03473703', 0xCF3A: '83474500', 0xCF3E: '1207', 0xCF40: '93861700',
    0xCF44: 'bd8a', 0xCF46: 'c19b', 0xCF48: 'd58f', 0xCF4A: '2302f500',
    0xCF56: '3e97', 0xCF58: '3697', 0xCF5A: '83470700',
    0xD2C6: '13853400', 0xD2CA: '0d46', 0xD2D4: '8297',
    0x17832: '83c72117', 0x17836: '13962700', 0x17842: 'b296', 0x17844: '9442',
    0x17856: '8507', 0x17858: '1d47', 0x1785A: 'b3e7e702', 0x17868: '2389f116',
    0xA146: '83c7010b', 0xA14A: '13971700', 0xA156: 'ba97', 0xA158: '83d70700',
    0xEE40: '83d78714', 0xEE48: '03572714', 0xEE54: '63e5e702',
    0xEE7E: '5840', 0xEE80: '8607', 0xEE84: 'ba97', 0xEE86: '03d60700',
    0xEE94: 'efa00fa9', 0xEFB8: '232af7fc', 0xEFBC: 'c547',
    0xEFC6: '2312f7fc', 0xEFF6: '7dbf', 0xF004: '2324f7f8', 0xF008: '93075003', 0xF00C: '4dbf',
    0x12046: '83c70a00', 0x1204A: '93151a00', 0x1204E: '1946',
    0x12050: 'be95', 0x12052: 'b3859503', 0x12056: '8327cd03', 0x1205C: 'e295', 0x1205E: '8297',
    0x12066: '83470700', 0x12072: '2300f700',
    0x8876: '83a7471a', 0x8882: '8145', 0x8884: '8297',
    0x8FB8: '83270413', 0x8FC4: '4146', 0x8FC6: '9145', 0x8FC8: '13850100', 0x8FCC: '8297',
    0x1236A: 'b7070400', 0x1236E: '83a7071b', 0x12382: '8297',
}

sha = lambda b: hashlib.sha256(b).hexdigest()
load = lambda p: json.loads(Path(p).read_bytes())
enc = lambda j: (json.dumps(j, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
rel = lambda p: Path(p).resolve().relative_to(W).as_posix()
sx = lambda v, n: v - (1 << n) if v & (1 << (n - 1)) else v


def intervals(values):
    out = []
    for value in sorted(set(values)):
        if out and out[-1][1] == value:
            out[-1][1] += 1
        else:
            out.append([value, value + 1])
    return out


def span(start, end):
    return dict(originalVA=start, end_exclusive=end, bytes=end - start)


def canonical(va):
    return '__tsl9v4160_' + ('conditional_address_' if va in CONDITIONAL else 'address_') + f'{va:x}'


def symview(e, s):
    return dict(name=s['name'], section=e['sections'][s['section']]['name'], section_value=s['value'],
                size=s['size'], elf_type=s['type'], bind=s['bind'], st_other=s['other'])


def derive():
    assert sha(READER.read_bytes()) == '735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    assert sha(DECODER.read_bytes()) == '124f2676dbec9084a4ab8ad00ec583842e4e7d16b8418ed8b5d37f3a08fd92a0'
    for name, digest in PRIOR.items():
        assert sha((W / name).read_bytes()) == digest, name
    raw = FW.read_bytes()
    assert len(raw) == 76800 and sha(raw) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    stage = load(STAGE)
    receipt = Path(stage['receipt'])
    assert sha(receipt.read_bytes()) == stage['receipt_sha256'] == '4902657856615eb9ce94db4c88e93c8d462441067505c1256e7035dce44f77be'
    r = load(receipt)
    assert r['passed'] and len(r['allocations']) == 660 and r['source_coverage_bytes'] == 76420
    alloc = r['allocations']
    parser = runpy.run_path(str(READER), run_name='sealed_metadata_reader_only')
    decoder = runpy.run_path(str(DECODER), run_name='sealed_instruction_width_reader_only')
    modes = {}; e = witness = None
    covered = set()
    for mode in ('c', 'cpp'):
        p = Path(r['modes'][mode]['integrated_object'])
        wp = p.parent / 'ADDRESS-WITNESS-ONLY.elf'
        o = parser['elf'](p); w = parser['elf'](wp)
        assert sha(p.read_bytes()) == r['modes'][mode]['integrated_sha256'] == stage['integrated_sha256']
        assert sha(wp.read_bytes()) == r['modes'][mode]['numeric_witness_sha256'] == stage['numeric_witness_sha256']
        assert o['kind'] == 1 and len(parser['allocated'](o)) == 660 and len(o['relas']) == 8280
        assert parser['und'](o) == {canonical(va) for va in SITES} | {'__tsl9v4160_rom_entry'}
        for name, a in alloc.items():
            s = o['byname'][name]; ws = w['byname'][name]
            assert s['size'] == ws['size'] == a['bytes'] and ws['address'] == a['originalVA']
            if s['type'] == 8:
                continue
            start, end = a['originalVA'], a['originalVA'] + a['bytes']
            assert 0x8000 <= start < end <= 0x1AC00
            assert ws['data'] == raw[start - 0x8000:end - 0x8000]
            covered.update(range(start, end))
        modes[mode] = dict(object=rel(p), object_sha256=sha(p.read_bytes()), numeric_witness=rel(wp),
                           numeric_witness_sha256=sha(wp.read_bytes()))
        if e is None:
            e, witness = o, w
    assert modes['c']['object_sha256'] == modes['cpp']['object_sha256']
    assert modes['c']['numeric_witness_sha256'] == modes['cpp']['numeric_witness_sha256']
    assert len(covered) == 76420
    addresses = {n: parser['named'](witness, n)['value'] for n in parser['und'](e)}
    starts = {pc: (width, word) for a in alloc.values() if a['kind'] == 'code'
              for pc, width, word in decoder['words'](raw, a['originalVA'], a['originalVA'] + a['bytes'])}
    assert len(starts) == 24585
    # r2 views are evidence, not authority for an invalid/truncated last instruction.
    ops = {}; snapshot_limits = []
    for p in sorted(HERE.glob('context-*.json')):
        for x in load(p):
            pc = x['addr']; shown = bytes.fromhex(x['bytes'])
            assert shown == raw[pc - 0x8000:pc - 0x8000 + len(shown)]
            if pc not in starts or len(shown) != x['size'] or starts[pc][0] != x['size']:
                snapshot_limits.append(dict(file=p.name, PC=pc, shown_bytes=len(shown), declared_width=x['size'],
                                            used_as_instruction_evidence=False))
                continue
            if pc in ops:
                assert ops[pc]['bytes'] == x['bytes']
            ops[pc] = x
    for pc, hx in CRITICAL.items():
        assert pc in starts and raw[pc - 0x8000:pc - 0x8000 + len(bytes.fromhex(hx))].hex() == hx
        assert ops[pc]['bytes'] == hx and starts[pc][0] == len(bytes.fromhex(hx))
    # Raw fields for the three local reads: unsigned byte, scaled byte, halfword.
    assert (struct.unpack_from('<I', raw, 0xCF0A - 0x8000)[0] >> 12) & 7 == 4
    assert (struct.unpack_from('<I', raw, 0xCF5A - 0x8000)[0] >> 12) & 7 == 4
    assert (struct.unpack_from('<I', raw, 0xA158 - 0x8000)[0] >> 12) & 7 == 5
    assert struct.unpack_from('<H', raw, 0x17844 - 0x8000)[0] == 0x4294  # C.LW, a3,0(a3)
    potential_byte_offsets = {16 * u8 + nibble for u8 in range(256) for nibble in range(16)}
    potential_word_bytes = {4 * u8 + j for u8 in range(256) for j in range(4)}
    potential_half_bytes = {2 * u8 + j for u8 in range(256) for j in range(2)}
    assert potential_byte_offsets == set(range(4096))
    assert potential_word_bytes == set(range(1024)) and potential_half_bytes == set(range(512))
    gaps = intervals(set(range(0x1A078, 0x1AC00)) - covered)
    assert gaps == [list(x) for x in EXPECTED_GAPS] and sum(b - a for a, b in gaps) == 261
    proposed_intervals = [(0x19DE0, 0x19DEC), (0x19DFC, 0x19E08)]
    for a, b in gaps:
        proposed_intervals += [(a, 0x1A668), (0x1A668, 0x1A674), (0x1A674, b)] if (a, b) == (0x1A636, 0x1A680) else [(a, b)]
    proposed_intervals.sort()
    assert len(proposed_intervals) == 21 and sum(b - a for a, b in proposed_intervals) == 285
    newbytes = set()
    fragments = []
    for start, end in proposed_intervals:
        assert start < end and not (set(range(start, end)) & (covered | newbytes))
        newbytes.update(range(start, end))
        content = raw[start - 0x8000:end - 0x8000]
        role = 'observed-three-word-record-view' if start in RECORDS else 'available-original-read-fragment'
        fragments.append(dict(name=f'.rodata.tsl9v4160.retained_data_{start:x}',
                              symbol=f'__tsl9v4160_retained_data_{start:x}', **span(start, end),
                              kind='RO', flags=2, alignment=1, elf_type=1, bind=1, st_other=0,
                              sha256=sha(content), raw_hex=content.hex(), source_file_offset=start - 0x8000,
                              capture_role=role, original_C_object_extent_proved=False))
    assert len(newbytes) == 285 and len(covered | newbytes) == 76705
    assert not (set(range(0x1A078, 0x1AC00)) - (covered | newbytes))
    # The four 12B layouts have eight actual instruction-start pointers and four nulls.
    records = []
    for va, expected in RECORDS.items():
        values = struct.unpack_from('<III', raw, va - 0x8000)
        assert values == expected
        pointers = []
        for i, value in enumerate(values):
            if value == 0:
                pointers.append(dict(word_offset=4 * i, original_value=0, null_word=True)); continue
            assert value in starts
            owner = [(name, a) for name, a in alloc.items() if a['kind'] == 'code'
                     and a['originalVA'] <= value < a['originalVA'] + a['bytes']]
            assert len(owner) == 1
            name, a = owner[0]; sec = e['byname'][name]
            globals_at_entry = [symview(e, s) for s in e['symbols'] if s['bind'] == 1
                                and s['section'] == sec['index'] and s['value'] == value - a['originalVA']]
            width = starts[value][0]
            pointers.append(dict(word_offset=4 * i, original_value=value, null_word=False,
                                 instruction_start=True, code_section=name, section_originalVA=a['originalVA'],
                                 section_offset=value - a['originalVA'], section_bytes=a['bytes'],
                                 raw_instruction_hex=raw[value - 0x8000:value - 0x8000 + width].hex(),
                                 global_views_at_instruction=globals_at_entry))
        records.append(dict(**span(va, va + 12), source_file_offset=va - 0x8000,
                            sha256=sha(raw[va - 0x8000:va - 0x8000 + 12]), words_LE32=list(values),
                            words=pointers, capture_is_conditional_record_view=True,
                            resident_record_read_extent_or_layout_proved=False,
                            original_C_same_object_or_function_pointer_type_proved=False,
                            pointer_encoding_contract='original-VA fixed u32 words; no new R_RISCV_32 or ADD/SUB relocations',
                            arbitrary_code_relayout_supported=False))
    assert sum(not w['null_word'] for rec in records for w in rec['words']) == 8
    assert sum(w['null_word'] for rec in records for w in rec['words']) == 4
    bindings = []
    for va, hi in SITES.items():
        name = canonical(va); s = parser['named'](e, name)
        assert (s['section'], s['value'], s['size'], s['info'], s['other']) == (0, 0, 0, 16, 0)
        refs = [z for z in e['relas'] if z['symbol']['name'] == name]
        assert len(refs) == 1
        hr = refs[0]
        assert hr['type'] == 23 and hr['addend'] == 0 and alloc[hr['section']]['originalVA'] + hr['offset'] == hi
        low = [z for z in e['relas'] if z['type'] in (24, 25) and parser['norm'](e, z, alloc, addresses) == hi]
        assert len(low) == 1
        lo = low[0]; lowpc = alloc[lo['section']]['originalVA'] + lo['offset']
        assert lowpc == hi + 4 and lo['type'] == 24 and lo['section'] == hr['section']
        assert lo['symbol']['section'] == e['byname'][hr['section']]['index']
        hw, lw = struct.unpack_from('<II', raw, hi - 0x8000)
        rd = (hw >> 7) & 31
        assert hw & 127 == 0x17 and lw & 127 == 0x13 and (lw >> 12) & 7 == 0
        assert (lw >> 15) & 31 == rd == (lw >> 7) & 31
        source_address = (hi + sx(hw & 0xFFFFF000, 32) + sx(lw >> 20, 12)) & 0xFFFFFFFF
        assert source_address == addresses[name] == va
        owners = [(n, a) for n, a in alloc.items() if a['kind'] != 'code' and a['kind'] != 'ram'
                  and a['originalVA'] <= va < a['originalVA'] + a['bytes']]
        assert len(owners) <= 1
        if owners:
            section, a = owners[0]; sec = e['byname'][section]
            assert sec['type'] == 1 and sec['flags'] == 2
            globals_in_owner = [symview(e, z) for z in e['symbols'] if z['section'] == sec['index'] and z['bind'] == 1]
            storage = dict(section=section, section_originalVA=a['originalVA'], section_bytes=a['bytes'],
                           offset=va - a['originalVA'], existing=True, sha256=sha(sec['data']),
                           global_views=globals_in_owner)
        else:
            fs = [f for f in fragments if f['originalVA'] <= va < f['end_exclusive']]
            assert len(fs) == 1
            f = fs[0]
            storage = dict(section=f['name'], section_originalVA=f['originalVA'], section_bytes=f['bytes'],
                           offset=va - f['originalVA'], existing=False, sha256=f['sha256'],
                           global_views=[dict(name=f['symbol'], elf_type=1, bind=1, size=f['bytes'],
                                              section_value=0, st_other=0)])
        bindings.append(dict(canonical=name, originalVA=va, elf_type=0, size=0, bind=1, st_other=0,
                             storage=storage, original_reference=dict(HI_PC=hi, LOW_PC=lowpc,
                             source_section=hr['section'], HI_section_offset=hr['offset'], LOW_section_offset=lo['offset'], HI_RELA_type=23,
                             HI_addend=0, LOW_RELA_type=24, LOW_addend=lo['addend'], LOW_symbol=lo['symbol']['name'],
                             LOW_is_own_HI_section_relative=True, source_register=rd,
                             HI_raw_hex=raw[hi - 0x8000:hi - 0x8000 + 4].hex(),
                             LOW_raw_hex=raw[hi - 0x8000 + 4:hi - 0x8000 + 8].hex()),
                             address_binding_supported=True, original_C_object_extent_or_type_proved=False,
                             runtime_data_contract_still_unproved=True))
    assert sum(b['storage']['existing'] for b in bindings) == 4
    # Current known direct ingress is retained as evidence; no arbitrary-indirect-entry claim.
    regions = {
        'first_U8_and_nibble_read': (0xCF0A, 0xCF5E), 'word_before_mod7': (0x17832, 0x17848),
        'halfword_from_fresh_U8': (0xA146, 0xA15C), 'parameter_guard_to_LHU': (0xEE40, 0xEE8A),
        'derived_pointer_first_U8': (0x1202E, 0x12060),
    }
    incoming = {n: [] for n in regions}
    for pc, (width, word) in starts.items():
        decoded = decoder['direct'](pc, width, word)
        if not decoded:
            continue
        typ, target, call = decoded
        for n, (lo, hi) in regions.items():
            if lo <= target < hi and not (lo <= pc < hi):
                incoming[n].append(dict(source_PC=pc, target_PC=target, type=typ, call=call,
                                        raw_hex=raw[pc - 0x8000:pc - 0x8000 + width].hex()))
    for rows in incoming.values():
        rows.sort(key=lambda x: (x['target_PC'], x['source_PC']))
    domains = []
    for va, size, width, readpc, formula in [
        (0x1A078, 4096, 1, 0xCF5A, '16*fresh_u8 + low_nibble((live_payload_byte4+1)&15)'),
        (0x1AAE8, 1024, 4, 0x17844, '4*fresh_u8, each load width4; later REM7 cannot bound first sample'),
        (0x1AB48, 512, 2, 0xA158, '2*fresh_u8, each load width2'),
    ]:
        end = va + size; available_end = min(end, 0x1AC00)
        domains.append(dict(canonical=canonical(va), originalVA=va, conservative_read_domain_bytes=size,
                            end_exclusive=end, read_width=width, read_PC=readpc, formula=formula,
                            potential_domain_is_observed_execution=False, all_index_values_observed=False,
                            source_intersection=span(va, available_end), missing_original_source=span(available_end, end),
                            current_preserved_bytes=len(set(range(va, available_end)) & covered),
                            proposed_preserved_source_bytes=len(set(range(va, available_end)) & (covered | newbytes)),
                            full_runtime_domain_backed=False, arbitrary_entry_or_mutation_covered=False))
    parameters = []
    for va, count, hi in [(0x1A430, 17, 0xEFAC), (0x1A454, 17, 0xEFEE), (0x1A478, 53, 0xEFF8)]:
        content = raw[va - 0x8000:va - 0x8000 + 2 * count]
        parameters.append(dict(canonical=canonical(va), setter_HI=hi, words=count, bytes=count * 2,
                               words_LE16=list(struct.unpack('<' + 'H' * count, content)), sha256=sha(content),
                               guarded_read_PC=0xEE86, guard_PC=0xEE54, pointer_load_PC=0xEE7E,
                               pointer_store_PC=0xF004 if va == 0x1A478 else 0xEFB8,
                               limit_value_PC=0xF008 if va == 0x1A478 else 0xEFBC, limit_store_PC=0xEFC6,
                               conditional_domain='coherent selected pointer+limit, normal guarded entry, expected state/context',
                               opaque_state_writer_or_alias_IRQ_lifetime_closed=False,
                               unconditional_maximum_original_C_object_extent_proved=False,
                               address_can_bind_existing_storage_without_claiming_runtime_closure=True))
    escapes = {
        canonical(0x19DE0): dict(argument='a2', indirect_PC=0x8884, nominal_slot=0x401A4, local_read_width=None,
                                read_extent_proved=False, record_view_bytes=12),
        canonical(0x19DFC): dict(argument='a3', indirect_PC=0x8FCC, nominal_slot=0x40130,
                                other_arguments=dict(a0='gp', a1=4, a2=16), local_read_width=None,
                                read_extent_proved=False, integers_are_not_proved_read_lengths=True, record_view_bytes=12),
        canonical(0x1A0D8): dict(argument='a1', indirect_PC=0xD2D4, nominal_slot=0x4004C,
                                other_arguments=dict(a0='s1+3', a2=3), local_read_width=None,
                                read_extent_proved=False, integer3_is_not_proved_read_length=True),
        canonical(0x1A638): dict(argument='a1', indirect_PC=0x1205E, nominal_slot=0x4003C,
                                other_arguments=dict(a2=6), local_read_width=None, read_extent_proved=False,
                                first_i0_pointer_formula='1A638+6*fresh_u8', first_pointer_maximum=0x1AC32,
                                later_i0_to3_pointer_formula='1A638+6*(2*i+fresh_u8)',
                                later_conditional_pointer_maximum=0x1AC56,
                                later_requires_normal_return_and_expected_saved_register_context=True,
                                pointer_may_exceed_retained_source=True, actual_outside_source_dereference_proved=False),
        canonical(0x1A668): dict(argument='a1', indirect_PC=0x12382, nominal_slot=0x401B0,
                                local_read_width=None, read_extent_proved=False, record_view_bytes=12),
        canonical(0x1A674): dict(argument='a2', indirect_PC=0x12382, nominal_slot=0x401B0,
                                local_read_width=None, read_extent_proved=False, record_view_bytes=12),
    }
    # Bounded host arithmetic/schema countercases; no mutated firmware is executed.
    negatives = [
        dict(name='1AAE8_first_sample255_not_mod7', passed=(255 * 4 + 3 == 1023 and 1023 >= 28)),
        dict(name='1AB48_first_sample255_not_AND3', passed=(255 * 2 + 1 == 511 and 511 >= 8)),
        dict(name='1A078_first_sample255_nibble15', passed=(255 * 16 + 15 == 4095 and 4095 >= 16)),
        dict(name='1A638_a2_6_does_not_bound_pointer', passed=(0x1A638 + 6 * 255 == 0x1AC32 > 0x1AC00)),
        dict(name='genuine_one_byte_fragment_is_missing_in_old_storage', passed=(0x1AB58 in newbytes and 0x1AB58 not in covered)),
        dict(name='no_image_external_bytes_in_proposed_set', passed=(not any(x >= 0x1AC00 for x in newbytes))),
        dict(name='four_records_are_not_function_ABI_proofs', passed=(all(not z['original_C_same_object_or_function_pointer_type_proved'] for z in records))),
    ]
    assert all(n['passed'] for n in negatives)
    files = [FW, STAGE, receipt, READER, DECODER] + [W / name for name in PRIOR]
    files += sorted(HERE.glob('context-*.json'))
    inputs = {rel(p): sha(p.read_bytes()) for p in files}
    proposal = dict(schema='ID2966-source-bound-data-carrier-proposal-v1', passed=True,
                    baseline_receipt=rel(receipt), baseline_receipt_sha256=sha(receipt.read_bytes()),
                    baseline_actual_object_sha256=modes['c']['object_sha256'],
                    source_firmware=rel(FW), source_sha256=sha(raw), source_load_base_model=0x8000,
                    source_end_exclusive=0x1AC00, sections=fragments, bindings=bindings, records=records,
                    new_RO_bytes=285, new_RO_sections=21, new_RELA=0, new_canonical_address_bindings=12,
                    data_runtime_contracts_still_unproved=[canonical(v) for v in SITES],
                    inherited_callback_runtime_contracts_still_unproved=stage['callback_runtime_contracts_still_unproved'],
                    original_C_object_extents_proved=False, original_VA_fixed_layout_required=True,
                    proposed_expected_remaining_UND=['__tsl9v4160_rom_entry'],
                    source_container_is_not_original_C_object=True, native_integration_performed=False,
                    BIN_generated=False, hardware_or_OTA_ready=False)
    report = dict(schema='ID2966-data-address-obligations-independent-review-v1', passed=True,
                  blocking_findings=[], inputs=inputs,
                  baseline=dict(stage=rel(STAGE), receipt=rel(receipt), receipt_sha256=sha(receipt.read_bytes()),
                                modes=modes, allocations=660, semantic_RELA=len(e['relas']), named_UND=13,
                                source_coverage_bytes=len(covered), captured_code_instruction_starts=len(starts),
                                HI_and_own_LOW_counts=parser['own_low_check'](e, alloc, addresses)),
                  address_bindings=bindings, local_read_domains=domains, parameter_domains=parameters,
                  pointer_escapes=escapes, observed_record_views=records,
                  critical_raw_fields=[dict(PC=pc, width=starts[pc][0], raw_hex=hx, opcode=ops[pc]['opcode'])
                                       for pc, hx in CRITICAL.items()],
                  evidence_preview_corrections=[dict(old_file='context-escape1a0d8.json',
                       old_PC=0xD2C8, old_preview='addi a3, sp, 8',
                       actual_instruction_PC=0xD2C6, actual_raw_hex='13853400', actual_instruction='addi a0, s1, 3',
                       reason='old view began inside a true current four-byte instruction',
                       corrected_file='context-escape1a0d8-corrected.json',
                       storage_or_domain_admission_changed=False)],
                  source_domain_union=dict(**span(0x1A078, 0x1AC00), rationale='available original-source intersection of conservative first-sample byte-read domain at CF5A',
                                           original_missing_intervals=[span(a, b) for a, b in gaps],
                                           original_missing_bytes=261, original_missing_intervals_count=17,
                                           split_74B_interval=dict(prefix=span(0x1A636, 0x1A668), record1=span(0x1A668, 0x1A674), record2=span(0x1A674, 0x1A680)),
                                           proposed_domain_sections=19, proposed_domain_bytes=261,
                                           additional_low_record_sections=2, additional_low_record_bytes=24,
                                           total_proposed_RO_sections=21, total_proposed_RO_bytes=285,
                                           expected_source_coverage_after_proposal=76705,
                                           remaining_unrepresented_original_source_bytes=95,
                                           original_source_external_bytes_filled=0,
                                           source_domain_is_not_original_C_object_or_global_lifetime_proof=True),
                  current_known_ingress=dict(captured_code_sections=sum(a['kind'] == 'code' for a in alloc.values()),
                                             captured_instructions=len(starts),
                                             regions={n: span(*v) for n, v in regions.items()}, raw_direct_incoming=incoming,
                                             all_known_direct_edges_scanned=True,
                                             arbitrary_indirect_entry_or_alias_closed=False,
                                             this_ledger_does_not_claim_global_state_invariants=True),
                  r2_snapshot_limits=snapshot_limits,
                  counts=dict(data_canonicals=12, existing_owner_bases=4, proposed_new_owner_bases=8,
                              canonical_HI20=12, canonical_own_LOW12_I=12, canonical_nonzero_addends=0,
                              conditional_record_views=4, record_nonzero_instruction_pointers=8, record_null_words=4,
                              proposed_RO_sections=21, proposed_RO_bytes=285, proposed_new_RELA=0),
                  address_vs_behavior_judgment=dict(all12_address_only_bindings_supported_after_exact_carrier_admission=True,
                                                   holding_UND_only_for_unknown_ROM_ABI_is_not_required_by_the_source_HI_LOW_references=True,
                                                   data_runtime_contracts_closed=0, callback_runtime_contracts_closed=0,
                                                   all12_runtime_data_unknowns_must_remain_explicit=True,
                                                   address_only_NOTYPE0_is_not_original_C_type_or_object_extent=True,
                                                   record_12B_is_conditional_source_view_not_proved_resident_read_length=True,
                                                   original_VA_fixed_record_words_are_not_symbolic_relocation_closure=True),
                  required_new_gate_conditions=[
                      'Fresh old660/8280/13 stage must pass unchanged; do not weaken any old sealed gate.',
                      'Preserve every old allocation and all old symbol/semantic-RELA multisets; new storage is exactly the21 source intervals,285B, flags2/align1.',
                      'All21 private objects have exact source bytes/extent and no relocations or UND; no canonical is defined by the C carrier unit.',
                      'A separate explicit layer may define exactly12 canonical labels as GLOBAL NOTYPE0/size0/default visibility, true section-relative offsets listed here; reject ABS/FUNC/OBJECT/weak/hidden/wrong offset.',
                      'Keep all old private RO symbols and sizes intact; no 4096B OBJECT, no zero/FF filling beyond source end, no duplicate storage.',
                      'The old1AB58 anchor must remain section-end of its original8B owner; the newly source-admitted byte at1AB58 is separate private storage and does not rewrite the old anchor contract.',
                      'Four records keep exact original-VA words and each nonzero pointer must remain an actual captured instruction start; no added R32 or ADD/SUB relocation is claimed.',
                      'Retain12 runtime-data and10 callback behavior contracts as unproved metadata; the remaining rom_entry UND must stay fatal for strict linking.',
                      'Check fresh C/CPP actual objects and original-VA witnesses; no firmware BIN, target execution, physical readiness or arbitrary re-layout claim follows.',
                  ],
                  host_arithmetic_boundary_checks=negatives,
                  limits=['First-sample domains are conservative value-set bounds under normal local instruction flow, not observed physical reads or a global state/lifetime invariant.',
                          'Opaque resident slot names and numeric integer arguments do not prove a read width, C ABI, record layout, lifetime or actual physical memory access.',
                          'Known raw direct ingress is scanned only within the current captured code; unresolved indirect transfers, IRQ writers and other aliases remain open.',
                          'The proposed21 objects describe a chosen source container representation; original C object boundaries are not recovered.',
                          'No producer/compiler/linker was invoked and no new native artifact was produced by this review.'],
                  native_integration_performed=False, ROOT_modified=False, D_modified=False,
                  network=False, target_executed=False, emulation=False, hardware=False, BIN_generated=False)
    return report, proposal


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true'); g.add_argument('--check', action='store_true')
    args = ap.parse_args()
    report, proposal = derive()
    for name, value in [('report.json', report), ('proposal.json', proposal)]:
        p = HERE / name; content = enc(value)
        if args.write:
            assert not (HERE / 'final-audit.json').exists(), 'sealed scope is immutable'
            p.write_bytes(content)
        else:
            assert p.read_bytes() == content, 'readonly byte-exact replay: ' + name
    print(json.dumps(dict(passed=True, readonly=not args.write, report_sha256=sha(enc(report)),
                          proposal_sha256=sha(enc(proposal)), new_RO_bytes=285, new_RO_sections=21,
                          data_runtime_contracts_still_unproved=12, native_integration_performed=False)))


if __name__ == '__main__':
    main()
