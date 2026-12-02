"""Local regression observation of the unmodified formal unit; never execute target code."""
import argparse
from collections import Counter
import hashlib
import json
import ntpath
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
NDK = Path.home() / 'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64'
PATHS = {'source': ROOT / 'src/native/receive/state_leaf_reads.c', 'manifest': ROOT / 'src/source-build-manifest.json', 'clang': NDK / 'bin/clang.exe', 'stdint.h': NDK / 'lib/clang/18/include/stdint.h'}
PINS = {'source': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487', 'manifest': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739', 'clang': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'stdint.h': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'}
SECTION = '.text.tsl9_state_leaf_entry_d4e0'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def section(data):
    check(len(data) >= 52 and data[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF32 little-endian')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    check(h[1] == 1 and h[2] == 243 and h[11] == 40 and h[12] > 0 and h[13] < h[12], 'invalid RISC-V ET_REL section table')
    off, count, names = h[6], h[12], h[13]
    check(off + count * 40 <= len(data), 'truncated section table')
    headers = [struct.unpack_from('<IIIIIIIIII', data, off + i * 40) for i in range(count)]
    sh = headers[names]
    check(sh[1] == 3 and sh[4] + sh[5] <= len(data), 'invalid section names')
    strings = data[sh[4]:sh[4]+sh[5]]
    found = []
    target_indices = []
    for index, s in enumerate(headers):
        check(s[0] < len(strings), 'invalid section name offset')
        end = strings.find(b'\0', s[0])
        check(end >= 0, 'unterminated section name')
        if strings[s[0]:end] == SECTION.encode():
            check(s[1] == 1 and s[2] == 6 and s[4] + s[5] <= len(data) and s[5] > 0, 'invalid target section')
            check(s[5] == 10, 'target section wrong size')
            check(data[s[4]:s[4]+s[5]] == bytes.fromhex('17f5ff1f034545a88280'), 'target section wrong bytes')
            found.append(data[s[4]:s[4]+s[5]])
            target_indices.append(index)
    check(len(found) == 1, 'target section missing or duplicated')
    symtabs = [s for s in headers if s[1] == 2]
    check(len(symtabs) == 1, 'invalid symbol table count')
    s = symtabs[0]
    check(s[9] == 16 and s[5] % 16 == 0 and s[4] + s[5] <= len(data) and s[6] < count, 'invalid symbol table')
    st = headers[s[6]]
    check(st[1] == 3 and st[4] + st[5] <= len(data), 'invalid symbol strings')
    names_data = data[st[4]:st[4]+st[5]]
    matches = []
    for pos in range(s[4], s[4] + s[5], 16):
        name, value, size, info, other, index = struct.unpack_from('<IIIBBH', data, pos)
        check(name < len(names_data), 'invalid symbol name offset')
        end = names_data.find(b'\0', name)
        check(end >= 0, 'unterminated symbol name')
        if names_data[name:end] == b'tsl9_state_leaf_entry_d4e0':
            matches.append((value, size, info, other, index))
    check(len(matches) == 1, 'target symbol missing or duplicated')
    value, size, info, other, index = matches[0]
    check(index != 0, 'target symbol undefined')
    check(info == 0x12, 'target symbol not global FUNC')
    check(other == 0, 'target symbol wrong st_other')
    check(size == 10, 'target symbol wrong size')
    check(value == 0, 'target symbol wrong value')
    check(index == target_indices[0], 'target symbol wrong section')
    return found[0], {'value': value, 'size': size, 'info': info, 'other': other, 'section_index': index}


def depfile(text):
    # Parse a single compiler-generated make rule, without evaluating make syntax.
    text = re.sub(r'\\\r?\n', ' ', text)
    words, token, separator = [], '', False
    i = 0
    while i < len(text):
        c = text[i]
        if c == '\\':
            check(i + 1 < len(text), 'malformed depfile')
            n = text[i + 1]
            if n == '\\' and not token:
                token += '\\\\'; i += 2; continue
            if n in ' \\#:\t':
                token += n; i += 2; continue
            token += c; i += 1; continue
        if c == '$':
            check(i + 1 < len(text) and text[i + 1] == '$', 'malformed depfile')
            token += '$'; i += 2; continue
        if c == ':' and not (len(token) == 1 and token.isalpha() and i + 1 < len(text) and text[i + 1] in '/\\'):
            check(not separator and token, 'malformed depfile')
            words.append(token); token = ''; separator = True; i += 1; continue
        if c in '\r\n':
            check(not text[i:].strip(), 'malformed depfile')
            break
        if c in ' \t':
            if token:
                words.append(token); token = ''
        else:
            check(c not in '#;|', 'malformed depfile')
            token += c
        i += 1
    if token:
        words.append(token)
    check(separator and len(words) >= 2, 'malformed depfile')
    return words[0], words[1:]


def c_path(text):
    # Clang emits C-escaped filename bytes in line markers and -H traces.
    raw = text.encode('utf-8')
    out = bytearray()
    i = 0
    escapes = {ord('\\'): 92, ord('"'): 34, ord('n'): 10, ord('r'): 13, ord('t'): 9}
    while i < len(raw):
        if raw[i] != 92:
            out.append(raw[i]); i += 1; continue
        i += 1
        check(i < len(raw), 'malformed C path escape')
        if 48 <= raw[i] <= 55:
            end = i
            while end < len(raw) and end < i + 3 and 48 <= raw[end] <= 55:
                end += 1
            value = int(raw[i:end], 8)
            check(value <= 255, 'malformed C path escape')
            out.append(value); i = end
        else:
            check(raw[i] in escapes, 'malformed C path escape')
            out.append(escapes[raw[i]]); i += 1
    return out.decode('utf-8')


def canonical(p):
    # Never resolve a UNC path on the host: comparison is lexical and offline.
    if p.startswith(('\\\\', '//')):
        return ntpath.normcase(ntpath.normpath(p))
    return os.path.normcase(os.path.realpath(p))


def check_dependencies(dependencies, allowed, base, mode):
    def dep_path(p):
        return canonical(p if os.path.isabs(p) or p.startswith(('\\\\', '//')) else os.path.join(base, p))
    check(len(dependencies) == 2 and {dep_path(p) for p in dependencies} == allowed, mode + ' unexpected dependencies')


def preprocessor_markers(text, allowed, mode):
    error = mode + ' unexpected preprocessor marker'
    markers = []
    for line in text.split('\n'):
        start = re.match(r'^[ \t\v\f\r]*#[ \t\v\f\r]*[0-9]', line)
        if not start:
            continue
        prefix = re.match(r'^[ \t\v\f\r]*#[ \t\v\f\r]*[0-9]+[ \t\v\f\r]+"', line)
        check(prefix is not None, error)
        i = prefix.end()
        begin = i
        while i < len(line) and line[i] != '"':
            if line[i] == '\\':
                i += 1
                check(i < len(line), error)
            i += 1
        check(i < len(line) and re.fullmatch(r'(?:[ \t\v\f\r]+[0-9]+)*[ \t\v\f\r]*', line[i + 1:]) is not None, error)
        try:
            path = c_path(line[begin:i])
        except (ValueError, UnicodeError):
            raise ValueError(error) from None
        check(path in ('<built-in>', '<command line>') or canonical(path) in allowed, error)
        markers.append(path)
    check(markers, error)
    return markers


def run(source=None, foreign=False):
    paths = dict(PATHS)
    if source is not None:
        paths['source'] = Path(source)
    result = {'passed': False, 'local_checks_passed': False, 'original_source_contains_inline_asm': True, 'pure_c': False, 'scope': 'local regression only; no equivalence, linking, target execution or hardware claim', 'inputs': {}, 'modes': {}}
    try:
        before = {k: p.read_bytes() for k, p in paths.items()}
        for k, data in before.items():
            result['inputs'][k] = {'path': str(paths[k]), 'before': sha(data), 'pin': PINS[k]}
            check(sha(data) == PINS[k], k + ' pin mismatch')
        manifest = json.loads(before['manifest'])
        entries = [e for e in manifest['files'] if e.get('destination') == 'src/native/receive/state_leaf_reads.c']
        units = [e for e in manifest['native_units'] if e.get('curated_unit') == 'src/native/receive/state_leaf_reads.c']
        check(len(entries) == 1 and entries[0]['sha256'] == PINS['source'] and len(units) == 1 and units[0]['profile'] == 'queue-consumer-a0-a5', 'manifest unit mismatch')
        flags = manifest['code_profiles']['queue-consumer-a0-a5']
        with tempfile.TemporaryDirectory(prefix='d4e0 original ') as td:
            t = Path(td); inc = t / 'include'; inc.mkdir()
            src = t / 'unit.c'; hdr = inc / 'stdint.h'
            src.write_bytes(before['source']); hdr.write_bytes(before['stdint.h'])
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update({'TEMP': td, 'TMP': td, 'TMPDIR': td})
            extra = []
            if foreign:
                (inc / 'foreign.h').write_text('/* unexpected */\n', encoding='ascii')
                extra = ['-include', str(inc / 'foreign.h')]
            for mode in ('c', 'cpp'):
                common = [str(paths['clang']), *flags[mode], '-nostdinc', '-isystem', str(inc)]
                proc = subprocess.run([*common, '-E', '-H', str(src)], cwd=td, env=env, capture_output=True, timeout=120)
                check(proc.returncode == 0, mode + ' preprocess failed: ' + proc.stderr.decode(errors='replace'))
                trace = proc.stderr.decode('utf-8').splitlines()
                check(len(trace) == 1 and trace[0].startswith('. ') and canonical(c_path(trace[0][2:])) == canonical(str(hdr)), mode + ' unexpected include trace')
                text = proc.stdout.decode('utf-8')
                allowed = {canonical(str(src)), canonical(str(hdr))}
                markers = preprocessor_markers(text, allowed, mode)
                obj = t / (mode + '.o')
                dep = t / (mode + '.d')
                comp = subprocess.run([*common, *extra, '-H', '-MD', '-MF', str(dep), '-c', str(src), '-o', str(obj)], cwd=td, env=env, capture_output=True, timeout=120)
                check(comp.returncode == 0, mode + ' compile failed: ' + comp.stderr.decode(errors='replace'))
                target_name, dependencies = depfile(dep.read_text(encoding='utf-8'))
                def dep_path(p):
                    return canonical(p if os.path.isabs(p) else os.path.join(td, p))
                check(dep_path(target_name) == canonical(str(obj)), mode + ' unexpected depfile target')
                check_dependencies(dependencies, allowed, td, mode)
                check(comp.stderr.decode('utf-8').splitlines() == trace, mode + ' compile unexpected include trace')
                data = obj.read_bytes(); target, symbol = section(data)
                result['modes'][mode] = {'symbol': symbol, 'manifest_flags': flags[mode], 'include_trace': trace, 'markers': markers, 'dependencies': [{'path': p, 'sha256': sha(Path(p if os.path.isabs(p) else os.path.join(td, p)).read_bytes())} for p in dependencies], 'preprocessed_sha256': sha(proc.stdout), 'object_sha256': sha(data), 'section': SECTION, 'section_bytes_hex': target.hex(), 'section_size': len(target)}
            result['snapshot_after'] = {'source': sha(src.read_bytes()), 'stdint.h': sha(hdr.read_bytes())}
            check(result['snapshot_after']['source'] == PINS['source'] and result['snapshot_after']['stdint.h'] == PINS['stdint.h'], 'snapshot posthash mismatch')
        for k, p in paths.items():
            result['inputs'][k]['after'] = sha(p.read_bytes())
            check(result['inputs'][k]['after'] == PINS[k], k + ' posthash mismatch')
        check(not foreign, 'negative control unexpectedly passed')
        result['local_checks_passed'] = True
    except Exception as exc:
        result['error'] = str(exc)
        for k, p in paths.items():
            try:
                result['inputs'].setdefault(k, {'path': str(p), 'pin': PINS[k]})['after'] = sha(p.read_bytes())
            except OSError:
                result['inputs'].setdefault(k, {'path': str(p), 'pin': PINS[k]})['after'] = None
    return result


# Exact deletion contract transcribed from turn11; never load or execute that probe.
OLD = b'''REGION void tsl9_state_leaf_entry_d4e0(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x1ffff\\n.option pop\\n");
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 - 1404u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}'''


def split_source(raw):
    check(sha(raw) == PINS['source'], 'source pin mismatch')
    check(b'\\\n' not in raw and b'\\\r\n' not in raw and b'??/' not in raw, 'phase2 alias')
    check(raw.count(b'tsl9_state_leaf_entry_d4e0') == 1, 'symbol count')
    check(raw.count(OLD) == 1, 'region count')
    anchor = b'/* Original D4E0..D4EA */\n' + OLD + b'\n\n/* Original D4EA..D4F4 */'
    check(raw.count(anchor) == 1, 'region adjacency')
    return raw.replace(OLD, b'', 1)


def allocated(data, forbid_target=False):
    check(len(data) >= 52 and data[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF envelope')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    check(h[1] == 1 and h[2] == 243 and h[3] == 1 and h[8] == 52 and h[11] == 40 and h[12] > 0 and 0 < h[13] < h[12] and h[6] >= 52 and h[6] + h[12]*40 <= len(data), 'invalid ELF envelope')
    check(h[4] == 0 and h[5] == 0 and h[9] == 0 and h[10] == 0, 'invalid ELF envelope')
    hs = [struct.unpack_from('<IIIIIIIIII', data, h[6] + i*40) for i in range(h[12])]
    check(hs[0] == (0,)*10, 'invalid ELF null section')
    sh = hs[h[13]]
    check(sh[1] == 3 and sh[4] + sh[5] <= len(data) and sh[5] > 0, 'invalid ELF names')
    strings = data[sh[4]:sh[4]+sh[5]]
    check(strings[0] == 0 and strings[-1] == 0, 'invalid ELF names')
    out = {}
    seen = set()
    for i, s in enumerate(hs):
        check(s[0] < len(strings), 'invalid ELF name offset')
        end = strings.find(b'\0', s[0])
        check(end >= 0, 'invalid ELF name')
        name = strings[s[0]:end].decode('ascii')
        check(not forbid_target or name != SECTION, 'split target present')
        if name:
            check(name not in seen, 'duplicate section name')
            seen.add(name)
        check(s[8] == 0 or s[8] & (s[8]-1) == 0, 'invalid ELF alignment')
        check(s[1] == 8 or s[4] + s[5] <= len(data), 'truncated ELF section')
        if s[2] & 2:
            check(name and s[1] != 0, 'invalid allocated section')
            check(s[1] != 8 or s[5] <= len(data), 'invalid ELF nobits size')
            content = bytes(s[5]) if s[1] == 8 else data[s[4]:s[4]+s[5]]
            out[name] = {'type': s[1], 'flags': s[2], 'size': s[5], 'alignment': s[8], 'bytes_hex': content.hex(), '_index': i, '_offset': s[4]}
    return out


def symtab_inventory(data):
    check(len(data) >= 52 and data[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF envelope')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    check(h[1] == 1 and h[2] == 243 and h[3] == 1 and h[8] == 52 and h[11] == 40 and 0 < h[12] < 0xff00 and 0 < h[13] < h[12] and h[6] >= 52 and h[6] + h[12] * 40 <= len(data), 'invalid ELF section table')
    hs = [struct.unpack_from('<IIIIIIIIII', data, h[6] + i * 40) for i in range(h[12])]
    check(hs[0] == (0,) * 10, 'invalid ELF section table')
    # Neither group signatures nor link-order dependencies are projected yet.
    check(not any(s[1] == 17 or s[2] & 0x80 for s in hs), 'unsupported section relationship')
    sh = hs[h[13]]
    check(sh[1] == 3 and sh[5] > 0 and sh[4] + sh[5] <= len(data), 'invalid section names')
    names = data[sh[4]:sh[4] + sh[5]]
    check(names[0] == 0 and names[-1] == 0, 'invalid section names')
    section_names = []
    for s in hs:
        check(s[0] < len(names), 'invalid section name offset')
        end = names.find(b'\0', s[0])
        check(end >= 0, 'unterminated section name')
        section_names.append(names[s[0]:end].decode('latin-1'))
    nonempty = [n for n in section_names if n]
    check(len(nonempty) == len(set(nonempty)), 'duplicate section name')
    tabs = [(i, s) for i, s in enumerate(hs) if s[1] == 2]
    check(len(tabs) == 1, 'invalid symbol table count')
    tab_index, s = tabs[0]
    check(s[9] == 16 and s[5] >= 16 and s[5] % 16 == 0 and s[4] + s[5] <= len(data) and s[6] < len(hs) and s[7] <= s[5] // 16, 'invalid symbol table')
    st = hs[s[6]]
    check(st[1] == 3 and st[5] > 0 and st[4] + st[5] <= len(data), 'invalid symbol strings')
    strings = data[st[4]:st[4] + st[5]]
    check(strings[0] == 0 and strings[-1] == 0, 'invalid symbol strings')
    def semantic_section_projection(index):
        header = hs[index]
        def resolved(value):
            check(value < len(hs), 'invalid section reference')
            return section_names[value] if value else None
        projection = {'name': section_names[index], 'type': header[1], 'flags': header[2],
                      'addr': header[3], 'size': header[5], 'alignment': header[8], 'entsize': header[9]}
        if header[1] in (2, 4, 6, 9, 11, 17, 18):
            projection['link'] = resolved(header[6])
        if header[1] in (4, 9) or header[2] & 0x40:
            projection['info'] = resolved(header[7])
        return projection
    entries = []
    for i in range(s[5] // 16):
        name, value, size, info, other, ndx = struct.unpack_from('<IIIBBH', data, s[4] + i * 16)
        check(name < len(strings), 'invalid symbol name offset')
        end = strings.find(b'\0', name)
        check(end >= 0, 'unterminated symbol name')
        if ndx in (0, 0xfff1, 0xfff2):
            section_name = None
        else:
            check(1 <= ndx < 0xff00 and ndx < len(hs), 'invalid symbol section index')
            section_name = section_names[ndx]
        metadata = None if section_name is None else {'name': section_name, 'header': list(hs[ndx])}
        projection = None if section_name is None else semantic_section_projection(ndx)
        if projection is not None:
            header = hs[ndx]
            check(header[1] != 8 or header[5] <= len(data), 'invalid symbol section size')
            check(header[1] == 8 or header[4] + header[5] <= len(data), 'truncated symbol section')
            projection['bytes_hex'] = (bytes(header[5]) if header[1] == 8 else data[header[4]:header[4] + header[5]]).hex()
        entries.append({'index': i, 'name': strings[name:end].decode('latin-1'), 'st_name': name, 'info': info, 'other': other, 'size': size, 'value': value, 'shndx': ndx, 'section_name': section_name, 'section_metadata': metadata, 'semantic_section_projection': projection, 'raw_hex': data[s[4] + i * 16:s[4] + (i + 1) * 16].hex()})
    return {'section_index': tab_index, 'section_name': section_names[tab_index], 'section_headers': [list(header) for header in hs], 'entries': entries}


def symbol_projection(entry):
    special = {0: 'undefined', 0xfff1: 'absolute', 0xfff2: 'common'}
    return {'name': entry['name'], 'info': entry['info'],
            'other': entry['other'], 'value': entry['value'], 'size': entry['size'],
            'semantic_section_projection': entry['semantic_section_projection'],
            'special_section': special[entry['shndx']] if entry['section_name'] is None else None}


def symbol_delta(original, split):
    def keyed(inventory):
        rows = {}
        for entry in inventory['entries']:
            key = json.dumps(symbol_projection(entry), sort_keys=True, ensure_ascii=True)
            rows.setdefault(key, []).append(entry)
        return rows
    a, b = keyed(original), keyed(split)
    ac, bc = Counter({k: len(v) for k, v in a.items()}), Counter({k: len(v) for k, v in b.items()})
    def differences(left, counts):
        return [{'projection': json.loads(k), 'count': n, 'raw_records': left[k][:n]} for k, n in sorted(counts.items())]
    missing, added = ac - bc, bc - ac
    return {'projection_name': 'conservative_symbol_projection',
            'missing_count': sum(missing.values()), 'added_count': sum(added.values()),
            'missing': differences(a, missing), 'added': differences(b, added), 'classification': 'unclassified'}


def classify_symbols(original, split):
    """Account for every raw member once; matching is evidence, not alias proof."""
    left = original['entries']
    right = split['entries']
    remaining = set(range(len(right)))
    rows = []
    target = 'tsl9_state_leaf_entry_d4e0'

    def kind(a, b):
        if a['name'] == target and b['name'] == target:
            if (a['section_name'] == SECTION and a['info'] == 0x12 and a['other'] == 0
                    and a['value'] == 0 and a['size'] == 10 and b['shndx'] == 0
                    and b['info'] == 0x10 and b['other'] == 0 and b['value'] == b['size'] == 0):
                return 'target_definition_to_undefined'
            return None
        if a['section_name'] == SECTION or b['section_name'] == SECTION or a['name'] == target or b['name'] == target:
            return None
        if a['info'] == b['info'] == 4 and a['shndx'] == b['shndx'] == 0xfff1 and a['name'] == 'original.c' and b['name'] == 'split.c' and all(a[k] == b[k] for k in ('value', 'size', 'other')):
            return 'file_rename'
        pa, pb = symbol_projection(a), symbol_projection(b)
        if pa == pb:
            if a['name'].startswith('$') and a['info'] == 0 and a['index'] != b['index']:
                return 'local_mapping_renumbering'
            return 'identical_raw' if a['raw_hex'] == b['raw_hex'] else 'non_target_semantic_tuple'
        # Mapping names embed an ordinal, not an address; require identical other fields.
        if (a['info'] == b['info'] == 0 and re.fullmatch(r'\$[a-z]\.[0-9]+', a['name'])
                and re.fullmatch(r'\$[a-z]\.[0-9]+', b['name']) and a['name'].split('.')[0] == b['name'].split('.')[0]):
            pa['name'] = pb['name']
            if pa == pb:
                return 'local_mapping_renumbering'
        return None

    # Unique candidate only: duplicates are left visible rather than guessed.
    candidates = {(i, j): k for i, a in enumerate(left) for j, b in enumerate(right)
                  if (k := kind(a, b)) is not None}
    for i, a in enumerate(left):
        js = [j for j in remaining if (i, j) in candidates]
        unique = [j for j in js if sum((x, j) in candidates for x in range(len(left))) == 1]
        if len(js) == 1 and len(unique) == 1:
            j = unique[0]; remaining.remove(j)
            rows.append({'classification': candidates[i, j], 'original': a, 'split': right[j]})
        else:
            rows.append({'classification': 'unclassified', 'original': a, 'split': None})
    rows.extend({'classification': 'unclassified', 'original': None, 'split': right[j]} for j in sorted(remaining))
    return {'aliases_proven': False, 'rows': rows, 'counts': dict(Counter(r['classification'] for r in rows))}


def classification_controls(original, split):
    baseline = classify_symbols(symtab_inventory(original), symtab_inventory(split))
    for side, data in [('original', original), ('split', split)]:
        entries = symtab_inventory(data)['entries']
        observed = [r[side]['index'] for r in baseline['rows'] if r[side] is not None]
        check(sorted(observed) == list(range(len(entries))), 'symbol accounting mismatch: ' + side)
    inv = symtab_inventory(original)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', original)
    tab = inv['section_headers'][inv['section_index']]
    target_index = next(e['shndx'] for e in inv['entries'] if e['name'] == 'tsl9_state_leaf_entry_d4e0')
    victim = next(e for e in inv['entries'] if e['index'] and e['section_name'] not in (None, SECTION) and e['info'] == 0x12)
    results = {}
    for value in (0, 1):
        changed = bytearray(original)
        pos = tab[4] + victim['index'] * 16
        struct.pack_into('<I', changed, pos + 4, value)
        struct.pack_into('<H', changed, pos + 14, target_index)
        rows = classify_symbols(symtab_inventory(bytes(changed)), symtab_inventory(split))['rows']
        row = next(r for r in rows if r['original'] is not None and r['original']['index'] == victim['index'])
        check(row['classification'] == 'unclassified' and row['split'] is None, 'target alias incorrectly classified')
        results['target_alias_value_' + str(value)] = 'unclassified'
    return results


def append_symbol(data, record, name=None):
    inv = symtab_inventory(data)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    tab = inv['section_headers'][inv['section_index']]
    out = bytearray(data)
    record = bytearray(record)
    if name is not None:
        st = inv['section_headers'][tab[6]]
        strings = data[st[4]:st[4] + st[5]] + name.encode('ascii') + b'\0'
        struct.pack_into('<I', record, 0, st[5])
        offset = len(out); out.extend(strings)
        struct.pack_into('<II', out, h[6] + tab[6]*40 + 16, offset, len(strings))
    offset = len(out)
    out.extend(data[tab[4]:tab[4]+tab[5]] + record)
    struct.pack_into('<II', out, h[6] + inv['section_index']*40 + 16, offset, tab[5] + 16)
    return bytes(out)


def ambiguity_observation(original, split):
    inventories = {k: symtab_inventory(v) for k, v in [('original', original), ('split', split)]}
    baseline = classify_symbols(inventories['original'], inventories['split'])
    def unclassified(rows):
        return {(side, r[side]['index']) for r in rows if r['classification'] == 'unclassified' for side in ('original', 'split') if r[side] is not None}
    base = unclassified(baseline['rows'])
    target = next(e for e in inventories['original']['entries'] if e['name'] == 'tsl9_state_leaf_entry_d4e0' and e['section_name'] == SECTION)
    controls = {}
    for label, value, size in [('size', 0, 10), ('at0', 0, 0), ('at2', 2, 0)]:
        record = bytearray.fromhex(target['raw_hex'])
        struct.pack_into('<II', record, 4, value, size)
        mutated = append_symbol(original, record, 'turn18_alias_' + label)
        inv = symtab_inventory(mutated)
        added = len(inv['entries']) - 1
        actual = unclassified(classify_symbols(inv, inventories['split'])['rows'])
        check(actual == base | {('original', added)}, 'alias unclassified difference: ' + label)
        controls[label] = {'added_index': added, 'exact_unclassified_difference': [['original', added]]}
    mapping = next(r for r in baseline['rows'] if r['classification'] == 'local_mapping_renumbering' and r['original'] and r['split'])
    mutated = append_symbol(split, bytes.fromhex(mapping['split']['raw_hex']))
    inv = symtab_inventory(mutated)
    added = len(inv['entries']) - 1
    actual = unclassified(classify_symbols(inventories['original'], inv)['rows'])
    expected = base | {('original', mapping['original']['index']), ('split', mapping['split']['index']), ('split', added)}
    check(actual == expected, 'duplicate mapping unclassified difference')
    controls['duplicate_mapping'] = {'exact_unclassified_difference': [list(x) for x in sorted(expected - base)]}
    counts = {}
    for side, data in [('original', original), ('split', split)]:
        inv = inventories[side]
        incoming = Counter()
        for header in inv['section_headers']:
            if header[1] not in (4, 9):
                continue
            width = 12 if header[1] == 4 else 8
            check(header[6] == inv['section_index'] and header[9] == width and header[5] % width == 0 and header[4] + header[5] <= len(data), 'invalid relocation table')
            for off in range(header[4], header[4] + header[5], width):
                info = struct.unpack_from('<I', data, off + 4)[0]
                index = info >> 8
                check(index < len(inv['entries']), 'invalid relocation symbol')
                incoming[index] += 1
        counts[side] = [dict(e, binding=e['info'] >> 4, type=e['info'] & 15, incoming_relocations=incoming[e['index']]) for e in inv['entries'] if e['section_name'] == SECTION]
    named = [r['original'] for r in baseline['rows'] if r['classification'] == 'unclassified' and r['original'] and r['original']['name'] == 'tsl9_state_leaf_entry_d4e0']
    check(len(named) == 1, 'unmatched named target guard')
    target_mapping = [e for e in counts['original'] if e['name'] == '$x.29' and e['info'] == 0 and e['other'] == 0 and e['value'] == 0 and e['size'] == 0]
    check(len(target_mapping) == 1, 'expected target mapping guard')
    return {'target_section_symbols': counts, 'unmatched_named_target': named, 'expected_mapping_found': True, 'expected_mapping_guard': 'one original target-section $x.29 local NOTYPE at offset 0 size 0', 'duplicate_mapping_guard': 'unique non-target mapping pair; duplicates remain unclassified', 'controls': controls}


def compare(original, split):
    a, b = allocated(original), allocated(split, forbid_target=True)
    check(SECTION in a, 'original target missing')
    check(SECTION not in b, 'split target present')
    del a[SECTION]
    check(set(a) == set(b), 'allocated section names mismatch')
    for name in a:
        for field in ('type', 'flags', 'size', 'alignment', 'bytes_hex'):
            check(a[name][field] == b[name][field], 'allocated section ' + field + ' mismatch')
    return a, b


def negative_controls(original, split):
    sections = allocated(split)
    name = next(n for n, s in sections.items() if s['type'] == 1 and s['size'] > 0)
    s = sections[name]
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', split)
    pos = h[6] + s['_index'] * 40
    cases = {}
    for case, expected in [('byte', 'allocated section bytes_hex mismatch'), ('flags', 'allocated section flags mismatch'), ('missing', 'allocated section names mismatch'), ('added', 'allocated section names mismatch'), ('duplicate', 'duplicate section name')]:
        data = bytearray(split)
        if case == 'byte': data[s['_offset']] ^= 1
        elif case == 'flags': struct.pack_into('<I', data, pos+8, s['flags'] ^ 1)
        elif case == 'missing': struct.pack_into('<I', data, pos+8, s['flags'] & ~2)
        elif case == 'duplicate':
            other = next(x for n, x in sections.items() if n != name and n != SECTION)
            name_offset = struct.unpack_from('<I', data, pos)[0]
            struct.pack_into('<I', data, h[6] + other['_index'] * 40, name_offset)
        else:
            headers = [struct.unpack_from('<IIIIIIIIII', data, h[6]+i*40) for i in range(h[12])]
            index = next(i for i, x in enumerate(headers) if i and x[0] and not x[2] & 2 and x[1] not in (0, 8))
            struct.pack_into('<I', data, h[6]+index*40+8, headers[index][2] | 2)
        try:
            compare(original, bytes(data))
        except ValueError as exc:
            check(str(exc) == expected, 'negative control wrong guard: ' + case + ': ' + str(exc))
            cases[case] = expected
        else:
            raise ValueError('negative control passed: ' + case)
    return cases


def run(source=None, foreign=False):
    paths = dict(PATHS)
    if source is not None: paths['source'] = Path(source)
    result = {'passed': False, 'local_checks_passed': False, 'section_checks_passed': False, 'classification_checks_passed': False, 'classification_scope': 'unapproved: missing independent baseline assertions and mutation coverage; raw classifications are observations, not proof', 'original_source_contains_inline_asm': True, 'pure_c': False, 'scope': 'local object section comparison only; no source-to-image, linking, execution or hardware claim', 'inputs': {}, 'modes': {}}
    try:
        before = {k: p.read_bytes() for k, p in paths.items()}
        for k, data in before.items():
            result['inputs'][k] = {'path': str(paths[k]), 'before': sha(data), 'pin': PINS[k]}
            check(sha(data) == PINS[k], k + ' pin mismatch')
        split = split_source(before['source'])
        manifest = json.loads(before['manifest'])
        entries = [e for e in manifest['files'] if e.get('destination') == 'src/native/receive/state_leaf_reads.c']
        units = [e for e in manifest['native_units'] if e.get('curated_unit') == 'src/native/receive/state_leaf_reads.c']
        check(len(entries) == 1 and entries[0]['sha256'] == PINS['source'] and len(units) == 1 and units[0]['profile'] == 'queue-consumer-a0-a5', 'manifest unit mismatch')
        flags = manifest['code_profiles']['queue-consumer-a0-a5']
        inventories = {}
        observations = {}
        staged_modes = {}
        with tempfile.TemporaryDirectory(prefix='d4e0 split ') as td:
            t = Path(td); inc = t / 'include'; inc.mkdir()
            hdr = inc / 'stdint.h'; hdr.write_bytes(before['stdint.h'])
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update({'TEMP': td, 'TMP': td, 'TMPDIR': td})
            srcs = {'original': t / 'original.c', 'split': t / 'split.c'}
            srcs['original'].write_bytes(before['source']); srcs['split'].write_bytes(split)
            for mode in ('c', 'cpp'):
                objects = {}
                for variant, src in srcs.items():
                    common = [str(paths['clang']), *flags[mode], '-nostdinc', '-isystem', str(inc)]
                    allowed = {canonical(str(src)), canonical(str(hdr))}
                    proc = subprocess.run([*common, '-E', '-H', str(src)], cwd=td, env=env, capture_output=True, timeout=120)
                    check(proc.returncode == 0, mode + ' preprocess failed')
                    trace = proc.stderr.decode('utf-8').splitlines()
                    check(len(trace) == 1 and trace[0].startswith('. ') and canonical(c_path(trace[0][2:])) == canonical(str(hdr)), mode + ' unexpected include trace')
                    preprocessor_markers(proc.stdout.decode('utf-8'), allowed, mode)
                    obj = t / (mode + variant + '.o'); dep = t / (mode + variant + '.d')
                    extra = []
                    if foreign:
                        extra_header = inc / 'foreign.h'; extra_header.write_text('/* unexpected */\n')
                        extra = ['-include', str(extra_header)]
                    comp = subprocess.run([*common, *extra, '-H', '-MD', '-MF', str(dep), '-c', str(src), '-o', str(obj)], cwd=td, env=env, capture_output=True, timeout=120)
                    check(comp.returncode == 0, mode + ' compile failed: ' + comp.stderr.decode(errors='replace'))
                    target, deps = depfile(dep.read_text(encoding='utf-8'))
                    check(canonical(target if os.path.isabs(target) else os.path.join(td, target)) == canonical(str(obj)), mode + ' unexpected depfile target')
                    check_dependencies(deps, allowed, td, mode)
                    check(comp.stderr.decode('utf-8').splitlines() == trace, mode + ' compile unexpected include trace')
                    objects[variant] = obj.read_bytes()
                target_bytes, target_symbol = section(objects['original'])
                inventories[mode] = {k: symtab_inventory(v) for k, v in objects.items()}
                a, b = compare(objects['original'], objects['split'])
                controls = classification_controls(objects['original'], objects['split'])
                observations[mode] = ambiguity_observation(objects['original'], objects['split'])
                staged_modes[mode] = {'classification_controls': controls, 'manifest_flags': flags[mode], 'target_bytes_hex': target_bytes.hex(), 'object_sha256': {k: sha(v) for k, v in objects.items()}, 'negative_controls': negative_controls(objects['original'], objects['split'])}
            snapshot_after = {'original': sha(srcs['original'].read_bytes()), 'split': sha(srcs['split'].read_bytes()), 'stdint.h': sha(hdr.read_bytes())}
            check(snapshot_after == {'original': PINS['source'], 'split': sha(split), 'stdint.h': PINS['stdint.h']}, 'snapshot posthash mismatch')
        for k, p in paths.items():
            result['inputs'][k]['after'] = sha(p.read_bytes())
            check(result['inputs'][k]['after'] == PINS[k], k + ' posthash mismatch')
        for mode in inventories:
            staged_modes[mode]['ambiguity_observation'] = observations[mode]
        result['snapshot_after'] = snapshot_after
        result['modes'] = staged_modes
        result['section_checks_passed'] = True
        # Do not publish symbols outside the target section, except the named
        # unmatched target diagnostic in ambiguity_observation.
    except Exception as exc:
        result['error'] = str(exc)
        for k, p in paths.items():
            try: result['inputs'].setdefault(k, {'path': str(p), 'pin': PINS[k]})['after'] = sha(p.read_bytes())
            except OSError: result['inputs'].setdefault(k, {'path': str(p), 'pin': PINS[k]})['after'] = None
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', help='test-only source override, still checked against the fixed pin')
    ap.add_argument('--foreign-dependency', action='store_true', help='negative control: inject a real extra header')
    args = ap.parse_args()
    print(json.dumps(run(args.source, args.foreign_dependency), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
