#!/usr/bin/env python3
"""Independent, fail-closed prerequisite audit. Never invokes a compiler."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NDK = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64')
PINS = {
    'receipt': (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json', '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'),
    'source': (ROOT / 'src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'curated': (ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'stdint': (NDK / 'lib/clang/18/include/stdint.h', '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'),
    'clang': (NDK / 'bin/clang.exe', '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'),
    'lld': (NDK / 'bin/ld.lld.exe', 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'),
    'depfile_c': (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/c/unit.d', 'ea30962117b38b16f67c0c6bdc07674ce3f189bc60f1cbd312cbb0e8fb5d064d'),
    'depfile_cpp': (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/cpp/unit.d', 'ea30962117b38b16f67c0c6bdc07674ce3f189bc60f1cbd312cbb0e8fb5d064d'),
}
NAME = b'tsl9_feature_state_records_provider_105c4'
ANCHOR = b'''REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}'''
DECL = b'\n#ifdef __cplusplus\nextern "C"\n#endif\nextern uint32_t tsl9_feature_state_records_provider_105c4(const volatile uint8_t *p);\n'
SOURCE_HASH = PINS['source'][1]
HEADER_HASH = PINS['stdint'][1]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def transform(source, baseline):
    require(source.count(ANCHOR) == 1, 'target count')
    require(not re.search(rb'(?m)^\s*#\s*define\b[^\n]*\b' + NAME + rb'\b', source), 'alias')
    require(source.count(NAME) == 3, 'name count')
    require(source == baseline, 'source differs from pinned baseline')
    return source.replace(ANCHOR, b'', 1) + DECL


def expected_argv(mode):
    base = ['${LLVM_BIN}\\clang.exe', '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-Oz', '-mllvm', '-enable-machine-outliner=never', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-mno-relax', '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror', '-x']
    base += ['c', '-std=c11'] if mode == 'c' else ['c++', '-std=c++17', '-fno-exceptions']
    base += ['-ffixed-x' + str(i) for i in list(range(1, 10)) + list(range(16, 32))]
    prefix = '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\'
    return base + ['-MD', '-MF', prefix + 'build\\native-v1\\' + mode + '\\unit.d', '-MT', 'unit.o', '-c', prefix + 'src\\feature_state_records.v1.c', '-o', prefix + 'build\\native-v1\\' + mode + '\\unit.o']


def audit_receipt(receipt):
    require(receipt['schema'] == 'TSL9-original-FEATURE-STATE-RECORDS-native-build-v1', 'receipt schema')
    require(set(receipt['modes']) == {'c', 'cpp'}, 'receipt modes')
    inputs = receipt['inputs']
    for key, name in [('${LLVM_BIN}\\clang.exe', 'clang'), ('${LLVM_BIN}\\ld.lld.exe', 'lld'), ('${CLANG_RESOURCE}\\include\\stdint.h', 'stdint'), ('${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\src\\feature_state_records.v1.c', 'curated')]:
        require(inputs[key]['sha256'] == PINS[name][1] and inputs[key]['bytes'] == PINS[name][0].stat().st_size, 'receipt input ' + name)
    for mode in ('c', 'cpp'):
        item = receipt['modes'][mode]
        require(item['commands'][0] == {'argv': expected_argv(mode), 'exit': 0, 'label': 'compile'}, 'compile command ' + mode)
        require(item['dependencies'] == {'${CLANG_RESOURCE}\\include\\stdint.h': HEADER_HASH, '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\src\\feature_state_records.v1.c': SOURCE_HASH}, 'dependencies ' + mode)
        require(item['artifacts']['unit.o']['sha256'] == item['result']['native_object_sha256'], 'object receipt ' + mode)


def run():
    result = {'passed': False, 'local_checks_passed': False, 'compiler_executed': False, 'snapshots': {}, 'blocked': ['exact transitive header closure and compiler predefines are not established; historical depfiles are claims', 'no fresh compilations, real-output ELF mutation or normalized comparison performed']}
    data = {}
    for name, (path, expected) in PINS.items():
        try:
            value = path.read_bytes()
            actual = digest(value)
            result['snapshots'][name] = {'sha256': actual, 'match': actual == expected}
            if actual == expected:
                data[name] = value
        except OSError as exc:
            result['snapshots'][name] = {'match': False, 'error': str(exc)}
    if len(data) != len(PINS):
        return result
    try:
        receipt = json.loads(data['receipt'])
        audit_receipt(receipt)
        depfile = ('unit.o: \\\r\n  ' + PINS['curated'][0].as_posix() + ' \\\r\n  ' + PINS['stdint'][0].as_posix() + '\r\n').encode('utf-8')
        for mode in ('c', 'cpp'):
            require(data['depfile_' + mode] == depfile, 'depfile contents ' + mode)
        require(data['source'] == data['curated'], 'source mismatch')
        derived = transform(data['source'], data['source'])
        require(b'# include_next <stdint.h>' in data['stdint'], 'header conditional include evidence missing')
        result['in_memory_transform_sha256'] = digest(derived)
        result['historical_objects'] = {}
        for mode in ('c', 'cpp'):
            obj = (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1' / mode / 'unit.o').read_bytes()
            meta = receipt['modes'][mode]['artifacts']['unit.o']
            require(len(obj) == meta['bytes'] and digest(obj) == meta['sha256'], 'object hash ' + mode)
            require(len(obj) >= 20 and obj[:6] == b'\x7fELF\x01\x01' and struct.unpack_from('<HH', obj, 16) == (1, 243), 'object class ' + mode)
            result['historical_objects'][mode] = {'sha256': digest(obj), 'class': 'ELF32 little-endian ET_REL RISC-V'}
        result['local_checks_passed'] = True
    except (OSError, ValueError, KeyError, TypeError, struct.error) as exc:
        result['error'] = str(exc)
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
