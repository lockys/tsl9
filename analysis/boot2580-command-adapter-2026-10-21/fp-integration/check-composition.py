"""Read-only artifact/source replay. Executes neither host tests nor target code."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def generate():
    receipts = sorted((HERE / 'build').glob('*/verification.json'))
    positive, negative, pins = {}, {}, {}
    for path in receipts:
        row = json.loads(path.read_text(encoding='utf-8-sig'))
        assert row['passed'] and row['target_execution'] is False
        directory = path.parent
        if row['schema'] == 'BOOT2580-BC-FP-host-composition-v1':
            assert row['mode'] not in positive
            assert row['native_ABI_proved'] is False and row['Flash_persistence_proved'] is False
            assert row['UID_packet_created'] is False
            result = row['result']
            assert result['passed'] and result['groups'] == 13 and result['assertions'] == 28572
            assert result['program_calls_success'] == 4 and result['live_source_words'] == 256
            assert result['helper_requests_success'] == 616
            assert result['hardware'] is False and result['target_execution'] is False
            for name, digest in row['source_sha256'].items():
                assert sha(REPO / name) == digest, name
                if name in pins:
                    assert pins[name] == digest
                pins[name] = digest
            assert sha(directory / 'host-composition.exe') == row['executable_sha256']
            actual = json.loads((directory / 'test-result.json').read_text(encoding='utf-8-sig'))
            assert actual == result
            positive[row['mode']] = {'receipt': str(path.relative_to(HERE)).replace('\\', '/'),
                                     'sha256': sha(path), 'result': result}
        else:
            assert row['schema'] == 'BOOT2580-snapshot-bridge-actual-countercase-v1'
            assert row['mode'] not in negative and row['actual_exit_code'] == 1
            assert 'q->value==v.value&&q->known==v.known' in row['rejection']
            assert 'q->value==v.value&&q->known==v.known' in (directory / 'rejection.log').read_text(encoding='utf-8-sig')
            assert sha(directory / 'snapshot-bridge.c') == row['mutant_sha256']
            assert sha(directory / 'snapshot-negative.exe') == row['executable_sha256']
            assert sha(REPO / 'experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.c') == row['original_bridge_sha256']
            negative[row['mode']] = {'receipt': str(path.relative_to(HERE)).replace('\\', '/'),
                                     'sha256': sha(path), 'mutation': row['mutation'],
                                     'actual_exit_code': row['actual_exit_code']}
    assert set(positive) == set(negative) == {'c', 'cpp'}
    return {
        'schema': 'BOOT2580-BC-FP-independent-composition-review-v1',
        'passed': True, 'blocking_findings': [], 'source_sha256': pins,
        'link_sources': ['experiments/tsl9-boot2580-command-adapter/src/boot_command.c',
                         'experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.c',
                         'experiments/tsl9-contract-model/src/flash_page.c',
                         'apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/fp-integration/test-composition.c'],
        'positive': positive, 'actual_snapshot_countercases': negative,
        'facts': {
            'success': 'Four BC_PROGRAM256 calls invoke the existing FP_BOOT engine through bc_fp_program; 256 aligned SRAM words remain live.',
            'primitive_order': '616 existing FP requests checked by original PC: CSR clear, unlock/status/erase, 64 stores per quarter, final lock and CSR set.',
            'live_test': 'CSR_CLEAR changes each quarter first source word; every successful store changes its next source word before the next old-engine read.',
            'no_source_callbacks': 'Aligned shared SRAM loads occur inside the existing FP source_word, not 256 FP_SOURCE_READ callbacks.',
            'nonreturn': 'HALT and TRANSFER at overall store 68 leave 67 stores, two CSR clears, one CSR set, no readback or reply.',
            'source_readback_order': 'Each BC_FLASH read at 2282 precedes the fresh SRAM read at 2288; mutation between them produces silent mismatch.',
            'negative_cases': ['busy observer budget', 'unknown status mask', 'unknown source mask reaches store then readback uncertainty', 'readback mismatch', 'source mutation after Flash read', 'inactive/length/page guards', 'invalid bridge request/image/knownness', 'actual compiled snapshot bridge rejected in C and C++'],
        },
        'limits': ['Synthetic host providers only; no physical MMIO, CSR or Flash persistence.',
                   'MMIO status reads are synthetic; RETURNED does not establish hardware success.',
                   'The spin budget is a host observation boundary, not an original native timeout.',
                   'Only W composition is exercised here; identity/metadata/TX/ROM ABI remain separate contracts.',
                   'No real UID bytes, BLE packets, target firmware execution or emulation.'],
        'target_execution': False, 'hardware': False, 'UID_packet_created': False,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = generate()
    output = HERE / 'review.json'
    if args.check:
        assert json.loads(output.read_text(encoding='utf-8')) == result
        seal = json.loads((HERE / 'seal.json').read_text(encoding='utf-8'))
        assert seal['passed']
        expected = {str(p.relative_to(HERE)).replace('\\', '/') for p in HERE.rglob('*') if p.is_file() and p.name != 'seal.json'}
        assert expected == {m['path'] for m in seal['members']}
        for member in seal['members']:
            path = HERE / member['path']
            assert path.stat().st_size == member['bytes'] and sha(path) == member['sha256']
    else:
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': True, 'readonly': args.check, 'modes': 2,
                      'groups_per_mode': 13, 'actual_snapshot_negatives': 2,
                      'target_execution': False, 'hardware': False}))

if __name__ == '__main__':
    main()
