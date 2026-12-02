#!/usr/bin/env python3
"""Observe addrsig bytes after symbol localization of the actual owner object.

Numeric lookup into an unlinked output is diagnostic only, not symbol identity.
"""
import argparse
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

import aggregate_insert_probe as aggregate
import compare_actual as survey
import objcopy_addrsig_probe as tools


def experiment(baseline):
    helper = survey.load_helper()
    tool = Path(helper.CLANG).parent / 'llvm-objcopy.exe'
    aggregate.require(tool.is_file() and tools.digest(tool.read_bytes()) == tools.OBJCOPY_SHA,
                      'objcopy missing or digest mismatch')
    aggregate.require(tools.digest(aggregate.PARSER.read_bytes()) == aggregate.PARSER_SHA, 'parser pin mismatch')
    ELF = runpy.run_path(str(aggregate.PARSER))['ELF']
    cases = {}
    with tempfile.TemporaryDirectory(prefix='tsl9-objcopy-nonempty-') as temp:
        for mode in ('c', 'cpp'):
            source = baseline / mode / 'feature-state-records' / 'unit.o'
            aggregate.require(source.is_file(), 'missing baseline owner')
            original = ELF(source)
            raw, status = aggregate.input_addrsig(original)
            aggregate.require(status == 'linked' and len(raw) > 0, 'expected linked nonempty input')
            entries = aggregate.linked_input_entries(original)
            targets = [e for e in entries if e['name'] == survey.NAME]
            aggregate.require(len(targets) == 1, 'target entry not unique')
            original_indices = aggregate.decode_uleb32(raw)
            variants = {}
            for name, flags in (('plain', []), ('unmatched', ['--localize-symbol=tsl9_nonexistent_objcopy_control']),
                                ('target', ['--localize-symbol=' + survey.NAME])):
                output = Path(temp) / (mode + '-' + name + '.o')
                proc = subprocess.run([str(tool), *flags, str(source), str(output)],
                                      capture_output=True, text=True, timeout=120)
                aggregate.require(proc.returncode == 0, 'objcopy failed: ' + proc.stderr[:1000])
                obj = ELF(output)
                out_raw, out_status = aggregate.input_addrsig(obj)
                aggregate.require(len(obj.symbol_tables) == 1, 'unexpected output symbol tables')
                output_symbols = next(iter(obj.symbol_tables.values()))
                aggregate.require(all(index < len(output_symbols) for index, _ in original_indices),
                                  'numeric lookup out of range')
                mismatches = sum(e['name'] != output_symbols[i]['name']
                                 for e, (i, _) in zip(entries, original_indices))
                index = targets[0]['index']
                variants[name] = {'link_status': out_status, 'raw_equal': out_raw == raw,
                                  'symbol_names_changed_at_old_indices': mismatches,
                                  'old_target_index': index,
                                  'numeric_name_at_old_target_index': output_symbols[index]['name'],
                                  'numeric_lookup_is_identity': False}
            cases[mode] = {'input_target': targets[0], 'variants': variants}
    return {'passed': False, 'status': 'DIAGNOSTIC_ONLY', 'flashable': False,
            'tool_sha256': tools.OBJCOPY_SHA, 'cases': cases,
            'limitations': ['unlinked output bytes cannot be resolved as symbol identities',
                            'numeric name lookup is only a negative control',
                            'no firmware, runtime, or final-link equivalence claimed']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(experiment(args.baseline), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
