#!/usr/bin/env python3
"""Trace only the validated positive bridge ELF, without changing bridge code or links."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BRIDGE = HERE.parent / 'v4160-fresh-tx-dispatch-bridge-next'
AUDIT = HERE.parent / 'v4160-dispatch-final-jal-audit-next' / 'audit.py'
BASELINE = Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')


def load_audit():
    spec = importlib.util.spec_from_file_location('live_jal_audit', AUDIT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def observation(data, audit):
    result = {'sha256': hashlib.sha256(data).hexdigest()}
    try:
        result.update(audit.audit(data))
        result['audit_ok'] = True
    except Exception as exc:
        result.update(audit_ok=False, error_type=type(exc).__name__, error=str(exc))
    return result


def trace_point(bridge):
    source = (BRIDGE / 'placement_next.py').read_text(encoding='utf-8').splitlines()
    matches = [i + 1 for i, line in enumerate(source) if line == '            controls = {}']
    codes = [c for c in bridge._run_lane.__code__.co_consts
             if isinstance(c, types.CodeType) and c.co_name == 'observe']
    if len(matches) != 1 or len(codes) != 1 or Path(codes[0].co_filename).resolve() != (BRIDGE / 'placement_next.py').resolve():
        raise RuntimeError('unsafe observer seam: unexpected bridge source or code')
    code = codes[0]
    if matches[0] not in {line for _, _, line in code.co_lines()}:
        raise RuntimeError('unsafe observer seam: trace line unavailable')
    return code, matches[0]


def execute(bridge, baseline, tools, audit):
    if sys.gettrace() is not None:
        raise RuntimeError('refusing to replace an existing tracer')
    code, line = trace_point(bridge)
    events = []

    def tracer(frame, event, arg):
        if frame.f_code is code and event == 'line' and frame.f_lineno == line:
            try:
                loc = frame.f_locals
                path = loc['dest']
                data = path.read_bytes()
                record = {'profile': loc['mode'], 'label': loc['label'], **observation(data, audit)}
                # Verify that reading and auditing did not mutate the live file.
                record['unchanged_after_audit'] = hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
                events.append(record)
            except Exception as exc:
                events.append({'observer_error': type(exc).__name__ + ': ' + str(exc)})
        return tracer

    sys.settrace(tracer)
    try:
        result = bridge.run(baseline, tools)
    finally:
        sys.settrace(None)
    return result, events


def check(result, events):
    expected = {(m, label) for m in ('c', 'cpp') for label in ('baseline', 'candidate')}
    if len(events) != 4 or {(e.get('profile'), e.get('label')) for e in events} != expected:
        raise ValueError('missing, duplicate, or failed observer events')
    for e in events:
        if e.get('audit_ok') is not True or e.get('unchanged_after_audit') is not True:
            raise ValueError('audit failure or observed ELF changed during audit')
        digest = e.get('sha256', '')
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('invalid observed ELF hash')
        try:
            raw = bytes.fromhex(e['raw_bytes'])
            word = int.from_bytes(raw, 'little')
            immediate = (((word >> 31) & 1) << 20 | ((word >> 12) & 255) << 12 | ((word >> 20) & 1) << 11 | ((word >> 21) & 1023) << 1)
            if immediate & (1 << 20):
                immediate -= 1 << 21
            if len(raw) != 4 or word & 127 != 0x6f or (word >> 7) & 31 != 1 or e['rd'] != 1 or e['pc'] != '0x14738' or e['target'] != '0x8a56' or e['signed_offset'] != immediate or 0x14738 + immediate != 0x8a56:
                raise ValueError('inconsistent JAL evidence')
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError('invalid JAL evidence') from exc
    failures = {m + '.' + k for m in ('c', 'cpp') for k in ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf')}
    if result['status'] != 'INFORMATIONAL_FAIL_CLOSED' or result['passed'] is not False or result['flashable'] is not False or set(result['parent_comparison_failures']) != failures:
        raise ValueError('unexpected parent assessment')
    shared = {'wrong_ram_address', 'missing_witness', 'missing_fragment', 'tx_byte_mutation_detected', 'fragment_mutation_detected', 'internal_alias_detected', 'external_alias_detected'}
    extra = {'missing_leaf', 'duplicate_stock_provider', 'wrong_target_address', 'leaf_input_mutation', 'leaf_image_mutation'}
    dispatcher = result['dispatcher']
    if dispatcher['isolated_checks_passed'] is not True or dispatcher['passed'] is not False or set(dispatcher['profiles']) != {'c', 'cpp'}:
        raise ValueError('dispatcher checks failed')
    for mode in ('c', 'cpp'):
        profile = dispatcher['profiles'][mode]
        for key in ('independent_and_reference_equal', 'strict_external_control', 'missing_fragment_control', 'wrong_internal_alias_control', 'zero_pt_load'):
            if profile[key] is not True:
                raise ValueError('dispatcher profile check failed: ' + mode + '/' + key)
        if profile['fragments'] != 85 or profile['global_definitions'] != 85:
            raise ValueError('dispatcher fragment inventory failed: ' + mode)
    for mode, label in expected:
        item = result['dispatcher']['profiles'][mode]['placed_observation'][label]
        controls = item['controls']
        if not item['link_succeeded'] or item['plan']['profile'] != mode or item['plan']['label'] != label or item['pt_load'] != [] or item['compared_bytes'] != 76800 or item['different_bytes'] != 0 or item['plan']['dispatcher_objects'] != 85:
            raise ValueError('bridge positive checks failed: ' + mode + '/' + label)
        if set(controls) != shared | (extra if label == 'candidate' else set()) or not all(controls[k] is True for k in shared):
            raise ValueError('bridge control inventory failed: ' + mode + '/' + label)
        if label == 'candidate' and (controls['duplicate_stock_provider'] != 'duplicate symbol: ' + bridge_target() or controls['wrong_target_address'] != 'target final section placement' or controls['leaf_input_mutation'] != 'candidate leaf bytes' or controls['leaf_image_mutation'] != 'image byte mismatch: 1 differences' or controls['missing_leaf'] not in {'target final section inventory', 'undefined symbol: ' + bridge_target(), 'relocation refers to a symbol in a discarded section: ' + bridge_target()}):
            raise ValueError('candidate controls failed: ' + mode)


def bridge_target():
    return 'tsl9_feature_state_records_provider_105c4'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    parser.add_argument('--tool-dir', type=Path, default=TOOLS)
    args = parser.parse_args()
    if os.name != 'nt' or not os.environ.get('LOCALAPPDATA'):
        raise RuntimeError('a validated Windows user system-temp root is required')
    root = Path(os.environ['LOCALAPPDATA']) / 'Temp'
    if not root.is_dir():
        raise RuntimeError('system-temp root unavailable')
    previous_env = {name: os.environ.get(name) for name in ('TMP', 'TEMP', 'TMPDIR')}
    previous_tempdir, previous_path = tempfile.tempdir, sys.path[:]
    try:
        with tempfile.TemporaryDirectory(prefix='tsl9-live-jal-', dir=root) as tmp:
            os.environ['TMP'] = os.environ['TEMP'] = os.environ['TMPDIR'] = tmp
            tempfile.tempdir = tmp
            sys.path.insert(0, str(BRIDGE))
            import placement_next as bridge
            audit = load_audit()
            result, events = execute(bridge, args.baseline, args.tool_dir, audit)
            output = {'python': sys.version, 'optimize': sys.flags.optimize, 'temp_root': str(root), 'events': events, 'bridge': result}
            try:
                check(result, events)
                output['observer_complete'] = True
            except Exception as exc:
                output['observer_complete'] = False
                output['observer_error'] = str(exc)
            print(json.dumps(output, indent=2))
            return 0 if output['observer_complete'] else 1
    finally:
        tempfile.tempdir = previous_tempdir
        sys.path[:] = previous_path
        for name, value in previous_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


if __name__ == '__main__':
    sys.exit(main())
