#!/usr/bin/env python3
"""Fresh, gated local compile attempt. Not yet an ET_REL comparison."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
NDK = Path.home() / 'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64'
PATHS = {
    'formal': (ROOT / 'src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'baseline': (ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'receipt': (ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json', '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'),
    'header': (NDK / 'lib/clang/18/include/stdint.h', '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'),
    'clang': (NDK / 'bin/clang.exe', '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'),
}
MANIFEST = ROOT / 'src/source-build-manifest.json'
NAME = b'tsl9_feature_state_records_provider_105c4'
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
BLOCKED = ('CPATH', 'C_INCLUDE_PATH', 'CPLUS_INCLUDE_PATH', 'OBJC_INCLUDE_PATH', 'INCLUDE', 'CL', '_CL_', 'CCC_OVERRIDE_OPTIONS', 'SDKROOT', 'DEPENDENCIES_OUTPUT', 'SUNPRO_DEPENDENCIES')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def run():
    result = {'passed': False, 'stage': 'pins', 'modes': {}, 'scope': 'fresh local objects only; no historical object identity implied'}
    try:
        check(not any(os.environ.get(k) for k in BLOCKED), 'injected environment')
        data = {k: p.read_bytes() for k, (p, _) in PATHS.items()}
        for k, (_, pin) in PATHS.items():
            check(sha(data[k]) == pin, k + ' pin mismatch')
        source = data['formal']
        check(source == data['baseline'], 'source mismatch')
        manifest = MANIFEST.read_bytes()
        entries = [e for e in json.loads(manifest)['files'] if e.get('destination') == 'src/native/receive/feature_state_records.c']
        check(len(entries) == 1 and entries[0]['sha256'] == sha(source), 'curated entry mismatch')
        directives = re.findall(rb'^\s*#\s*(?:include|include_next|import)\b[^\r\n]*', source, re.M)
        check(len(directives) == 1 and re.fullmatch(rb'\s*#\s*include\s*<stdint\.h>\s*', directives[0]), 'unexpected include syntax')
        check(source.count(ANCHOR) == 1 and source.count(NAME) == 3, 'anchor or references changed')
        start = source.index(ANCHOR)
        split = source[:start] + DECL + source[start + len(ANCHOR):]
        check(split.replace(DECL, ANCHOR, 1) == source and split.count(NAME) == 4, 'split mismatch')
        receipt = json.loads(data['receipt'])
        result['inputs'] = {k: sha(v) for k, v in data.items()}
        result['inputs']['manifest'] = sha(manifest)
        result['split_sha256'] = sha(split)
        # Fail closed until Windows trace and make depfile escaping are parsed
        # independently, including paths containing spaces and backslashes.
        result['stage'] = 'dependency parser unavailable'
        raise ValueError('strict full-path include trace and depfile parser not implemented; no preprocessing closure or compilation authorized')
        with tempfile.TemporaryDirectory(prefix='tsl9-fresh-') as td:
            temp = Path(td).resolve()
            inc = temp / 'include'; inc.mkdir()
            hdr = inc / 'stdint.h'; hdr.write_bytes(data['header'])
            sources = {'original': source, 'split': split}
            for name, content in sources.items():
                (temp / (name + '.c')).write_bytes(content)
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update({'TEMP': str(temp), 'TMP': str(temp), 'TMPDIR': str(temp)})
            for mode in ('c', 'cpp'):
                argv = receipt['modes'][mode]['commands'][0]['argv']
                check(argv[0] == '${LLVM_BIN}\\clang.exe' and argv[-9:-4] == ['-MD', '-MF', '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\build\\native-v1\\' + mode + '\\unit.d', '-MT', 'unit.o'] and argv[-4:] == ['-c', '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\src\\feature_state_records.v1.c', '-o', '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\build\\native-v1\\' + mode + '\\unit.o'], 'receipt argv mismatch')
                flags = argv[1:-9]
                check('--target=riscv32-unknown-elf' in flags and '-std=' + ('c11' if mode == 'c' else 'c++17') in flags, 'receipt target/mode mismatch')
                result['modes'][mode] = {}
                for name in ('original', 'split'):
                    src = temp / (name + '.c'); dep = temp / (mode + '-' + name + '.d')
                    base = [str(PATHS['clang'][0].resolve()), *flags, '-nostdinc', '-isystem', str(inc)]
                    cmd = base + ['-E', '-H', '-MD', '-MF', str(dep), '-MT', 'unit.o', str(src)]
                    result['stage'] = 'preprocess ' + mode + ' ' + name
                    proc = subprocess.run(cmd, cwd=temp, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
                    check(proc.returncode == 0, 'preprocess failed: ' + proc.stderr.decode('utf-8', 'replace')[:4000])
                    preprocessed_hash = sha(proc.stdout)
                    trace = re.sub(r'/+', '/', proc.stderr.decode('utf-8', 'replace').replace('\\', '/'))
                    check(trace.splitlines() == ['. ' + hdr.as_posix()], 'unexpected include trace: ' + trace[:1000])
                    deps = ' '.join(dep.read_text().replace('\\\n', ' ').replace('\\\r\n', ' ').replace('\\', '/').split())
                    check(deps == 'unit.o: ' + src.as_posix() + ' ' + hdr.as_posix(), 'unexpected dependencies: ' + deps[:1000])
                    obj = temp / (mode + '-' + name + '.o')
                    cmd = base + ['-MD', '-MF', str(dep), '-MT', 'unit.o', '-c', str(src), '-o', str(obj)]
                    result['stage'] = 'compile ' + mode + ' ' + name
                    proc = subprocess.run(cmd, cwd=temp, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
                    entry = {'argv': cmd, 'exit': proc.returncode, 'stdout': proc.stdout.decode('utf-8', 'replace')[:4000], 'stderr': proc.stderr.decode('utf-8', 'replace')[:8000], 'preprocessed_sha256': preprocessed_hash}
                    if obj.exists():
                        blob = obj.read_bytes(); entry['object_bytes'] = len(blob); entry['object_sha256'] = sha(blob)
                    result['modes'][mode][name] = entry
                # Continue to the other mode even if a compile failed.
            check(hdr.read_bytes() == data['header'] and all((temp / (n + '.c')).read_bytes() == b for n, b in sources.items()), 'snapshot changed')
        for k, (path, _) in PATHS.items():
            check(path.read_bytes() == data[k], k + ' changed')
        check(MANIFEST.read_bytes() == manifest, 'manifest changed')
        result['stage'] = 'comparison unavailable'
        result['error'] = 'ET_REL parser, relocation comparison and mutation control are not implemented; no equivalence claim'
    except Exception as exc:
        result['error'] = str(exc)[:8000]
    return result


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
    sys.exit(1)
