#!/usr/bin/env python3
"""Bounded observation of fresh ET_REL addrsig only; never executes target code."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TOOL = Path(os.environ.get('BD46_CLANG', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe'))
SRC = 'src/native/receive/record_continuations.c'
SPEC = 'experiments/tsl9-record-continuations/spec-v1.json'
READER = 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
PINS = {
    SRC: '8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    SPEC: '9207967d0689aca3c11a779ac1459bf0e00cc5de8487aca8fb3c18ae2c25180e',
    READER: '2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15',
}
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
CLEARED_ENV = frozenset(('CPATH', 'C_INCLUDE_PATH', 'CPLUS_INCLUDE_PATH',
    'OBJC_INCLUDE_PATH', 'OBJCPLUS_INCLUDE_PATH', 'COMPILER_PATH', 'LIBRARY_PATH',
    'GCC_EXEC_PREFIX', 'SDKROOT', 'INCLUDE', 'CCC_OVERRIDE_OPTIONS',
    'CLANG_CONFIG_FILE_SYSTEM_DIR', 'CLANG_CONFIG_FILE_USER_DIR',
    'DEPENDENCIES_OUTPUT', 'SUNPRO_DEPENDENCIES'))
LEAF_NAMES = ('tsl9_record_helpers_provider_bd46', 'tsl9_record_helpers_provider_bd50')
LEAF_BYTES = (bytes.fromhex('170500201305b51c8280'), bytes.fromhex('170500201305051c8280'))
BLOCKS = tuple(('REGION void ' + name + '(void)\n{\n'
    '    REGS;\n    PORT(".option push\\n.option norvc\\nauipc a0, 0x20000\\n.option pop\\n");\n'
    '    a0 = a0 + UINT32_C(0x' + value + '); LIVE;\n'
    '    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");\n'
    '    __builtin_unreachable();\n}').encode() for name, value in zip(LEAF_NAMES, ('000001cb', '000001c0')))
# Explicit names, independently pinned to the ordered regions in spec-v1.json.
EXPECTED = (
 'tsl9_record_helpers_provider_bd46', 'tsl9_record_helpers_provider_bd50',
 'tsl9_record_dispatch_provider_bd64', 'tsl9_record_helpers_provider_edf2',
 'tsl9_record_continuations_block_ee00', 'tsl9_record_continuations_block_ee2a',
 'tsl9_record_helpers_provider_ee30', 'tsl9_record_continuations_block_ee3c',
 'tsl9_record_continuations_block_ee58', 'tsl9_record_continuations_block_ee64',
 'tsl9_record_continuations_block_ee68', 'tsl9_record_continuations_block_ee7e',
 'tsl9_record_continuations_block_ee98', 'tsl9_record_helpers_provider_ee9a',
 'tsl9_record_continuations_block_eea2', 'tsl9_record_continuations_block_eeae',
 'tsl9_record_continuations_block_eec6', 'tsl9_record_continuations_block_eed6',
 'tsl9_record_continuations_block_eed8', 'tsl9_record_helpers_provider_eee0',
 'tsl9_record_continuations_block_eee8', 'tsl9_record_continuations_block_eef4',
 'tsl9_record_continuations_block_ef00', 'tsl9_record_continuations_block_ef04',
 'tsl9_record_continuations_block_ef16', 'tsl9_record_continuations_block_ef2e',
 'tsl9_record_continuations_block_ef3c', 'tsl9_record_continuations_block_ef40',
 'tsl9_record_continuations_block_ef42', 'tsl9_record_continuations_block_ef56',
 'tsl9_record_continuations_block_ef5c', 'tsl9_record_continuations_block_ef60',
 'tsl9_record_continuations_provider_ef6c',
)


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def pinned(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, 'hash mismatch: ' + str(path))
    return raw


def split_source(raw):
    require(digest(raw) == PINS[SRC], 'source hash')
    for block in BLOCKS:
        require(raw.count(block) == 1, 'complete leaf block not unique')
        raw = raw.replace(block, b'', 1)
    return raw


def snapshot_inputs():
    data = {p: pinned(ROOT / p, h) for p, h in PINS.items()}
    m = json.loads(data['src/source-manifest.json'])
    b = json.loads(data['src/source-build-manifest.json'])
    spec = json.loads(data[SPEC])
    files = [x for x in m['files'] if x.get('destination') == SRC]
    buildfiles = [x for x in b['files'] if x.get('destination') == SRC]
    units = [x for x in b['native_units'] if x.get('curated_unit') == SRC]
    require(len(files) == len(buildfiles) == len(units) == 1, 'manifest uniqueness')
    require(files[0]['sha256'] == files[0]['origin_sha256'] == buildfiles[0]['sha256'] == digest(data[SRC]) and files[0]['replacements'] == [], 'manifest identity')
    require(units[0]['profile'] == spec['profile'] and b['code_profiles'][spec['profile']] == spec['flags'], 'profile flags')
    require([r['name'] for r in spec['regions']] == list(EXPECTED), 'pinned region names/order')
    require(spec['reader'] == READER, 'spec reader path')
    require(spec['tools']['clang.exe'] == CLANG_SHA and spec['reader_sha256'] == PINS[READER] and spec['source_sha256'] == PINS[SRC], 'spec pins')
    require(TOOL.is_absolute(), 'BD46_CLANG must be an absolute path')
    pinned(TOOL, CLANG_SHA)
    pinned(TOOL.parent.parent / 'lib/clang/18/include/stdint.h', spec['stdint_sha256'])
    ns = {'__name__': 'pinned_reader'}
    exec(compile(data[READER], 'pinned-reader', 'exec'), ns)
    return data, spec, ns['ELF']


def decode(raw, count):
    """Bounded 32-bit ULEB hypothesis, not a claim about the format specification."""
    result = []
    pos = 0
    while pos < len(raw):
        start = pos
        value = 0
        for n in range(5):
            require(pos < len(raw), 'truncated ULEB')
            byte = raw[pos]; pos += 1
            require(n != 4 or byte <= 15, 'ULEB32 overflow')
            value |= (byte & 127) << (7 * n)
            if byte < 128:
                require(n == 0 or byte != 0, 'nonminimal ULEB')
                require(0 < value < count, 'symbol index out of range')
                result.append((value, raw[start:pos].hex()))
                break
        else:
            raise ValueError('ULEB32 overflow')
    return result


def section(e):
    require(e.header[0] == 1 and not e.program_headers, 'ET_REL required')
    tables = [s for s in e.sections if s['type'] == 2]
    require(len(tables) == 1, 'exactly one symtab')
    tab = tables[0]
    require(tab['name'] == '.symtab' and tab['flags'] == 0 and tab['address'] == 0 and tab['align'] == 4 and tab['entsize'] == 16 and tab['size'] == 16 * len(e.symbols), 'symtab shape')
    require(e.symbols and e.symbols[0] == {'index': 0, 'name': '', 'value': 0, 'size': 0, 'info': 0, 'other': 0, 'section': 0} and e.data(tab)[:16] == bytes(16), 'null symbol')
    require(0 < tab['link'] < len(e.sections) and e.sections[tab['link']]['type'] == 3, 'symtab strings')
    require([s['index'] for s in e.symbols] == list(range(len(e.symbols))), 'symbol entries')
    require(tab['info'] <= len(e.symbols) and all((s['info'] >> 4 == 0) == (i < tab['info']) for i, s in enumerate(e.symbols)), 'symtab local boundary')
    hits = [s for s in e.sections if s['name'] == '.llvm_addrsig' or s['type'] == 0x6fff4c03]
    require(len(hits) == 1, 'exactly one named and typed addrsig')
    s = hits[0]
    require(s['name'] == '.llvm_addrsig' and s['type'] == 0x6fff4c03 and s['flags'] == 0x80000000 and s['link'] == tab['index'] and s['info'] == 0 and s['align'] == 1 and s['entsize'] == 0 and s['address'] == 0, 'addrsig metadata')
    return s


def identity(e, sym):
    idx = sym['section']
    require(0 < idx < len(e.sections) and idx < 0xff00, 'function must be defined')
    sec = e.sections[idx]
    require(sec['type'] == 1 and sec['flags'] == 6 and sec['link'] == 0 and sec['info'] == 0 and sec['name'] == '.text.' + sym['name'], 'function section provenance')
    require(sym['info'] == 0x12 and sym['other'] == 0 and sym['value'] == 0 and sym['size'] == sec['size'] and sym['size'] > 0, 'GLOBAL FUNC identity/extent')
    return (sym['name'], sym['value'], sym['size'], sym['info'], sym['other'], sec['name'], sec['type'], sec['flags'], sec['address'], sec['size'], sec['align'], sec['entsize'], sec['link'], sec['info'])


def inspect(e, form):
    s = section(e)
    raw = e.data(s)
    decoded = decode(raw, len(e.symbols))
    records = []
    for index, encoded in decoded:
        sym = e.symbols[index]
        require(sym['index'] == index, 'subject index')
        ident = identity(e, sym)
        require(sum(1 for other in e.symbols if other['name'] == sym['name']) == 1, 'ambiguous name')
        records.append({'index': index, 'uleb': encoded, 'identity': ident})
    expected = EXPECTED if form == 'original' else EXPECTED[2:]
    require(len(records) == len(expected) and tuple(x['identity'][0] for x in records) == expected, 'entry count/order/name')
    require(len({r['identity'] for r in records}) == len(records), 'duplicate canonical identity')
    leaves = []
    for name, leaf in zip(LEAF_NAMES, LEAF_BYTES):
        matches = [x for x in e.symbols if x['name'] == name]
        require(len(matches) == 1, 'leaf symbol uniqueness')
        sym = matches[0]
        if form == 'original':
            ident = identity(e, sym)
            sec = e.sections[sym['section']]
            require(sym['size'] == len(leaf) and e.data(sec) == leaf and ident[5] == '.text.' + name, 'leaf bytes/identity')
            leaves.append({'symbol': dict(sym), 'section': sec['name'], 'raw_hex': e.data(sec).hex()})
        else:
            require((sym['section'], sym['value'], sym['size'], sym['info'], sym['other']) == (0, 0, 0, 0x10, 0), 'split leaf must be UND NOTYPE, not original FUNC')
            leaves.append({'symbol': dict(sym), 'section': 'UND', 'raw_hex': None})
    tab = e.sections[s['link']]
    return {'metadata': {k: s[k] for k in ('name', 'type', 'flags', 'address', 'link', 'info', 'align', 'entsize', 'size')},
            'symtab': {k: tab[k] for k in ('name', 'type', 'flags', 'address', 'link', 'info', 'align', 'entsize', 'size')},
            'null_symbol': dict(e.symbols[0]), 'null_symbol_raw_hex': e.data(tab)[:16].hex(),
            'raw_hex': raw.hex(), 'entries': records, 'leaf_symbols': leaves}


def compare(a, b):
    original = inspect(a, 'original')
    split = inspect(b, 'split')
    require([x['identity'] for x in original['entries'][2:]] == [x['identity'] for x in split['entries']], 'retained full canonical identity/order mismatch')
    return original, split


def checked_run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)
    require(p.returncode == 0, 'compiler failed (exit code ' + str(p.returncode) +
            ', hex 0x' + format(p.returncode & 0xffffffff, '08X') + '): ' + repr(cmd) +
            '\nstdout:\n' + p.stdout + '\nstderr:\n' + p.stderr)
    return p.stderr


def check_includes(stderr, spec):
    # -H is emitted by the actual compile, not a separate preprocessing run.
    paths = re.findall(r'^\.+ (.+)$', stderr, re.MULTILINE)
    expected = TOOL.parent.parent / 'lib/clang/18/include/stdint.h'
    require(len(paths) == 1 and Path(paths[0]).resolve() == expected.resolve(), 'unexpected compiler include trace: ' + stderr)
    pinned(expected, spec['stdint_sha256'])
    print('include trace', json.dumps(paths), flush=True)


def compile_pair(work, data, spec, ELF, runner=checked_run):
    derived = split_source(data[SRC])
    (work / 'original.c').write_bytes(data[SRC])
    (work / 'split.c').write_bytes(derived)
    env = {k: v for k, v in os.environ.items() if k.upper() not in CLEARED_ENV}
    env.update(TEMP=str(work), TMP=str(work), TMPDIR=str(work))
    snapshots, failures = {}, []
    for lang in ('c', 'cpp'):
        for form in ('original', 'split'):
            obj = work / (lang + '-' + form + '.o')
            # These two observation-tool flags are not part of the manifest profile.
            cmd = [str(TOOL), '--no-default-config', *spec['flags'][lang], '-H', '-c', str(work / (form + '.c')), '-o', str(obj)]
            print('command', json.dumps(cmd), flush=True)
            try:
                stderr = runner(cmd, cwd=work, env=env)
                check_includes(stderr, spec)
                raw = obj.read_bytes()
                snapshots[lang, form] = raw
                print(lang, form, 'sha256', digest(raw), flush=True)
            except Exception as exc:
                failures.append(lang + '/' + form + ': ' + str(exc))
    for lang in ('c', 'cpp'):
        if all((lang, f) in snapshots for f in ('original', 'split')):
            try:
                result = compare(*(ELF(snapshots[lang, f]) for f in ('original', 'split')))
                print(json.dumps({'language': lang, 'original': result[0], 'split': result[1]}, indent=2), flush=True)
            except Exception as exc:
                failures.append(lang + '/comparison: ' + str(exc))
    require(not failures and len(snapshots) == 4, '; '.join(failures) or 'incomplete builds')


def main():
    require(len(sys.argv) == 1, 'no arguments accepted')
    data, spec, ELF = snapshot_inputs()
    print(json.dumps({'inputs': {p: digest(raw) for p, raw in data.items()}, 'split_sha256': digest(split_source(data[SRC])), 'clang_sha256': CLANG_SHA, 'stdint_sha256': spec['stdint_sha256'], 'profile': spec['profile'], 'flags': spec['flags'], 'python_optimize': sys.flags.optimize}, indent=2), flush=True)
    with tempfile.TemporaryDirectory(prefix='bd46-addrsig-') as tmp:
        compile_pair(Path(tmp), data, spec, ELF)
    print('PASS: bounded direct addrsig observation, not ABI or linker equivalence')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAIL:', exc, file=sys.stderr)
        sys.exit(1)
