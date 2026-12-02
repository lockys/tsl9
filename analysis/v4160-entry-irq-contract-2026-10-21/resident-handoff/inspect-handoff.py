"""Historical V1.31 source-field/interval audit. Never steps or runs RV32 code."""
import argparse
import hashlib
import json
import runpy
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
CANDIDATE = W / 'apk-analysis/tsl9-wch-resident-candidate-2026-10-21'
HEX = CANDIDATE / 'original-dec2023/wchble_rom.hex'
CARRIER = CANDIDATE / 'carrier-dec2023'
HEX_READER = CARRIER / 'intel_hex.py'
APP = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
STAGE = W / 'exports/v4160-retained-data-stage.json'
ELF_READER = W / 'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
CONTROL_READER = W / 'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/gap-code/check-gap.py'
OLD_SOURCE_MAP = CANDIDATE / 'resident-entry/source-map.json'
APP_SOURCE_MAP = W / 'experiments/tsl9-v4160-reset-contract/source-map.json'
SHA = lambda b: hashlib.sha256(b).hexdigest()
LOAD = lambda p: json.loads(Path(p).read_bytes())
ENC = lambda j: (json.dumps(j, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
REL = lambda p: Path(p).resolve().relative_to(W).as_posix()
SX = lambda v, n: v - (1 << n) if v & (1 << (n - 1)) else v


def span(start, end):
    return dict(start=start, end_exclusive=end, bytes=end - start)


def runs(values):
    out = []
    for a in sorted(set(values)):
        if out and out[-1]['end_exclusive'] == a:
            out[-1]['end_exclusive'] += 1
            out[-1]['bytes'] += 1
        else:
            out.append(span(a, a + 1))
    return out


def take(memory, start, size):
    assert all(start + i in memory for i in range(size)), 'source hole: ' + hex(start)
    return bytes(memory[start + i] for i in range(size))


def word(memory, pc):
    return int.from_bytes(take(memory, pc, 4), 'little')


def constant_pair(memory, high_pc, low_pc, rd, high_kind='AUIPC'):
    """Read two fixed source fields and state their arithmetic equation, not a CPU step."""
    high, low = word(memory, high_pc), word(memory, low_pc)
    assert high & 127 == (0x17 if high_kind == 'AUIPC' else 0x37)
    assert (high >> 7) & 31 == rd
    assert low & 127 == 0x13 and (low >> 12) & 7 == 0
    assert (low >> 7) & 31 == rd == (low >> 15) & 31
    upper, lower = SX(high & 0xFFFFF000, 32), SX(low >> 20, 12)
    base = high_pc if high_kind == 'AUIPC' else 0
    return dict(high_PC=high_pc, low_PC=low_pc, register=rd, high_kind=high_kind,
                raw_high=take(memory, high_pc, 4).hex(), raw_low=take(memory, low_pc, 4).hex(),
                base_PC=base, signed_upper=upper, signed_lower=lower,
                value=(base + upper + lower) & 0xFFFFFFFF)


def call_pair(memory, high_pc, low_pc, rd, link):
    high, low = word(memory, high_pc), word(memory, low_pc)
    assert high & 127 == 0x17 and (high >> 7) & 31 == rd
    assert low & 127 == 0x67 and (low >> 12) & 7 == 0
    assert (low >> 15) & 31 == rd and (low >> 7) & 31 == link
    return dict(high_PC=high_pc, JALR_PC=low_pc, source_register=rd, link_register=link,
                target=((high_pc + SX(high & 0xFFFFF000, 32) + SX(low >> 20, 12)) & 0xFFFFFFFF) & ~1,
                raw_high=take(memory, high_pc, 4).hex(), raw_JALR=take(memory, low_pc, 4).hex())


def branch_fields(memory, pc, funct3, rs1, rs2):
    x = word(memory, pc)
    assert x & 127 == 0x63 and ((x >> 12) & 7, (x >> 15) & 31, (x >> 20) & 31) == (funct3, rs1, rs2)
    imm = SX(((x >> 31) & 1) << 12 | ((x >> 25) & 63) << 5 | ((x >> 8) & 15) << 1 | ((x >> 7) & 1) << 11, 13)
    return dict(PC=pc, raw_hex=take(memory, pc, 4).hex(), funct3=funct3, rs1=rs1, rs2=rs2,
                taken_target=pc + imm, fallthrough=pc + 4)


def inclusive_copy(source, destination, last_word):
    assert 0 <= source <= 0xFFFFFFFF and 0 <= destination <= last_word <= 0xFFFFFFFF
    assert (source | destination | last_word) & 3 == 0
    size = last_word - destination + 4
    assert source + size <= 0x100000000 and last_word + 4 <= 0x100000000
    return dict(source=span(source, source + size), destination=span(destination, destination + size),
                last_word_inclusive=last_word, words=size // 4, copy_width=4,
                arithmetic_requires_aligned_fixed_arguments_and_no_32bit_wrap=True)


def derive():
    assert SHA(HEX.read_bytes()) == '11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5'
    assert SHA(HEX_READER.read_bytes()) == '727ec4a519e751f72180381ab9129d58e351affd0bc467a99889f1f14e77e5df'
    assert SHA(ELF_READER.read_bytes()) == '735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    assert SHA(CONTROL_READER.read_bytes()) == '124f2676dbec9084a4ab8ad00ec583842e4e7d16b8418ed8b5d37f3a08fd92a0'
    assert SHA((CARRIER / 'final-audit.json').read_bytes()) == '3e1b0273334d42b7fc249f457b0c42cb639e2233c70de13fa7dc0e482d8e83a0'
    parser = runpy.run_path(str(HEX_READER), run_name='strict_HEX_parser_only')
    decoded = parser['parse'](HEX.read_bytes())
    memory = {base + i: v for base, data in decoded['segments'] for i, v in enumerate(data)}
    assert len(memory) == 191244
    ledger = LOAD(CARRIER / 'source-map.json')
    segments = []
    for start, data in decoded['segments']:
        match = [s for s in ledger['segments'] if s['start'] == start]
        assert len(match) == 1
        s = match[0]; path = CARRIER / s['path']
        assert data == path.read_bytes() and len(data) == s['bytes'] and SHA(data) == s['sha256']
        segments.append(dict(path=REL(path), **span(start, start + len(data)), sha256=SHA(data)))
    app_data = APP.read_bytes()
    assert len(app_data) == 76800 and SHA(app_data) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    app = {0x8000 + i: v for i, v in enumerate(app_data)}
    direct = runpy.run_path(str(CONTROL_READER), run_name='control_field_reader_only')['direct']
    views = {}
    for filename, source, base, size in [
        ('historical-entry', memory, 0x6DE7E, 68), ('historical-initializer', memory, 0x6DE0C, 114),
        ('historical-seed', memory, 0x40280, 48), ('app-reset', app, 0x186AA, 138),
        ('app-lowram-irq', app, 0x1873E, 12),
    ]:
        rows = LOAD(HERE / (filename + '.json')); at = base
        for row in rows:
            assert row['addr'] == at and row['size'] in (2, 4)
            assert take(source, at, row['size']).hex() == row['bytes']
            width = 4 if source[at] & 3 == 3 else 2
            assert width == row['size']
            at += width
        assert at == base + size
        views[filename] = rows
    for filename, source in [('historical-header', memory), ('app-header', app)]:
        for row in LOAD(HERE / (filename + '.json')):
            # A disassembler's reserved/illegal-word width is not a code boundary claim.
            assert bytes.fromhex(row['bytes']) == take(source, row['addr'], len(bytes.fromhex(row['bytes'])))
    # Every constant below is derived anew from the historical source operands.
    entry_jump = direct(0x40000, 4, word(memory, 0x40000))
    assert entry_jump == (17, 0x6DE7E, False)
    gp = constant_pair(memory, 0x6DE7E, 0x6DE82, 3)
    sp = constant_pair(memory, 0x6DE86, 0x6DE8A, 2)
    seed_src = constant_pair(memory, 0x6DE8E, 0x6DE92, 10)
    seed_dst = constant_pair(memory, 0x6DE96, 0x6DE9A, 11)
    seed_end = constant_pair(memory, 0x6DE9E, 0x6DEA2, 12)
    assert gp['value'] == 0x20004000 and sp['value'] == 0x20010000
    assert (seed_src['value'], seed_dst['value'], seed_end['value']) == (0x40280, 0x20000010, 0x20000040)
    seed_guard = branch_fields(memory, 0x6DEA6, 7, 11, 12)
    seed_loop = branch_fields(memory, 0x6DEB6, 6, 11, 12)
    assert seed_guard['taken_target'] == 0x6DEBE and seed_loop['taken_target'] == 0x6DEAA
    assert take(memory, 0x6DEAA, 4).hex() == '83220500' and take(memory, 0x6DEAE, 4).hex() == '23a05500'
    assert take(memory, 0x6DEB2, 4).hex() == '11059105'
    init_call = direct(0x6DEBA, 4, word(memory, 0x6DEBA))
    assert init_call == (17, 0x6DE0C, True) and word(memory, 0x6DEBE) == 0x30200073
    words = {
        'RAM0': constant_pair(memory, 0x6DE0E, 0x6DE18, 14, 'LUI'),
        'RAM4': constant_pair(memory, 0x6DE1E, 0x6DE22, 14, 'LUI'),
        'RAM8': constant_pair(memory, 0x6DE28, 0x6DE2C, 14, 'LUI'),
    }
    assert [words[k]['value'] for k in ('RAM0', 'RAM4', 'RAM8')] == [0x200007D0, 0x2000251C, 0x20002E34]
    assert word(memory, 0x6DE14) == 0x200007B7
    # Compressed SW rs2=a4, base=a5, offsets0/4/8; no candidate-header naming used.
    for pc, offset in [(0x6DE1C, 0), (0x6DE26, 4), (0x6DE3C, 8)]:
        h = int.from_bytes(take(memory, pc, 2), 'little')
        imm = ((h >> 10) & 7) << 3 | ((h >> 6) & 1) << 2 | ((h >> 5) & 1) << 6
        assert h & 3 == 0 and h >> 13 == 6 and 8 + ((h >> 7) & 7) == 15
        assert 8 + ((h >> 2) & 7) == 14 and imm == offset
        words['RAM' + str(offset)].update(store_PC=pc, destination=0x20000000 + offset,
                                         raw_store=take(memory, pc, 2).hex())
    first_args = [constant_pair(memory, 0x6DE38, 0x6DE46, 10, 'LUI'),
                  constant_pair(memory, 0x6DE34, 0x6DE42, 11, 'LUI'),
                  constant_pair(memory, 0x6DE30, 0x6DE3E, 12, 'LUI')]
    second_args = [constant_pair(memory, 0x6DE5A, 0x6DE66, 10, 'LUI'),
                   constant_pair(memory, 0x6DE56, 0x6DE62, 11, 'LUI'),
                   constant_pair(memory, 0x6DE52, 0x6DE5E, 12, 'LUI')]
    first = inclusive_copy(*(x['value'] for x in first_args))
    second = inclusive_copy(*(x['value'] for x in second_args))
    assert first['source'] == span(0x402B0, 0x430E4) and first['destination'] == span(0x20000040, 0x20002E74)
    assert second['source'] == span(0x6EAA4, 0x6EB30) and second['destination'] == span(0x20002E70, 0x20002EFC)
    first['argument_fields'] = first_args; second['argument_fields'] = second_args
    calls = [call_pair(memory, 0x6DE4A, 0x6DE4E, 1, 1), call_pair(memory, 0x6DE6A, 0x6DE6E, 1, 1)]
    assert all(c['target'] == 0x20000010 for c in calls)
    helper_branch = branch_fields(memory, 0x40280, 7, 12, 11)
    assert helper_branch['taken_target'] == 0x40286
    assert take(memory, 0x40284, 14).hex() == '82801c419105110523aef5fec5bf'
    first['source_captured_bytes'] = sum(a in memory for a in range(0x402B0, 0x430E4))
    second['source_captured_bytes'] = sum(a in memory for a in range(0x6EAA4, 0x6EB30))
    second['missing_source'] = runs(a for a in range(0x6EAA4, 0x6EB30) if a not in memory)
    assert first['source_captured_bytes'] == 11828 and second['source_captured_bytes'] == 136
    assert second['missing_source'] == [span(0x6EB2C, 0x6EB30)]
    for item in words.values():
        target = item['value']
        assert first['destination']['start'] <= target < first['destination']['end_exclusive']
        mapped = first['source']['start'] + target - first['destination']['start']
        item.update(conditional_first_copy_source_address=mapped,
                    mapped_source_first4_raw=take(memory, mapped, 4).hex(),
                    field_role_or_function_entry_ABI_proved=False)
    assert words['RAM4']['conditional_first_copy_source_address'] == 0x4278C
    zero_start = constant_pair(memory, 0x40292, 0x4029A, 15, 'LUI')
    zero_last = constant_pair(memory, 0x40296, 0x4029E, 14, 'LUI')
    zero_branch = branch_fields(memory, 0x402A2, 7, 14, 15)
    assert zero_branch['taken_target'] == 0x402A8
    assert take(memory, 0x402A6, 10).hex() == '828023a007009107d5bf'
    assert zero_start['value'] == 0x20002EF8 and zero_last['value'] == 0x20003614
    zero_span = span(zero_start['value'], zero_last['value'] + 4)
    assert zero_span['bytes'] == 1824
    tail = call_pair(memory, 0x6DE76, 0x6DE7A, 6, 0)
    assert tail['target'] == 0x20000022
    # Stack transactions preserve an address/value dependency, not an ABI assumption.
    assert take(memory, 0x6DE0C, 2).hex() == '4111' and take(memory, 0x6DE74, 2).hex() == '4101'
    save = int.from_bytes(take(memory, 0x6DE12, 2), 'little')
    restore = int.from_bytes(take(memory, 0x6DE72, 2), 'little')
    assert save & 3 == 2 and save >> 13 == 6 and (save >> 2) & 31 == 1
    assert (((save >> 9) & 15) << 2 | ((save >> 7) & 3) << 6) == 12
    assert restore & 3 == 2 and restore >> 13 == 2 and (restore >> 7) & 31 == 1
    assert (((restore >> 12) & 1) << 5 | ((restore >> 4) & 7) << 2 | ((restore >> 2) & 3) << 6) == 12
    stack = dict(entry_SP=sp['value'], decrement_PC=0x6DE0C, frame_bytes=16,
                 frame_SP=sp['value'] - 16, save_PC=0x6DE12, load_PC=0x6DE72,
                 save_and_fresh_load_address=sp['value'] - 4, width=4,
                 saved_source_register='ra', expected_direct_call_return_PC=0x6DEBE,
                 increment_PC=0x6DE74, final_SP_if_normal_return=sp['value'],
                 fresh_load_may_observe_external_mutation=True, saved_RA_value_preserved_without_interference_only=True,
                 physical_stack_capacity_or_accessibility_proved=False)
    # No CSR read/write instructions in bounded historical code; MRET is separate.
    resident_instruction_rows = sum((views[n] for n in ['historical-entry', 'historical-initializer', 'historical-seed']), [])
    csr_accesses = [x for x in resident_instruction_rows if x['size'] == 4 and
                    int.from_bytes(bytes.fromhex(x['bytes']), 'little') & 127 == 0x73 and
                    (int.from_bytes(bytes.fromhex(x['bytes']), 'little') >> 12) & 7 != 0]
    assert not csr_accesses
    agp = constant_pair(app, 0x186AA, 0x186AE, 3)
    asp = constant_pair(app, 0x186B2, 0x186B6, 2)
    init_source = constant_pair(app, 0x186BA, 0x186BE, 10)
    bss_end = constant_pair(app, 0x186E2, 0x186E6, 11)
    mtvec_base = constant_pair(app, 0x18710, 0x18714, 5)
    mepc = constant_pair(app, 0x18724, 0x18728, 5)
    mstatus_mask = constant_pair(app, 0x18704, 0x18708, 5, 'LUI')
    assert agp['value'] == gp['value'] and asp['value'] == sp['value']
    assert init_source['value'] == 0x1AB60 and bss_end['value'] == 0x2000C958
    assert mtvec_base['value'] == 0x8038 and mepc['value'] == 0x9008 and mstatus_mask['value'] == 0x1888
    assert word(app, 0x18718) == 0x0032E293
    csr = []
    for pc, number, operation, value in [(0x186FA, 0xBC0, 1, 31), (0x18700, 0x804, 1, 3),
                                        (0x1870C, 0x300, 2, 0x1888), (0x1871C, 0x305, 1, 0x803B),
                                        (0x1872C, 0x341, 1, 0x9008)]:
        x = word(app, pc)
        assert (x & 127, x >> 20, (x >> 12) & 7, (x >> 15) & 31, (x >> 7) & 31) == (0x73, number, operation, 5, 0)
        csr.append(dict(PC=pc, CSR=number, operation='SET' if operation == 2 else 'WRITE', value=value,
                        raw_hex=take(app, pc, 4).hex(), vendor_or_hardware_semantics_proved=False))
    assert direct(0x18720, 4, word(app, 0x18720)) == (17, 0x1874A, True)
    assert direct(0x18730, 4, word(app, 0x18730)) == (17, 0x40000, False)
    assert direct(0x8000, 4, word(app, 0x8000)) == (17, 0x186AA, False)
    assert take(app, 0x1873E, 12).hex() == 'b7070020dc43829773002030'
    # Bind the current native image; the reference resident is still not a provider.
    stage = LOAD(STAGE); receipt = W / stage['receipt']
    assert SHA(receipt.read_bytes()) == stage['receipt_sha256'] == 'cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805'
    native = LOAD(receipt); er = runpy.run_path(str(ELF_READER), run_name='ELF_metadata_only')
    assert native['passed'] and len(native['allocations']) == 681
    modes = {}; ram = None
    for mode in ('c', 'cpp'):
        p = Path(native['modes'][mode]['integrated_object']); wp = p.parent / 'ADDRESS-WITNESS-ONLY.elf'
        e = er['elf'](p); wit = er['elf'](wp)
        assert e['kind'] == 1 and len(er['allocated'](e)) == 681 and len(e['relas']) == 8280
        assert er['und'](e) == {'__tsl9v4160_rom_entry'}
        assert SHA(p.read_bytes()) == stage['integrated_sha256'] == native['modes'][mode]['integrated_sha256']
        assert SHA(wp.read_bytes()) == stage['numeric_witness_sha256'] == native['modes'][mode]['numeric_witness_sha256']
        rs = er['named'](e, '__tsl9v4160_rom_entry')
        assert (rs['type'], rs['size'], rs['bind'], rs['other'], rs['section']) == (0, 0, 1, 0, 0)
        assert er['named'](wit, '__tsl9v4160_rom_entry')['value'] == 0x40000
        rams = [(n, a) for n, a in native['allocations'].items() if e['byname'][n]['type'] == 8]
        assert len(rams) == 1
        rn, ra = rams[0]
        assert (ra['originalVA'], ra['bytes']) == (0x20004000, 35160)
        ram = dict(section=rn, **span(ra['originalVA'], ra['originalVA'] + ra['bytes']), kind='NOBITS')
        modes[mode] = dict(object=REL(p), sha256=SHA(p.read_bytes()), numeric_witness=REL(wp),
                           numeric_witness_sha256=SHA(wp.read_bytes()), resident_is_true_UND=True)
    assert modes['c']['sha256'] == modes['cpp']['sha256']
    assert modes['c']['numeric_witness_sha256'] == modes['cpp']['numeric_witness_sha256']
    low_write_intervals = [span(0x20000000, 0x2000000C), span(0x20000010, 0x20003618)]
    assert all(x['end_exclusive'] <= ram['start'] for x in low_write_intervals)
    assert stack['save_and_fresh_load_address'] == 0x2000FFFC >= ram['end_exclusive']
    # Explicit source spans keep holes visible. No synthesized bytes or RAM image.
    requested = [
        ('historical jump', memory, 0x40000, 4), ('historical bootstrap', memory, 0x6DE7E, 68),
        ('historical initializer', memory, 0x6DE0C, 114), ('historical copied helpers', memory, 0x40280, 48),
        ('historical first-copy source', memory, 0x402B0, 11828),
        ('historical second-copy source', memory, 0x6EAA4, 140),
        ('historical version marker', memory, 0x6E6A0, 23),
        ('app reset', app, 0x186AA, 138), ('app initializer', app, 0x1AB60, 128),
        ('app header', app, 0x8000, 56), ('app low-RAM IRQ consumer', app, 0x1873E, 12),
    ]
    spans = []
    for role, source, start, size in requested:
        known = [a for a in range(start, start + size) if a in source]
        chunks = []
        for region in runs(known):
            content = take(source, region['start'], region['bytes'])
            if source is app:
                carrier = dict(path=REL(APP), source_file_offset=region['start'] - 0x8000)
            else:
                seg = next(s for s in segments if s['start'] <= region['start'] and region['end_exclusive'] <= s['end_exclusive'])
                carrier = dict(path=seg['path'], source_file_offset=region['start'] - seg['start'])
            chunks.append(dict(**region, **carrier, sha256=SHA(content)))
        spans.append(dict(role=role, requested=span(start, start + size), captured_bytes=len(known),
                          captured_spans=chunks, missing_spans=runs(a for a in range(start, start + size) if a not in source)))
    assert take(memory, 0x6E6A0, 23) == b'CH32V20x_BLE_LIB_V1.31\0'
    files = [HEX, HEX_READER, CARRIER / 'final-audit.json', CARRIER / 'source-map.json',
             CANDIDATE / 'original-dec2023/download.json', OLD_SOURCE_MAP, APP_SOURCE_MAP,
             APP, STAGE, receipt, ELF_READER, CONTROL_READER] + sorted(HERE.glob('*.json'))
    files = [p for p in files if p.name not in ('contract.json', 'source-map.json', 'final-audit.json') or p.parent != HERE]
    inputs = {REL(p): SHA(p.read_bytes()) for p in files}
    maps = dict(schema='ID2966-historical-V1.31-handoff-source-map-v1', passed=True, inputs=inputs,
                historical_HEX=REL(HEX), repository_commit='ec059e0b18046b111ee850e44f105fcd095e775c',
                historical_marker='CH32V20x_BLE_LIB_V1.31', historical_segments=segments,
                historical_data_bytes=len(memory), preserved_carrier_holes=runs(a for a in range(0x40000, 0x6EB2C) if a not in memory),
                historical_start_records=decoded['starts'], source_spans=spans,
                source_holes_filled=False, generated_RAM_provider=False, target_executed=False, emulation=False)
    contract = dict(schema='ID2966-historical-V1.31-conditional-resident-handoff-v1', passed=True,
        blocking_findings=[], reference_candidate_only=True,
        baseline=dict(stage=REL(STAGE), receipt=REL(receipt), receipt_sha256=SHA(receipt.read_bytes()),
                      allocations=681, semantic_RELA=8280, named_UND=1, modes=modes),
        original_installed_resident_identity_proved=False, resident_provider_generated=False,
        entry=dict(nominal_entry=0x40000, jump_raw=take(memory, 0x40000, 4).hex(), jump_target=0x6DE7E,
                   bytes=68, GP=gp, SP=sp, seed_source=seed_src, seed_destination=seed_dst, seed_end_exclusive=seed_end,
                   seed_copy_bytes=48, seed_copy_words=12, seed_guard=seed_guard, seed_loop=seed_loop,
                   initializer_call_PC=0x6DEBA, initializer_target=0x6DE0C, MRET_PC=0x6DEBE,
                   guard_true_skips_initializer_to_MRET=True, fixed_normal_arguments_make_seed_guard_false=True),
        low_RAM_words=words, initializer=dict(entry=0x6DE0C, bytes=114, stack=stack,
            copy_helper=dict(source=span(0x40280, 0x40292), conditional_RAM=span(0x20000010, 0x20000022),
                             branch=helper_branch, inclusive_last_word=True, every_read_precedes_its_write=True,
                             numeric_calls=calls),
            copies=[first, second], zero_helper=dict(source=span(0x40292, 0x402B0),
                conditional_RAM=span(0x20000022, 0x20000040), start_operand=zero_start, last_operand=zero_last,
                branch=zero_branch, writes=zero_span, words=zero_span['bytes'] // 4,
                last_word_inclusive=True, tail_call=tail, return_register='ra'),
            first_second_destination_overlap=span(0x20002E70, 0x20002E74),
            second_zero_destination_overlap=span(0x20002EF8, 0x20002EFC),
            missing_source_word_destination=span(0x20002EF8, 0x20002EFC),
            missing_source_word_later_zeroed_if_all_accesses_complete=True,
            missing_source_read_may_fault_or_return_unknown_before_zero=True,
            ignoring_missing_read_because_of_later_zero_is_invalid=True),
        handoff=dict(bounded_explicit_CSR_accesses=csr_accesses, bounded_MEPC_write_sites=[], bounded_MTVEC_write_sites=[],
            bounded_historical_instruction_count=len(resident_instruction_rows), bounded_historical_code_bytes=230,
            normal_saved_RA_if_memory_unchanged=0x6DEBE, normal_final_SP=0x20010000, normal_final_GP=0x20004000,
            terminal_instruction_raw='73002030', terminal_instruction='MRET',
            MRET_is_not_RET_or_JALR_to_saved_RA=True,
            original_APP_last_explicit_MEPC_value=0x9008,
            incoming_MEPC_preservation_is_bounded_source_fact_only=True,
            no_global_or_IRQ_preservation_claim=True,
            transfer_to_APP9008_requires_expected_MEPC_and_privilege_context_no_intervening_trap_and_normal_memory_access=True,
            MSTATUS_or_vendor_CSR_return_semantics_proved=False),
        APP_comparison=dict(source_base=0x8000, source_bytes=76800,
            header_jump_PC=0x8000, reset_entry=0x186AA, GP=agp, SP=asp,
            initialized_RAM=span(0x20004000, 0x20004080), initializer_source=init_source,
            BSS_zero=span(0x20004080, bss_end['value']), current_RAM_carrier=ram,
            CSR_operations=csr, mtvec_raw_base=mtvec_base, mtvec_written_value=0x803B, MEPC=mepc,
            clock_call_PC=0x18720, clock_call_target=0x1874A,
            final_jump_PC=0x18730, final_jump_target=0x40000,
            same_GP_and_SP_constants=True, historical_low_RAM_write_union=low_write_intervals,
            historical_low_RAM_untouched_gap=span(0x2000000C, 0x20000010),
            low_write_union_overlaps_APP_global_carrier=False,
            stack_save_word_is_outside_established_APP_NOBITS=True,
            low_RAM_IRQ_consumer=dict(entry=0x1873E, load_PC=0x18742, source_address=0x20000004,
                conditional_historical_pointer=0x2000251C, conditional_pointer_source_flash=0x4278C,
                indirect_call_PC=0x18744, MRET_PC=0x18746,
                original_interrupt_entry_ABI_or_frame_producer_proved=False)),
        static_counterexamples=[
            dict(name='end_exclusive_copy_would_omit_final_word', alternative_bytes=136, actual_second_copy_bytes=140),
            dict(name='mainV1.40_addresses_are_not_historical_inputs', checked_historical_entry=0x6DE7E, checked_historical_seed=0x40280),
            dict(name='later_zero_does_not_cancel_earlier_read_obligation', missing_read=span(0x6EB2C, 0x6EB30)),
            dict(name='same_SP_is_not_stack_storage_proof', stack_word=0x2000FFFC, established_APP_RAM_end=0x2000C958),
            dict(name='bounded_no_MEPC_write_is_not_no_intervening_trap', interrupt_and_fault_contract_proved=False),
        ],
        implementable_fact_contracts=[
            'Host/source semantic backend may express the listed fixed source/RAM numeric transactions, preserving inclusive word bounds and ordering.',
            'Expose missing final source word as an unknown/read-failure obligation before the later zero write; never fill it or silently skip it.',
            'Use a fresh stack save/load transaction at2000FFFC and explicit normal-return/transfer conditions rather than assuming RA always survives.',
            'Keep MRET as an explicit delegated machine handoff; preserve the distinction from ordinary RET and from a proved C/IRQ ABI.',
            'APP CSR writes and unchanged bounded MEPC/MTVEC facts may parameterize a conditional IRQ/frame model; they do not provide the actual resident.',
        ],
        limits=[
            'The public historical V1.31 candidate has not been matched to installed TSL9 resident bytes or silicon; marker-prefix agreement is insufficient.',
            'All RAM instruction views are source-address mappings only; no RAM provider image, firmware BIN or executable resident was generated.',
            'No target instructions were executed, interpreted or emulated. Pure host field/interval equations are not an execution trace.',
            'Normal flow facts require mapped aligned memory, expected ISA/privilege semantics, successful reads/writes and no interfering IRQ/trap/alias mutation.',
            'The low-RAM write ranges do not establish physical SRAM capacity, stack validity, reserved-region safety or interrupt frame layout.',
            'Only the bounded bootstrap, initializer and copied helpers are covered by the no-explicit-CSR-write conclusion.',
        ],
        ROOT_modified=False, D_modified=False, network=False, target_executed=False, emulation=False,
        hardware=False, resident_or_BIN_generated=False, OTA_ready=False)
    return contract, maps


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true'); g.add_argument('--check', action='store_true')
    args = ap.parse_args(); contract, maps = derive()
    for filename, value in [('contract.json', contract), ('source-map.json', maps)]:
        p = HERE / filename; data = ENC(value)
        if args.write:
            assert not (HERE / 'final-audit.json').exists(), 'sealed scope is immutable'
            p.write_bytes(data)
        else:
            assert p.read_bytes() == data, 'readonly byte-exact replay: ' + filename
    print(json.dumps(dict(passed=True, readonly=not args.write, contract_sha256=SHA(ENC(contract)),
                          source_map_sha256=SHA(ENC(maps)), candidate_only=True, explicit_resident_MEPC_writes=0,
                          missing_second_copy_source_bytes=4, resident_provider_generated=False)))


if __name__ == '__main__':
    main()
