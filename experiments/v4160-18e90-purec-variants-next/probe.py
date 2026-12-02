"""Offline static compile/link experiment; never run the generated target code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG, LD = TOOLS / 'clang.exe', TOOLS / 'ld.lld.exe'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
LEAF = ROOT / 'experiments/v4160-18e90-register-matrix-next/leaf.c'
MANIFEST = ROOT / 'src/source-build-manifest.json'
PINS = {
    'bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    'leaf': 'a2a291bc18c69ec4911de3e46149234e9d968ea2fac0f5df3180edb180aa0536',
    'manifest': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'layout': 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
    'spec': '7b2ceff7344a0e4bcc92906926925a49bf2a1f00316cebf31274cfec3efc5f17',
    'ota': '8b429370793df5149ff3a324a17f656b19c3158caa9ba89d3da8cc155fedbbc0',
    'variants': '198052da02fdc47d9befec5a3a23daadc82ab58aa932b4333617777d6c298c2a',
    'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
    'ld': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
}
ADDR, BASE, SIZE = 0x18e90, 0x8000, 8
SYMBOL = 'candidate_18e90_direct'
WINDOW = bytes.fromhex('b7270240c8c78280')
# Independently enumerated expectations for each language, including baseline 0.
EXPECTED = {
    'c': {'linked': {0, 1, 2, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 27, 28},
          'compile failed': {4, 5, 6, 20, 26}},
    'cpp': {'linked': {0, 1, 2, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 27, 28},
            'compile failed': {4, 5, 6, 20, 26}},
}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(data, key):
    need(sha(data) == PINS[key], key + ' digest')
    return data


def window(image, address, size):
    need(address >= BASE and size >= 0 and address - BASE + size <= len(image), 'BIN range')
    return image[address - BASE:address - BASE + size]


def bincheck(image):
    need(len(image) == 76800, 'bin size')
    pin(image, 'bin')
    need(window(image, ADDR, SIZE) == WINDOW, 'bin window')
    return WINDOW


def span(data, off, length):
    need(off >= 0 and length >= 0 and off + length <= len(data), 'ELF bounds')
    return data[off:off + length]


def text(data, typ, expected_address):
    """Inspect symbol extent and its section; for ET_EXEC validate sole covering load."""
    h = struct.unpack('<16sHHIIIIIHHHHHH', span(data, 0, 52))
    ident, kind, machine, ver, entry, phoff, shoff, _, eh, phsize, phnum, shsize, shnum, _ = h
    need(ident == b'\x7fELF\x01\x01\x01' + b'\0' * 9 and kind == typ and machine == 243 and ver == 1 and eh == 52, 'ELF header')
    need(shsize == 40 and shnum > 0, 'section table')
    sections = [struct.unpack('<IIIIIIIIII', span(data, shoff + i * shsize, 40)) for i in range(shnum)]
    syms = [s for s in sections if s[1] == 2]
    need(len(syms) == 1, 'symtab count')
    sym = syms[0]
    need(sym[9] == 16 and sym[5] % 16 == 0 and sym[6] < shnum, 'symtab layout')
    strings = span(data, sections[sym[6]][4], sections[sym[6]][5])
    matches = []
    for pos in range(sym[4], sym[4] + sym[5], 16):
        n, value, length, info, other, index = struct.unpack('<IIIBBH', span(data, pos, 16))
        need(n < len(strings), 'string index')
        end = strings.find(b'\0', n)
        need(end >= 0, 'string terminator')
        if strings[n:end] == SYMBOL.encode():
            matches.append((value, length, info, other, index))
    need(len(matches) == 1, 'symbol count')
    value, length, info, other, index = matches[0]
    need(info == 0x12 and other == 0 and 0 < index < shnum and length > 0, 'function symbol')
    sec = sections[index]
    need(sec[1] == 1 and sec[2] & 6 == 6, 'code section')
    relative = value - sec[3]
    need(relative >= 0 and relative + length <= sec[5], 'function range')
    need(value == (0 if typ == 1 else expected_address), 'function address')
    need(not any(s[1] in (4, 9) and s[7] == index and s[5] for s in sections), 'code relocations')
    off = sec[4] + relative
    content = span(data, off, length)
    if typ == 2:
        need(entry == expected_address and phsize == 32 and phnum > 0, 'entry')
        overlaps = []
        for i in range(phnum):
            p = struct.unpack('<IIIIIIII', span(data, phoff + i * phsize, 32))
            if p[0] == 1 and p[2] < value + length and value < p[2] + max(p[4], p[5]):
                overlaps.append(p)
        need(len(overlaps) == 1, 'PT_LOAD overlap')
        _, poff, va, pa, filesz, memsz, flags, _ = overlaps[0]
        need(flags & 1 and filesz <= memsz and va <= value and value + length <= va + filesz and value + length <= va + memsz and poff + value - va == off, 'PT_LOAD mapping')
        # Static linked-image mapping, not a claim about runtime hardware addresses.
        need(pa + value - va == expected_address, 'PT_LOAD physical mapping')
        span(data, poff, filesz)
    else:
        need(entry == 0, 'rel entry')
    return content, off


def byte_match(actual, reference):
    return actual == reference


def accept(obj, exe, image, address=ADDR, reference=None):
    ref = bincheck(image)
    if reference is not None:
        ref = reference
    a, _ = text(obj, 1, address)
    b, _ = text(exe, 2, address)
    need(a == b, 'object/link bytes')
    # Matching requires the entire symbol be exactly the 8-byte reference window.
    return {'bytes': b.hex(), 'first_8': b[:8].hex() if len(b) >= 8 else None,
            'first_8_match': len(b) >= 8 and byte_match(b[:8], ref), 'size': len(b), 'match': byte_match(b, ref)}


def require_matching_control(obj, exe, image, reference):
    result = accept(obj, exe, image, reference=reference)
    need(result['match'] and result['first_8_match'], 'matching control failed')
    return result


def validate_results(results, out):
    need(len(results) == 58, 'matrix case count')
    totals = {'linked': 0, 'compile failed': 0}
    for lang in ('c', 'cpp'):
        expected = EXPECTED[lang]
        need(not expected['linked'] & expected['compile failed'] and
             expected['linked'] | expected['compile failed'] == set(range(29)), lang + ' expectation coverage')
        rows = [r for r in results if r['lang'] == lang]
        need(len(rows) == 29, lang + ' case count')
        for status in totals:
            ids = [int(r['label'].removeprefix(lang + '-')) for r in rows if r['status'] == status]
            need(len(ids) == len(expected[status]) and set(ids) == expected[status], lang + ' ' + status + ' case ids')
            totals[status] += len(ids)
        for r in rows:
            case = int(r['label'].removeprefix(lang + '-'))
            need(r['label'] == lang + '-' + str(case) and r['case'] == (None if case == 0 else case), 'case identity')
            cc = r['commands'][0]
            if r['status'] == 'compile failed':
                # The complete diagnostic is from the pinned compiler's real stderr;
                # only the output directory path varies across runs.
                diagnostic = (str(out / r['label'] / 'input.c') + ':6:10: error: Stack pointer required, but has been reserved.\r\n'
                              '    6 | uint32_t candidate_18e90_direct(uint32_t v) {\r\n'
                              '      |          ^\r\n1 error generated.\r\n')
                need(len(r['commands']) == 1 and cc['returncode'] == 1 and cc['stdout'] == '' and cc['stderr'] == diagnostic,
                     r['label'] + ' unexpected compiler failure: ' + repr(cc))
            else:
                need(len(r['commands']) == 2 and all(c['returncode'] == 0 and c['stdout'] == '' and c['stderr'] == '' for c in r['commands']),
                     r['label'] + ' unexpected compile/link diagnostic')
    need(totals == {'linked': 48, 'compile failed': 10}, 'matrix totals')
    return totals


def run(args, cwd, require_success=True):
    env = dict(os.environ, TEMP=str(cwd), TMP=str(cwd))
    p = subprocess.run([str(a) for a in args], cwd=cwd, env=env, capture_output=True, timeout=60)
    result = {'argv': [str(a) for a in args], 'returncode': p.returncode,
              'stdout': p.stdout.decode(errors='replace'), 'stderr': p.stderr.decode(errors='replace')}
    if require_success:
        need(p.returncode == 0, 'command failed: ' + repr(result))
    return result


def reject(label, fn, expected):
    try:
        fn()
    except ValueError as e:
        need(str(e) == expected, label + ': unexpected ' + str(e))
        return {'case': label, 'rejected': str(e)}
    raise ValueError(label + ' accepted')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    arg = ap.parse_args()
    out = (HERE / arg.out).resolve()
    need(out.parent == HERE and not out.exists(), 'out must be a new direct child')
    source = pin(LEAF.read_bytes(), 'leaf')
    image = BIN.read_bytes(); bincheck(image)
    manifest = json.loads(pin(MANIFEST.read_bytes(), 'manifest'))
    pin(CLANG.read_bytes(), 'clang'); pin(LD.read_bytes(), 'ld')
    units = [u for u in manifest['native_units'] if u['name'] == 'ota-runtime']
    need(len(units) == 1 and units[0]['curated_unit'] == 'src/native/receive/ota_runtime.c' and units[0]['profile'] == 'queue-consumer-a0-a5', 'unit selection')
    flags = manifest['code_profiles'][units[0]['profile']]
    spec = json.loads(pin((ROOT / 'experiments/tsl9-ota-runtime/spec-v1.json').read_bytes(), 'spec'))
    need(spec['flags'] == flags and spec['profile'] == units[0]['profile'], 'profile/spec disagreement')
    need(any(r['name'] == 'tsl9_ota_flash_entry_18e90' and r['start'] == ADDR and r['end'] == ADDR + SIZE for r in spec['regions']), 'spec region')
    layout = json.loads(pin((ROOT / 'src/compact-layout.json').read_bytes(), 'layout'))
    need('.text.tsl9_flash_status_18e90' in layout['exclude_sections'] and '.text.tsl9_ota_flash_entry_18e90' not in layout['exclude_sections'], 'layout selection')
    pin((ROOT / units[0]['curated_unit']).read_bytes(), 'ota')
    need(window(image, 0x9c22, 14).hex() == '13051003eff0a0262685eff08029', 'caller bytes')
    variants = pin((HERE / 'variants.c').read_bytes(), 'variants')
    out.mkdir()
    versions = [run([CLANG, '--version'], out), run([LD, '--version'], out)]
    results = []
    def build(label, src, lang, case=None, address=ADDR):
        d = out / label; d.mkdir()
        c = d / 'input.c'; c.write_bytes(src)
        if lang == 'cpp' and case is None:
            wrapper = d / 'wrapper.cpp'
            wrapper.write_text('extern "C" {\n#include "input.c"\n}\n', encoding='ascii')
            compile_input = wrapper
        else:
            compile_input = c
        obj, exe = d / 'code.o', d / 'code.elf'
        cc = [CLANG, *flags[lang], *([] if case is None else ['-DCASE=' + str(case)]), '-c', compile_input, '-o', obj]
        ld = [LD, '-m', 'elf32lriscv', '--no-relax', '-Ttext=' + hex(address), '-e', SYMBOL, obj, '-o', exe]
        compile_command = run(cc, d, require_success=False)
        if compile_command['returncode'] != 0:
            return ({'label': label, 'lang': lang, 'case': case, 'source_sha256': sha(src),
                     'status': 'compile failed', 'commands': [compile_command]}, None, None)
        commands = [compile_command, run(ld, d)]
        ob, ex = obj.read_bytes(), exe.read_bytes()
        r = accept(ob, ex, image, address)
        r.update({'label': label, 'lang': lang, 'case': case, 'status': 'linked', 'source_sha256': sha(src), 'object_sha256': sha(ob), 'elf_sha256': sha(ex), 'commands': commands})
        return r, ob, ex
    for lang in ('c', 'cpp'):
        for case in range(29):
            r, ob, ex = build(lang + '-' + str(case), source if case == 0 else variants, lang, None if case == 0 else case)
            results.append(r)
            if lang == 'c' and case == 0:
                baseobj, baseexe = ob, ex
    totals = validate_results(results, out)
    # Use the production byte_match, with baseline bytes only as a test reference;
    # this does not claim a firmware match.
    baseline_bytes = bytes.fromhex(results[0]['bytes'])
    require_matching_control(baseobj, baseexe, image, baseline_bytes)
    neg = []
    # Replace the actual production function and rerun the identical positive test.
    global byte_match
    original_byte_match = byte_match
    try:
        byte_match = lambda a, b: False
        neg.append(reject('false-always production comparator fails baseline control',
                          lambda: require_matching_control(baseobj, baseexe, image, baseline_bytes),
                          'matching control failed'))
    finally:
        byte_match = original_byte_match
    require_matching_control(baseobj, baseexe, image, baseline_bytes)
    changed_obj, changed_exe = bytearray(baseobj), bytearray(baseexe)
    _, co = text(changed_obj, 1, ADDR); _, ce = text(changed_exe, 2, ADDR)
    changed_obj[co] ^= 1; changed_exe[ce] ^= 1
    (out / 'control-mutated.o').write_bytes(changed_obj)
    (out / 'control-mutated.elf').write_bytes(changed_exe)
    changed = accept(bytes(changed_obj), bytes(changed_exe), image)
    need(not changed['match'], 'mutated control matched firmware')
    neg.append(reject('paired mutation fails baseline control',
                      lambda: require_matching_control(bytes(changed_obj), bytes(changed_exe), image, baseline_bytes),
                      'matching control failed'))
    neg.append({'case': 'paired object and ELF baseline-byte mutation', 'result': changed,
                'object_sha256': sha(changed_obj), 'elf_sha256': sha(changed_exe)})
    wrong_source = source.replace(b'0x4002200c', b'0x40022010')
    need(wrong_source != source, 'negative source construction')
    wrong, wo, we = build('wrong-c-address', wrong_source, 'c')
    need(not wrong['match'] and wrong['bytes'] != results[0]['bytes'], 'wrong C address matched')
    neg.append({'case': 'genuine compiled wrong MMIO C address', 'result': wrong})
    neg.append(reject('wrong C against original candidate bytes',
                      lambda: need(accept(wo, we, image)['bytes'] == results[0]['bytes'], 'candidate bytes mismatch'),
                      'candidate bytes mismatch'))
    wrong_vma, _, wexe = build('wrong-vma', source, 'c', address=ADDR + 4)
    neg.append(reject('wrong linked VMA', lambda: accept(baseobj, wexe, image), 'function address'))
    neg.append(reject('out of BIN range', lambda: window(image, BASE + len(image) - 7, 8), 'BIN range'))
    bad = bytearray(image); bad[ADDR - BASE] ^= 1
    neg.append(reject('mutated BIN pin', lambda: bincheck(bytes(bad)), 'bin digest'))
    badsrc = bytearray(source); badsrc[0] ^= 1
    neg.append(reject('mutated input leaf pin', lambda: pin(bytes(badsrc), 'leaf'), 'leaf digest'))
    raw = bytearray(baseexe); _, off = text(raw, 2, ADDR); raw[off] ^= 1
    (out / 'mutated.elf').write_bytes(raw)
    neg.append(reject('raw ELF symbol-byte mutation', lambda: accept(baseobj, bytes(raw), image), 'object/link bytes'))
    rawobj = bytearray(baseobj); _, objoff = text(rawobj, 1, ADDR); rawobj[objoff] ^= 1
    (out / 'mutated.o').write_bytes(rawobj)
    neg.append(reject('raw object symbol-byte mutation', lambda: accept(bytes(rawobj), baseexe, image), 'object/link bytes'))
    # Mutate only p_paddr of the original linked executable's covering PT_LOAD.
    phoff = struct.unpack_from('<I', baseexe, 28)[0]
    phsize, phnum = struct.unpack_from('<HH', baseexe, 42)
    loads = [(phoff + i * phsize, struct.unpack_from('<IIIIIIII', baseexe, phoff + i * phsize))
             for i in range(phnum)]
    covering = [(pos, p) for pos, p in loads if p[0] == 1 and p[2] <= ADDR < p[2] + p[4]]
    need(len(covering) == 1, 'control PT_LOAD selection')
    pos, p = covering[0]
    mapping = {'vaddr': p[2], 'paddr': p[3], 'function_image_address': p[3] + ADDR - p[2]}
    badpa = bytearray(baseexe); struct.pack_into('<I', badpa, pos + 12, p[3] + 4)
    (out / 'bad-paddr.elf').write_bytes(badpa)
    neg.append(reject('raw ELF p_paddr mutation', lambda: accept(baseobj, bytes(badpa), image), 'PT_LOAD physical mapping'))
    badentry = bytearray(baseexe); struct.pack_into('<I', badentry, 24, ADDR + 4)
    (out / 'bad-entry.elf').write_bytes(badentry)
    neg.append(reject('raw ELF entry mutation', lambda: accept(baseobj, bytes(badentry), image), 'entry'))
    summary = {'python': sys.version, 'optimize': sys.flags.optimize, 'pins': PINS, 'versions': versions,
               'unit': units[0], 'profile': flags, 'variants_sha256': sha(variants), 'reference': WINDOW.hex(),
               'results': results, 'matrix_totals': totals, 'baseline_comparator_control': baseline_bytes.hex(),
               'linked_static_mapping': mapping, 'negative': neg, 'wrong_vma_build': wrong_vma}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    for r in results:
        if r['status'] == 'linked':
            print(r['label'], r['size'], r['bytes'], 'match=' + str(r['match']))
        else:
            print(r['label'], r['status'], r['commands'][0]['stderr'].strip())
    print('negative:', ', '.join(x['case'] for x in neg))
    print('receipt:', out / 'summary.json')


if __name__ == '__main__':
    main()
