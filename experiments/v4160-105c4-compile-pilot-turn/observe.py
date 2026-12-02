"""Local full-source preprocessing and compile pilot; never executes target code."""
import argparse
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
CLANG = NDK / 'bin/clang.exe'
HEADER = NDK / 'lib/clang/18/include/stdint.h'
SOURCE = ROOT / 'src/native/receive/feature_state_records.c'
BASELINE = ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c'
RECEIPT = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json'
CURATED = ROOT / 'src/source-build-manifest.json'
SRC_HASH = '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'
HEADER_HASH = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'
CLANG_HASH = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
RECEIPT_HASH = '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'
# Measured locally for regression detection, not an external provenance claim.
CURATED_HASH = '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'
BLOCKED_ENV = ('CPATH', 'C_INCLUDE_PATH', 'CPLUS_INCLUDE_PATH', 'OBJC_INCLUDE_PATH', 'INCLUDE', 'CL', '_CL_', 'CCC_OVERRIDE_OPTIONS', 'SDKROOT', 'DEPENDENCIES_OUTPUT', 'SUNPRO_DEPENDENCIES')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse_depfile(text):
    """Parse one make dependency rule, rejecting unsupported or malformed escapes."""
    text = text.replace('\\\r\n', ' ').replace('\\\n', ' ')
    words, word, separator = [], [], False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == '\\':
            if i + 1 >= len(text) or text[i + 1] not in ' \\\t#':
                raise ValueError('malformed dependency escape')
            word.append(text[i + 1])
            i += 2
            continue
        if ch == '$':
            require(i + 1 < len(text) and text[i + 1] == '$', 'malformed dependency dollar')
            word.append('$')
            i += 2
            continue
        if ch == ':' and not separator:
            # A drive prefix is part of a path, not the rule separator.
            if len(word) == 1 and word[0].isascii() and word[0].isalpha() and i + 1 < len(text) and text[i + 1] in '/\\':
                word.append(ch)
            else:
                if word:
                    words.append(''.join(word))
                    word = []
                require(len(words) == 1, 'malformed dependency target')
                separator = True
            i += 1
            continue
        if ch.isspace():
            if word:
                words.append(''.join(word))
                word = []
        else:
            word.append(ch)
        i += 1
    if word:
        words.append(''.join(word))
    require(separator and len(words) >= 2, 'malformed dependency rule')
    return words[0], words[1:]


def canonical(path):
    return os.path.normcase(str(Path(path).resolve()))


def trace_path(path):
    if path.startswith('\\\\'):
        return '//' + re.sub(r'\\+', '/', path.lstrip('\\'))
    return re.sub(r'\\+', '/', path)


def run(negative=None):
    record = {'passed': False, 'source_preprocess_checks_passed': False, 'fresh_objects_built': False, 'scope': 'local compile pilot only; not proof of historic preprocessing or execution', 'modes': {}}
    src = hdr = None
    try:
        require(not any(os.environ.get(k) for k in BLOCKED_ENV), 'environment injection variable present')
        source, baseline, receipt_bytes, header, compiler, curated = [p.read_bytes() for p in (SOURCE, BASELINE, RECEIPT, HEADER, CLANG, CURATED)]
        require(source == baseline and digest(source) == SRC_HASH, 'formal/baseline source mismatch')
        require(digest(receipt_bytes) == RECEIPT_HASH and digest(header) == HEADER_HASH and digest(compiler) == CLANG_HASH and digest(curated) == CURATED_HASH, 'pinned input mismatch')
        receipt = json.loads(receipt_bytes)
        manifest = json.loads(curated)
        entry = [x for x in manifest['files'] if x.get('destination') == 'src/native/receive/feature_state_records.c']
        require(len(entry) == 1 and entry[0]['sha256'] == SRC_HASH, 'curated entry mismatch')
        require(receipt['inputs']['${CLANG_RESOURCE}\\include\\stdint.h']['sha256'] == HEADER_HASH and receipt['inputs']['${LLVM_BIN}\\clang.exe']['sha256'] == CLANG_HASH, 'receipt tool mismatch')
        historical = {mode: ROOT / 'experiments/tsl9-feature-state-records/build/native-v1' / mode / 'unit.o' for mode in ('c', 'cpp')}
        historical_hashes = {mode: digest(path.read_bytes()) for mode, path in historical.items()}
        require(all(historical_hashes[mode] == receipt['modes'][mode]['artifacts']['unit.o']['sha256'] for mode in historical), 'pinned input mismatch')
        record['pre'] = {'source': digest(source), 'baseline': digest(baseline), 'header': digest(header), 'compiler': digest(compiler), 'receipt': digest(receipt_bytes), 'curated_manifest': digest(curated), **{'historical_' + m: h for m, h in historical_hashes.items()}}
        with tempfile.TemporaryDirectory(prefix='tsl9-preprocess-') as td:
            temp = Path(td).resolve()
            inc = temp / 'include'
            inc.mkdir()
            src = temp / 'unit.c'
            hdr = inc / 'stdint.h'
            src.write_bytes(source)
            if negative != 'missing-header':
                hdr.write_bytes(header)
            if negative == 'foreign-dep':
                (inc / 'foreign.h').write_text('/* foreign */\n', encoding='ascii')
                src.write_bytes(b'#include <foreign.h>\n' + source)
            def snapshot_post():
                record['snapshot_post'] = {name: digest(path.read_bytes()) if path.exists() else None for name, path in (('source', src), ('header', hdr))}
                require(record['snapshot_post'] == {'source': SRC_HASH, 'header': HEADER_HASH}, 'snapshot changed')
            if negative is None:
                snapshot_post()
                record['snapshot_pre'] = dict(record['snapshot_post'])
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update({'TEMP': str(temp), 'TMP': str(temp), 'TMPDIR': str(temp)})
            for mode in ('c', 'cpp'):
                argv = receipt['modes'][mode]['commands'][0]['argv']
                require(argv[-9:-4] == ['-MD', '-MF', '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\build\\native-v1\\' + mode + '\\unit.d', '-MT', 'unit.o'] and argv[-4] == '-c' and argv[-2] == '-o' and argv[-1].endswith('unit.o'), 'unexpected receipt operands')
                # Retain all compile flags in order; replace only dependency/output and source operands.
                flags = argv[1:-9]
                dep = temp / 'out.d'
                dep.unlink(missing_ok=True)
                cmd = [str(CLANG.resolve()), *flags, '-nostdinc', '-isystem', str(inc), '-E', '-H', '-dD', '-MD', '-MF', str(dep), '-MT', 'unit.o', str(src)]
                if negative == 'hosted':
                    cmd.insert(-1, '-fhosted')
                proc = subprocess.run(cmd, cwd=temp, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
                if negative is None:
                    snapshot_post()
                require(proc.returncode == 0, mode + ' preprocess failed: ' + proc.stderr.decode('utf-8', 'replace'))
                out = proc.stdout.decode('utf-8')
                trace = proc.stderr.decode('utf-8')
                # Clang -H reports one line per actual include, including duplicates.
                lines = trace.splitlines()
                require(len(lines) == 1 and lines[0].startswith('. ') and canonical(trace_path(lines[0][2:])) == canonical(hdr), mode + ' unexpected include trace: ' + trace)
                target, dependencies = parse_depfile(dep.read_text(encoding='utf-8'))
                require(target == 'unit.o' and len(dependencies) == 2 and {canonical(p) for p in dependencies} == {canonical(src), canonical(hdr)}, mode + ' unexpected dependencies: ' + repr(dependencies))
                normalized = dependencies
                markers = re.findall(r'^#\s+\d+\s+"([^"]+)"', out, re.M)
                allowed = {canonical(src), canonical(hdr)}
                require(markers and all(x in ('<built-in>', '<command line>') or canonical(trace_path(x)) in allowed for x in markers), mode + ' foreign output marker: ' + repr(markers))
                require('#define __STDC_HOSTED__ 0' in out, mode + ' not freestanding')
                require('#define __riscv_xlen 32' in out and '#define UINT32_C' in out and 'tsl9_feature_state_records_provider_105c4' in out, mode + ' missing expected output')
                record['modes'][mode] = {'argv': cmd, 'include_trace': trace, 'dependencies': normalized, 'markers': markers, 'preprocessed_sha256': digest(proc.stdout), 'preprocessed_bytes': len(proc.stdout), 'macros': [line for line in out.splitlines() if line.startswith('#define ')], 'passed': True}
            record['source_preprocess_checks_passed'] = True
            for mode in ('c', 'cpp'):
                argv = receipt['modes'][mode]['commands'][0]['argv']
                dep = temp / (mode + '.d')
                obj = temp / (mode + '.o')
                cmd = [str(CLANG.resolve()), *argv[1:-9], '-nostdinc', '-isystem', str(inc), '-MD', '-MF', str(dep), '-MT', 'unit.o', '-c', str(src), '-o', str(obj)]
                proc = subprocess.run(cmd, cwd=temp, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
                record['modes'][mode]['compile'] = {'argv': cmd, 'exit': proc.returncode, 'stdout': proc.stdout.decode('utf-8', 'replace'), 'stderr': proc.stderr.decode('utf-8', 'replace')}
                snapshot_post()
                require(proc.returncode == 0, mode + ' compile failed: ' + proc.stderr.decode('utf-8', 'replace'))
                target, dependencies = parse_depfile(dep.read_text(encoding='utf-8'))
                require(target == 'unit.o' and len(dependencies) == 2 and {canonical(p) for p in dependencies} == {canonical(p) for p in record['modes'][mode]['dependencies']}, mode + ' compile dependencies mismatch: ' + repr(dependencies))
                data = obj.read_bytes()
                require(len(data) >= 52 and data[:6] == b'\x7fELF\x01\x01' and data[16:20] == b'\x01\x00\xf3\x00', mode + ' invalid ELF32 little-endian RISC-V ET_REL')
                record['modes'][mode]['compile'].update({'dependencies': dependencies, 'object_bytes': len(data), 'object_sha256': digest(data), 'historical_object_sha256': historical_hashes[mode], 'matches_historical_object': digest(data) == historical_hashes[mode]})
            require(digest(src.read_bytes()) == SRC_HASH and digest(hdr.read_bytes()) == HEADER_HASH, 'snapshot changed')
            record['snapshot_post'] = {'source': digest(src.read_bytes()), 'header': digest(hdr.read_bytes())}
        paths = {'source': SOURCE, 'baseline': BASELINE, 'header': HEADER, 'compiler': CLANG, 'receipt': RECEIPT, 'curated_manifest': CURATED, **{'historical_' + m: p for m, p in historical.items()}}
        record['post'] = {key: digest(path.read_bytes()) for key, path in paths.items()}
        require(record['post'] == record['pre'], 'input changed during observation')
        require(negative is None, 'negative control unexpectedly passed')
        record['fresh_objects_built'] = True
    except Exception as exc:
        record['fresh_objects_built'] = False
        record['error'] = str(exc)
        record['post'] = {}
        for key, path in (('source', SOURCE), ('baseline', BASELINE), ('header', HEADER), ('compiler', CLANG), ('receipt', RECEIPT), ('curated_manifest', CURATED), *((('historical_' + m, ROOT / 'experiments/tsl9-feature-state-records/build/native-v1' / m / 'unit.o') for m in ('c', 'cpp')))):
            try:
                record['post'][key] = digest(path.read_bytes())
            except OSError as post_error:
                record['post'][key] = 'unavailable: ' + str(post_error)
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--negative', choices=['hosted', 'missing-header', 'foreign-dep'])
    args = parser.parse_args()
    record = run(args.negative)
    print(json.dumps(record, indent=2))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
