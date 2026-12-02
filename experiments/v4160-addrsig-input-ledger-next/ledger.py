#!/usr/bin/env python3
"""Offline input-side address-significance ledger; never an aggregate validity gate."""
import contextlib
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import subprocess
from collections import Counter

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / 'experiments/v4160-105c4-real-object-contract-next/aggregate_insert_probe.py'
NAME = 'tsl9_feature_state_records_provider_105c4'


def load_probe():
    sys.path.insert(0, str(PROBE.parent))
    spec = importlib.util.spec_from_file_location('aggregate_probe_ledger', PROBE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ledger(elf, label, probe):
    if elf.kind != 1:
        raise ValueError('input is not ET_REL')
    sections = [s for s in elf.sections if s['name'] == '.llvm_addrsig']
    raw, status = probe.input_addrsig(elf)
    if sections and sections[0]['link'] and status != 'linked':
        raise ValueError('invalid addrsig symtab link')
    out = {'source': label, 'object_sha256': digest(elf.raw),
           'status': status, 'raw_hex': raw.hex(), 'raw_sha256': digest(raw),
           'header': dict(sections[0]) if sections else None, 'entries': [], 'identities': 'UNKNOWN'}
    if status != 'linked':
        return out
    table = elf.sections[sections[0]['link']]
    if table['link'] >= len(elf.sections) or elf.sections[table['link']]['type'] != 3:
        raise ValueError('invalid symtab string table')
    symbols = elf.symbol_tables[sections[0]['link']]
    names = Counter(s['name'] for s in elf.sections)
    rows = []
    offset = 0
    for ordinal, (index, encoding) in enumerate(probe.decode_uleb32(raw)):
        if index >= len(symbols):
            raise ValueError('symbol index out of range')
        symbol = symbols[index]
        owner = symbol['index']
        if owner == 0xffff:
            raise ValueError('extended symbol index unsupported')
        if owner == 0:
            section = '<UND>'
        elif owner >= 0xff00:
            section = '<SPECIAL:%04x>' % owner
        else:
            if owner >= len(elf.sections):
                raise ValueError('section index out of range')
            section = elf.sections[owner]['name']
            if names[section] != 1:
                raise ValueError('ambiguous section name')
        identity = [symbol['name'], section, symbol['value'], symbol['size'], symbol['info'], symbol['other']]
        rows.append(tuple(identity))
        out['entries'].append({'ordinal': ordinal, 'offset': offset, 'encoding': encoding.hex(),
                               'symbol_index': index, 'section_index': owner, 'identity': identity})
        offset += len(encoding)
    counts = Counter(rows)
    out['identities'] = [{'identity': list(row), 'count': count} for row, count in sorted(counts.items())]
    mapped = Counter((r[0], '.target-105c4' if r[1] in ('.leaf', '.text.' + NAME) else r[1], *r[2:]) for r in rows)
    out['mapped_identities'] = [{'identity': list(row), 'count': count} for row, count in sorted(mapped.items())]
    out['projection_collision'] = len({tuple(e['identity']) for e in out['entries']}) < len({(e['symbol_index'], tuple(e['identity'])) for e in out['entries']})
    return out


def trace(inputs, aggregate_raw):
    """Stop attribution at first mismatch; unknown input is never decoded."""
    offset = 0
    segments = []
    for item in inputs:
        raw = bytes.fromhex(item['raw_hex'])
        if item['status'] == 'linked':
            position = 0
            for ordinal, entry in enumerate(item['entries']):
                encoding = bytes.fromhex(entry['encoding'])
                if (entry['ordinal'] != ordinal or entry['offset'] != position or not encoding or
                        encoding[-1] & 0x80 or any(not (byte & 0x80) for byte in encoding[:-1]) or
                        raw[position:position + len(encoding)] != encoding):
                    raise ValueError('invalid input entry boundary')
                position += len(encoding)
            if position != len(raw):
                raise ValueError('incomplete input entry boundaries')
        actual = aggregate_raw[offset:offset + len(raw)]
        if actual != raw:
            raise ValueError('aggregate segment mismatch')
        segments.append({'source': item['source'], 'start': offset, 'end': offset + len(raw),
                         'input_status': item['status'], 'entry_boundary': 'VERIFIED' if item['status'] == 'linked' else 'UNKNOWN',
                         'input_identities': item['identities']})
        offset += len(raw)
    if offset != len(aggregate_raw):
        raise ValueError('aggregate trailing bytes')
    return segments


def checked_temp_root():
    # The Windows known-folder API is independent of redirectable environment variables.
    if os.name != 'nt':
        raise ValueError('unsupported platform')
    buffer = ctypes.create_unicode_buffer(32768)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x1c, None, 0, buffer) != 0:
        raise ValueError('local app data unavailable')
    local = Path(buffer.value)
    configured = Path(os.environ['LOCALAPPDATA'])
    if not local.is_absolute() or not configured.is_absolute() or local != configured:
        raise ValueError('unexpected local app data')
    root = local / 'Temp'
    for item in (root, *root.parents):
        stat = item.lstat()
        if item.is_symlink() or getattr(stat, 'st_file_attributes', 0) & 0x400:
            raise ValueError('reparse point in temp ancestry')
    resolved = root.resolve(strict=True)
    if (not resolved.is_dir() or resolved != root or
            Path(tempfile.gettempdir()).resolve(strict=True) != resolved or
            resolved == ROOT or ROOT in resolved.parents):
        raise ValueError('unsafe system temp')
    return resolved


def _run():
        system_temp = checked_temp_root()
        baseline_path = system_temp / 'tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'
        stat = baseline_path.lstat()
        if baseline_path.is_symlink() or getattr(stat, 'st_file_attributes', 0) & 0x400:
            raise ValueError('baseline reparse point')
        baseline = baseline_path.resolve(strict=True)
        if baseline.parent != system_temp or baseline != baseline_path:
            raise ValueError('unsafe baseline')
        for folder, dirs, files in os.walk(baseline, followlinks=False):
            for name in dirs + files:
                item = Path(folder) / name
                st = item.lstat()
                if item.is_symlink() or getattr(st, 'st_file_attributes', 0) & 0x400:
                    raise ValueError('reparse point')
        probe = load_probe()
        helper = probe.survey.load_helper()
        manifest = json.loads(helper.snapshot()['manifest'])
        units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
        owners = [i for i, u in enumerate(units) if u['curated_unit'] == 'src/native/receive/feature_state_records.c']
        if len(owners) != 1 or len(units) != 140:
            raise ValueError('unexpected inventory')
        owner = owners[0]
        observations = {}
        def observe(mode, alias_base, alias_candidate, directory, elf_class, ld, compact):
            paths = []
            for unit in units:
                folder = baseline / mode / unit['name']
                selected = folder / 'localized.o'
                paths.append(selected if selected.is_file() else folder / 'unit.o')
            base = [ledger(elf_class(p), 'owner' if i == owner else 'input-%03d' % i, probe)
                    for i, p in enumerate(paths)]
            candidate = list(base)
            candidate[owner:owner + 1] = [ledger(elf_class(directory / 'split.o'), 'split', probe),
                                          ledger(elf_class(directory / 'leaf.o'), 'leaf', probe)]
            stages = {}
            for label, first, alias, inputs in [('baseline', directory / 'baseline.o', alias_base, base),
                                                 ('candidate', directory / 'candidate.o', alias_candidate, candidate)]:
                first_elf, alias_elf = elf_class(first), elf_class(alias)
                first_raw, first_status = probe.input_addrsig(first_elf)
                alias_raw, alias_status = probe.input_addrsig(alias_elf)
                # The upstream relink invokes ld with precisely first as its sole input.
                stages[label] = {'inputs': inputs, 'segments': trace(inputs, first_raw),
                                 'aggregate': {'raw_hex': first_raw.hex(), 'status': first_status,
                                               'header': dict(first_elf.byname['.llvm_addrsig']), 'identity': 'UNRESOLVED'},
                                 'alias': {'raw_hex': alias_raw.hex(), 'status': alias_status,
                                           'header': dict(alias_elf.byname['.llvm_addrsig']),
                                           'sole_input_sha256': digest(first.read_bytes()),
                                           'raw_equal_to_sole_input': alias_raw == first_raw,
                                           'identity': 'UNRESOLVED'}}
                if alias_raw != first_raw:
                    raise ValueError('alias raw mismatch')
            def mapped_counter(item):
                if item['status'] != 'linked':
                    raise ValueError('owner/split/leaf identities unavailable')
                return Counter({tuple(row['identity']): row['count'] for row in item['mapped_identities']})
            stages['owner_split_leaf'] = {'mapped_input_multiset_equal':
                mapped_counter(base[owner]) == mapped_counter(candidate[owner]) + mapped_counter(candidate[owner + 1]),
                'meaning': 'input projection only; not aggregate validity'}
            observations[mode] = stages
            return {'ledger_captured': True}
        with tempfile.TemporaryDirectory(prefix='addrsig-ledger-', dir=system_temp) as temp:
            cwd, old_temp = Path.cwd(), tempfile.tempdir
            env = {k: os.environ.get(k) for k in ('TEMP', 'TMP', 'TMPDIR')}
            try:
                os.chdir(temp)
                tempfile.tempdir = temp
                for k in env:
                    os.environ[k] = temp
                result = probe.experiment(baseline, placed_observer=observe)
            finally:
                os.chdir(cwd)
                tempfile.tempdir = old_temp
                for k, v in env.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
        if set(observations) != {'c', 'cpp'}:
            raise ValueError('missing profile')
        return {'status': 'OBSERVED_NOT_A_GATE', 'passed': False, 'cases': observations,
                'strict_comparisons': {mode: {k: result['cases'][mode][k] for k in
                    ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf')}
                    for mode in observations}}


def run():
    # Upstream tools capture subprocess output already; enforce capture for every
    # subprocess.run call as a defense against helper changes. Never expose
    # helper diagnostics or exception text, including SystemExit messages.
    original_run = subprocess.run
    def captured_run(*args, **kwargs):
        kwargs.pop('capture_output', None)
        kwargs['stdout'] = subprocess.PIPE
        kwargs['stderr'] = subprocess.PIPE
        return original_run(*args, **kwargs)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            subprocess.run = captured_run
            try:
                return _run()
            finally:
                subprocess.run = original_run
    except BaseException:
        return {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
