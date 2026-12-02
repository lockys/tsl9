#!/usr/bin/env python3
"""Bounded source declaration observation, never tree or build approval."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree/src/native/receive/state_leaf_reads.c'
DERIVED = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree/src/native/receive/state_leaf_reads.c'
LEAF = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree/src/native/receive/eight_leaf_10408.c'
SPLIT = ROOT / 'experiments/v4160-10408-split-proof/proof.py'
PURE = ROOT / 'experiments/v4160-10408-pure-c/leaf.c'
OLD = b'''REGION void tsl9_state_leaf_entry_10408(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlbu a0, 82(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW = b'ENTRY int tsl9_state_leaf_entry_10408(void);'
NAME = b'tsl9_state_leaf_entry_10408'
PINS = {'base': '9b70d1a6fa87b0ede6b6ffae14ba2a949d8c7bc70711a4a8cd6fbfa6dec0f4d9',
        'derived': '77de179c174f9bc97ab28bacb93ebc6d31040c00e8140d8d37a5d50188b918f5',
        'leaf': '5ab82f376fca7c16e1226b16c277f1780d291ca2fbe53bcba9d2735376c5ef92',
        'split': '05e443a6cf2f72c448c99cf732c0a4b9bf9038149eced90ad499e36b3df783e3',
        'pure': '618cea1b9c3ca6cf75ce4be60ef19c5ab9ce9191b7814c1461cdc614f2c9d3d8'}

def check(base, derived, leaf, split, pure):
    if base.count(OLD) != 1 or base.count(NAME) != 1:
        raise ValueError('old definition identity/uniqueness')
    if derived.count(NEW) != 1 or derived.count(NAME) != 1:
        raise ValueError('declaration identity/uniqueness')
    if derived != base.replace(OLD, NEW, 1):
        raise ValueError('source transformation')
    for name, data in (('base', base), ('derived', derived), ('leaf', leaf), ('split', split), ('pure', pure)):
        if hashlib.sha256(data).hexdigest() != PINS[name]:
            raise ValueError(name + ' hash')
    if b"NEW = b'ENTRY int tsl9_state_leaf_entry_10408(void);'" not in split:
        raise ValueError('independent split expected')
    return True

def main():
    result = {'passed': False, 'declaration_delta_passed': False, 'optimize': sys.flags.optimize}
    try:
        check(*(p.read_bytes() for p in (BASE, DERIVED, LEAF, SPLIT, PURE)))
        result['declaration_delta_passed'] = True
        result['error'] = 'FAIL-CLOSED: declaration only; tree, build flags, ET_REL provenance and final image unresolved'
    except (OSError, ValueError) as exc:
        result['error'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
