#!/usr/bin/env python3
"""Fail-closed preflight for the proposed fresh TX/dispatcher bridge.

This is NOT a co-link. It deliberately never reports a passing graph.
"""
import argparse
import json
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / 'experiments/v4160-symbolic-direct-full-next/fresh_aggregate_tx_probe_v2.py'
PARENT_KEYS = ('target_bytes_equal', 'other_allocated_sections_equal', 'target_incoming_relocations_equal',
               'all_relocation_projections_equal', 'relocation_header_projections_equal', 'symbol_projections_equal',
               'alias_target_bytes_equal', 'alias_other_allocated_sections_equal', 'alias_relocation_projection_equal',
               'alias_relocation_header_projection_equal', 'alias_undefined_names_equal', 'alias_symbol_projections_equal',
               'owner_equals_split_plus_leaf', 'input_addrsig_other_projection_equal',
               'other_input_addrsig_streams_equal', 'global_weak_undefined_names_equal')
TX_KEYS = ('tx_sections_equal', 'tx_symbol_inventory_equal', 'incoming_equal', 'internal_equal',
           'outgoing_equal', 'projected_symbols_equal', 'ram_relocations_equal',
           'retained_section_count_equal', 'retained_relocation_count_equal')


def assess(result):
    comparisons = {}
    for mode in ('c', 'cpp'):
        case = result.get('cases', {}).get(mode, {})
        values = {key: case.get(key) for key in PARENT_KEYS}
        tx = case.get('placed_observation', {}).get('comparison', {})
        values.update({'tx.' + key: tx.get(key) for key in TX_KEYS})
        comparisons[mode] = values
    failures = [mode + '.' + key for mode, values in comparisons.items()
                for key, value in values.items() if value is not True]
    incomplete = any(value is not True and value is not False
                     for values in comparisons.values() for value in values.values())
    status = ('INCOMPLETE_FAIL_CLOSED' if incomplete else
              'PARENT_MISMATCH_FAIL_CLOSED' if failures else 'BRIDGE_NOT_IMPLEMENTED_FAIL_CLOSED')
    return {'status': status,
            'passed': False, 'flashable': False, 'co_link_performed': False,
            'comparison_failures': failures, 'comparisons': comparisons}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args()
    try:
        module = runpy.run_path(str(PARENT))
        report = assess(module['execute'](args.baseline, args.tool_dir))
    except Exception as exc:
        report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'flashable': False,
                  'co_link_performed': False, 'error_type': type(exc).__name__, 'error': str(exc)}
    print(json.dumps(report, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
