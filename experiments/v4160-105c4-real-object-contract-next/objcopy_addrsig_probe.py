#!/usr/bin/env python3
"""Reproduce local objcopy addrsig observations; not a firmware gate."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

import aggregate_insert_probe as aggregate
import compare_actual as survey

OBJCOPY_SHA = 'e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469'
HELPERS = ('ml_port_read8', 'ml_port_read32', 'ml_port_write32')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def experiment(baseline):
    helper = survey.load_helper()
    tool = Path(helper.CLANG).parent / 'llvm-objcopy.exe'
    aggregate.require(tool.is_file() and digest(tool.read_bytes()) == OBJCOPY_SHA,
                      'objcopy missing or digest mismatch')
    aggregate.require(digest(aggregate.PARSER.read_bytes()) == aggregate.PARSER_SHA,
                      'parser pin mismatch')
    elf_class = runpy.run_path(str(aggregate.PARSER))['ELF']
    results = {}
    with tempfile.TemporaryDirectory(prefix='tsl9-objcopy-addrsig-') as tmp:
        tmp = Path(tmp)
        for mode in ('c', 'cpp'):
            for unit in ('adc', 'resident-memory'):
                folder = baseline / mode / unit
                source, saved = folder / 'unit.o', folder / 'localized.o'
                aggregate.require(source.is_file() and saved.is_file(), 'missing baseline unit')
                variants = {'source': source, 'saved': saved}
                for variant in ('plain', 'unmatched', *HELPERS, 'localized'):
                    output = tmp / (mode + '-' + unit + '-' + variant + '.o')
                    names = HELPERS if variant == 'localized' else (('tsl9_nonexistent_objcopy_control',) if variant == 'unmatched' else ((variant,) if variant in HELPERS else ()))
                    flags = ['--localize-symbol=' + x for x in names]
                    proc = subprocess.run([str(tool), *flags, str(source), str(output)],
                                          capture_output=True, text=True, timeout=120)
                    aggregate.require(proc.returncode == 0, 'objcopy failed: ' + proc.stderr[:1000])
                    variants[variant] = output
                observations = {}
                for name, path in variants.items():
                    elf = elf_class(path)
                    raw, status = aggregate.input_addrsig(elf)
                    section = next(s for s in elf.sections if s['name'] == '.llvm_addrsig')
                    bindings = {}
                    for symbol_name in HELPERS:
                        matches = [s for s in elf.symbols if s['name'] == symbol_name]
                        aggregate.require(len(matches) == 1, 'helper symbol count mismatch')
                        bindings[symbol_name] = matches[0]['info'] >> 4
                    observations[name] = {'sha256': digest(path.read_bytes()),
                                          'size': len(raw), 'raw_sha256': digest(raw),
                                          'link_index': section['link'], 'link_status': status,
                                          'helper_bindings': bindings}
                results[mode + '/' + unit] = {
                    'observations': observations,
                    'fresh_localized_equals_saved': variants['localized'].read_bytes() == saved.read_bytes(),
                    'plain_equals_source': variants['plain'].read_bytes() == source.read_bytes(),
                }
    return {'passed': False, 'status': 'DIAGNOSTIC_ONLY', 'flashable': False,
            'tool_sha256': OBJCOPY_SHA, 'cases': results,
            'limitations': ['local baseline and execution environment trusted',
                            'no semantics assigned to unlinked sections',
                            'no runtime or final-link equivalence established']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = experiment(args.baseline)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}))
        return 1
    print(json.dumps(result, indent=2))
    return 1  # Never a firmware acceptance result.


if __name__ == '__main__':
    raise SystemExit(main())
