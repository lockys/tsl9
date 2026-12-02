#!/usr/bin/env python3
"""Offline formal-profile dependency survey; not an integration approval."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
ACTUAL = ROOT / 'experiments/v4160-105c4-real-object-contract-next/compare_actual.py'
PARSER = ROOT / 'experiments/v4160-105c4-header-closure-local/run.py'
HEADER_PIN = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    spec = importlib.util.spec_from_file_location('closure_helper_' + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(paths):
    for path, expected in paths.items():
        require(digest(path) == expected, 'pin or stability mismatch')


def dependencies(raw, parser, cwd, target, source, header, resource_root):
    name, deps = parser.parse_depfile(raw)
    def resolve(p):
        p = Path(p)
        return (p if p.is_absolute() else cwd / p).resolve(strict=True)
    require(Path(name).is_absolute(), 'depfile target must be absolute')
    require(Path(name).resolve() == target.resolve(), 'depfile target mismatch')
    source_resolved = source.resolve(strict=True)
    header_resolved = header.resolve(strict=True)
    require(source_resolved.is_relative_to(cwd.resolve(strict=True)), 'source escaped temporary root')
    require(header_resolved.is_relative_to(resource_root.resolve(strict=True)), 'header escaped resource root')
    paths = [resolve(p) for p in deps]
    require(len(paths) == len(set(paths)), 'duplicate dependency')
    # Only the generated source and the independently pinned Clang resource
    # are allowed. No arbitrary outside-workspace paths or symlink escapes.
    allowed = {source_resolved, header_resolved}
    require(source_resolved in paths and set(paths) <= allowed, 'unexpected dependency')
    return set(paths)


def compile_object(argv, cwd, out):
    # An old artifact must never turn a successful no-output process into a pass.
    out.unlink(missing_ok=True)
    result = subprocess.run(argv, cwd=cwd, capture_output=True, check=True, timeout=90)
    raw = out.read_bytes()
    require(len(raw) >= 52 and raw[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF32 object')
    fields = struct.unpack_from('<HHIIIIIHHHHHH', raw, 16)
    etype, machine, version, _, _, shoff, _, ehsize, _, _, shentsize, shnum, shstrndx = fields
    require(etype == 1 and machine == 243 and version == 1 and ehsize == 52,
            'not a RISC-V relocatable ELF')
    require(shnum > 0 and shentsize == 40 and shoff >= 52 and
            shoff + shnum * shentsize <= len(raw) and shstrndx < shnum,
            'invalid ELF section table')
    return result


def survey():
    require(os.name == 'nt', 'Windows host required')
    actual, parser = load(ACTUAL), load(PARSER)
    h = actual.load_helper()
    data = h.snapshot()  # independently pinned original inputs and tools
    resource_root = h.CLANG.parent.parent
    header = resource_root / 'lib/clang/18/include/stdint.h'
    pins = {header: HEADER_PIN, **h.TOOL_PINS}
    verify(pins)
    require(data['owner'].count(h.BLOCK) == 1, 'split block count')
    sources = {'original': data['owner'], 'split': data['owner'].replace(h.BLOCK, b'', 1), 'leaf': data['leaf']}
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    report = {'status': 'PASS', 'tool_sha256': digest(h.CLANG), 'input_sha256': {k: h.sha(v) for k, v in data.items()}, 'input_paths': {k: v[0] for k, v in h.PINS.items()}, 'helper_sha256': actual.HELPER_SHA, 'cases': [], 'limitations': ['Preflight -M and actual -MD are distinct compiler processes; pre/post hashes cannot establish exact read times or exclude change-and-restore.', 'Depfiles cover preprocessing dependencies, not compiler DLLs or environment provenance.', 'No ABI, full image or historical equivalence claim.']}
    with tempfile.TemporaryDirectory(prefix='closure-105c4-') as temp:
        cwd = Path(temp)
        for language in ('c', 'cpp'):
            for name, content in sources.items():
                folder = cwd / language / name
                folder.mkdir(parents=True)
                src = folder / ('leaf.c' if name == 'leaf' else 'feature_state_records.c')
                src.write_bytes(content)
                out, dep, pre = folder / 'unit.o', folder / 'unit.d', folder / 'pre.d'
                extra = ['-Dleaf=' + h.NAME, '-nostdinc'] if name == 'leaf' else []
                base = [h.CLANG.as_posix(), *profiles[language], *extra]
                # -M discovers dependencies; -MD emits dependencies during the actual compile.
                scan = [*base, '-M', '-MF', pre.as_posix(), '-MT', out.as_posix(), src.as_posix()]
                compile_argv = [*base, '-MD', '-MF', dep.as_posix(), '-c', src.as_posix(), '-o', out.as_posix()]
                subprocess.run(scan, cwd=cwd, capture_output=True, check=True, timeout=90)
                before_set = dependencies(pre.read_bytes(), parser, cwd, out, src, header, resource_root)
                before = {p: digest(p) for p in before_set}
                verify(pins)
                require(digest(src) == h.sha(content), 'generated source mismatch')
                result = compile_object(compile_argv, cwd, out)
                dep_raw = dep.read_bytes()
                after_set = dependencies(dep_raw, parser, cwd, out, src, header, resource_root)
                require(after_set == before_set, 'compile dependency closure changed')
                verify(before); verify(pins)
                require(h.snapshot() == data, 'original inputs changed')
                labels = {src.resolve(): '${TEMP}/' + src.relative_to(cwd).as_posix(), header.resolve(): '${CLANG_RESOURCE}/stdint.h'}
                def redact(arg):
                    return arg.replace(cwd.as_posix(), '${TEMP}').replace(h.CLANG.as_posix(), '${CLANG}')
                report['cases'].append({'language': language, 'case': name, 'source_sha256': h.sha(content), 'preflight_argv': list(map(redact, scan)), 'compile_argv': list(map(redact, compile_argv)), 'exit': result.returncode, 'depfile_sha256': hashlib.sha256(dep_raw).hexdigest(), 'dependencies': {labels[p]: before[p] for p in sorted(before, key=str)}, 'object_sha256': digest(out)})
    return report


def main():
    try:
        result = survey()
    except Exception as exc:
        # Avoid publishing paths or compiler stderr from the local environment.
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'error_type': type(exc).__name__}
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
