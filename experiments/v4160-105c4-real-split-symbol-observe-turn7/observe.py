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


def conventional_symbol(s):
    # The reference objects contain exactly one such target mapping and no
    # target STT_SECTION symbol.  Do not exempt $d or other NOTYPE aliases.
    return s[:8] == ('$x.13', 0, 0, 0, TARGET, 0, 0, 0)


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
    ordinary_names = names[1:]
    require(all(ordinary_names) and len(set(ordinary_names)) == len(ordinary_names), 'duplicate or empty section name')
    require(not set(ordinary_names) & {'UND', 'ABS', 'COMMON'}, 'section name collides with special index')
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


def target_symbols(original, split):
    from collections import Counter
    a, ar = symbols(original)
    b, br = symbols(split)
    at = [s[:8] for s in a if s[0] == SYMBOL]
    bt = [s[:8] for s in b if s[0] == SYMBOL]
    require(at == [(SYMBOL, 1, 2, 0, TARGET, 0, 12, 0)], 'original target symbol mismatch')
    require(bt == [(SYMBOL, 1, 0, 0, 'UND', 0, 0, 0)], 'split target symbol mismatch')
    require(sum(conventional_symbol(s) for s in a) == 1 and not any(conventional_symbol(s) for s in b), 'target bookkeeping mismatch')
    # Any other definition at the target's address is an alias, including locals.
    require(not any(s[0] != SYMBOL and s[4] == TARGET and s[5] == 0 and not conventional_symbol(s) for s in a), 'target alias detected')
    require(ar == EXPECTED_REFS and br == EXPECTED_REFS, 'target references mismatch')
    # Preserve the full st_other byte; visibility alone discards upper bits.
    ac = Counter(s[:8] for s in a if s[0] != SYMBOL)
    bc = Counter(s[:8] for s in b if s[0] != SYMBOL)
    raw_a, raw_b = Counter(a), Counter(b)
    def differences(counter):
        return [{'symbol': list(symbol), 'count': n} for symbol, n in sorted(counter.items())]
    return {'original_target': at, 'split_target': bt, 'original_references': ar, 'split_references': br, 'non_target_original_count': sum(ac.values()), 'non_target_split_count': sum(bc.values()), 'non_target_equal': ac == bc, 'original_only': differences(ac - bc), 'split_only': differences(bc - ac), 'raw_original_only': differences(raw_a - raw_b), 'raw_split_only': differences(raw_b - raw_a), 'target_definition_delta': -1, 'target_undefined_delta': 1}


def compare_symbols(original, split, original_path, split_path):
    from collections import Counter
    # Do not allow callers to bypass the complete target and relocation guards.
    target_symbols(original, split)
    original_path, split_path = Path(original_path).name, Path(split_path).name
    a, _ = symbols(original)
    b, _ = symbols(split)
    an = [s for s in a if s[0] != SYMBOL]
    bn = [s for s in b if s[0] != SYMBOL]
    def diff(c):
        return [{'fields': list(s), 'count': n} for s, n in sorted(c.items())]
    ca, cb = Counter(an), Counter(bn)
    result = {'fields': ['name', 'binding', 'type', 'visibility', 'section_name', 'value', 'size', 'raw_other', 'st_shndx'],
              'original_only': diff(ca - cb), 'split_only': diff(cb - ca)}
    def key(s, path):
        name, binding, typ, vis, section, value, size, other, index = s
        tag = 'exact'
        if typ == 4 and name == path:
            tag, name = 'actual-input', ''
        elif section != TARGET and typ == 0 and re.fullmatch(r'\$[xd]\.[0-9]+', name):
            tag, name = 'mapping', name[:2]
        return (tag, name, binding, typ, vis, section, value, size, other)
    files_a = [s for s in an if s[2] == 4]
    files_b = [s for s in bn if s[2] == 4]
    require(len(files_a) == len(files_b) == 1 and files_a[0][0] == original_path and files_b[0][0] == split_path, 'file symbol mismatch')
    # Fail closed unless the exact reference bookkeeping is present once.
    require(sum(conventional_symbol(s) for s in an) == 1 and not any(conventional_symbol(s) for s in bn), 'target bookkeeping mismatch')
    require(not any(s[0] != SYMBOL and s[4] == TARGET and not conventional_symbol(s) for s in a), 'unexpected target section symbol')
    require(not any(s[4] == TARGET for s in b), 'unexpected split target section symbol')
    # Removed target-section bookkeeping is the sole excluded mapping/section symbol.
    def retained(s):
        return not (s[4] == TARGET and conventional_symbol(s))
    ka = Counter(key(s, original_path) for s in an if retained(s))
    kb = Counter(key(s, split_path) for s in bn if retained(s))
    result.update({'normalized_original_only': diff(ka - kb), 'normalized_split_only': diff(kb - ka),
                   'actual_file_counts': [len(files_a), len(files_b)],
                   'equal': len(files_a) == len(files_b) == 1 and ka == kb})
    if result['equal']:
        from collections import defaultdict, deque
        remaining = defaultdict(deque)
        for i, s in enumerate(b):
            if s[0] != SYMBOL and retained(s):
                remaining[key(s, split_path)].append((i, s))
        pairs = []
        for i, s in enumerate(a):
            if s[0] != SYMBOL and retained(s):
                j, t = remaining[key(s, original_path)].popleft()
                pairs.append({'original_index': i, 'split_index': j, 'original': list(s), 'split': list(t)})
        require(not any(remaining.values()), 'bijection has unmatched entries')
        result['bijection'] = pairs
    return result


def symbol_mutations(original, split, original_path, split_path):
    split_path = Path(split_path).name
    entries, _ = symbols(split)
    f = struct.unpack_from('<16sHHIIIIIHHHHHH', split)
    hs = [struct.unpack_from('<10I', split, f[6] + 40*i) for i in range(f[12])]
    sym = next(h for h in hs if h[1] == 2)
    mapping = next(i for i, s in enumerate(entries) if s[4] not in ('UND', 'ABS', 'COMMON', TARGET) and s[0].startswith('$x.') and re.fullmatch(r'\$x\.[0-9]+', s[0]))
    ordinary = next(i for i, s in enumerate(entries) if s[0] and s[0] != SYMBOL and s[1] == 1 and s[2] != 4)
    file_index = next(i for i, s in enumerate(entries) if s[2] == 4 and s[0] == split_path)
    results = {}
    for kind in ('mapping_address', 'mapping_x_to_d', 'extra_file', 'ordinary_binding'):
        data = bytearray(split)
        if kind == 'mapping_address':
            p = sym[4] + mapping * 16 + 4
            struct.pack_into('<I', data, p, struct.unpack_from('<I', data, p)[0] + 1)
        elif kind == 'mapping_x_to_d':
            # Change only this entry's name offset to an existing valid $d name, if present;
            # otherwise append a new string and repoint the string-table section.
            strings = hs[sym[6]]
            table = bytes(data[strings[4]:strings[4]+strings[5]])
            pos = table.find(b'$d.0\0')
            if pos < 0:
                pos = len(table)
                newtable = table + b'$d.0\0'
                start = len(data)
                data.extend(newtable)
                struct.pack_into('<II', data, f[6] + sym[6]*40 + 16, start, len(newtable))
            struct.pack_into('<I', data, sym[4] + mapping*16, pos)
        elif kind == 'extra_file':
            # Add a local FILE entry before globals, preserving relocation indices.
            boundary = sym[7]
            table = bytes(data[sym[4]:sym[4]+sym[5]])
            entry = table[file_index*16:file_index*16+16]
            table = table[:boundary*16] + entry + table[boundary*16:]
            start = len(data)
            data.extend(table)
            sym_index = next(i for i, h in enumerate(hs) if h[1] == 2)
            struct.pack_into('<II', data, f[6] + sym_index*40 + 16, start, len(table))
            struct.pack_into('<I', data, f[6] + sym_index*40 + 28, boundary + 1)
            for h in hs:
                if h[1] in (4, 9):
                    for pos in range(h[4], h[4] + h[5], h[9]):
                        info = struct.unpack_from('<I', data, pos + 4)[0]
                        if info >> 8 >= boundary:
                            struct.pack_into('<I', data, pos + 4, info + 256)
        else:
            p = sym[4] + ordinary*16 + 12
            data[p] = (2 << 4) | (data[p] & 15)
        result = compare_symbols(original, bytes(data), original_path, split_path)
        counts = (sum(x['count'] for x in result['normalized_original_only']),
                  sum(x['count'] for x in result['normalized_split_only']))
        require(not result['equal'] and counts == ((0, 1) if kind == 'extra_file' else (1, 1)), kind + ' mutation not detected exactly')
        results[kind] = result
    return results


def run_split():
    # Disabled until real-binary adversarial mutations validate every guard with
    # exact expected rows in both normal and optimized Python builds.
    return {'passed': False, 'split_compile_succeeded': False,
            'non_target_alloc_match': False, 'symbol_check': False, 'modes': {},
            'error': 'turn7 fail closed: same-session paired observation and exact ELF mutation validation incomplete'}


def _disabled_run_split_implementation():
    raise RuntimeError('unsafe observation disabled: required mutation validation incomplete')
    record = {'passed': False, 'split_compile_succeeded': False, 'non_target_alloc_match': False, 'symbol_check': False, 'scope': 'fresh allocated sections and symbol tables, target relocation references only; no semantic, source-to-image, complete relocation, linking, execution or hardware equivalence claim', 'modes': {}}
    paths = {'source': SOURCE, 'baseline': BASELINE, 'header': HEADER, 'compiler': CLANG, 'receipt': RECEIPT, 'curated_manifest': CURATED}
    snapshots = {}
    try:
        require(not any(os.environ.get(k) for k in BLOCKED_ENV), 'environment injection variable present')
        snapshots = {k: p.read_bytes() for k, p in paths.items()}
        record['pre'] = {k: digest(v) for k, v in snapshots.items()}
        require(record['pre'] == {'source': SRC_HASH, 'baseline': SRC_HASH, 'header': HEADER_HASH, 'compiler': CLANG_HASH, 'receipt': RECEIPT_HASH, 'curated_manifest': CURATED_HASH} and snapshots['source'] == snapshots['baseline'], 'pinned input mismatch')
        receipt = json.loads(snapshots['receipt'])
        manifest = json.loads(snapshots['curated_manifest'])
        require([x['sha256'] for x in manifest['files'] if x.get('destination') == 'src/native/receive/feature_state_records.c'] == [SRC_HASH], 'curated entry mismatch')
        require(receipt['inputs']['${CLANG_RESOURCE}\\include\\stdint.h']['sha256'] == HEADER_HASH and receipt['inputs']['${LLVM_BIN}\\clang.exe']['sha256'] == CLANG_HASH, 'receipt tool mismatch')
        source = snapshots['source']
        split, offset = split_source(source)
        record['replacement'] = {'offset': offset, 'block_bytes': len(BLOCK), 'block_sha256': digest(BLOCK), 'split_sha256': digest(split)}
        comparisons = {}
        captured = {}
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
                captured[mode] = (objects['original'], objects['split'])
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
        for mode in ('c', 'cpp'):
            original, split_object = captured[mode]
            details = record['modes'][mode]
            details['symbols'] = compare_symbols(original, split_object, str(sources['original']), str(sources['split']))
            details['target_guards'] = target_symbols(original, split_object)
            details['symbol_mutations'] = symbol_mutations(original, split_object, str(sources['original']), str(sources['split']))
        record['split_compile_succeeded'] = True
        record['symbol_check'] = all(record['modes'][m]['symbols']['equal'] and all(not v['equal'] for v in record['modes'][m]['symbol_mutations'].values()) for m in ('c', 'cpp'))
        record['non_target_alloc_match'] = all(comparisons[mode]['equal'] for mode in ('c', 'cpp'))
        if not record['non_target_alloc_match'] or not record['symbol_check']:
            record['error'] = 'allocated sections or symbols differ; no semantic equality claim'
    except Exception as exc:
        record['passed'] = False
        record['split_compile_succeeded'] = False
        record['non_target_alloc_match'] = False
        record['symbol_check'] = False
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
