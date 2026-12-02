#!/usr/bin/env python3
"""Snapshot and byte-exact split gate; incomplete experiment, always fails closed."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
NDK = Path.home() / 'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64'
INPUTS = {
    'source': (ROOT / 'src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'baseline': (ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'manifest': (ROOT / 'src/source-manifest.json', '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479'),
    'build_manifest': (ROOT / 'src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
    'binary': (ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
    'candidate': (ROOT / 'experiments/v4160-105c4-formal-transform-proof/leaf.c', 'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead'),
    'receipt': (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json', '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'),
    'compiler': (NDK / 'bin/clang.exe', '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'),
    'header': (NDK / 'lib/clang/18/include/stdint.h', '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'),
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
DECL = b'extern void tsl9_feature_state_records_provider_105c4(void);'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def transform(source, baseline):
    require(source == baseline, 'source differs from pinned baseline')
    require(source.count(ANCHOR) == 1, 'target anchor not unique')
    require(source.count(NAME) == 3, 'unexpected target references')
    start = source.index(ANCHOR)
    split = source[:start] + DECL + source[start + len(ANCHOR):]
    require(split[:start] == source[:start] and split[start + len(DECL):] == source[start + len(ANCHOR):], 'non-target bytes changed')
    return split


def main():
    result = {'passed': False, 'stage': 'input pins', 'inputs': {}, 'scope': 'local byte snapshot only; no build or equivalence claim'}
    try:
        data = {}
        for name, (path, pin) in INPUTS.items():
            blob = path.read_bytes()
            actual = digest(blob)
            result['inputs'][name] = {'sha256': actual, 'match': actual == pin}
            require(actual == pin, name + ' pin mismatch')
            data[name] = blob
        result['stage'] = 'byte transform'
        split = transform(data['source'], data['baseline'])
        require(data['binary'][0x105c4-0x8000:0x105d0-0x8000].hex() == '034535007115133515008280', 'binary target mismatch')
        manifest = json.loads(data['build_manifest'])
        entries = [x for x in manifest['files'] if x.get('destination') == 'src/native/receive/feature_state_records.c']
        require(len(entries) == 1 and entries[0]['sha256'] == digest(data['source']), 'manifest entry mismatch')
        result['transform'] = {'offset': data['source'].index(ANCHOR), 'removed_sha256': digest(ANCHOR), 'split_sha256': digest(split), 'non_target_bytes_unchanged': True}
        result['stage'] = 'dependency closure and ELF comparison unavailable'
        result['error'] = ('Independent validated depfile and include-trace parsers, four prechecks, gated builds, '
                           'ELF section/symbol/RELA parser and actual mutation tests are not implemented; '
                           'no compiler invoked and no object comparison made.')
    except Exception as exc:
        result['error'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
