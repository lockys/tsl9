#!/usr/bin/env python3
"""Offline preparation only. This is deliberately not an aggregate proof."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
PREVIOUS = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild'
INVENTORY_PIN = '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'
SOURCE = 'src/native/receive/state_leaf_reads.c'
SOURCE_PIN = '9b70d1a6fa87b0ede6b6ffae14ba2a949d8c7bc70711a4a8cd6fbfa6dec0f4d9'
OLD = b'''REGION void tsl9_state_leaf_entry_10408(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlbu a0, 82(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW = b'ENTRY int tsl9_state_leaf_entry_10408(void);'
LEAF = b'''#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char tsl9_witness_10408 __attribute__((visibility("hidden")));
__attribute__((section(".text.tsl9_state_leaf_entry_10408"),used))
int tsl9_state_leaf_entry_10408(void) { return tsl9_witness_10408; }
#ifdef __cplusplus
}
#endif
'''
LEAF_PATH = 'src/native/receive/eight_leaf_10408.c'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def transform(raw):
    if sha(raw) != SOURCE_PIN:
        raise ValueError('source hash')
    if raw.count(OLD) != 1:
        raise ValueError('unique exact asm block')
    return raw.replace(OLD, NEW, 1)


def prepare(out):
    # Reuse the prior inventory walk, including its reparse/special-file checks.
    spec = importlib.util.spec_from_file_location('seven_fresh', PREVIOUS / 'probe.py')
    previous = importlib.util.module_from_spec(spec)
    # Importing the old experiment must never write its __pycache__, even without -B.
    prior_bytecode_setting = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(previous)
    finally:
        sys.dont_write_bytecode = prior_bytecode_setting
    inventory_bytes = (PREVIOUS / 'tree-inventory.json').read_bytes()
    if sha(inventory_bytes) != INVENTORY_PIN:
        raise ValueError('inventory pin')
    expected = json.loads(inventory_bytes)
    if previous.inventory(BASE, ROOT) != expected:
        raise ValueError('input tree inventory')
    if sha(LEAF) != '5ab82f376fca7c16e1226b16c277f1780d291ca2fbe53bcba9d2735376c5ef92':
        raise ValueError('leaf source identity')
    raw = (BASE / SOURCE).read_bytes()
    derived = transform(raw)
    if LEAF_PATH in expected:
        raise ValueError('leaf path already exists')
    out = Path(os.path.abspath(out))
    if out.parent != HERE or out == HERE or out.exists():
        raise ValueError('new direct-child output required')
    out.mkdir()
    tree = out / 'tree'
    shutil.copytree(BASE, tree)
    if previous.inventory(BASE, ROOT) != expected or previous.inventory(tree, out) != expected:
        raise ValueError('copy inventory')
    (tree / SOURCE).write_bytes(derived)
    (tree / LEAF_PATH).write_bytes(LEAF)
    changed = dict(expected)
    changed[SOURCE] = sha(derived)
    changed[LEAF_PATH] = sha(LEAF)
    if previous.inventory(tree, out) != changed or previous.inventory(BASE, ROOT) != expected:
        raise ValueError('derived tree inventory')
    report = {'passed': False, 'stage': 'isolated source preparation only',
              'source_sha256': sha(raw), 'derived_sha256': sha(derived),
              'leaf_sha256': sha(LEAF), 'inventory_sha256': sha(inventory_bytes),
              'python_optimize': sys.flags.optimize,
              'unimplemented': ['manifest integration and independent leaf flags',
                                'fresh C11/C++17 unplaced and alias aggregates (148 inputs)',
                                'seven-leaf guards', 'caller and leaf symbol/relocation/section checks',
                                'complete non-10408 aggregate delta and undefined witness checks',
                                'aggregate negative tests']}
    (out / 'failure.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.out), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
