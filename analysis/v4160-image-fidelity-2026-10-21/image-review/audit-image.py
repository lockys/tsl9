"""Independent actual ELF/source/flat-fixture review; never builds or runs targets."""
import argparse
import collections
import copy
import hashlib
import json
import re
import runpy
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
ROOT = W / 'experiments/tsl9-v4160-startup'
RECEIPT = ROOT / 'build/image-fidelity-999d8125159a4d80bd6df9153f267002/verification.json'
RECEIPT_SHA = '2e6585594c1b02de058e2fbb5838f591a5915efed7bc461b9083e99a2e97b8bd'
SOURCE = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER = W / 'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
SHA = lambda b: hashlib.sha256(b).hexdigest()
LOAD = lambda p: json.loads(Path(p).read_bytes())
ENC = lambda j: (json.dumps(j, indent=2, ensure_ascii=False) + '\n').encode()
REL = lambda p: Path(p).resolve().relative_to(W).as_posix()


def image_gate(raw_elf, sections, allocations, flat, original):
    assert len(flat) == 76800 and flat == original, 'exact original76800B fixture'
    backed = [s for s in sections if s['flags'] & 2 and s['size'] and s['type'] != 8]
    nobits = [s for s in sections if s['flags'] & 2 and s['size'] and s['type'] == 8]
    assert len(backed) == 690 and len(nobits) == 1, 'exact690 file-backed plus1 NOBITS'
    points = {}
    for s in backed:
        assert s['type'] == 1 and 0x8000 <= s['address'] < s['address'] + s['size'] <= 0x1AC00
        for i, b in enumerate(s['data']):
            at = s['address'] + i
            assert at not in points, 'no section overlap'
            points[at] = b
    assert set(points) == set(range(0x8000, 0x1AC00)), 'no implicit section holes'
    assert bytes(points[a] for a in range(0x8000, 0x1AC00)) == flat
    phoff = struct.unpack_from('<I', raw_elf, 28)[0]
    stride, count = struct.unpack_from('<HH', raw_elf, 42)
    assert stride == 32 and phoff + stride * count <= len(raw_elf)
    loads = []; loaded = {}
    for index in range(count):
        at = phoff + stride * index
        typ, offset, va, pa, filesz, memsz, flags, align = struct.unpack_from('<8I', raw_elf, at)
        if typ != 1:
            continue
        assert pa == va, 'objcopy LMA/PADDR must equal original VMA'
        assert offset + filesz <= len(raw_elf) and memsz >= filesz
        if filesz:
            assert 0x8000 <= va < va + filesz <= 0x1AC00, 'no foreign file-backed LOAD/ROM outside runtime'
            assert memsz == filesz, 'runtime LOAD cannot silently add memory'
            for a in range(va, va + filesz):
                b = raw_elf[offset + a - va]
                assert a not in loaded or loaded[a] == b
                loaded[a] = b
        else:
            assert (va, memsz, flags) == (0x20004000, 35160, 6), 'only expected NOBITS RAM LOAD'
        loads.append(dict(index=index, header_offset=at, file_offset=offset, VMA=va, PADDR=pa,
                          filesz=filesz, memsz=memsz, flags=flags, alignment=align))
    assert loaded == points, 'all file-backed LOAD bytes equal section-backed source'
    return loads


def expected_new_roles(reader, unit, sections):
    extra = collections.Counter()
    for s in unit['symbols']:
        key = reader['symbol_key'](unit, s)
        if key == ('', '#0', 0, 0, 0, 0):
            continue
        name, owner, value, size, info, other = key
        if owner == '.riscv.attributes':
            a = unit['byname'][owner]
            assert (a['type'], a['flags'], a['size'], value, size, info, other) == (0x70000003, 0, 43, 0, 0, 0, 0)
            owner = '#65521'  # exact nonALLOC attribute marker mapping used by ld-r
        extra[(name, owner, value, size, info, other)] += 1
    for s in sections:
        extra[('', s['name'], 0, 0, 3, 0)] += 1
    return extra


def merged_gate(reader, obj, old, unit, new_sections, allocations, addresses):
    assert obj['kind'] == 1 and len(obj['relas']) == 8280
    assert set(reader['allocated'](obj)) == set(allocations)
    for name, s in reader['allocated'](old).items():
        z = obj['byname'][name]
        assert all(s[k] == z[k] for k in ('type', 'flags', 'address', 'size', 'align', 'data'))
    for s in new_sections:
        sec = obj['byname'][s['name']]; sym = reader['named'](obj, s['symbol'])
        assert (sec['type'], sec['flags'], sec['size'], sec['align']) == (1, 2, s['bytes'], 1)
        assert SHA(sec['data']) == s['sha256']
        assert (sym['section'], sym['value'], sym['size'], sym['info'], sym['other']) == (sec['index'], 0, s['bytes'], 17, 0)
    assert reader['und'](obj) == {'__tsl9v4160_rom_entry'}
    assert reader['symbol_counter'](obj) == reader['symbol_counter'](old) + expected_new_roles(reader, unit, new_sections), 'exact full symbol multiset'
    assert reader['role_counter'](obj) == reader['role_counter'](old), 'exact raw RELA symbol/addend/site multiset'
    assert reader['semantic_counter'](obj, allocations, addresses) == reader['semantic_counter'](old, allocations, addresses)
    assert reader['own_low_check'](obj, allocations, addresses) == reader['own_low_check'](old, allocations, addresses)


def derive(write_fixtures=False):
    assert SHA(RECEIPT.read_bytes()) == RECEIPT_SHA
    r = LOAD(RECEIPT); oldpath = Path(r['baseline_receipt']); oldr = LOAD(oldpath)
    assert SHA(oldpath.read_bytes()) == r['baseline_receipt_sha256'] and r['passed'] and oldr['passed']
    assert SHA(READER.read_bytes()) == '735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    reader = runpy.run_path(str(READER), run_name='independent_ELF_reader_only')
    pre = runpy.run_path(str(HERE / 'preflight.py'), run_name='preflight_readonly_only')['derive']()
    assert (HERE / 'preflight.json').read_bytes() == ENC(pre)
    original = SOURCE.read_bytes()
    assert len(original) == 76800 and SHA(original) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    sourcepins = {}
    for name, digest in r['source_files'].items():
        p = ROOT / name; assert SHA(p.read_bytes()) == digest
        sourcepins[REL(p)] = digest
    allocations = r['allocations']; oldalloc = oldr['allocations']
    assert len(allocations) == 691 and len(oldalloc) == 681
    covered = {a['originalVA'] + i for a in oldalloc.values() if a['kind'] != 'RAM' for i in range(a['bytes'])}
    missing = set(range(0x8000, 0x1AC00)) - covered
    sections = []
    for name in sorted(set(allocations) - set(oldalloc), key=lambda n: allocations[n]['originalVA']):
        a = allocations[name]; va = a['originalVA']; size = a['bytes']
        assert a['kind'] == 'opaque-image' and a['flags'] == 2 and a['alignment'] == 1
        assert name == f'.rodata.tsl9v4160.image_only_{va:x}'
        data = original[va - 0x8000:va - 0x8000 + size]
        assert set(range(va, va + size)) <= missing
        assert a['raw_hex'] == data.hex() and a['sha256'] == SHA(data)
        sections.append(dict(name=name, symbol=f'__tsl9v4160_image_only_{va:x}', originalVA=va, bytes=size, sha256=SHA(data)))
    assert len(sections) == 10 and sum(s['bytes'] for s in sections) == 95
    assert {s['originalVA'] + i for s in sections for i in range(s['bytes'])} == missing
    mode_rows = {}; own_negatives = []; parent_negatives = []; artifacts = {}
    for mode in ('c', 'cpp'):
        m = r['modes'][mode]; om = oldr['modes'][mode]
        paths = {k: Path(m[k]) for k in ('unit_object', 'integrated_object', 'numeric_witness', 'flat_fixture')}
        for k, p in paths.items():
            digest_key = {'unit_object': 'unit_sha256', 'integrated_object': 'integrated_sha256', 'numeric_witness': 'numeric_witness_sha256', 'flat_fixture': 'flat_fixture_sha256'}[k]
            assert SHA(p.read_bytes()) == m[digest_key]
            artifacts[REL(p)] = SHA(p.read_bytes())
        old = reader['elf'](Path(om['integrated_object'])); oldw = reader['elf'](Path(om['integrated_object']).parent / 'ADDRESS-WITNESS-ONLY.elf')
        assert SHA(old['raw']) == om['integrated_sha256'] and SHA(oldw['raw']) == om['numeric_witness_sha256']
        unit = reader['elf'](paths['unit_object']); obj = reader['elf'](paths['integrated_object']); wit = reader['elf'](paths['numeric_witness'])
        assert unit['kind'] == 1 and not unit['relas'] and not reader['und'](unit)
        assert len(reader['allocated'](unit)) == 10
        assert {s['name'] for s in unit['symbols'] if s['bind'] == 1} == {s['symbol'] for s in sections}
        addresses = {'__tsl9v4160_rom_entry': 0x40000}
        merged_gate(reader, obj, old, unit, sections, allocations, addresses)
        for name in allocations:
            sec = wit['byname'][name]; a = allocations[name]
            assert sec['address'] == a['originalVA'] and sec['size'] == a['bytes']
            if a['kind'] != 'RAM':
                assert sec['data'] == original[a['originalVA'] - 0x8000:a['originalVA'] - 0x8000 + a['bytes']]
            if name in oldalloc:
                os = oldw['byname'][name]
                assert all(os[k] == sec[k] for k in ('type', 'flags', 'address', 'size', 'align', 'data'))
        expected_final_extra = collections.Counter()
        for key, count in expected_new_roles(reader, unit, sections).items():
            name, owner, value, size, info, other = key
            if owner in {s['name'] for s in sections} and not name and info == 3:
                continue
            if owner == '.comment':
                assert re.fullmatch(r'\$d\.\d+', name) and (value, size, info, other, count) == (0, 0, 0, 0, 1)
                continue
            if owner in allocations:
                value += allocations[owner]['originalVA']
            expected_final_extra[(name, owner, value, size, info, other)] += count
        assert reader['symbol_counter'](wit) == reader['symbol_counter'](oldw) + expected_final_extra
        rs = reader['named'](wit, '__tsl9v4160_rom_entry')
        assert (rs['section'], rs['value'], rs['size'], rs['info'], rs['other']) == (65521, 0x40000, 0, 16, 0)
        numeric = paths['numeric_witness'].with_suffix('.ld').read_text()
        assert re.sub(r'/\*.*?\*/', '', numeric, flags=re.S).strip() == '__tsl9v4160_rom_entry = 0x40000;'
        log = (paths['integrated_object'].parent / 'strict-final-link.log').read_text()
        assert set(re.findall(r'undefined symbol: (\w+)', log)) == {'__tsl9v4160_rom_entry'}
        assert not (paths['integrated_object'].parent / 'strict-incomplete.elf').exists()
        export_log = (paths['integrated_object'].parent / 'export-offline-image-fixture.log').read_text()
        # Successful run logs retain stdout/stderr only (normally empty), not argv.
        # Bind the declared command to the actual receipt-pinned verifier source.
        producer_text = (ROOT / 'verify-image-fidelity.py').read_text()
        assert "run([BIN/'llvm-objcopy.exe','-O','binary',wp,flat]" in producer_text
        loads = image_gate(wit['raw'], wit['sections'], allocations, paths['flat_fixture'].read_bytes(), original)
        # Parent's actual files are re-read and rejected by this independent gate.
        assert len(m['actual_countercases']) == 12
        for row in m['actual_countercases']:
            p = Path(row['path']); assert SHA(p.read_bytes()) == row['sha256'] and row['rejected']
            if p.suffix == '.o':
                bad = reader['elf'](p)
                try:
                    merged_gate(reader, bad, old, unit, sections, allocations, addresses)
                except AssertionError as error:
                    reason = str(error) or 'independent exact storage/roles assertion'
                else:
                    raise AssertionError('independent acceptance of actual ELF countercase: ' + row['case'])
            else:
                try:
                    image_gate(wit['raw'], wit['sections'], allocations, p.read_bytes(), original)
                except AssertionError as error:
                    reason = str(error)
                else:
                    raise AssertionError('independent acceptance of actual flat countercase')
            parent_negatives.append(dict(mode=mode, case=row['case'], path=REL(p), sha256=SHA(p.read_bytes()), rejected=True, independent_reason=reason))
        if mode == 'c':
            # Mutate actual file bytes only; no compiler/objcopy/target is invoked.
            first = next(l for l in loads if l['filesz'])
            for tag in ('wrong_PADDR', 'foreign_filebacked_ROM_LOAD'):
                raw = bytearray(wit['raw']); at = first['header_offset']
                if tag == 'wrong_PADDR':
                    struct.pack_into('<I', raw, at + 12, first['PADDR'] + 0x1000)
                    changed = dict(field='p_paddr', offset=at + 12, before=first['PADDR'], after=first['PADDR'] + 0x1000)
                else:
                    struct.pack_into('<II', raw, at + 8, 0x40000, 0x40000)
                    changed = dict(fields=['p_vaddr', 'p_paddr'], offset=at + 8, after=0x40000)
                try:
                    image_gate(bytes(raw), wit['sections'], allocations, original, original)
                except AssertionError as error:
                    reason = str(error)
                else:
                    raise AssertionError('accepted independent PHDR counterexample')
                fixture = HERE / 'scratch' / (tag + '.negative-fixture')
                if write_fixtures:
                    fixture.write_bytes(raw)
                assert fixture.read_bytes() == bytes(raw)
                own_negatives.append(dict(case=tag, path=fixture.relative_to(HERE).as_posix(), original_ELF_sha256=SHA(wit['raw']), mutated_ELF_sha256=SHA(raw), mutation=changed, rejected=True, reason=reason))
            for tag in ('private_OBJECT_to_FUNC', 'numeric_ROM_ABS_value_wrong'):
                original_elf = obj if tag == 'private_OBJECT_to_FUNC' else wit
                raw = bytearray(original_elf['raw'])
                symbol_name = sections[0]['symbol'] if tag == 'private_OBJECT_to_FUNC' else '__tsl9v4160_rom_entry'
                symbol = reader['named'](original_elf, symbol_name)
                if tag == 'private_OBJECT_to_FUNC':
                    offset = symbol['file_offset'] + 12
                    assert raw[offset] == 17
                    raw[offset] = 18
                    change = dict(field='st_info', symbol=symbol_name, offset=offset, before=17, after=18)
                else:
                    offset = symbol['file_offset'] + 4
                    assert struct.unpack_from('<I', raw, offset)[0] == 0x40000
                    struct.pack_into('<I', raw, offset, 0x40004)
                    change = dict(field='st_value', symbol=symbol_name, offset=offset, before=0x40000, after=0x40004)
                fixture = HERE / 'scratch' / (tag + '.negative-fixture')
                if write_fixtures:
                    fixture.write_bytes(raw)
                assert fixture.read_bytes() == bytes(raw)
                bad = reader['elf'](fixture)
                try:
                    if tag == 'private_OBJECT_to_FUNC':
                        merged_gate(reader, bad, old, unit, sections, allocations, addresses)
                    else:
                        z = reader['named'](bad, '__tsl9v4160_rom_entry')
                        assert (z['section'], z['value'], z['size'], z['info'], z['other']) == (65521, 0x40000, 0, 16, 0), 'only exact numeric40000 original resident witness'
                except AssertionError as error:
                    reason = str(error) or 'independent typed real-storage assertion'
                else:
                    raise AssertionError('accepted independent symbol metadata counterexample')
                own_negatives.append(dict(case=tag, path=fixture.relative_to(HERE).as_posix(),
                    original_ELF_sha256=SHA(original_elf['raw']), mutated_ELF_sha256=SHA(raw), mutation=change,
                    rejected=True, reason=reason))
        def sc(e, bind):
            return sum(s['bind'] == bind and 0 < s['section'] < 0xFF00 and e['sections'][s['section']]['flags'] & 2 != 0 for s in e['symbols'])
        mode_rows[mode] = dict(object=REL(paths['integrated_object']), object_sha256=SHA(obj['raw']),
            unit=REL(paths['unit_object']), unit_sha256=SHA(unit['raw']), witness=REL(paths['numeric_witness']), witness_sha256=SHA(wit['raw']),
            flat_fixture=REL(paths['flat_fixture']), flat_fixture_sha256=SHA(paths['flat_fixture'].read_bytes()), flat_bytes=76800,
            all681_old_allocations_preserved=True, all_old_partial_and_final_symbol_occurrences_preserved=True,
            all8280_raw_RELA_roles_signed_addends_and_semantic_occurrences_preserved=True,
            objcopy_command_evidence='hash-bound producer source and actual output; stdout/stderr log is not an argv trace',
            objcopy_stdout_stderr_log_sha256=SHA(export_log.encode()),
            HI_own_LOW_counts=reader['own_low_check'](obj, allocations, addresses), strict_link_rejected=True, strict_ELF_absent=True,
            old_allocated_globals=sc(old, 1), actual_allocated_globals=sc(obj, 1), old_allocated_locals=sc(old, 0), actual_allocated_locals=sc(obj, 0),
            all_filebacked_LOADs=loads)
    for key in ('object_sha256', 'unit_sha256', 'witness_sha256', 'flat_fixture_sha256'):
        assert mode_rows['c'][key] == mode_rows['cpp'][key]
    flags_false = ['original_data_object_extents_proved', 'data_runtime_domains_complete', 'original_C_ABIs_proved', 'IRQ_ABI_proved',
                   'firmware_executed', 'emulation', 'network', 'hardware', 'flashable_BIN_proved', 'native_runtime_ready', 'ota_verified', 'goal_complete']
    assert all(r[k] is False for k in flags_false)
    proofs = {}
    proof_rows = LOAD(ROOT / 'evidence/image-fidelity-plan.json')['proofs']
    assert {(x['scope'], x['seal']) for x in proof_rows} == {('residual-source', 'seal.json'), ('opaque-producer', 'final-audit.json')}
    for proof in proof_rows:
        p = HERE.parent / proof['scope'] / proof['seal']; seal = LOAD(p)
        assert SHA(p.read_bytes()) == proof['sha256'] and seal['passed']
        assert seal.get('sealed') is True or seal.get('all_scope_writers_stopped_after_seal') is True
        for member in seal['members']:
            child = p.parent / member['path']
            assert child.resolve().is_relative_to(p.parent.resolve()) and child.stat().st_size == member['bytes'] and SHA(child.read_bytes()) == member['sha256']
        proofs[REL(p)] = SHA(p.read_bytes())
    return dict(schema='ID2966-full-source-image-independent-review-v1', passed=True, blocking_findings=[],
        receipt=REL(RECEIPT), receipt_sha256=RECEIPT_SHA, native_receipt_sha256=RECEIPT_SHA,
        reviewed_source_hashes=sourcepins, reviewed_proof_seals=proofs,
        baseline_preflight_sha256=SHA((HERE / 'preflight.json').read_bytes()), current_artifact_hashes=artifacts,
        modes=mode_rows, new_opaque_sections=sections,
        counts=dict(old_allocations=681, allocations=691, filebacked_ALLOC_sections=690, NOBITS_sections=1,
            inherited_RELA=8280, new_RELA=0, actual_RELA=8280, actual_named_UND=1, opaque_source_bytes=95,
            new_code_contract_bytes=0, new_canonical_contracts_closed=0, flat_source_bytes=76800,
            original_source_unrepresented_bytes=0, implicit_source_hole_bytes=0, exported_NOBITS_or_metadata_bytes=0,
            parent_actual_countercases=24, independent_PHDR_counterexamples=2, independent_actual_counterexamples=4),
        actual_parent_countercases=parent_negatives, independent_actual_counterexamples=own_negatives,
        opaque_classification=dict(source_storage_only=True, original_function_or_padding_classification_proved=False,
            original_object_extent_or_record_ABI_proved=False, IRQ_obligations_closed=0),
        source_fidelity=dict(original_source_sha256=SHA(original), flat_sha256=mode_rows['c']['flat_fixture_sha256'],
            every_byte_from_true_original_VA_PROGBITS=True, all_LMA_PADDR_equal_VMA=True,
            all_nonzero_filebacked_LOADs_wholly_inside_source=True, no_reference_ROM_or_cross_version_bytes=True,
            no_gap_fill_flag_used=True, implicit_holes_credited=0, raw_objcopy_artifacts_created_by_parent=True,
            this_reviewer_reran_objcopy_on_full_runtime=False),
        unresolved=dict(named_UND=['__tsl9v4160_rom_entry'], numeric_witness_is_not_resident_provider=True,
            callback_contracts=r['callback_runtime_contracts_still_unproved'], data_contracts=r['data_runtime_contracts_still_unproved'],
            unprovided_source_exterior_read_union_bytes=1144, runtime_ready=False, hardware_validated=False, OTA_ready=False,
            byte_equality_is_not_execution_or_hardware_proof=True),
        reviewed_claim_flags={k:r[k] for k in flags_false}, ROOT_modified=False, D_modified=False,
        network=False, target_executed=False, emulation=False, hardware=False,
        limits=['Flat-file/source equality proves representation fidelity for this fixed original image, not correct resident, silicon, memory map or IRQ semantics.',
                'The only absolute external binding is a numeric40000 witness; strict final link remains fatal for the real missing resident.',
                'Synthetic objcopy tests process data-only ELF fixtures; original RV32 code was neither executed nor emulated.',
                'Opaque95B source carriers are not new function/object-boundary or padding classifications.'])


def main():
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true'); g.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.write:
        assert not (HERE / 'final-audit.json').exists(), 'sealed review is immutable'
    result = derive(args.write); p = HERE / 'review.json'
    if args.write:
        assert not (HERE / 'final-audit.json').exists(), 'sealed review is immutable'
        p.write_bytes(ENC(result))
    else:
        assert p.read_bytes() == ENC(result), 'readonly byte-exact current artifact review'
    print(json.dumps(dict(passed=True, readonly=not args.write, review_sha256=SHA(ENC(result)),
                          native_receipt_sha256=RECEIPT_SHA, allocations=691, RELA=8280, named_UND=1,
                          source_bytes=76800, original_RV32_executed=False, flash_validated=False)))


if __name__ == '__main__':
    main()
