"""Read-only R21 DND producer disassembly audit; never executes target code."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
LISTING = ROOT / 'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
BASE = 0x8000
IDENTITIES = {
    BIN: '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc',
    LISTING: '82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8',
}
# Half-open boundaries are instruction-aligned and include all return/tail paths.
# They are corroborated against adjacent entries and direct targets, not symbols.
FUNCTIONS = [
    ('configuration_selector', 0x81DE, 0x81EE),
    ('selector_getter', 0x81EE, 0x81F8),
    ('state_getter', 0x81F8, 0x8202),
    ('channel_counter_clear', 0x8202, 0x8214),
    ('mode_getter', 0x8294, 0x829E),
    ('duration_flag_clear_callback', 0x9E8E, 0x9E94),
    ('mode1_id370_observer_and_mutator', 0x9F6E, 0xA128),
    ('mode1_request_producer', 0xA128, 0xA20E),
    ('mode1_one_wrapper', 0xA20E, 0xA212),
    ('mode_split_producer', 0xA212, 0xA2A0),
    ('ap_observation_dispatch', 0xAC72, 0xACE2),
    ('shared_request_store', 0xB574, 0xB57E),
    ('shared_request_reschedule', 0xB57E, 0xB5BA),
    ('direct_request_fields', 0xCEBA, 0xCEDA),
    ('mode2_predicate', 0x103EC, 0x1041A),
    ('mode6_predicate', 0x1041A, 0x10442),
    ('mode3_predicate', 0x10442, 0x1044E),
    ('mode4_predicate', 0x1044E, 0x1046A),
    ('mode5_predicate', 0x1046A, 0x1049A),
    ('pending_flag_clear', 0x1049A, 0x104AE),
    ('mode6_template_callback', 0x104AE, 0x1051C),
    ('sum_check', 0x1051C, 0x1053C),
    ('mode_event_debounce_entry', 0x1053C, 0x1055C),
    ('mode_reset', 0x105C8, 0x1063C),
    ('mode_reset_zero_callback', 0x1063C, 0x10642),
    ('non_mode1_duration_producer', 0x10692, 0x106B8),
    ('predicate_liveness_wrapper', 0x106B8, 0x106EC),
    ('sum_builder', 0xEBBC, 0xEBF0),
    ('receive_mode_dispatch', 0x14AF8, 0x1524E),
    ('scaled_clock_getter', 0x81B0, 0x81CA),
    ('mode_gpio_clear_if_enabled', 0x9ACE, 0x9AE0),
    ('observation_priority_update', 0x9F3E, 0x9F48),
    ('input_seen_set', 0xA57E, 0xA58A),
    ('recovery_arm', 0xA58A, 0xA5D0),
    ('pending_observation_clear_callback', 0xA9F4, 0xA9FE),
    ('shared_request13_callback', 0xAA66, 0xAA6C),
    ('observed_state_request', 0xAB2A, 0xAB9E),
    ('recovery_trigger_gate', 0xAB9E, 0xAC72),
    ('class_channel_observation_gate', 0xACE2, 0xAD16),
    ('raw_speed_getter', 0x10280, 0x10286),
    ('mode_event_idle_callback', 0x1055C, 0x10564),
    ('shared_mode_reset', 0x10586, 0x105C8),
    ('mode_input_event_selector', 0x106EC, 0x10754),
    ('raw_gear_getter', 0xCEB0, 0xCEBA),
    ('report_b0_builder', 0x135D4, 0x13960),
    ('report_b0_throttle', 0x13A62, 0x13AF0),
    ('input_event_debounce', 0xEA36, 0xEB32),
]
TABLES = [('receive_mode_relative_table', 0x1A33C, 28),
          ('class_relative_table', 0x1A358, 32),
          ('mode6_packet_rows', 0x1A18C, 34),
          ('mode1_field_offsets', 0x1A7C8, 8)]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_row(x: dict) -> dict:
    return {k: x[k] for k in ('addr', 'size', 'bytes', 'opcode', 'type', 'jump') if k in x}


def capture() -> dict:
    before = {str(p): digest(p.read_bytes()) for p in (*IDENTITIES, R2)}
    for p, expected in IDENTITIES.items():
        assert before[str(p)] == expected, f'input mismatch: {p.name}'
    raw = BIN.read_bytes()
    listing = json.loads(LISTING.read_text(encoding='utf-8-sig'))
    canonical = {x['addr']: x for x in listing}
    scopes = []
    for name, lo, hi in FUNCTIONS:
        command = [str(R2), '-N', '-q', '-n', '-a', 'riscv', '-b', '32',
                   '-m', hex(BASE), '-c', f'pDj {hi-lo} @ {hex(lo)};q', str(BIN)]
        result = subprocess.run(command, capture_output=True, text=True,
                                encoding='utf-8', errors='strict', timeout=30)
        assert result.returncode == 0, (name, result.returncode, result.stderr)
        fresh = json.loads(result.stdout)
        assert fresh and fresh[0]['addr'] == lo
        end = lo
        rows = []
        for x in fresh:
            assert x['addr'] == end and x['size'] in (2, 4), (name, x)
            end += x['size']
            assert end <= hi
            c = canonical[x['addr']]
            assert all(x[k] == c[k] for k in ('bytes', 'size', 'opcode'))
            assert raw[x['addr']-BASE:end-BASE].hex() == x['bytes']
            rows.append(canonical_row(x))
        assert end == hi, (name, hex(end), hex(hi))
        for x in fresh:
            if x.get('type') == 'cjmp' and 'jump' in x:
                assert lo <= x['jump'] < hi and x['jump'] in canonical, (name, x)
        scopes.append({'name': name, 'coverage_kind': 'complete_instruction_interval',
                       'start_va': hex(lo), 'end_va_exclusive': hex(hi),
                       'file_offset': hex(lo-BASE), 'instruction_count': len(rows),
                       'span_sha256': digest(raw[lo-BASE:hi-BASE]),
                       'r2_command': command, 'stderr': result.stderr,
                       'instructions': rows})
    tables = []
    for name, va, size in TABLES:
        data = raw[va-BASE:va-BASE+size]
        table = {'name': name, 'va': hex(va), 'file_offset': hex(va-BASE),
                 'size': size, 'raw_hex': data.hex(), 'sha256': digest(data)}
        if name in ('receive_mode_relative_table', 'class_relative_table'):
            table['relative_targets'] = [
                {'index': i, 'raw_le32': data[i*4:i*4+4].hex(),
                 'signed_displacement': displacement,
                 'target_va': hex(va+displacement)}
                for i, displacement in enumerate(struct.unpack('<'+str(size//4)+'i', data))]
            if name == 'receive_mode_relative_table':
                assert [int(t['target_va'],16) for t in table['relative_targets']] == [
                    0x14B1C, 0x14B28, 0x15162, 0x15182, 0x151A2, 0x151E2, 0x15222]
            assert all(t['target_va'] and int(t['target_va'],16) in canonical for t in table['relative_targets'])
        tables.append(table)
    edges = []
    for scope in scopes:
        lo, hi = int(scope['start_va'],16), int(scope['end_va_exclusive'],16)
        for x in scope['instructions']:
            if x.get('type') in ('call', 'jmp') and 'jump' in x and not lo <= x['jump'] < hi:
                edges.append({'function_va': hex(lo), 'instruction_va': hex(x['addr']),
                              'kind': x['type'], 'target_va': hex(x['jump']),
                              'opcode': x['opcode']})
    after = {str(p): digest(p.read_bytes()) for p in (*IDENTITIES, R2)}
    assert before == after, 'audit changed input or tool'
    return {'schema': 'tsl9-r21-producer-native-v1', 'evidence_type': 'offline_static',
            'base_va': hex(BASE), 'runtime_sha256': before[str(BIN)],
            'listing_sha256': before[str(LISTING)], 'r2_sha256': before[str(R2)],
            'scopes': scopes, 'tables': tables, 'direct_external_interval_edges': edges,
            'limits': ['No original BIN execution, emulation, network, BLE, CAN or hardware.',
                       'Complete interval is not proof of dynamic reachability or physical behavior.',
                       'ROM implementations and writable callback values require explicit external boundaries.',
                       'Full shared receive dispatcher contains unrelated feature targets; its callees are not all DND descendants.']}


def asm_text(evidence: dict) -> str:
    out = ['; R21 DND producers: source-bound read-only RV32+C disassembly',
           '; Runtime SHA256 '+evidence['runtime_sha256'],
           '; VA base 0x8000; file offset = VA - 0x8000', '']
    for s in evidence['scopes']:
        out.append(f"; {s['name']} [{s['start_va']}, {s['end_va_exclusive']})")
        for x in s['instructions']:
            out.append(f"{x['addr']:08x} file+{x['addr']-BASE:06x}  {x['bytes']:<8}  {x['opcode']}")
        out.append('')
    return '\n'.join(out)+'\n'


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--emit', action='store_true')
    parser.add_argument('--emit-asm', action='store_true')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    evidence = capture()
    if args.emit:
        print(json.dumps(evidence, ensure_ascii=True, indent=2))
        return
    if args.emit_asm:
        print(asm_text(evidence), end='')
        return
    saved = json.loads((HERE/'native-evidence.json').read_text(encoding='utf-8-sig'))
    assert saved == evidence, 'saved evidence differs from fresh read-only disassembly'
    assert (HERE/'DISASSEMBLY.asm.txt').read_text(encoding='utf-8-sig') == asm_text(evidence)
    index = json.loads((HERE/'coverage-index.json').read_text(encoding='utf-8-sig'))
    bindings = json.loads((HERE/'prior-source-bindings.json').read_text(encoding='utf-8-sig'))
    for binding in bindings['sources']:
        data = (ROOT / binding['path']).read_bytes()
        assert len(data) == binding['size'] and digest(data) == binding['sha256'], binding['path']
    assert [(x['start'], x['end_exclusive'], x['instruction_count']) for x in index['functions']] == [
        (int(x['start_va'],16), int(x['end_va_exclusive'],16), x['instruction_count']) for x in evidence['scopes']]
    rows = {x['addr']: x for s in evidence['scopes'] for x in s['instructions']}
    anchors = json.loads((HERE/'semantic-anchors.json').read_text(encoding='utf-8-sig'))
    for claim in anchors['claims']:
        for va, opcode in claim['anchors']:
            assert rows[int(va,16)]['opcode'] == opcode, (claim['id'], va, opcode)
    for reference in index['callback_references']:
        x = rows[reference['va']]
        match = re.fullmatch(r'auipc ([a-z0-9]+), (0x[0-9a-f]+)', x['opcode'])
        assert match, reference
        reg, upper = match.group(1), int(match.group(2),16)
        if upper >= 0x80000:
            upper -= 0x100000
        following = rows[x['addr']+x['size']]
        match = re.fullmatch(r'addi '+reg+', '+reg+r', (-?[0-9]+)', following['opcode'])
        assert match, reference
        target = (x['addr']+(upper<<12)+int(match.group(1))) & 0xFFFFFFFF
        assert target == reference['callback'], (reference, hex(target))
    print(json.dumps({'status': 'pass', 'scopes': len(evidence['scopes']),
                      'rows': sum(s['instruction_count'] for s in evidence['scopes']),
                      'distinct_instruction_addresses': len({x['addr'] for s in evidence['scopes'] for x in s['instructions']}),
                      'raw_tables': len(evidence['tables']),
                      'callback_references': len(index['callback_references']),
                      'semantic_claim_anchors': len(anchors['claims']),
                      'prior_source_bindings': len(bindings['sources']),
                      'direct_edges_outside_interval': len(evidence['direct_external_interval_edges']),
                      'original_execution': False, 'input_unchanged': True}))


if __name__ == '__main__':
    main()
