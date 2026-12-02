"""Offline index of one frozen historical receipt, not a replay of its proof."""
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
INPUTS = {
    'reference': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
    'receipt': ('experiments/tsl9-event-word-table-integration/audit-result-v1.json', '909568acaeb650abbddaa3539230bb24c9969cf09d58bcb352082060a45fd17c'),
    'readme': ('experiments/tsl9-event-word-table-integration/README.md', 'afabca6e27618ccaed7656e7badb9226a460b5511715e414510dfe6ee9d0263b'),
}


def snapshot(root, phase):
    result, errors = {}, []
    for name, (path, expected) in INPUTS.items():
        try:
            data = (root / path).read_bytes()
        except OSError:
            errors.append(f'{phase} {name}: read failed')
            continue
        result[name] = data
        if hashlib.sha256(data).hexdigest() != expected:
            errors.append(f'{phase} {name}: hash mismatch')
    return result, errors


class AuditError(ValueError):
    def __init__(self, errors):
        self.errors = errors
        super().__init__('; '.join(errors))


class ValidationError(ValueError):
    pass


def require(value, expected, name):
    if type(value) is not type(expected) or value != expected:
        raise ValidationError('unexpected receipt field: ' + name)


def validate(before):
    receipt = json.loads(before['receipt'], parse_float=Decimal)
    require(len(before['reference']), 76800, 'reference length')
    require(receipt['schema'], 'TSL9-source-curated-original-coordinate-event-word-DATA-audit-v1', 'schema')
    for key, expected in {'passed': True, 'CODE_bytes': 69412, 'DATA_bytes': 4126,
                          'original_coordinate_bytes_equal': 73538, 'uncovered_bytes': 3262,
                          'withheld_missing_bytes': 3128, 'other_unselected_bytes': 134,
                          'source_objects': 552, 'source_comparisons': 276,
                          'full_firmware_rebuilt': False, 'goal_complete': False}.items():
        require(receipt[key], expected, key)
    native = receipt['native_layout_result']
    for key, expected in {'passed': True, 'code_bytes': 69412, 'data_bytes': 4126,
                          'original_coordinate_bytes_equal': 73538, 'full_image_rebuilt': False,
                          'whole_firmware_original_layout_proved': False}.items():
        require(native[key], expected, 'native.' + key)
    source = receipt['source_proof']
    for key, expected in {'passed': True, 'code_bytes': 69412, 'data_bytes': 4126,
                          'source_objects': 552, 'source_comparisons': 276}.items():
        require(source[key], expected, 'source.' + key)
    historical = source['original_source_proof']
    for key, expected in {'passed': True, 'parent_objects_retained': 548,
                          'parent_inputs_rehashed': 2240, 'new_DATA_objects': 4,
                          'all_parent_objects_reparsed_now': False,
                          'parent_source_proof_rerun_after_extension': False}.items():
        require(historical[key], expected, 'historical.' + key)
    total = len(before['reference'])
    covered = receipt['original_coordinate_bytes_equal']
    if covered != receipt['CODE_bytes'] + receipt['DATA_bytes'] or total - covered != receipt['uncovered_bytes'] or receipt['withheld_missing_bytes'] + receipt['other_unselected_bytes'] != receipt['uncovered_bytes']:
        raise ValidationError('inconsistent arithmetic')
    percent = Decimal(covered) * 100 / Decimal(total)
    rounded = percent.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if receipt['coverage_percent'] != rounded or native['accepted_coordinate_coverage_percent'] != rounded:
        raise ValidationError('historical percentage mismatch')
    if '73,538／76,800 bytes（95.75%）' not in before['readme'].decode('utf-8'):
        raise ValidationError('historical README metric missing')
    return {'passed': False, 'audit_passed': True, 'global': False, 'metric': 'historical original-coordinate byte coverage',
            'covered_bytes': covered, 'reference_bytes': total, 'percent': str(percent),
            'percent_rounded_2dp': str(rounded), 'uncovered_bytes': 3262,
            'historical_residual': {'withheld_missing_bytes': 3128, 'other_unselected_bytes': 134},
            'historical_metadata': {'parent_objects_retained': 548, 'parent_inputs_rehashed': 2240},
            'input_sha256': {name: digest for name, (_, digest) in INPUTS.items()},
            'high_level_c_percent': None, 'full_image_verified': False}


def audit(root=ROOT):
    before, errors = snapshot(root, 'pre')
    result = None
    try:
        if not errors:
            try:
                result = validate(before)
            except ValidationError as exc:
                errors.append('validation: ' + str(exc))
            except (ValueError, KeyError, TypeError, UnicodeError, ArithmeticError):
                errors.append('validation: invalid input')
    finally:
        after, post_errors = snapshot(root, 'post')
        errors.extend(post_errors)
        for name in INPUTS:
            if name in before and name in after and before[name] != after[name]:
                errors.append(f'{name}: changed during audit')
    if errors:
        raise AuditError(errors)
    return result


def main(argv=None):
    arguments = sys.argv[1:] if argv is None else argv
    errors = ['unsupported arguments'] if any(arg != '--global' for arg in arguments) else []
    try:
        result = audit()
    except AuditError as exc:
        errors.extend(exc.errors)
    if errors:
        result = {'passed': False, 'audit_passed': False, 'global': False, 'errors': errors}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
