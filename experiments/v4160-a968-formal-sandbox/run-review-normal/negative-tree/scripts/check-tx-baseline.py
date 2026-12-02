#!/usr/bin/env python3
"""Rebuild both TX sources and check the pinned 280-byte diagnostic baseline."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('attribution', ROOT / 'scripts/attribute-tx-window.py')
attribution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(attribution)


def check_windows(original, c, cpp):
    reports = [attribution.attribute(original, data) for data in (c, cpp)]
    if c != cpp:
        raise ValueError('C and C++ TX differ')
    return reports[0]


def run(args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True, text=True).stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool-dir', type=Path, required=True)
    p.add_argument('--reference', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    if out.exists() or out == ROOT or ROOT in out.parents:
        raise ValueError('output must be a new directory outside the project')
    # This verifier rebuilds the inline source in C and C++ and compares each to
    # the pinned reference window; it also runs its own source mutations.
    inline = run([sys.executable, '-B', ROOT / 'experiments/tsl9-tx-whole-inline/verify.py',
                  '--tool-dir', a.tool_dir.resolve(), '--reference', a.reference.resolve()])
    facts = json.loads(run([sys.executable, '-B', ROOT / 'scripts/compare-tx-reference.py',
                            '--tool-dir', a.tool_dir.resolve(), '--reference', a.reference.resolve(), '--out', out]))
    original = (out / 'NOT-FLASHABLE-reference-tx.bin').read_bytes()
    bins = [out / 'tx' / ('NOT-FLASHABLE-TX-ONLY-' + mode + '.bin') for mode in ('c', 'cpp')]
    report = check_windows(original, *(p.read_bytes() for p in bins))
    objdump = a.tool_dir.resolve() / 'llvm-objdump'
    if objdump.with_suffix('.exe').is_file():
        objdump = objdump.with_suffix('.exe')
    for label, elf in [('original', out / 'NOT-FLASHABLE-reference-tx.elf')] + [
        (mode, out / 'tx' / ('NOT-FLASHABLE-TX-ONLY-' + mode + '.elf')) for mode in ('c', 'cpp')]:
        listing = run([objdump, '-d', '--mattr=+m,+a,+c,+zicsr,+zifencei', elf])
        (out / (label + '-disassembly.txt')).write_text(listing, encoding='utf-8')
    print(json.dumps({'passed': True, 'inline_verification': inline.strip(), 'comparison': facts,
                      'attribution': report, 'disassembly_directory': str(out),
                      'behavior_equivalence_proved': False, 'hardware_validated': False}, indent=2))


if __name__ == '__main__':
    main()
