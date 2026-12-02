"""Local full-source preprocessing and compile pilot; never executes target code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import struct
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


def alloc_sections(data, spans=None):
    """Bounded ELF32 LE RISC-V ET_REL section inventory; no symbol parsing."""
    require(len(data) >= 52 and data[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF identification')
    fields = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(fields[1] == 1 and fields[2] == 243 and fields[3] == 1, 'invalid ELF target')
    off, ehsize, entsize, count, names_index = fields[6], fields[8], fields[11], fields[12], fields[13]
    require(ehsize == 52 and entsize == 40 and 0 < count <= 4096 and 0 < names_index < count, 'invalid section table')
    require(off >= 52 and off + count * entsize <= len(data), 'section table out of bounds')
    headers = [struct.unpack_from('<10I', data, off + i * entsize) for i in range(count)]
    names = headers[names_index]
    require(names[1] == 3 and names[5] <= 1048576 and names[4] + names[5] <= len(data), 'invalid shstrtab')
    table = data[names[4]:names[4] + names[5]]
    require(table and table[0] == 0 and table[-1] == 0, 'invalid shstrtab')
    result, seen = [], set()
    for h in headers:
        nameoff, typ, flags, addr, pos, size, _, _, align, _ = h
        require(nameoff < len(table), 'section name out of bounds')
        end = table.find(b'\0', nameoff)
        require(end >= 0 and end - nameoff <= 1024, 'invalid section name')
        try:
            name = table[nameoff:end].decode('ascii')
        except UnicodeDecodeError:
            raise ValueError('invalid section name')
        if not flags & 2:
            continue
        require(name and name not in seen, 'duplicate or empty allocated section name: ' + name)
        seen.add(name)
        require(typ in (1, 8), 'unknown allocated section type: ' + name)
        require(align == 0 or align & (align - 1) == 0, 'invalid section alignment: ' + name)
        if typ == 8:
            sha = None  # SHT_NOBITS has no raw bytes, not SHA of empty bytes.
        else:
            require(pos + size <= len(data), 'section data out of bounds: ' + name)
            sha = digest(memoryview(data)[pos:pos + size])
        if spans is not None:
            spans[name] = None if typ == 8 else memoryview(data)[pos:pos + size]
        result.append({'name': name, 'type': typ, 'flags': flags, 'addr': addr, 'size': size, 'align': align, 'raw_sha256': sha})
    require(result, 'no allocated sections')
    return sorted(result, key=lambda x: x['name'])


def compare_objects(historical, fresh):
    old_spans, new_spans = {}, {}
    old, new = alloc_sections(historical, old_spans), alloc_sections(fresh, new_spans)
    a, b = {x['name']: x for x in old}, {x['name']: x for x in new}
    fields = ('type', 'flags', 'addr', 'size', 'align')
    differences = sorted(name for name in a.keys() | b.keys()
                         if name not in a or name not in b
                         or any(a[name][field] != b[name][field] for field in fields)
                         or old_spans[name] != new_spans[name])
    return {'historical': old, 'fresh': new, 'difference_names': differences, 'equal': not differences}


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
    record = {'passed': False, 'allocated_sections_match': False, 'source_preprocess_checks_passed': False, 'fresh_objects_built': False, 'scope': 'allocated section inventory only; no relocation, symbol, metadata, source-to-image or execution equivalence claim' , 'modes': {}}
    src = hdr = None
    comparisons = {}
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
        historical_bytes = {mode: path.read_bytes() for mode, path in historical.items()}
        historical_hashes = {mode: digest(data) for mode, data in historical_bytes.items()}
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
                record['modes'][mode] = {'argv': cmd, 'include_trace': trace, 'dependencies': normalized, 'markers': markers, 'preprocessed_sha256': digest(proc.stdout), 'preprocessed_bytes': len(proc.stdout), 'macros': [line for line in out.splitlines() if line.startswith('#define ')]}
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
                comparison = compare_objects(historical_bytes[mode], data)
                require(all(any(x['name'] == '.text.tsl9_feature_state_records_provider_105c4' and x['size'] > 0 for x in comparison[side]) for side in ('historical', 'fresh')), mode + ' target section missing')
                comparisons[mode] = comparison
                record['modes'][mode]['compile'].update({'dependencies': dependencies, 'object_bytes': len(data), 'object_sha256': digest(data), 'historical_object_sha256': historical_hashes[mode], 'matches_historical_object': digest(data) == historical_hashes[mode]})
            require(digest(src.read_bytes()) == SRC_HASH and digest(hdr.read_bytes()) == HEADER_HASH, 'snapshot changed')
            record['snapshot_post'] = {'source': digest(src.read_bytes()), 'header': digest(hdr.read_bytes())}
        paths = {'source': SOURCE, 'baseline': BASELINE, 'header': HEADER, 'compiler': CLANG, 'receipt': RECEIPT, 'curated_manifest': CURATED, **{'historical_' + m: p for m, p in historical.items()}}
        record['post'] = {key: digest(path.read_bytes()) for key, path in paths.items()}
        require(record['post'] == record['pre'], 'input changed during observation')
        require(negative is None, 'negative control unexpectedly passed')
        for mode in ('c', 'cpp'):
            record['modes'][mode]['alloc_sections'] = comparisons[mode]
            record['modes'][mode]['preprocess_passed'] = True
            record['modes'][mode]['compile']['object_captured'] = True
        record['source_preprocess_checks_passed'] = True
        record['fresh_objects_built'] = True
        record['allocated_sections_match'] = all(record['modes'][mode]['alloc_sections']['equal'] for mode in ('c', 'cpp'))
        if not record['allocated_sections_match']:
            record['error'] = 'allocated sections differ'
    except Exception as exc:
        record['source_preprocess_checks_passed'] = False
        record['fresh_objects_built'] = False
        record['passed'] = False
        record['allocated_sections_match'] = False
        record['error'] = str(exc)
        for details in record['modes'].values():
            details.pop('alloc_sections', None)
            details['preprocess_passed'] = False
            if 'compile' in details:
                details['compile']['object_captured'] = False
        record['post'] = {}
        for key, path in (('source', SOURCE), ('baseline', BASELINE), ('header', HEADER), ('compiler', CLANG), ('receipt', RECEIPT), ('curated_manifest', CURATED), *((('historical_' + m, ROOT / 'experiments/tsl9-feature-state-records/build/native-v1' / m / 'unit.o') for m in ('c', 'cpp')))):
            try:
                record['post'][key] = digest(path.read_bytes())
            except OSError as post_error:
                record['post'][key] = 'unavailable: ' + str(post_error)
    return record


TARGET = '.text.tsl9_feature_state_records_provider_105c4'
BLOCK = b'''REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}'''
DECL = b'extern void tsl9_feature_state_records_provider_105c4(void);'


def split_compare(original, split):
    a_spans, b_spans = {}, {}
    a = {x['name']: x for x in alloc_sections(original, a_spans)}
    b = {x['name']: x for x in alloc_sections(split, b_spans)}
    missing, added = sorted(a.keys() - b.keys()), sorted(b.keys() - a.keys())
    changed = {}
    for name in sorted(a.keys() & b.keys()):
        fields = [f for f in ('addr', 'type', 'flags', 'size', 'align') if a[name][f] != b[name][f]]
        if a_spans[name] != b_spans[name]:
            fields.append('raw_bytes')
        if fields:
            changed[name] = fields
    target_ok = TARGET in a and a[TARGET]['type'] == 1 and a[TARGET]['size'] > 0 and len(a_spans[TARGET]) == a[TARGET]['size']
    return {'original': list(a.values()), 'split': list(b.values()), 'missing': missing, 'added': added, 'changed': changed, 'target_original_bytes_hex': bytes(a_spans[TARGET]).hex() if target_ok else None, 'equal': target_ok and missing == [TARGET] and not added and not changed}


def mutate_non_target(data, change_flags=False):
    inventory = alloc_sections(data)
    name = next(x['name'] for x in inventory if x['name'] != TARGET and x['type'] == 1 and x['size'] > 0)
    fields = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    off, count, names_index = fields[6], fields[12], fields[13]
    headers = [struct.unpack_from('<10I', data, off + i * 40) for i in range(count)]
    names = headers[names_index]
    table = data[names[4]:names[4] + names[5]]
    index = next(i for i, h in enumerate(headers) if table[h[0]:].split(b'\0', 1)[0].decode('ascii') == name)
    mutated = bytearray(data)
    if change_flags:
        struct.pack_into('<I', mutated, off + index * 40 + 8, headers[index][2] ^ 1)
    else:
        mutated[headers[index][4]] ^= 1
    return name, mutated


SYMBOL = 'tsl9_feature_state_records_provider_105c4'
EXPECTED_REFS = [('.text.tsl9_feature_external_10944', 8, 23, 0),
                 ('.text.tsl9_feature_state_records_block_10bde', 6, 23, 0)]


def split_source(source):
    require(source.count(BLOCK) == 1, 'exact raw block mismatch')
    prefix, suffix = source.split(BLOCK)
    return prefix + DECL + suffix, len(prefix)


def symbols(data):
    """Read all ELF32 symbols and relocation references, retaining duplicate entries."""
    alloc_sections(data)  # validate the ELF and section-table envelope
    f = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    off, count, ni = f[6], f[12], f[13]
    hs = [struct.unpack_from('<10I', data, off + 40*i) for i in range(count)]
    def contents(h):
        require(h[4] + h[5] <= len(data), 'section data out of bounds')
        return data[h[4]:h[4]+h[5]]
    def string(tab, pos):
        require(pos < len(tab), 'symbol string out of bounds')
        end = tab.find(b'\0', pos)
        require(end >= 0, 'unterminated symbol string')
        return tab[pos:end].decode('utf-8', 'strict')
    st = contents(hs[ni])
    names = [string(st, h[0]) for h in hs]
    indices = [i for i, h in enumerate(hs) if h[1] == 2]
    require(len(indices) == 1, 'expected one symtab')
    si = indices[0]
    h = hs[si]
    require(h[9] == 16 and h[5] % 16 == 0 and h[6] < count and hs[h[6]][1] == 3, 'invalid symtab')
    table, strings = contents(h), contents(hs[h[6]])
    require(strings and strings[0] == 0 and strings[-1] == 0, 'invalid strtab')
    require(h[7] <= len(table)//16, 'invalid symtab local boundary')
    result = []
    for i in range(len(table)//16):
        name, value, size, info, other, section = struct.unpack_from('<IIIBBH', table, i*16)
        require((info >> 4 == 0) == (i < h[7]), 'invalid symtab local boundary')
        require(section < count or section in (0xfff1, 0xfff2), 'invalid symbol section')
        sec = ('UND' if section == 0 else 'ABS' if section == 0xfff1 else 'COMMON' if section == 0xfff2 else names[section])
        result.append((string(strings, name), info >> 4, info & 15, other & 3, sec, value, size, other, section))
    refs = []
    for rh in hs:
        if rh[1] not in (4, 9):
            continue
        width = 12 if rh[1] == 4 else 8
        require(rh[9] == width and rh[5] % width == 0 and rh[6] == si and 0 < rh[7] < count, 'invalid relocation table')
        raw = contents(rh)
        for pos in range(0, len(raw), width):
            r_offset, info = struct.unpack_from('<II', raw, pos)
            index = info >> 8
            require(index < len(result), 'relocation symbol out of bounds')
            if result[index][0] == SYMBOL:
                refs.append((names[rh[7]], r_offset, info & 255, struct.unpack_from('<i', raw, pos+8)[0] if width == 12 else None))
    return result, sorted(refs)


def compare_symbols(original, split):
    from collections import Counter
    a, ar = symbols(original)
    b, br = symbols(split)
    at = [s[:7] for s in a if s[0] == SYMBOL]
    bt = [s[:7] for s in b if s[0] == SYMBOL]
    require(at == [(SYMBOL, 1, 2, 0, TARGET, 0, 12)], 'original target symbol mismatch')
    require(bt == [(SYMBOL, 1, 0, 0, 'UND', 0, 0)], 'split target symbol mismatch')
    # Any other definition at the target's address is an alias, including locals.
    require(not any(s[0] and s[0] != SYMBOL and s[4] == TARGET and s[5] == 0 for s in a), 'target alias detected')
    require(ar == EXPECTED_REFS and br == EXPECTED_REFS, 'target references mismatch')
    ac = Counter(s[:7] for s in a if s[0] != SYMBOL)
    bc = Counter(s[:7] for s in b if s[0] != SYMBOL)
    raw_a, raw_b = Counter(a), Counter(b)
    def differences(counter):
        return [{'symbol': list(symbol), 'count': n} for symbol, n in sorted(counter.items())]
    return {'original_target': at, 'split_target': bt, 'original_references': ar, 'split_references': br, 'non_target_original_count': sum(ac.values()), 'non_target_split_count': sum(bc.values()), 'non_target_equal': ac == bc, 'original_only': differences(ac - bc), 'split_only': differences(bc - ac), 'raw_original_only': differences(raw_a - raw_b), 'raw_split_only': differences(raw_b - raw_a), 'target_definition_delta': -1, 'target_undefined_delta': 1}


TSEC = '.text.' + SYMBOL
A = '.text.tsl9_feature_external_10944'
B = '.text.tsl9_feature_state_records_block_10bde'


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def parse(data, mode):
    need(mode in ('def', 'undef'), 'invalid mode')
    def unpack(fmt, off):
        need(0 <= off <= len(data) - struct.calcsize(fmt), 'out of bounds')
        return struct.unpack_from(fmt, data, off)
    def span(off, size):
        need(0 <= off <= len(data) and 0 <= size <= len(data) - off, 'out of bounds')
        return data[off:off + size]
    def string(table, off):
        need(off < len(table), 'string offset')
        end = table.find(b'\0', off)
        need(end >= 0 and end - off <= 1024, 'unterminated string')
        return table[off:end].decode('ascii')
    h = unpack('<16sHHIIIIIHHHHHH', 0)
    need(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:4] == (1, 243, 1), 'ELF identity')
    off, size, count, ni = h[6], h[11], h[12], h[13]
    need(h[8] == 52 and size == 40 and 0 < count <= 4096 and 0 < ni < count and off >= 52, 'section header')
    span(off, size * count)
    sections = [unpack('<10I', off + i * size) for i in range(count)]
    namesh = sections[ni]
    need(namesh[1] == 3 and namesh[5] <= 1048576, 'section strings')
    names = span(namesh[4], namesh[5])
    sn = [string(names, s[0]) for s in sections]
    need(sn[0] == '' and all(sn[1:]) and len(set(sn)) == len(sn), 'duplicate or empty section names')
    for s in sections:
        if s[1] != 8:
            span(s[4], s[5])
        need(s[1] != 9, 'unsupported SHT_REL')
    tables = [i for i, s in enumerate(sections) if s[1] == 2]
    need(len(tables) == 1, 'symbol table count')
    ti = tables[0]
    st = sections[ti]
    need(st[9] == 16 and st[5] % 16 == 0 and 0 < st[6] < count and sections[st[6]][1] == 3 and st[7] <= st[5] // 16, 'symbol table')
    strings = span(sections[st[6]][4], sections[st[6]][5])
    symbols = []
    for i, p in enumerate(range(st[4], st[4] + st[5], 16)):
        name, value, sz, info, other, shndx = unpack('<IIIBBH', p)
        need(shndx < count or shndx in (0xfff1, 0xfff2), 'symbol section index')
        need((info >> 4 == 0) == (i < st[7]), 'symbol local boundary: index %d st_info 0x%02x boundary %d' % (i, info, st[7]))
        kind = ('UND', None) if shndx == 0 else ('ABS', None) if shndx == 0xfff1 else ('COMMON', None) if shndx == 0xfff2 else ('section', sn[shndx])
        symbols.append(dict(name=string(strings, name), st_name=name, st_value=value, st_size=sz, st_info=info, st_other=other, st_shndx=shndx, index=i, value=value, size=sz, binding=info >> 4, type=info & 15, visibility=other & 3, other=other, section_index=shndx, kind=kind, entry_offset=p))
    matches = [i for i, s in enumerate(symbols) if s['name'] == SYMBOL]
    target = matches[0] if len(matches) == 1 else None
    ts = symbols[target] if target is not None else None
    caller_bytes = {}
    for name, hi, lo, reg, expected_hi, expected_lo in (
        (A, 8, 12, 10, bytes.fromhex('17050000'), bytes.fromhex('13050500')),
        (B, 6, 10, 13, bytes.fromhex('97060000'), bytes.fromhex('93860600')),
    ):
        if name in sn:
            sec = sections[sn.index(name)]
            if sec[1] != 8:
                caller_bytes[name] = span(sec[4], sec[5])
    relocs = []
    all_relocs = []
    for i, s in enumerate(sections):
        if s[1] != 4:
            continue
        need(s[6] == ti and 0 < s[7] < count and s[9] == 12 and s[5] % 12 == 0, 'RELA structure')
        for p in range(s[4], s[4] + s[5], 12):
            roff, info, addend = unpack('<IIi', p)
            index, typ = info >> 8, info & 255
            width = 2 if typ in (44, 45) else 4 if typ in (16, 17, 23, 24) else None
            need(index < len(symbols) and roff < sections[s[7]][5] and
                 (width is None or width <= sections[s[7]][5] - roff), 'RELA bounds')
            sym = symbols[index]
            target_sec = sections[s[7]]
            def section_record(idx):
                return dict(zip(('sh_name', 'sh_type', 'sh_flags', 'sh_addr', 'sh_offset', 'sh_size', 'sh_link', 'sh_info', 'sh_addralign', 'sh_entsize'), sections[idx]), index=idx, name=sn[idx], header_offset=off + idx * size)
            all_relocs.append({'width': width, 'width_validated': width is not None, 'canonical': [sn[s[7]], target_sec[1], target_sec[2], roff, typ, addend, sym['name'], sym['binding'], sym['type'], sym['other'], list(sym['kind']), sym['value'], target_sec[3], target_sec[5], target_sec[8], target_sec[9], sym['size']], 'raw': {'origin_section': section_record(s[7]), 'relocation_section': section_record(i), 'relocation': {'index': (p - s[4]) // 12, 'entry_offset': p, 'r_offset': roff, 'r_info': info, 'r_addend': addend}, 'symbol': {k: sym[k] for k in ('index', 'entry_offset', 'st_name', 'st_value', 'st_size', 'st_info', 'st_other', 'st_shndx')}}, 'provenance': {'rela_section': sn[i], 'rela_section_index': i, 'entry_offset': p, 'symbol_index': index, 'target_section_index': s[7], 'symbol_entry_offset': sym['entry_offset'], 'symbol_section_index': sym['section_index']}})
            if sn[s[7]] not in (A, B):
                continue
            canonical = (sn[s[7]], roff, typ, addend, sym['name'], sym['binding'], sym['type'], sym['visibility'], sym['other'], (*sym['kind'], sym['value']))
            relocs.append(dict(canonical=canonical, entry_offset=p, symbol_index=index))
    return dict(target=ts, target_index=target, relocs=relocs, all_relocs=all_relocs, symbols=symbols, sections=sections, section_names=sn, section_offset=off, caller_bytes=caller_bytes)


# Independently transcribed from build/native-v1/c/read.log disassembly and symbol table.
EXPECTED_DEF = [
    (A, 8, 23, 0, SYMBOL, 1, 2, 0, 0, ('section', TSEC, 0)),
    (A, 12, 24, 0, '.Lfeature_state_records_literal_1094c', 0, 0, 0, 0, ('section', A, 8)),
    (A, 18, 17, 0, 'tsl9_feature_external_1083c', 1, 0, 0, 0, ('UND', None, 0)),
    (B, 6, 23, 0, SYMBOL, 1, 2, 0, 0, ('section', TSEC, 0)),
    (B, 10, 24, 0, '.Lfeature_state_records_literal_10be4', 0, 0, 0, 0, ('section', B, 6)),
    (B, 24, 45, 0, 'tsl9_feature_state_records_block_10bbe', 1, 2, 0, 0, ('section', '.text.tsl9_feature_state_records_block_10bbe', 0)),
]
EXPECTED_UNDEF = [
    (A, 8, 23, 0, SYMBOL, 1, 0, 0, 0, ('UND', None, 0)),
    (A, 12, 24, 0, '.Lfeature_state_records_literal_1094c', 0, 0, 0, 0, ('section', A, 8)),
    (A, 18, 17, 0, 'tsl9_feature_external_1083c', 1, 0, 0, 0, ('UND', None, 0)),
    (B, 6, 23, 0, SYMBOL, 1, 0, 0, 0, ('UND', None, 0)),
    (B, 10, 24, 0, '.Lfeature_state_records_literal_10be4', 0, 0, 0, 0, ('section', B, 6)),
    (B, 24, 45, 0, 'tsl9_feature_state_records_block_10bbe', 1, 2, 0, 0, ('section', '.text.tsl9_feature_state_records_block_10bbe', 0)),
]


def validate_caller(result, mode):
    ts = result['target']
    need(ts is not None, 'missing or duplicate target symbol')
    need((ts['binding'], ts['type'], ts['visibility'], ts['other'], ts['value'], ts['size']) == ((1, 2, 0, 0, 0, 12) if mode == 'def' else (1, 0, 0, 0, 0, 0)), 'target symbol mismatch')
    if mode == 'def':
        need(ts['kind'] == ('section', TSEC), 'target section mismatch')
        sec = result['sections'][ts['section_index']]
        need(sec[1] == 1 and sec[2] == 6 and ts['size'] <= sec[5], 'target section structure')
    else:
        need(ts['section_index'] == 0, 'target section mismatch')
    for name, hi, lo, expected_hi, expected_lo in (
        (A, 8, 12, '17050000', '13050500'),
        (B, 6, 10, '97060000', '93860600'),
    ):
        need(name in result['section_names'], 'missing caller section')
        sec = result['sections'][result['section_names'].index(name)]
        need(sec[1] == 1 and sec[2] & 6 == 6, 'caller section structure')
        raw = result['caller_bytes'][name]
        need(len(raw) >= lo + 4, 'caller instruction bounds')
        need(raw[hi:hi + 4].hex() == expected_hi and raw[lo:lo + 4].hex() == expected_lo, 'caller instruction mismatch')
    need([r['canonical'] for r in result['relocs']] == (EXPECTED_DEF if mode == 'def' else EXPECTED_UNDEF), 'caller relocation mismatch')


def check(data, mode):
    result = parse(data, mode)
    validate_caller(result, mode)
    return result


def compare(definition, undefined):
    need(definition is not None and undefined is not None, 'paired objects required')
    a, b = parse(definition, 'def'), parse(undefined, 'undef')
    validate_caller(a, 'def')
    validate_caller(b, 'undef')
    need(a['caller_bytes'] == b['caller_bytes'], 'caller bytes mismatch')
    return {'definition': [r['canonical'] for r in a['relocs']], 'undefined': [r['canonical'] for r in b['relocs']], 'caller_raw_bytes_hex': {name: raw.hex() for name, raw in a['caller_bytes'].items()}, 'target_delta': 'defined FUNC size 12 -> undefined NOTYPE size 0'}



def caller_mutations(data, mode):
    parsed = check(data, mode)
    outcomes = []
    for section in (A, B):
        for typ in (23, 24):
            reloc = next(r for r in parsed['relocs'] if r['canonical'][0] == section and r['canonical'][2] == typ)
            pos = reloc['entry_offset']
            sec = parsed['sections'][parsed['section_names'].index(section)]
            for kind in ('type', 'offset', 'symbol_index', 'addend', 'instruction') + (('anchor_other',) if typ == 24 else ()):
                mutated = bytearray(data)
                if kind == 'type':
                    mutated[pos + 4] = 0
                elif kind == 'offset':
                    struct.pack_into('<I', mutated, pos, reloc['canonical'][1] + 2)
                elif kind == 'symbol_index':
                    struct.pack_into('<I', mutated, pos + 4, typ)
                elif kind == 'addend':
                    struct.pack_into('<i', mutated, pos + 8, 1)
                elif kind == 'anchor_other':
                    mutated[parsed['symbols'][reloc['symbol_index']]['entry_offset'] + 13] = 4
                else:
                    mutated[sec[4] + reloc['canonical'][1]] ^= 1
                expected = 'caller instruction mismatch' if kind == 'instruction' else 'caller relocation mismatch'
                try:
                    check(bytes(mutated), mode)
                except ValueError as error:
                    require(str(error) == expected, 'unexpected mutation rejection: ' + str(error))
                else:
                    raise ValueError('mutation accepted: ' + kind)
                outcomes.append({'section': section, 'relocation_type': typ, 'mutation': kind, 'rejection': expected})
    for section, typ in ((A, 24), (A, 17), (B, 24), (B, 45)):
        reloc = next(r for r in parsed['relocs'] if r['canonical'][0] == section and r['canonical'][2] == typ)
        mutated = bytearray(data)
        pos = parsed['symbols'][reloc['symbol_index']]['entry_offset'] + 12
        mutated[pos] = (mutated[pos] & 0xf0) | ((mutated[pos] + 1) & 0x0f)
        try:
            check(bytes(mutated), mode)
        except ValueError as error:
            require(str(error) == 'caller relocation mismatch', 'unexpected mutation rejection: ' + str(error))
        else:
            raise ValueError('symbol type mutation accepted')
        outcomes.append({'section': section, 'relocation_type': typ, 'mutation': 'symbol_type', 'rejection': 'caller relocation mismatch'})
    mutated = bytearray(data)
    pos = parsed['target']['entry_offset'] + 12
    mutated[pos] = (mutated[pos] & 0xf0) | ((mutated[pos] + 1) & 0x0f)
    try:
        check(bytes(mutated), mode)
    except ValueError as error:
        require(str(error) == 'target symbol mismatch', 'unexpected mutation rejection: ' + str(error))
    else:
        raise ValueError('target symbol type mutation accepted')
    outcomes.append({'mutation': 'target_symbol_type', 'rejection': 'target symbol mismatch'})
    return outcomes


def raw_relocation_observation(original, split):
    from collections import Counter
    a = parse(original, 'def')['all_relocs']
    b = parse(split, 'undef')['all_relocs']
    def counts(entries, key):
        return Counter(json.dumps(x[key], sort_keys=True, separators=(',', ':')) for x in entries)
    def delta(c):
        return [{'record': json.loads(k), 'count': v} for k, v in sorted(c.items())]
    ac, bc = counts(a, 'raw'), counts(b, 'raw')
    semantic_a, semantic_b = counts(a, 'canonical'), counts(b, 'canonical')
    return {'original': a, 'split': b, 'raw_original_only': delta(ac - bc), 'raw_split_only': delta(bc - ac), 'raw_equal': ac == bc, 'semantic_summary': {'fields': 'canonical (index/layout omitted; not a proof of semantic equivalence)', 'original_only': delta(semantic_a - semantic_b), 'split_only': delta(semantic_b - semantic_a), 'equal': semantic_a == semantic_b}}


def raw_symtab_observation(original, split):
    from collections import Counter
    # Decode raw entries independently of the classifier's symbol records.
    def inventory(data, mode):
        parse(data, mode)  # Validate the ELF envelope before the independent walk.
        h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
        sections = [struct.unpack_from('<10I', data, h[6] + i * h[11]) for i in range(h[12])]
        def contents(s):
            return data[s[4]:s[4] + s[5]]
        def string(table, offset):
            return table[offset:table.index(b'\0', offset)].decode('ascii')
        names = contents(sections[h[13]])
        st = next(s for s in sections if s[1] == 2)
        strings = contents(sections[st[6]])
        rows = []
        for index in range(st[5] // 16):
            pos = st[4] + 16 * index
            name, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', data, pos)
            kind = (('UND', None) if shndx == 0 else ('ABS', None) if shndx == 0xfff1 else
                    ('COMMON', None) if shndx == 0xfff2 else ('section', string(names, sections[shndx][0])))
            rows.append(dict(index=index, entry_offset=pos, name=string(strings, name), st_name=name,
                             st_value=value, st_size=size, st_info=info, st_other=other, st_shndx=shndx, kind=kind))
        return rows
    a, b = inventory(original, 'def'), inventory(split, 'undef')
    def counts(entries):
        return Counter(json.dumps({k: v for k, v in s.items() if k != 'index'}, sort_keys=True) for s in entries)
    ac, bc = counts(a), counts(b)
    def delta(counts):
        return [{'record': json.loads(symbol), 'count': count} for symbol, count in sorted(counts.items())]
    return {'original': a, 'split': b, 'difference_basis': 'all fields except symbol table index; no filtering',
            'original_only': delta(ac - bc), 'split_only': delta(bc - ac)}


def classify_symbols(original, split):
    """Account for every entry; layout differences are reported, never discarded."""
    from collections import defaultdict
    pa, pb = parse(original, 'def'), parse(split, 'undef')
    a, b = pa['symbols'], pb['symbols']
    section_comparison = {}
    section_maps = []
    for parsed, data in ((pa, original), (pb, split)):
        section_maps.append({name: (s[1], s[2], s[3], s[5], s[8],
                                    None if s[1] == 8 else data[s[4]:s[4] + s[5]])
                             for name, s in zip(parsed['section_names'][1:], parsed['sections'][1:])})
    fields = ('type', 'flags', 'addr', 'size', 'alignment', 'raw contents')
    for name in sorted(section_maps[0].keys() | section_maps[1].keys()):
        if name not in section_maps[0] or name not in section_maps[1]:
            section_comparison[name] = ['absent in ' + ('original' if name not in section_maps[0] else 'split')]
        else:
            section_comparison[name] = [field for field, x, y in zip(fields, section_maps[0][name], section_maps[1][name]) if x != y]
    raw_fields = ('index', 'entry_offset', 'name', 'st_name', 'st_value', 'st_size', 'st_info', 'st_other', 'st_shndx', 'kind')
    def raw(s):
        return {k: s[k] for k in raw_fields}
    def structural(s):
        return (s['kind'], s['binding'], s['type'], s['other'], s['value'], s['size'])
    def mapping_name(s):
        return bool(re.fullmatch(r'\$[xd](?:\.\d+)?', s['name']))
    def mapping(s):
        # A name alone is not sufficient evidence to suppress a symbol delta.
        return (mapping_name(s) and s['binding'] == 0 and s['type'] == 0
                and s['other'] == 0 and s['size'] == 0 and s['value'] == 0
                and s['kind'][0] == 'section')
    groups = {'target': [], 'file': [], 'mapping': [], 'other': [], 'unclassified': []}
    used = [set(), set()]
    def pair(category, x, y):
        used[0].add(x['index']); used[1].add(y['index'])
        left, right = raw(x), raw(y)
        groups[category].append({'original': left, 'split': right,
                                 'differences': {k: [left[k], right[k]] for k in raw_fields if left[k] != right[k]}})
    targets = [[s for s in entries if s['name'] == SYMBOL] for entries in (a, b)]
    if len(targets[0]) == len(targets[1]) == 1:
        x, y = targets[0][0], targets[1][0]
        if structural(x) == (('section', TSEC), 1, 2, 0, 0, 12) and structural(y) == (('UND', None), 1, 0, 0, 0, 0):
            pair('target', x, y)
    files = [[s for s in entries if s['type'] == 4] for entries in (a, b)]
    if len(files[0]) == len(files[1]) == 1:
        x, y = files[0][0], files[1][0]
        if x['name'] == 'original.c' and y['name'] == 'split.c' and structural(x) == structural(y) == (('ABS', None), 0, 4, 0, 0, 0):
            pair('file', x, y)
    for category in ('mapping', 'other'):
        indexes = []
        for side, entries in enumerate((a, b)):
            index = defaultdict(list)
            for s in entries:
                if s['index'] in used[side] or s['name'] == SYMBOL or s['type'] == 4:
                    continue
                if s['kind'][0] == 'section' and section_comparison[s['kind'][1]]:
                    continue
                if category == 'mapping':
                    # Relocation and section cross-references have not been proven equivalent.
                    continue
                if category == 'other' and mapping_name(s):
                    continue
                key = structural(s) if category == 'mapping' else (s['name'], structural(s))
                index[key].append(s)
            indexes.append(index)
        for key in indexes[0].keys() & indexes[1].keys():
            x, y = indexes[0][key], indexes[1][key]
            if len(x) == len(y) == 1 and (category != 'mapping' or x[0]['name'].split('.')[0] == y[0]['name'].split('.')[0]):
                pair(category, x[0], y[0])
    for side, entries in enumerate((a, b)):
        for s in entries:
            if s['index'] not in used[side]:
                differences = section_comparison.get(s['kind'][1], []) if s['kind'][0] == 'section' else []
                reason = ('mapping symbol has special section index' if mapping_name(s) and s['binding'] == 0 and s['type'] == 0 and s['kind'][0] != 'section' else
                          ('section differs: ' + ', '.join(differences)) if differences else 'no unique compatible pair')
                groups['unclassified'].append({'side': ('original', 'split')[side], 'entry': raw(s), 'reason': reason})
    for key in ('target', 'file', 'mapping', 'other'):
        groups[key].sort(key=lambda x: x['original']['index'])
    independent = raw_symtab_observation(original, split)
    for side, entries in zip(('original', 'split'), (a, b)):
        rows = [row[side] for category in ('target', 'file', 'mapping', 'other') for row in groups[category]]
        rows += [row['entry'] for row in groups['unclassified'] if row['side'] == side]
        inventory = {s['index']: s for s in independent[side]}
        need(len(inventory) == len(independent[side]), 'duplicate raw symbol index: ' + side)
        need(len(rows) == len(inventory) and len({row['index'] for row in rows}) == len(rows)
             and all(inventory.get(row['index']) == row for row in rows), 'symbol accounting mismatch: ' + side)
    section_inventory = {side: {name: dict(zip(fields, (*values[:5], None if values[5] is None else values[5].hex())))
                                for name, values in sections.items()}
                         for side, sections in zip(('original', 'split'), section_maps)}
    return {'groups': groups, 'section_comparison': section_comparison, 'section_inventory': section_inventory, 'counts': {'original': len(a), 'split': len(b)},
            'accounted': [sum(len(groups[k]) for k in ('target', 'file', 'mapping', 'other')) + sum(x['side'] == side for x in groups['unclassified']) for side in ('original', 'split')],
            'proof_complete': False}


def target_alias_observation(original, split):
    """Strict, independent local observation; never relaxes the existing guard."""
    observations = {}
    parsed = [(side, data, parse(data, mode)) for side, data, mode in
              (('original', original, 'def'), ('split', split, 'undef'))]
    errors = []
    for side, data, p in parsed:
        def guard(ok, message):
            if not ok:
                errors.append(side + ': ' + message)
        indices = [i for i, name in enumerate(p['section_names']) if name == TSEC]
        guard(len(indices) == (1 if side == 'original' else 0), 'target section presence')
        target_index = indices[0] if indices else None
        target_symbols = [s for s in p['symbols'] if s['name'] == SYMBOL]
        guard(len(target_symbols) == 1, 'target symbol count')
        target = target_symbols[0] if len(target_symbols) == 1 else None
        expected = (0x12, 0, 12, 0, target_index) if side == 'original' else (0x10, 0, 0, 0, 0)
        if target:
            guard((target['st_info'], target['st_other'], target['st_size'], target['st_value'], target['st_shndx']) == expected, 'target symbol fields')
        sec = p['sections'][target_index] if target_index is not None else None
        raw = data[sec[4]:sec[4] + sec[5]] if sec is not None and sec[1] != 8 else None
        if side == 'original':
            guard(sec is not None and sec[1] == 1 and sec[2] == 6 and sec[5] == 12 and sec[8] >= 2 and sec[8] & (sec[8] - 1) == 0, 'target section structure')
        members = [s for s in p['symbols'] if target_index is not None and s['st_shndx'] == target_index]
        address = [s for s in members if target and s['st_value'] == target['st_value']]
        if side == 'original':
            others = [s for s in members if target is None or s['index'] != target['index']]
            for s in others:
                guard(bool(re.fullmatch(r'\$x\.[0-9]+', s['name'])), 'non-mapping target section member')
                guard(s['st_info'] == 0, 'mapping st_info')
                guard(s['st_other'] == 0, 'mapping st_other')
                guard(s['st_size'] == 0, 'mapping st_size')
                guard(s['st_value'] == 0, 'mapping st_value')
            guard(len(others) == 1, 'mapping count')
        def row(s):
            return {'symbol': {k: s[k] for k in ('index', 'name', 'st_name', 'st_info', 'st_other', 'st_size', 'st_shndx', 'st_value', 'entry_offset')},
                    'relocations': [r['raw'] for r in p['all_relocs'] if r['provenance']['symbol_index'] == s['index']]}
        incoming = [r for r in p['all_relocs'] if r['provenance']['symbol_index'] in {s['index'] for s in members} or (target and r['provenance']['symbol_index'] == target['index'])]
        refs = sorted((r['canonical'][0], r['canonical'][3], r['canonical'][4], r['canonical'][5]) for r in incoming if target and r['provenance']['symbol_index'] == target['index'])
        guard(refs == EXPECTED_REFS and all(target and r['provenance']['symbol_index'] == target['index'] for r in incoming), 'target incoming relocations')
        schema = dict(zip(('sh_name', 'sh_type', 'sh_flags', 'sh_addr', 'sh_offset', 'sh_size', 'sh_link', 'sh_info', 'sh_addralign', 'sh_entsize'), sec)) if sec else None
        observations[side] = {'target_section_index': target_index, 'target_section': schema,
                              'target_raw_hex': raw.hex() if raw is not None else None,
                              'target_raw_sha256': digest(raw) if raw is not None else None,
                              'target': row(target) if target else None,
                              'target_section_members': [row(s) for s in members],
                              'target_address_symbols': [row(s) for s in address], 'incoming_relocations': incoming}
    return {'status': 'guard_failed' if errors else 'passed', 'passed': not errors, 'errors': errors, 'scope': 'local target alias classification only', **observations}


def target_alias_mutations(original, split):
    p = parse(original, 'def')
    target = p['target']
    mapping = next(s for s in p['symbols'] if s['st_shndx'] == target['st_shndx'] and s['index'] != target['index'])
    local = next(s for s in p['symbols'] if s['binding'] == 0 and s['index'] not in (0, mapping['index']) and s['name'] and s['st_shndx'] != target['st_shndx'])
    global_symbol = next(s for s in p['symbols'] if s['binding'] == 1 and s['index'] != target['index'])
    cases = []
    def test(label, mutate, expected, on_split=False):
        data = bytearray(split if on_split else original)
        mutate(data)
        result = target_alias_observation(original if on_split else bytes(data), bytes(data) if on_split else split)
        need(bytes(data) != (split if on_split else original), label + ': mutation changed no bytes')
        expected_errors = [expected] if isinstance(expected, str) else expected
        need(result['errors'] == expected_errors, label + ': unexpected rejection: ' + repr(result['errors']))
        inventory = raw_symtab_observation(original if on_split else bytes(data), bytes(data) if on_split else split)
        cases.append({'mutation': label, 'expected_errors': expected_errors, 'actual': result,
                      'mutated_sha256': digest(data), 'raw_symtab': inventory})
    pos = mapping['entry_offset']
    for label, offset, fmt, value, reason in (
        ('named_alias', 0, '<I', local['st_name'], 'non-mapping target section member'),
        ('mapping_type', 12, '<B', 1, 'mapping st_info'),
        ('mapping_other', 13, '<B', 4, 'mapping st_other'),
        ('mapping_size', 8, '<I', 1, 'mapping st_size'),
        ('mapping_value', 4, '<I', 1, 'mapping st_value'),
    ):
        test(label, lambda d, o=offset, f=fmt, v=value: struct.pack_into(f, d, pos + o, v), 'original: ' + reason)
    def duplicate(d):
        d[local['entry_offset']:local['entry_offset'] + 16] = d[pos:pos + 16]
    test('duplicate_mapping', duplicate, 'original: mapping count')
    def wrong_binding(d):
        d[global_symbol['entry_offset']:global_symbol['entry_offset'] + 16] = d[pos:pos + 16]
        d[global_symbol['entry_offset'] + 12] = 0x10
    test('mapping_binding', wrong_binding, ['original: mapping st_info', 'original: mapping count', 'original: target incoming relocations'])
    def extra_member(d):
        struct.pack_into('<H', d, local['entry_offset'] + 14, target['st_shndx'])
    test('extra_named_member', extra_member, ['original: non-mapping target section member', 'original: mapping st_info', 'original: mapping count'])
    secpos = p['section_offset'] + target['st_shndx'] * 40
    for label, offset, value in (('section_flags', 8, 7), ('section_type', 4, 8), ('section_size', 20, 11)):
        test(label, lambda d, o=offset, v=value: struct.pack_into('<I', d, secpos + o, v),
             'original: target section structure')
    incoming = next(r for r in p['all_relocs'] if r['provenance']['symbol_index'] == target['index'])
    def repoint(d):
        pos = incoming['provenance']['entry_offset'] + 4
        info = struct.unpack_from('<I', d, pos)[0]
        struct.pack_into('<I', d, pos, (mapping['index'] << 8) | (info & 255))
    test('repoint_to_mapping', repoint, 'original: target incoming relocations')
    return cases


PRIOR_LOG_HASHES = {'c': '1117a0396e576242207418734a92d99d456b0f00724a57605a111dabcd673fcd', 'cpp': '846b0f9d06fc60c20cc2fd42bda598681231838a757fa2f47179e2d76b0f9aaa'}


def prior_relocation_counts(snapshots):
    # Parse the same pinned bytes included in the pre/post input inventory.
    maps = []
    for mode, wanted in PRIOR_LOG_HASHES.items():
        log = snapshots['prior_log_' + mode]
        require(digest(log) == wanted, 'prior observation hash mismatch: ' + mode)
        rows = re.findall(rb'^\s*\d+ (\.rela\S+)\s+([0-9a-f]{8}) ', log, re.M)
        counts = {name.decode('ascii'): int(size, 16) // 12 for name, size in rows}
        require(len(counts) == len(rows) and all(int(size, 16) % 12 == 0 for _, size in rows) and sum(counts.values()) == 115, 'prior relocation counts invalid')
        maps.append(counts)
    require(maps[0] == maps[1], 'prior C/C++ relocation counts differ')
    return maps[0]


def symbol_and_caller_checks(original, split):
    try:
        symbols_result = compare_symbols(original, split)
    except ValueError as error:
        symbol_guard = {'status': 'failed', 'passed': False, 'error': str(error)}
        symbols_result = None
    else:
        symbol_guard = {'status': 'unresolved', 'passed': False, 'error': 'alias classification and symbol equivalence are unresolved'}
    try:
        caller = {'status': 'passed', 'passed': True, 'comparison': compare(original, split),
                  'mutations': {variant: caller_mutations(data, state) for variant, data, state in
                                (('original', original, 'def'), ('split', split, 'undef'))}}
    except ValueError as error:
        caller = {'status': 'failed', 'passed': False, 'error': str(error)}
    return symbol_guard, symbols_result, caller


def relocation_alias_gap(data, mode):
    """Inventory every relocation without asserting cross-object equivalence."""
    p = parse(data, mode)
    errors, incoming, other, unknown = [], [], [], []
    target = p['target']
    sections = p['sections']
    target_indices = [i for i, n in enumerate(p['section_names']) if n == TSEC]
    target_section = target_indices[0] if len(target_indices) == 1 else None
    expected = (0x12, 0, 0, 12, target_section) if mode == 'def' else (0x10, 0, 0, 0, 0)
    if target is None or (target['st_info'], target['st_other'], target['st_value'], target['st_size'], target['st_shndx']) != expected:
        errors.append('target definition fields mismatch')
    if mode == 'def' and (target_section is None or sections[target_section][5] != 12):
        errors.append('target section size mismatch')
    members = [s for s in p['symbols'] if target_section is not None and s['st_shndx'] == target_section]
    mappings = [s for s in members if re.fullmatch(r'\$[xd](?:\.\d+)?', s['name'])]
    for s in members:
        if target and s['index'] == target['index']:
            continue
        if s not in mappings:
            errors.append('target alias symbol index %d: %s' % (s['index'], s['name']))
        elif (s['st_info'], s['st_other'], s['st_value'], s['st_size']) != (0, 0, 0, 0):
            errors.append('target mapping fields mismatch symbol index %d' % s['index'])
    for r in p['all_relocs']:
        s = p['symbols'][r['provenance']['symbol_index']]
        si = s['st_shndx']
        symbol_section = (dict(zip(('sh_name', 'sh_type', 'sh_flags', 'sh_addr', 'sh_offset', 'sh_size', 'sh_link', 'sh_info', 'sh_addralign', 'sh_entsize'), sections[si]), index=si, name=p['section_names'][si]) if 0 < si < len(sections) else None)
        entry = {'relocation': r, 'complete_symbol': s, 'symbol_section': symbol_section}
        if (target and s['index'] == target['index']) or (target_section is not None and s['st_shndx'] == target_section):
            incoming.append(entry)
            if not target or s['index'] != target['index']:
                errors.append('incoming target alias symbol index %d at %s+%d' % (s['index'], r['canonical'][0], r['canonical'][3]))
            if r['canonical'][5] != 0 or s['st_value'] != 0:
                errors.append('unsupported target offset symbol index %d addend %d value %d' % (s['index'], r['canonical'][5], s['st_value']))
        elif r['width'] is None:
            unknown.append(entry)
        else:
            other.append(entry)
    refs = sorted((e['relocation']['canonical'][0], e['relocation']['canonical'][3], e['relocation']['canonical'][4], e['relocation']['canonical'][5]) for e in incoming if target and e['complete_symbol']['index'] == target['index'])
    if refs != EXPECTED_REFS:
        errors.append('target incoming relocation set mismatch')
    return {'status': 'unapproved', 'passed': False, 'errors': errors, 'target': target,
            'target_section_members': members, 'incoming': incoming, 'other': other, 'unknown_unmatched': unknown,
            'total': len(p['all_relocs']), 'accounted': len(incoming) + len(other) + len(unknown)}


def relocation_gap_mutations(data, mode):
    p = parse(data, mode)
    target = p['target']
    incoming = next(r for r in p['all_relocs'] if r['provenance']['symbol_index'] == target['index'])
    cases = []
    def test(name, mutated, expected):
        need(mutated != data, name + ': unchanged')
        try:
            result = relocation_alias_gap(bytes(mutated), mode)
            errors = result['errors']
        except ValueError as exc:
            result, errors = None, [str(exc)]
        need(errors == expected, name + ': unexpected errors: ' + repr(errors))
        cases.append({'mutation': name, 'sha256': digest(mutated), 'expected_error': expected, 'errors': errors, 'observation': result})
    changed = bytearray(data)
    struct.pack_into('<i', changed, incoming['provenance']['entry_offset'] + 8, 1)
    test('unsupported_target_offset', changed, ['unsupported target offset symbol index %d addend 1 value 0' % target['index'], 'target incoming relocation set mismatch'])
    # Append an actual RELA entry, relocating the table rather than overwriting an existing reference.
    changed = bytearray(data)
    rh = incoming['raw']['relocation_section']
    start, size = rh['sh_offset'], rh['sh_size']
    table = bytes(changed[start:start + size])
    changed.extend(table + struct.pack('<IIi', incoming['canonical'][3], (target['index'] << 8) | incoming['canonical'][4], 0))
    struct.pack_into('<II', changed, rh['header_offset'] + 16, len(data), size + 12)
    test('extra_incoming_target', changed, ['target incoming relocation set mismatch'])
    if mode == 'def':
        mapping = next(s for s in p['symbols'] if s['st_shndx'] == target['st_shndx'] and s['index'] != target['index'])
        changed = bytearray(data)
        extra = next(r for r in p['all_relocs'] if r['provenance']['symbol_index'] != target['index'] and r['provenance']['symbol_index'] != mapping['index'] and r['canonical'][5] == 0)
        pos = extra['provenance']['entry_offset'] + 4
        info = struct.unpack_from('<I', changed, pos)[0]
        struct.pack_into('<I', changed, pos, (mapping['index'] << 8) | (info & 255))
        test('extra_incoming_mapping_alias', changed, ['incoming target alias symbol index %d at %s+%d' % (mapping['index'], extra['canonical'][0], extra['canonical'][3])])
        changed = bytearray(data)
        changed[mapping['entry_offset'] + 12] = 0x10
        test('mapping_binding', changed, ['symbol local boundary: index %d st_info 0x10 boundary %d' % (mapping['index'], next(s[7] for s in p['sections'] if s[1] == 2))])
    return cases


def run_split():
    record = {'passed': False, 'all_relocation_checks_passed': False, 'unresolved': 'unapproved: symbol equivalence and alias guard incomplete; raw inventory only, strict cross-object section/anchor mapping and exact local conversion not implemented', 'actual_split_caller_reloc_checks_passed': False, 'split_compile_succeeded': False, 'non_target_alloc_match': False, 'symbol_check': False, 'scope': 'partial raw relocation observation; no all-relocation equivalence, linking, execution or hardware equivalence', 'modes': {}}
    paths = {'source': SOURCE, 'baseline': BASELINE, 'header': HEADER, 'compiler': CLANG, 'receipt': RECEIPT, 'curated_manifest': CURATED,
             **{'prior_log_' + mode: ROOT / 'experiments/tsl9-feature-state-records/build/native-v1' / mode / 'read.log' for mode in PRIOR_LOG_HASHES}}
    snapshots = {}
    try:
        require(not any(os.environ.get(k) for k in BLOCKED_ENV), 'environment injection variable present')
        snapshots = {k: p.read_bytes() for k, p in paths.items()}
        record['pre'] = {k: digest(v) for k, v in snapshots.items()}
        require(record['pre'] == {'source': SRC_HASH, 'baseline': SRC_HASH, 'header': HEADER_HASH, 'compiler': CLANG_HASH, 'receipt': RECEIPT_HASH, 'curated_manifest': CURATED_HASH, **{'prior_log_' + mode: value for mode, value in PRIOR_LOG_HASHES.items()}} and snapshots['source'] == snapshots['baseline'], 'pinned input mismatch')
        receipt = json.loads(snapshots['receipt'])
        manifest = json.loads(snapshots['curated_manifest'])
        require([x['sha256'] for x in manifest['files'] if x.get('destination') == 'src/native/receive/feature_state_records.c'] == [SRC_HASH], 'curated entry mismatch')
        require(receipt['inputs']['${CLANG_RESOURCE}\\include\\stdint.h']['sha256'] == HEADER_HASH and receipt['inputs']['${LLVM_BIN}\\clang.exe']['sha256'] == CLANG_HASH, 'receipt tool mismatch')
        source = snapshots['source']
        split, offset = split_source(source)
        record['replacement'] = {'offset': offset, 'block_bytes': len(BLOCK), 'block_sha256': digest(BLOCK), 'split_sha256': digest(split)}
        comparisons = {}
        caller_results = {}
        raw_symtabs = {}
        classifications = {}
        aliases = {}
        expected_counts = prior_relocation_counts(snapshots)
        record['prior_relocation_section_counts'] = expected_counts
        with tempfile.TemporaryDirectory(prefix='tsl9-fresh-split-') as td:
            temp = Path(td).resolve()
            inc = temp / 'include'
            inc.mkdir()
            hdr = inc / 'stdint.h'
            hdr.write_bytes(snapshots['header'])
            sources = {'original': temp / 'original.c', 'split': temp / 'split.c'}
            for name, data in (('original', source), ('split', split)):
                sources[name].write_bytes(data)
            def check_temp():
                require(hdr.read_bytes() == snapshots['header'] and sources['original'].read_bytes() == source and sources['split'].read_bytes() == split, 'temporary inputs changed')
            check_temp()
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update({'TEMP': str(temp), 'TMP': str(temp), 'TMPDIR': str(temp)})
            for mode in ('c', 'cpp'):
                argv = receipt['modes'][mode]['commands'][0]['argv']
                require(argv[-9:-4] == ['-MD', '-MF', '${PROJECT_ROOT}\\experiments\\tsl9-feature-state-records\\build\\native-v1\\' + mode + '\\unit.d', '-MT', 'unit.o'] and argv[-4] == '-c' and argv[-2] == '-o', 'unexpected receipt operands')
                flags = argv[1:-9]
                details = record['modes'][mode] = {}
                objects = {}
                for variant, src in sources.items():
                    details[variant] = {}
                    for phase in ('preprocess', 'compile'):
                        dep = temp / (mode + '-' + variant + '-' + phase + '.d')
                        obj = temp / (mode + '-' + variant + '.o')
                        common = [str(CLANG.resolve()), *flags, '-nostdinc', '-isystem', str(inc)]
                        cmd = common + (['-E', '-H', '-dD'] if phase == 'preprocess' else []) + ['-MD', '-MF', str(dep), '-MT', 'unit.o'] + (['-c'] if phase == 'compile' else []) + [str(src)] + (['-o', str(obj)] if phase == 'compile' else [])
                        proc = subprocess.run(cmd, cwd=temp, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
                        stderr = proc.stderr.decode('utf-8', 'replace')
                        info = details[variant][phase] = {'argv': cmd, 'exit': proc.returncode, 'stderr': stderr, 'stdout_bytes': len(proc.stdout), 'stdout_sha256': digest(proc.stdout)}
                        if phase == 'compile':
                            info['stdout'] = proc.stdout.decode('utf-8', 'replace')
                        check_temp()
                        require(proc.returncode == 0, mode + ' ' + variant + ' ' + phase + ' failed: ' + stderr)
                        target, deps = parse_depfile(dep.read_text(encoding='utf-8'))
                        require(target == 'unit.o' and len(deps) == 2 and {canonical(p) for p in deps} == {canonical(src), canonical(hdr)}, 'unexpected dependencies: ' + repr(deps))
                        info['dependencies'] = deps
                        if phase == 'preprocess':
                            lines = stderr.splitlines()
                            require(len(lines) == 1 and lines[0].startswith('. ') and canonical(trace_path(lines[0][2:])) == canonical(hdr), 'unexpected include trace: ' + stderr)
                            text = proc.stdout.decode('utf-8')
                            markers = re.findall(r'^#\s+\d+\s+"([^"]+)"', text, re.M)
                            require(markers and all(x in ('<built-in>', '<command line>') or canonical(trace_path(x)) in {canonical(src), canonical(hdr)} for x in markers), 'foreign preprocessor marker')
                            require('#define __STDC_HOSTED__ 0' in text and '#define __riscv_xlen 32' in text and '#define UINT32_C' in text, 'unexpected preprocessing macros')
                        else:
                            objects[variant] = obj.read_bytes()
                            info['object_sha256'] = digest(objects[variant])
                comparisons[mode] = split_compare(objects['original'], objects['split'])
                details['comparison'] = comparisons[mode]
                details['raw_relocations'] = raw_relocation_observation(objects['original'], objects['split'])
                details['relocation_alias_gap'] = {variant: relocation_alias_gap(objects[variant], state) for variant, state in (('original', 'def'), ('split', 'undef'))}
                details['relocation_alias_gap_mutations'] = {variant: relocation_gap_mutations(objects[variant], state) for variant, state in (('original', 'def'), ('split', 'undef'))}
                raw_symtabs[mode] = raw_symtab_observation(objects['original'], objects['split'])
                classifications[mode] = classify_symbols(objects['original'], objects['split'])
                aliases[mode] = target_alias_observation(objects['original'], objects['split'])
                details['target_alias_mutations'] = target_alias_mutations(objects['original'], objects['split']) if aliases[mode]['passed'] else []
                from collections import Counter
                for variant in ('original', 'split'):
                    entries = details['raw_relocations'][variant]
                    counts = Counter(x['provenance']['rela_section'] for x in entries)
                    matches = counts == expected_counts and len(entries) == 115 and sum(counts.values()) == 115
                    details.setdefault('relocation_counts_match', {})[variant] = matches
                    if not matches:
                        details['relocation_alias_gap'][variant]['errors'].append('inventory_count_guard_failed')
                require(objects['original'] != objects['split'], 'paired objects must differ')
                guard, symbol_result, caller_results[mode] = symbol_and_caller_checks(objects['original'], objects['split'])
                details['symbol_guard'] = guard
                if symbol_result is not None:
                    details['legacy_symbol_comparison'] = symbol_result
                details['mutations'] = {}
                if comparisons[mode]['equal']:
                    for kind in ('raw_bytes', 'flags'):
                        name, mutated = mutate_non_target(objects['split'], kind == 'flags')
                        result = split_compare(objects['original'], mutated)
                        details['mutations'][kind] = {'section': name, 'missing': result['missing'], 'added': result['added'], 'changed': result['changed'], 'equal': result['equal']}
                        require(not result['equal'] and result['missing'] == [TARGET] and not result['added'] and result['changed'] == {name: [kind]}, 'mutation not detected exactly')
            check_temp()
        record['post'] = {k: digest(p.read_bytes()) for k, p in paths.items()}
        require(record['post'] == record['pre'], 'input changed during observation')
        # The observed guard is not an approved proof or a complete negative matrix.
        record['target_alias_status'] = 'unapproved'
        for mode in ('c', 'cpp'):
            record['modes'][mode]['target_alias_observation'] = {'status': 'unapproved', 'passed': False, 'raw_observation': aliases[mode]}
            record['modes'][mode]['raw_symtab'] = raw_symtabs[mode]
            record['modes'][mode]['symbol_classification'] = classifications[mode]
        record['actual_split_caller_reloc_checks_passed'] = all(x['passed'] for x in caller_results.values())
        failures = []
        for mode in ('c', 'cpp'):
            guard = record['modes'][mode]['symbol_guard']
            caller = caller_results[mode]
            if not guard['passed']:
                failures.append('symbol guard failed: ' + mode + ': ' + guard['error'])
            if not caller['passed']:
                failures.append('caller checks failed: ' + mode + ': ' + caller['error'])
        if failures:
            record['error'] = '; '.join(failures)
        for mode in ('c', 'cpp'):
            record['modes'][mode]['caller_relocations'] = caller_results[mode]
        record['split_compile_succeeded'] = True
        # No legacy comparison or alias exemption can establish symbol equivalence.
        record['symbol_check'] = False
        record['non_target_alloc_match'] = all(comparisons[mode]['equal'] for mode in ('c', 'cpp'))
        if not record['non_target_alloc_match'] and 'error' not in record:
            record['error'] = 'allocated sections differ'
        if not record['symbol_check'] and 'error' not in record:
            record['error'] = 'symbol checks failed'
    except Exception as exc:
        record['passed'] = False
        record['all_relocation_checks_passed'] = False
        record['actual_split_caller_reloc_checks_passed'] = False
        record['split_compile_succeeded'] = False
        record['non_target_alloc_match'] = False
        record['symbol_check'] = False
        record['modes'] = {}
        record['target_alias_status'] = 'unapproved'
        record.pop('replacement', None)
        record.pop('prior_relocation_section_counts', None)
        record['error'] = str(exc)
        record['post'] = {}
        for k, p in paths.items():
            try:
                record['post'][k] = digest(p.read_bytes())
            except OSError as error:
                record['post'][k] = 'unavailable: ' + str(error)
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.parse_args()
    record = run_split()
    print(json.dumps(record, indent=2))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
