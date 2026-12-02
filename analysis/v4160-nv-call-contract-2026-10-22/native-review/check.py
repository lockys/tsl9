#!/usr/bin/env python3
"""Independent real ASM/compiler-call contract review, without target execution."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import contracts
import objects
import readers

need, sha, read, locate, module = readers.need, readers.sha, readers.read, readers.locate, readers.module
MODEL = 'experiments/tsl9-nv-write-call-contract'
OLDMODEL = 'experiments/tsl9-nv-write-callback'
FLASH = 'experiments/tsl9-v4160-flash-entry-order/src'
TOOLS = {'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
         'llvm-objdump': 'de40d1188fe63ff373e1a5dd83a12e2cb4545ca3b314da16a476ecf072e5a0fa'}
RESOURCE = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'


def metadata(root):
    seal = read(HERE / 'seal.json')
    for name, pin in seal['members'].items():
        p = (HERE / name).resolve()
        need(p.is_relative_to(HERE) and sha(p) == pin, 'Independent sealed member ' + name)
    for name, pin in seal['external_inputs'].items():
        need(sha(locate(root, name)) == pin, 'Independent sealed dependency ' + name)
    producer_seal = locate(root, 'analysis/v4160-nv-call-contract-2026-10-22/implementation/seal.json')
    need(sha(producer_seal) == '234dd5f667df41cd4342fa72aebb0ad157604a2d4fb22787c524cba8d8a079d3', 'Exact final producer source freeze')
    producer = read(producer_seal)
    for group in ('members', 'model_members', 'external_pins'):
        for row in producer[group]:
            need(sha(locate(root, row['path'])) == row['sha256'], 'Complete frozen producer source member ' + row['path'])
    readers.context(root)
    need((HERE / 'README.md').read_bytes() == (HERE / 'readme.zh-TW.md').read_bytes(), 'Traditional Chinese default')
    return dict(passed=True, metadata_only=True, actual_artifacts_read=False,
                full_original_ABI_proved=False, target_execution=False, new_BIN=False)


def closure(root, folder, record):
    need(record['schema'] == 'TSL9-real-NV-call-contract-v1' and record['mode'] in ('c', 'cpp'), 'Actual new native recipe/schema')
    tools = {n: Path(p) for n, p in record['tools'].items()}
    need(set(tools) == set(TOOLS) and all(sha(tools[n]) == pin for n, pin in TOOLS.items()), 'Pinned actual LLVM tools')
    old = module(locate(root, 'analysis/v4160-resident-native-2026-10-22/implementation/probe.py'))
    flags = old.flags(record['mode'])
    src = root / MODEL / 'src/call_contract.c'
    recipes = [('compiler-resource-dir', [tools['clang'], '-print-resource-dir']),
               ('native-object', [tools['clang'], *flags, '-c', '-MD', '-MF', folder / 'native.d', '-MT', 'native.o', src, '-o', folder / 'native.o']),
               ('native-IR', [tools['clang'], *flags, '-S', '-emit-llvm', src, '-o', folder / 'native.ll']),
               ('complete-static-disassembly', [tools['llvm-objdump'], '--mattr=+m,+a,+c,+zicsr,+zifencei', '-d', '-r', folder / 'native.o']),
               ('baseline-static-disassembly', [tools['llvm-objdump'], '--mattr=+m,+a,+c,+zicsr,+zifencei', '-d', '-r', folder / 'baseline/native.o'])]
    need([(x['label'], x['argv']) for x in record['commands']] == [(label, [str(v) for v in argv]) for label, argv in recipes],
         'Exact original ordinary compiler profile, two static disassemblies, no adaptive flags')
    for command in record['commands']:
        need(command['exit'] == 0 and command['log'] == command['label'] + '.log'
             and sha(folder / command['log']) == command['log_sha256']
             and command['TMP'] == command['TEMP'] == str(folder / 'compiler-temp'), 'Successful actual recipe/log/temp identity')
    need(record['artifacts'] == {p.relative_to(folder).as_posix(): dict(bytes=p.stat().st_size, sha256=sha(p))
                                  for p in folder.rglob('*') if p.is_file() and p != folder / 'verification.json'}, 'Complete self-contained actual archive')
    resource = Path((folder / 'compiler-resource-dir.log').read_text().strip()) / 'include/stdint.h'
    need(sha(resource) == RESOURCE, 'Actual compiler stdint resource')
    text = (folder / 'native.d').read_text().replace('\\\n', ' ')
    lhs, _, rhs = text.partition(':')
    deps = {Path(re.sub(r'\\(.)', r'\1', p)).resolve() for p in re.findall(r'(?:\\.|[^\s])+', rhs)}
    expected = {src, resource, *[root / OLDMODEL / 'src' / n for n in ('nv_write_callback.c', 'nv_write_callback.h')],
                *[root / FLASH / n for n in ('flash_native.c', 'flash_native.h', 'native_io.h')]}
    need(lhs == 'native.o' and deps == expected, 'Independent complete MD closure, including guarded original IO and both original C bodies')
    producer = locate(root, 'analysis/v4160-nv-call-contract-2026-10-22/implementation')
    pins = expected | {producer / 'probe.py', producer / 'baseline-facts.json', Path(sys.executable).resolve(), *tools.values(),
        locate(root, 'analysis/v4160-nv-write-2026-10-22/implementation/probe.py'), old.parser(root),
        locate(root, 'analysis/function-hardware/fifty-seventh-round/independent-provider-witness/audit_gp_elf.py'),
        locate(root, 'analysis/function-hardware/fifty-fifth-round/independent-service-events-contract/elf_service_events.py')}
    need(record['source_pins'] == {str(p): sha(p) for p in pins}, 'Exact source/tool/Python/reader/resource pins; no old receipt dependency')
    return [dict(path=str(p), sha256=sha(p)) for p in sorted(deps)]


def compare_ir(old_ir, new_ir, old_machine, new_machine):
    old_coverage = contracts.coverage(old_ir, old_machine, False)
    new_coverage = contracts.coverage(new_ir, new_machine)
    need(old_coverage['missing'] == [dict(callee='tsl9_flash_unlock_18e98', register=11),
                                     dict(callee='tsl9_flash_erase_18ec4', register=11)], 'Actual old machine/IR has exactly the two observed A1 omissions')
    old_body, old_calls = contracts.calls(old_ir)
    new_body, new_calls = contracts.calls(new_ir)
    restored = new_ir
    repairs = []
    for before, after in zip(old_calls, new_calls):
        name = before['callee']
        need(name == after['callee'] and before['outputs'] == after['outputs'] and before['inputs'] == after['inputs']
             and before['memory'] == after['memory'], 'Ordinary inputs/outputs/memory declarations unchanged')
        missing = {x['register'] for x in old_coverage['missing'] if x['callee'] == name}
        added = set(after['clobbers']) - set(before['clobbers'])
        removed = set(before['clobbers']) - set(after['clobbers'])
        need(added == missing and not removed, 'Only actual previously uncovered writes added, no weakening elsewhere')
        if added:
            replacement = after['matched']
            for reg in sorted(added):
                token = ',~{x' + str(reg) + '}'
                need(replacement.count(token) == 1, 'One real emitted clobber addition')
                replacement = replacement.replace(token, '', 1)
            restored = restored.replace(after['matched'], replacement, 1)
            repairs.append(dict(callee=name, newly_declared=sorted(added)))
    need(readers.normalized_ir(restored) == readers.normalized_ir(old_ir),
         'Complete actual IR equal except two added clobbers and scalar source-location metadata')
    need(contracts.lifetimes(old_ir, old_machine) == contracts.lifetimes(new_ir, new_machine), 'Actual ordinary input/lifetime contracts retained')
    return old_coverage, new_coverage, repairs


def inspect(root, folder):
    record = read(folder / 'verification.json')
    inputs = closure(root, folder, record)
    mode = record['mode']
    baseline = read(HERE / 'original-baseline.json')[mode]
    before, bm, baseline_blobs, _, _, _ = objects.inspect(root, folder / 'baseline/native.o', folder / 'baseline-static-disassembly.log')
    need(before['object_sha256'] == baseline['object_sha256'], 'Local baseline snapshot is the genuinely read original object, no old W receipt pin')
    for function in before['functions']:
        need({k: function[k] for k in ('bytes', 'instructions', 'code_sha256')} == baseline['functions'][function['name']], 'Every actual baseline function identity')
    old_ir = (folder / 'baseline/native.ll').read_text()
    need(hashlib.sha256(readers.normalized_ir(old_ir).encode()).hexdigest() == read(HERE / 'baseline-ir.json')[mode]['normalized_IR_sha256'],
         'Genuinely read old IR fingerprint with only precise source-location normalization')
    after, am, blobs, fields, ctx, prior_ir = objects.inspect(root, folder / 'native.o', folder / 'complete-static-disassembly.log')
    comparison = []
    index = {f['name']: f for f in before['functions']}
    for function in after['functions']:
        name = function['name']
        comparison.append(dict(name=name, before_bytes=index[name]['bytes'], after_bytes=function['bytes'],
                               code_sha256=function['code_sha256'], raw_code_equal=blobs[name] == baseline_blobs[name],
                               own_written_GPRs_equal=function['own_written_GPRs'] == index[name]['own_written_GPRs']))
    need(all(x['raw_code_equal'] and x['own_written_GPRs_equal'] for x in comparison)
         and before['relocations'] == after['relocations'], 'This actual fixed-profile result changes declarations only, no function bytes or relocation targets')
    new_ir = (folder / 'native.ll').read_text()
    old_cov, new_cov, repairs = compare_ir(old_ir, new_ir, bm, am)
    selected = prior_ir.contract(new_ir)
    lifetimes = contracts.lifetimes(new_ir, am)
    controls = contracts.negatives(new_ir, am) + contracts.raw_negatives(new_ir, am, blobs, fields, ctx)
    return dict(schema='TSL9-nv-call-contract-independent-native-v1', passed=True, actual_artifacts_read=True,
                language=mode, **after, actual_baseline_object_sha256=before['object_sha256'],
                actual_baseline_IR_sha256=sha(folder / 'baseline/native.ll'), baseline_missing_calls=len(old_cov['missing']),
                new_missing_calls=len(new_cov['missing']), baseline_call_contract=old_cov, new_call_contract=new_cov,
                repairs=repairs, compiler_call_contract_complete=True, contract_scope='Actual quarter ASM calls to the five reviewed ordinary-profile genuine leaves',
                input_lifetimes=lifetimes, selected_write_timer_IR=selected, controls=controls,
                per_function_comparison=comparison, all_function_code_equal=True, relocations_equal=True,
                complete_IR_equal_except_two_A1_clobbers_and_source_locations=True, actual_MD_inputs=inputs,
                unused_genuine_functions=['tsl9_flash_status_18e90', 'tsl9_flash_quarter_9c0a'],
                declaration_repair_only=True, original_scratch_ABI_differences_remain=True,
                full_original_ABI_proved=False, fault_or_IRQ_equivalence=False, placement_proved=False,
                installed_provider_proved=False, physical_compatibility_proved=False,
                target_execution=False, ISA_emulation=False, HOST_tests_run=False, producer_replay_called=False,
                network=False, hardware=False, linked=False, new_BIN=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-root', required=True, type=Path)
    p.add_argument('--folder', type=Path)
    p.add_argument('--receipt', type=Path)
    p.add_argument('--replay', type=Path)
    a = p.parse_args()
    root = a.project_root.resolve()
    result = metadata(root)
    if a.replay:
        need(a.folder is None and a.receipt is None, 'Read-only replay rejects generation options')
        previous = read(a.replay)
        need(previous['checker_sha256'] == sha(HERE / 'check.py'), 'Exact independent checker identity')
        result = inspect(root, Path(previous['folder']))
        need(result == previous['result'], 'Read-only actual native review replay equality')
    elif a.folder:
        need(a.receipt is not None and not a.receipt.exists(), 'Create-only actual review receipt')
        result = inspect(root, a.folder.resolve())
        a.receipt.parent.mkdir(parents=True, exist_ok=True)
        with a.receipt.open('xb') as stream:
            stream.write((json.dumps(dict(checker_sha256=sha(HERE / 'check.py'), folder=str(a.folder.resolve()), result=result), indent=2) + '\n').encode())
    else:
        need(a.receipt is None, 'Receipt requires explicit actual artifact folder')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
