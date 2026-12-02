"""Local regression observation of the unmodified formal unit; never execute target code."""
import argparse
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
RABIN = Path(r'C:\Users\locky\Tools\radare2\bin\rabin2.exe')
RABIN_PIN = '3cae223b15259f154ff4fc5c150487913081b5b70c9b4524e7989c9f04a3320b'
VERSION = 'rabin2 6.2.4 +1 abi:152 @ windows-x86_64'
R2 = Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
R2_PIN = 'cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58'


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
            check(s[1] == 1 and s[2] & 4 and s[4] + s[5] <= len(data) and s[5] > 0, 'invalid target section')
            check(s[5] == 10, 'target section wrong size')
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
            # ELF32 sh_size is already bounded by its unsigned 32-bit encoding.
            # NOBITS has no file content; never materialize its virtual zeros.
            content = None if s[1] == 8 else data[s[4]:s[4]+s[5]].hex()
            out[name] = {'type': s[1], 'flags': s[2], 'size': s[5], 'alignment': s[8], 'bytes_hex': content, '_index': i, '_offset': s[4]}
    return out


def symtab_inventory(data):
    check(len(data) >= 52 and data[:7] == b'\x7fELF\x01\x01\x01', 'invalid ELF envelope')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    check(h[1] == 1 and h[2] == 243 and h[3] == 1 and h[8] == 52 and h[11] == 40 and 0 < h[12] < 0xff00 and 0 < h[13] < h[12] and h[6] >= 52 and h[6] + h[12] * 40 <= len(data), 'invalid ELF section table')
    hs = [struct.unpack_from('<IIIIIIIIII', data, h[6] + i * 40) for i in range(h[12])]
    check(hs[0] == (0,) * 10, 'invalid ELF section table')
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
    tabs = [(i, s) for i, s in enumerate(hs) if s[1] == 2]
    check(len(tabs) == 1, 'invalid symbol table count')
    tab_index, s = tabs[0]
    check(s[9] == 16 and s[5] >= 16 and s[5] % 16 == 0 and s[4] + s[5] <= len(data) and s[6] < len(hs) and s[7] <= s[5] // 16, 'invalid symbol table')
    st = hs[s[6]]
    check(st[1] == 3 and st[5] > 0 and st[4] + st[5] <= len(data), 'invalid symbol strings')
    strings = data[st[4]:st[4] + st[5]]
    check(strings[0] == 0 and strings[-1] == 0, 'invalid symbol strings')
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
        entries.append({'index': i, 'name': strings[name:end].decode('latin-1'), 'st_name': name, 'info': info, 'other': other, 'size': size, 'value': value, 'shndx': ndx, 'section_name': section_name})
    return {'section_index': tab_index, 'section_name': section_names[tab_index], 'entries': entries}


def relocation_inventory(data):
    # allocated() validates the complete section table, including duplicate names.
    allocated(data)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    hs = [struct.unpack_from('<10I', data, h[6] + 40*i) for i in range(h[12])]
    st = hs[h[13]]
    names = data[st[4]:st[4]+st[5]]
    section_names = [names[s[0]:names.index(b'\0', s[0])].decode('latin-1') for s in hs]
    syms = symtab_inventory(data)
    fields = ('sh_name', 'sh_type', 'sh_flags', 'sh_addr', 'sh_offset', 'sh_size', 'sh_link', 'sh_info', 'sh_addralign', 'sh_entsize')
    result = []
    for i, s in enumerate(hs):
        check(s[1] != 9, 'SHT_REL unsupported')
        if s[1] != 4:
            continue
        check(s[9] == 12 and s[5] % 12 == 0 and s[4] + s[5] <= len(data), 'invalid RELA section')
        check(s[6] == syms['section_index'] and 0 < s[7] < len(hs), 'invalid RELA links')
        target = hs[s[7]]
        entries = []
        for j in range(s[5] // 12):
            pos = s[4] + j*12
            offset, info, addend = struct.unpack_from('<IIi', data, pos)
            sym, typ = info >> 8, info & 255
            check(sym < len(syms['entries']), 'invalid relocation symbol index')
            # Unknown types have unknown width; validate the starting offset only.
            width = {0: 0, 1: 4, 2: 8}.get(typ)
            check(offset < target[5] and (width is None or width <= target[5] - offset), 'relocation offset out of bounds')
            entries.append({'index': j, 'file_offset': pos, 'r_offset': offset, 'r_info': info, 'addend': addend, 'symbol_index': sym, 'type': typ, 'width': width, 'symbol': syms['entries'][sym]})
        result.append({'index': i, 'name': section_names[i], 'header': dict(zip(fields, s)), 'target_name': section_names[s[7]], 'entries': entries})
    return result


def rabin_snapshot(obj, data, env, cwd, option='-Rj', execute=None):
    check(sha(RABIN.read_bytes()) == RABIN_PIN, 'rabin2 pre-call hash mismatch')
    proc = (execute or subprocess.run)([str(RABIN), option, str(obj)], cwd=cwd, env=env, capture_output=True, timeout=120)
    reasons = []
    for path, expected, label in ((RABIN, RABIN_PIN, 'rabin2'), (obj, sha(data), 'object')):
        try:
            if sha(path.read_bytes()) != expected:
                reasons.append(label + ' post-call hash mismatch')
        except OSError as exc:
            reasons.append(label + ' post-call hash unavailable: ' + str(exc))
    if reasons:
        return {'posthash_reasons': reasons}
    text = proc.stdout.decode('utf-8', errors='replace')
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    rows = parsed.get('relocs') if isinstance(parsed, dict) else None
    assessment = assess_relocations(data, rows) if isinstance(rows, list) else None
    if proc.returncode != 0:
        status = 'tool_exit_nonzero'
    elif not isinstance(rows, list):
        status = 'invalid_relocation_json'
    elif assessment.get('status') == 'missing_required_fields':
        status = 'missing_required_fields'
    elif not assessment['partial_match']:
        status = 'partial_multiset_mismatch'
    else:
        status = 'addend_section_missing'
    def sanitize(value):
        return value.replace(str(cwd), '<temp>').replace(str(RABIN), '<rabin2>')
    return {'stdout': sanitize(text), 'stderr': sanitize(proc.stderr.decode('utf-8', errors='replace')), 'returncode': proc.returncode, 'entries': len(rows) if isinstance(rows, list) else None, 'assessment': assessment, 'status': status, 'posthash_reasons': reasons, 'trusted_equality': False}


def assess_relocations(data, rows):
    from collections import Counter
    inventory = relocation_inventory(data)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    headers = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
    expected = []
    for section in inventory:
        target = headers[section['header']['sh_info']]
        for entry in section['entries']:
            expected.append((target[4] + entry['r_offset'], entry['type'], entry['symbol']['name']))
    actual = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('paddr'), int) or not isinstance(row.get('ntype'), int) or not isinstance(row.get('name'), str):
            return {'partial_match': False, 'status': 'missing_required_fields', 'reason': 'missing paddr, ntype or symbol name; raw addend unavailable'}
        actual.append((row['paddr'], row['ntype'], row['name']))
    a, b = Counter(expected), Counter(actual)
    return {'partial_match': a == b, 'expected_count': len(expected), 'reported_count': len(actual), 'missing': [[*k, n] for k, n in (a-b).items()], 'extra': [[*k, n] for k, n in (b-a).items()], 'reason': 'raw addend and relocation section identity omitted; paddr checked against ELF target sh_offset + r_offset, vaddr not assumed raw'}


def raw_comparison(obj, data, env, cwd, execute):
    inventory = relocation_inventory(data)
    sections = []
    for sec in inventory:
        start, size = sec['header']['sh_offset'], sec['header']['sh_size']
        records = []
        for entry in sec['entries']:
            pos = entry['file_offset']
            proc = execute([str(R2), '-2', '-NN', '-n', '-q', '-c', 'p8j 12 @ ' + str(pos), str(obj)], cwd=cwd, env=env, capture_output=True, timeout=120)
            check(proc.returncode == 0, 'r2 raw read failed')
            values = json.loads(proc.stdout.decode('utf-8'))
            check(isinstance(values, list) and len(values) == 12 and all(type(x) is int and 0 <= x <= 255 for x in values), 'invalid r2 raw JSON')
            raw = bytes(values)
            check(raw == data[pos:pos+12] == struct.pack('<IIi', entry['r_offset'], entry['r_info'], entry['addend']), 'raw relocation mismatch')
            records.append({'offset': pos, 'hex': raw.hex(), 'r2_stdout': proc.stdout.decode('utf-8').strip()})
        check(b''.join(bytes.fromhex(r['hex']) for r in records) == data[start:start+size], 'section raw envelope mismatch')
        sections.append({'name': sec['name'], 'offset': start, 'size': size, 'raw_hex': data[start:start+size].hex(), 'records': records})
    check(any(s['records'] for s in sections), 'no relocations')
    return sections


def mutation_controls(obj, data, env, cwd, execute, objects_to_check, mode, variant):
    inventory = relocation_inventory(data)
    entry = next(e for s in inventory for e in s['entries'])
    pos = entry['file_offset']
    cases = {}
    for name in ('unknown_type', 'mutated_addend', 'malformed_elf'):
        mutated = bytearray(data)
        if name == 'unknown_type':
            mutated[pos+4] = 255
        elif name == 'mutated_addend':
            struct.pack_into('<i', mutated, pos+8, -1234567)
        else:
            mutated[0] = 0
        path = Path(cwd) / (mode + '-' + variant + '-' + name + '.o')
        path.write_bytes(mutated)
        before = sha(mutated)
        objects_to_check['mutation ' + mode + ' ' + variant + ' ' + name] = (path, before)
        proc = execute([str(R2), '-2', '-NN', '-n', '-q', '-c', 'p8j 12 @ ' + str(pos), str(path)], cwd=cwd, env=env, capture_output=True, timeout=120)
        check(sha(path.read_bytes()) == before, 'mutation posthash mismatch')
        check(proc.returncode == 0, 'mutation r2 failed')
        values = json.loads(proc.stdout.decode('utf-8'))
        check(isinstance(values, list) and len(values) == 12 and all(type(x) is int and 0 <= x <= 255 for x in values), 'invalid mutation output')
        check(bytes(values) == bytes(mutated[pos:pos+12]), 'mutation raw mismatch')
        try:
            parsed = relocation_inventory(bytes(mutated))
        except ValueError as exc:
            check(name == 'malformed_elf', 'unexpected parser failure')
            parser = 'rejected: ' + str(exc)
        else:
            check(name != 'malformed_elf', 'malformed ELF accepted')
            actual = next(e for s in parsed for e in s['entries'] if e['file_offset'] == pos)
            check(struct.pack('<IIi', actual['r_offset'], actual['r_info'], actual['addend']) == bytes(values), 'mutation parser mismatch')
            check(actual['type'] == 255 if name == 'unknown_type' else actual['addend'] == -1234567, 'mutation not detected')
            parser = {'type': actual['type'], 'addend': actual['addend']}
        cases[name] = {'object_sha256_before': before, 'object_sha256_after': sha(path.read_bytes()), 'offset': pos, 'bytes_hex': bytes(values).hex(), 'r2_stdout': proc.stdout.decode('utf-8').strip(), 'parser': parser}
    return cases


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
    paths['rabin2'] = RABIN
    paths['r2'] = R2
    pins = dict(PINS, rabin2=RABIN_PIN, r2=R2_PIN)
    if source is not None: paths['source'] = Path(source)
    result = {'passed': False, 'local_checks_passed': False, 'independent_local_passed': False, 'original_source_contains_inline_asm': True, 'pure_c': False, 'scope': 'local object section comparison only; no source-to-image, linking, execution or hardware claim', 'inputs': {}, 'modes': {}, 'posthash_status': 'not_run', 'posthash_reasons': []}
    before = {}
    snapshots = {}
    objects_to_check = {}
    def verify(items):
        for label, (path, expected) in items.items():
            try:
                if sha(path.read_bytes()) != expected:
                    result['posthash_reasons'].append(label + ' posthash mismatch')
            except OSError as exc:
                result['posthash_reasons'].append(label + ' posthash unavailable: ' + str(exc))

    def execute(*args, **kwargs):
        try:
            return subprocess.run(*args, **kwargs)
        finally:
            verify({k: (path, pins[k]) for k, path in paths.items()})
            verify({'snapshot ' + k: item for k, item in snapshots.items()})
            verify(objects_to_check)
            guard()

    def guard():
        check(not result['posthash_reasons'], 'posthash verification failed')

    class CheckedTemporaryDirectory(tempfile.TemporaryDirectory):
        def __exit__(self, *args):
            result['snapshot_after'] = {}
            for k, (path, expected) in snapshots.items():
                try:
                    value = sha(path.read_bytes())
                    result['snapshot_after'][k] = value
                    if value != expected:
                        result['posthash_reasons'].append('snapshot ' + k + ' posthash mismatch')
                except OSError as exc:
                    result['snapshot_after'][k] = None
                    result['posthash_reasons'].append('snapshot ' + k + ' posthash unavailable: ' + str(exc))
            verify(objects_to_check)
            return super().__exit__(*args)
    try:
        for k, p in paths.items():
            result['inputs'][k] = {'path': str(p), 'before': None, 'pin': pins[k]}
            try:
                before[k] = p.read_bytes()
                result['inputs'][k]['before'] = sha(before[k])
            except OSError as exc:
                result['posthash_reasons'].append(k + ' prehash unavailable: ' + str(exc))
        check(len(before) == len(paths), 'input prehash unavailable')
        for k, data in before.items():
            check(sha(data) == pins[k], k + ' pin mismatch')
        version = execute([str(RABIN), '-v'], capture_output=True, timeout=120)
        guard()
        result['rabin2_version'] = version.stdout.decode('utf-8', errors='replace')
        check(version.returncode == 0 and result['rabin2_version'].splitlines()[0] == VERSION, 'rabin2 version mismatch')
        split = split_source(before['source'])
        manifest = json.loads(before['manifest'])
        entries = [e for e in manifest['files'] if e.get('destination') == 'src/native/receive/state_leaf_reads.c']
        units = [e for e in manifest['native_units'] if e.get('curated_unit') == 'src/native/receive/state_leaf_reads.c']
        check(len(entries) == 1 and entries[0]['sha256'] == PINS['source'] and len(units) == 1 and units[0]['profile'] == 'queue-consumer-a0-a5', 'manifest unit mismatch')
        flags = manifest['code_profiles']['queue-consumer-a0-a5']
        inventories = {}
        with CheckedTemporaryDirectory(prefix='d4e0 split ') as td:
            t = Path(td); inc = t / 'include'; inc.mkdir()
            hdr = inc / 'stdint.h'
            srcs = {'original': t / 'original.c', 'split': t / 'split.c'}
            snapshots.update({'original': (srcs['original'], PINS['source']), 'split': (srcs['split'], sha(split)), 'stdint.h': (hdr, PINS['stdint.h'])})
            hdr.write_bytes(before['stdint.h'])
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update({'TEMP': td, 'TMP': td, 'TMPDIR': td})
            srcs['original'].write_bytes(before['source']); srcs['split'].write_bytes(split)
            result['snapshot_before'] = {}
            for k, (p, expected) in snapshots.items():
                try:
                    value = sha(p.read_bytes())
                    result['snapshot_before'][k] = value
                    if value != expected:
                        result['posthash_reasons'].append('snapshot ' + k + ' prehash mismatch')
                except OSError as exc:
                    result['snapshot_before'][k] = None
                    result['posthash_reasons'].append('snapshot ' + k + ' prehash unavailable: ' + str(exc))
            guard()
            for mode in ('c', 'cpp'):
                objects = {}
                for variant, src in srcs.items():
                    common = [str(paths['clang']), *flags[mode], '-nostdinc', '-isystem', str(inc)]
                    allowed = {canonical(str(src)), canonical(str(hdr))}
                    proc = execute([*common, '-E', '-H', str(src)], cwd=td, env=env, capture_output=True, timeout=120)
                    guard()
                    check(proc.returncode == 0, mode + ' preprocess failed')
                    trace = proc.stderr.decode('utf-8').splitlines()
                    check(len(trace) == 1 and trace[0].startswith('. ') and canonical(c_path(trace[0][2:])) == canonical(str(hdr)), mode + ' unexpected include trace')
                    preprocessor_markers(proc.stdout.decode('utf-8'), allowed, mode)
                    obj = t / (mode + variant + '.o'); dep = t / (mode + variant + '.d')
                    extra = []
                    if foreign:
                        extra_header = inc / 'foreign.h'; extra_header.write_text('/* unexpected */\n')
                        extra = ['-include', str(extra_header)]
                    comp = execute([*common, *extra, '-H', '-MD', '-MF', str(dep), '-c', str(src), '-o', str(obj)], cwd=td, env=env, capture_output=True, timeout=120)
                    guard()
                    check(comp.returncode == 0, mode + ' compile failed')
                    target, deps = depfile(dep.read_text(encoding='utf-8'))
                    check(canonical(target if os.path.isabs(target) else os.path.join(td, target)) == canonical(str(obj)), mode + ' unexpected depfile target')
                    check_dependencies(deps, allowed, td, mode)
                    check(comp.stderr.decode('utf-8').splitlines() == trace, mode + ' compile unexpected include trace')
                    objects[variant] = obj.read_bytes()
                    objects_to_check['object ' + mode + ' ' + variant] = (obj, sha(objects[variant]))
                    receipts = result['modes'].setdefault(mode, {}).setdefault('rabin2', {}).setdefault(variant, {})
                    receipts['requested_rj'] = rabin_snapshot(obj, objects[variant], env, td, '-rj', execute=execute)
                    result['posthash_reasons'].extend(receipts['requested_rj']['posthash_reasons'])
                    guard()
                    receipts['raw_r2'] = raw_comparison(obj, objects[variant], env, td, execute)
                    receipts['mutation_controls'] = mutation_controls(obj, objects[variant], env, td, execute, objects_to_check, mode, variant)
                    receipts['alternate_A_Rj'] = rabin_snapshot(obj, objects[variant], env, td, '-ARj', execute=execute)
                    receipts['relocations_Rj'] = rabin_snapshot(obj, objects[variant], env, td, execute=execute)
                    receipt = receipts['relocations_Rj']
                    result['posthash_reasons'].extend(receipt['posthash_reasons'])
                    guard()
                    if 'status' in receipt:
                        check(receipt['status'] == 'addend_section_missing', receipt['status'])
                inventories[mode] = {k: {'symtab': symtab_inventory(v), 'relocations': relocation_inventory(v)} for k, v in objects.items()}
                a, b = compare(objects['original'], objects['split'])
                result['modes'][mode].update({'manifest_flags': flags[mode], 'object_sha256': {k: sha(v) for k, v in objects.items()}, 'original_allocated': allocated(objects['original']), 'split_allocated': b, 'negative_controls': negative_controls(objects['original'], objects['split'])})

        for k, p in paths.items():
            result['inputs'][k]['after'] = sha(p.read_bytes())
            if result['inputs'][k]['after'] != pins[k]:
                result['posthash_reasons'].append(k + ' posthash mismatch')
        guard()
        snapshots.clear()
        objects_to_check.clear()
        version_after = execute([str(RABIN), '-v'], capture_output=True, timeout=120)
        guard()
        check(version_after.returncode == 0 and version_after.stdout == version.stdout, 'rabin2 post-version mismatch')
        result['rabin2_version_after'] = version_after.stdout.decode('utf-8', errors='replace')
        for mode, inventory in inventories.items():
            result['modes'][mode]['symtab_inventory'] = {k: v['symtab'] for k, v in inventory.items()}
            result['modes'][mode]['relocation_inventory'] = {k: v['relocations'] for k, v in inventory.items()}
        raise ValueError('rabin2 -rj is radare output, not relocations; -Rj omits raw addends and relocation section identity, so exact equality is unproven')
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        for k, p in paths.items():
            entry = result['inputs'].setdefault(k, {'path': str(p), 'pin': pins[k], 'before': None})
            try:
                entry['after'] = sha(p.read_bytes())
                if entry['after'] != pins[k]:
                    result['posthash_reasons'].append(k + ' posthash mismatch')
            except OSError as exc:
                entry['after'] = None
                result['posthash_reasons'].append(k + ' posthash unavailable: ' + str(exc))
        if len(result.get('snapshot_after', {})) != 3:
            result['posthash_reasons'].append('temporary snapshot posthash not observed')
        if 'snapshot_before' not in result:
            result['posthash_reasons'].append('temporary snapshot prehash not observed')
        result['posthash_status'] = 'failed' if result['posthash_reasons'] else 'passed'
        if result['posthash_status'] == 'failed':
            result['error'] = 'posthash verification failed'
            result['modes'] = {}
            result['inputs'] = {}
            for key in ('snapshot_before', 'snapshot_after', 'rabin2_version', 'rabin2_version_after'):
                result.pop(key, None)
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
