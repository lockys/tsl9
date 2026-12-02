#!/usr/bin/env python3
"""Bounded, fail-closed offline probe. This is NOT an acceptance verifier."""
import hashlib
import json
from contextlib import nullcontext
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER = ROOT / 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {
    'src/native/receive/action_dispatch.c': '9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23',
    'experiments/v4160-bd5a-symbolic-c/candidate.c': 'bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7',
    'experiments/v4160-bd64-symbolic-c/candidate.c': '9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd',
}
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
READER_SHA = '2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15'
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
HEADER_SHA = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pinned(path, expected):
    data = path.read_bytes()
    need(sha(data) == expected, 'hash mismatch: ' + str(path))
    return data

def sym(e, name):
    matches = [s for s in e.symbols if s['name'] == name]
    need(len(matches) == 1, 'symbol identity: ' + name)
    return matches[0]

def selected(e, suffix, size, target, offset):
    name = 'tsl9_record_dispatch_block_' + suffix
    sec = e.section('.text.' + name)
    fn = sym(e, name)
    need((sec['type'], sec['flags'], sec['address'], sec['size']) == (1, 6, 0, size), 'caller section shape: ' + name)
    need((fn['value'], fn['size'], fn['info'], fn['other'], fn['section']) == (0, size, 0x12, 0, sec['index']), 'caller FUNC: ' + name)
    dst = sym(e, target)
    need((dst['value'], dst['size'], dst['info'], dst['other'], dst['section']) == (0, 0, 0x10, 0, 0), 'caller undefined target: ' + target)
    rel = [r for r in e.relocations if r['section'] == sec['index']]
    need(len(rel) == 1 and (rel[0]['offset'], rel[0]['type'], rel[0]['symbol'], rel[0]['addend']) == (offset, 17, dst['index'], 0), 'caller relocation: ' + name)
    payload = e.data(sec)
    insn = int.from_bytes(payload[offset:offset + 4], 'little')
    rd = 1 if suffix == '15e5a' else 0
    need(insn == (rd << 7 | 0x6f), 'caller JAL placeholder: ' + name)
    return {'section': sec, 'symbol': fn, 'relocations': rel, 'target': dst, 'bytes_before_link': payload.hex()}

def run(argv):
    p = subprocess.run([str(x) for x in argv], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    need(p.returncode == 0, 'compiler failed: ' + repr(argv) + '\n' + p.stderr.decode('utf-8', 'replace'))
    return {'argv': [str(x) for x in argv], 'exit': p.returncode,
            'stdout': p.stdout.decode('utf-8', 'replace'), 'stderr': p.stderr.decode('utf-8', 'replace')}

def main():
    clang = TOOLS / 'clang.exe'
    pinned(clang, CLANG_SHA)
    pinned(TOOLS.parent / 'lib/clang/18/include/stdint.h', HEADER_SHA)
    reader = pinned(READER, READER_SHA)
    env = {'__name__': 'pinned_reader'}
    exec(compile(reader, str(READER), 'exec'), env)
    ELF = env['ELF']
    binary = pinned(BIN, BIN_SHA)
    need(len(binary) == 76800, 'binary size')
    sources = [pinned(ROOT / name, digest) for name, digest in PINS.items()]
    # Git blob IDs recorded in the local 860eb301 candidate-commit receipt.
    blob_ids = [hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest() for data in sources[1:]]
    need(blob_ids == ['0d5507f9a660ffb04ef23ea778224010ff6528b2', 'f21a73487d6b7a60f11e3d5c2599cd22e8c14854'], 'committed candidate blob identity')
    base_flags = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-Oz',
                  '-mllvm', '-enable-machine-outliner=never', '-ffreestanding', '-fno-builtin',
                  '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables',
                  '-mno-relax', '-ffunction-sections', '-fdata-sections', '-Wall', '-Wextra', '-Werror']
    reserved = list(range(1, 10)) + list(range(16, 32))
    leaf_flags = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32',
                  '-mcmodel=medany', '-mno-relax', '-fno-pic', '-ffreestanding', '-fno-stack-protector',
                  '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-Oz', '-Wall', '-Wextra', '-Werror']
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'source_sha256': PINS,
              'candidate_commit_receipt': '860eb301dec8a8ac3885afe75de63656000c195f',
              'candidate_git_blob_sha1': blob_ids, 'bin_sha256': BIN_SHA,
              'reader_sha256': READER_SHA, 'clang_sha256': CLANG_SHA, 'stdint_sha256': HEADER_SHA,
              'python_executable': sys.executable, 'python_sha256_observed_not_tool_index_pinned': sha(Path(sys.executable).read_bytes()),
              'original_bytes': {'bd5a_bd6e': binary[0xbd5a-0x8000:0xbd6e-0x8000].hex(),
                                 '15e5a_15e74': binary[0x15e5a-0x8000:0x15e74-0x8000].hex()},
              'languages': {}}
    # Preserve the complete caller object and source snapshots, including all unselected units.
    with nullcontext(tempfile.mkdtemp(prefix='probe-', dir=HERE)) as td:
        tmp = Path(td)
        report['retained_workspace'] = str(tmp)
        paths = [tmp / 'caller.c', tmp / 'setter.c', tmp / 'getter.c']
        for path, data in zip(paths, sources):
            path.write_bytes(data)
        for lang, standard in (('c', 'c11'), ('c++', 'c++17')):
            out = report['languages'][standard] = {}
            for kind, src in zip(('caller', 'setter', 'getter'), paths):
                obj = tmp / (standard.replace('+', 'p') + '-' + kind + '.o')
                if kind == 'caller':
                    flags = base_flags + ['-x', lang, '-std=' + standard] + (['-fno-exceptions'] if lang == 'c++' else []) + ['-ffixed-x%d' % r for r in reserved]
                else:
                    macros = (['-Dcandidate=tsl9_record_dispatch_provider_bd5a', '-Drecord_flag_bd5a=shared_flag'] if kind == 'setter' else
                              ['-Dtsl9_get_bd64=tsl9_record_dispatch_provider_bd64', '-Drecord_flag_bd64=shared_flag'])
                    flags = leaf_flags + (['-ffixed-x%d' % r for r in range(11, 15)] if kind == 'setter' else []) + macros + ['-x', lang, '-std=' + standard]
                cmd = [clang] + flags + ['-c', src, '-o', obj]
                result = run(cmd)
                raw = obj.read_bytes()
                e = ELF(raw)
                need(e.header[0] == 1 and e.header[6] == 1 and not e.program_headers, 'object type/flags')
                result.update({'object_sha256': sha(raw), 'section_count': len(e.sections), 'symbol_count': len(e.symbols), 'relocation_count': len(e.relocations)})
                if kind == 'caller':
                    result['selected'] = [selected(e, '15e5a', 4, 'tsl9_record_dispatch_provider_bd64', 0),
                                          selected(e, '15e5e', 22, 'tsl9_record_dispatch_provider_bd5a', 18)]
                    result['complete_unit_retained_at'] = str(obj)
                else:
                    sec = e.section('.leaf')
                    fn = sym(e, 'tsl9_record_dispatch_provider_bd5a' if kind == 'setter' else 'tsl9_record_dispatch_provider_bd64')
                    target = sym(e, 'shared_flag')
                    result.update({'section': sec, 'function': fn, 'data_symbol': target,
                                   'relocations': e.relocations, 'bytes_before_link': e.data(sec).hex()})
                out[kind] = result
    print(json.dumps(report, indent=2))
    print('FAILED: extraction, selected-only link, strict ELF validation, byte comparison and negative tests not implemented; probe is not acceptance', file=sys.stderr)
    return 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('FAILED: ' + str(e), file=sys.stderr)
        sys.exit(1)
