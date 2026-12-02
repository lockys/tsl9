#!/usr/bin/env python3
"""Static dependency subset only. Never launch compiler or build tools."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / 'experiments/v4160-nine-leaf-fresh-object-pilot/audit.py'
PIN = '8f86a462f036c4c970d62778bc53c7ada3490931b2964818260e6a52a006b73d'
NDK = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006')
LLVM = NDK / 'toolchains/llvm/prebuilt/windows-x86_64'
RESOURCE = LLVM / 'lib/clang/18/include'
SYSROOT = LLVM / 'sysroot/usr/include'
DIRECTIVE = re.compile(rb'^[ \t\v\f]*#[ \t\v\f]*(include_next|include)(?=[ \t\v\f<"])[ \t\v\f]*([^\r\n]+)', re.M)
LITERAL = re.compile(rb'^[<"]([^>"\r\n]+)[>"]')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def literals(data):
    # Phase 2 line splicing only; this is not a C preprocessor.
    data = re.sub(rb'\\\r?\n', b'', data)
    return [(m.group(1).decode(), m.group(2).strip().decode('ascii', 'replace'))
            for m in DIRECTIVE.finditer(data)]


def observe(resource=RESOURCE, sysroot=SYSROOT, limit=512):
    """Read possible local literal targets, including inactive branches; not search resolution."""
    roots = [resource.resolve(), sysroot.resolve()]
    start = roots[0] / 'stdint.h'
    queue = [start]
    seen, files, edges = set(), {}, []
    while queue:
        path = queue.pop(0).resolve()
        if path in seen:
            continue
        if len(seen) >= limit:
            raise ValueError('observation file limit exceeded')
        seen.add(path)
        data = path.read_bytes()
        files[str(path)] = {'sha256': digest(data), 'size': len(data)}
        for kind, token in literals(data):
            match = LITERAL.match(token.encode('ascii', 'replace'))
            edge = {'from': str(path), 'directive': kind, 'operand': token, 'candidates': []}
            if match:
                name = match.group(1).decode('ascii', 'replace')
                # include_next is only known to start after the resource directory for
                # its stdint.h; other cases retain all candidate roots conservatively.
                dirs = ([roots[1]] if kind == 'include_next' and path == start else
                        ([path.parent] if token.startswith('"') else []) + roots)
                for directory in dirs:
                    candidate = (directory / name).resolve()
                    if not any(candidate == r or r in candidate.parents for r in roots):
                        continue
                    if candidate.is_file() and str(candidate) not in edge['candidates']:
                        edge['candidates'].append(str(candidate))
                        queue.append(candidate)
            edges.append(edge)
    return {'files': files, 'literal_edges': edges, 'interpretation':
            'phase 2 line splicing and regex observation only; not macro expansion, comment handling or trigraph processing; all conditional alternatives, candidate paths not resolved compiler search; missing and macro includes remain unclosed'}


def report(_resource=RESOURCE):
    try:
        raw = PILOT.read_bytes()
        if digest(raw) != PIN:
            raise ValueError('pilot pin mismatch')
        ns = {'__name__': '_pinned_pilot_', '__file__': str(PILOT)}
        exec(compile(raw, str(PILOT), 'exec'), ns)
        subset = ns['run']()  # one inventory-verified candidate snapshot
        result = {'passed': False, 'dependency_closure': False, 'compiler_invoked': False,
                  'snapshot_subset': subset,
                  'branch': 'native_io.h uses #if defined(TSL9_IRQ_REGISTERS_HOST_TEST): both branches possible; profile direct options are not compiler/environment macro proof',
                  'observation_not_historical': {}}
        obs = result['observation_not_historical']
        try:
            obs['resource_literal_graph'] = observe(resource=_resource)
        except (OSError, ValueError) as exc:
            obs['resource_error'] = str(exc)
        # Hash the compiler bytes, without executing even --version. This is not a
        # hash of version output and does not authenticate any historical compiler.
        try:
            data = (LLVM / 'bin/clang.exe').read_bytes()
            obs['clang_executable'] = {'sha256': digest(data), 'size': len(data)}
        except OSError as exc:
            obs['clang_error'] = str(exc)
        try:
            data = (NDK / 'source.properties').read_bytes()
            obs['ndk_source_properties'] = {'sha256': digest(data), 'text': data.decode('utf-8', 'replace')}
        except OSError as exc:
            obs['ndk_version_error'] = str(exc)
        obs['clang_version_output_sha256'] = None
        obs['clang_version_note'] = 'unavailable: compiler execution prohibited without frozen sandbox; executable hash and NDK metadata are not a CLANG version output hash'
        return result
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        return {'passed': False, 'dependency_closure': False, 'compiler_invoked': False, 'error': str(exc)}


def main():
    print(json.dumps(report(), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
