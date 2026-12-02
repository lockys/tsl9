#!/usr/bin/env python3
"""Limited read-only preflight, never an equivalence verifier."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NDK = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64')
PINS = {
    'receipt': (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json', '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'),
    'formal': (ROOT / 'src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'curated': (ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'stdint': (NDK / 'lib/clang/18/include/stdint.h', '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'),
    'clang': (NDK / 'bin/clang.exe', '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'),
    'lld': (NDK / 'bin/ld.lld.exe', 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'),
}
REQUIRED_KEYS = frozenset(('receipt', 'formal', 'curated', 'stdint', 'clang', 'lld'))
ANCHOR = b'''/* Original0x105C4..0x105D0. */
REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}'''
DECL = b'''#ifdef __cplusplus
extern "C" void tsl9_feature_state_records_provider_105c4(void);
#else
extern void tsl9_feature_state_records_provider_105c4(void);
#endif'''


def verified(path, expected):
    data = path.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise ValueError(f'{path}: SHA-256 mismatch: {actual}')
    return data


def split(source):
    count = source.count(ANCHOR)
    if count != 1:
        raise ValueError(f'expected exactly one anchor, found {count}')
    return source.replace(ANCHOR, DECL, 1)


def preflight(pins=None):
    if pins is None:
        pins = PINS
    result = {'passed': False, 'local_checks_passed': False, 'stage': 'limited_preflight', 'pins': {}, 'blocked': ['transitive include and compiler predefine closure not established', 'recorded flags/LTO policy and asm relocation preservation not independently closed', 'fresh C/C++ objects, exact ELF comparison, linked leaf and real-output mutations not implemented'], 'limitations': ['local regression pins are not external authentication', 'sequential reads are not an atomic snapshot', 'no baseline script, compiler, linker, target or hardware executed']}
    missing = REQUIRED_KEYS - pins.keys()
    extra = pins.keys() - REQUIRED_KEYS
    if missing or extra:
        result['pins_error'] = f"invalid pin keys: missing={sorted(missing)!r}, extra={sorted(extra)!r}"
        return result
    data = {}
    for name, (path, expected) in pins.items():
        try:
            data[name] = verified(path, expected)
            result['pins'][name] = {'path': str(path), 'status': 'match', 'sha256': expected}
        except (OSError, ValueError) as exc:
            result['pins'][name] = {'path': str(path), 'status': 'failed', 'error': str(exc)}
    # Treat all snapshots as one input set: no interpretation until every pin passes.
    if len(data) != len(pins):
        return result
    if 'receipt' in data:
        try:
            receipt = json.loads(data['receipt'])
            result['receipt_modes'] = sorted(receipt['modes'])
        except (ValueError, KeyError, TypeError) as exc:
            result['receipt_error'] = str(exc)
    if 'formal' in data:
        try:
            transformed = split(data['formal'])
            result['in_memory_split'] = {'unique_anchor': True, 'declaration': DECL.decode(), 'sha256': hashlib.sha256(transformed).hexdigest(), 'persisted': False}
        except ValueError as exc:
            result['split_error'] = str(exc)
    result['local_checks_passed'] = (len(data) == len(pins) and result.get('receipt_modes') == ['c', 'cpp'] and 'in_memory_split' in result)
    return result


if __name__ == '__main__':
    print(json.dumps(preflight(), indent=2))
    sys.exit(1)
