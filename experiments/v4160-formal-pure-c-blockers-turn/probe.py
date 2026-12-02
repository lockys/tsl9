#!/usr/bin/env python3
"""Read-only local inventory; no imported project code, compiler, or target execution."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SCRIPTS = ['scripts/verify-curated-source.py', 'scripts/generate-source-build-manifest.py',
           'scripts/source-build-support.py', 'scripts/verify-source-aggregate.py',
           'scripts/verify-source-layout.py', 'scripts/verify-conditional-full-payload-link.py',
           'scripts/verify-conditional-tx-storage.py', 'scripts/source-ota-epilogue.py']
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIAGNOSTIC_BIN = 'artifacts/offline-images/ID2966-V4.1.60-source-image-fidelity/NOT-FLASH-VALIDATED-original-layout.bin'
HISTORICAL_OBJECT = 'experiments/tsl9-original-layout/build/event-word-table-data-v1/c/split-C-payload.o'
EXTRA = ['src/source-manifest.json', 'src/source-build-manifest.json', 'src/compact-layout.json', BIN, DIAGNOSTIC_BIN, HISTORICAL_OBJECT] + SCRIPTS


def digest(b):
    return hashlib.sha256(b).hexdigest()


def paths():
    return sorted(set(EXTRA) | {p.relative_to(ROOT).as_posix() for p in (ROOT / 'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts})


def load():
    return {p: (ROOT / p).read_bytes() for p in paths()}


def splice(text):
    # Phase 2 deletes both characters (or all three for CRLF), including inside
    # comments and literals. Map every surviving character to its physical line.
    chars, lines = [], []
    line, i = 1, 0
    while i < len(text):
        length = 3 if text.startswith('\\\r\n', i) else 2 if text.startswith('\\\n', i) else 0
        if length:
            i += length
            line += 1
        else:
            chars.append(text[i])
            lines.append(line)
            if text[i] == '\n':
                line += 1
            i += 1
    return ''.join(chars), lines


def mask_spliced(text):
    # Phase 3: comments and literals cannot expose tokens. Reject unresolved
    # constructs rather than reporting tokens from malformed input.
    out = list(text)
    i = 0
    while i < len(text):
        start = i
        if text.startswith('//', i):
            end = text.find('\n', i + 2)
            i = len(text) if end < 0 else end
        elif text.startswith('/*', i):
            end = text.find('*/', i + 2)
            if end < 0:
                raise ValueError('unterminated comment')
            i = end + 2
        elif text[i] in ('"', "'"):
            quote = text[i]
            i += 1
            while i < len(text) and text[i] != quote:
                if text[i] in '\r\n':
                    raise ValueError('unterminated literal')
                if text[i] == '\\':
                    i += 1
                    if i >= len(text) or text[i] in '\r\n':
                        raise ValueError('unterminated literal')
                i += 1
            if i == len(text):
                raise ValueError('unterminated literal')
            i += 1
        else:
            i += 1
            continue
        for j in range(start, i):
            if text[j] not in '\r\n':
                out[j] = ' '
    return ''.join(out)


def masked(text):
    return mask_spliced(splice(text)[0])


def findings(blobs):
    result = {}
    for path, raw in sorted(blobs.items()):
        if not path.startswith('src/native/') or not path.endswith(('.c', '.h', '.cpp', '.hpp', '.inc')):
            continue
        spliced, lines = splice(raw.decode('utf-8'))
        text = mask_spliced(spliced)
        hits = []
        for match in re.finditer(r'\b(?:asm|__asm|__asm__)\b\s*(?:(?:volatile|__volatile|__volatile__)\s*)?\(', text):
            start = text.rfind('\n', 0, match.start()) + 1
            prefix = text[start:match.start()]
            kind = 'macro_definition' if re.match(r'^\s*#\s*define\b', prefix) else ('register_asm_label' if re.search(r'\bregister\b', prefix) else 'asm_syntax')
            hits.append({'line': lines[match.start()], 'kind': kind, 'token': re.sub(r'\s+', ' ', match.group()).strip()})
        if hits:
            result[path] = hits
    return result


def include_references(blobs):
    # Literal include directives only; no macro expansion or include-path search.
    result = []
    for path, raw in sorted(blobs.items()):
        if not path.startswith('src/native/') or not path.endswith(('.c', '.h', '.cpp', '.hpp', '.inc')):
            continue
        text, lines = splice(raw.decode('utf-8'))
        visible = mask_spliced(text)
        for directive in re.finditer(r'^[ \t]*#[ \t]*include\b', visible, re.MULTILINE):
            # Comments between directive tokens are whitespace in phase 3.
            pos = directive.end()
            while pos < len(text):
                if text[pos] in ' \t\r':
                    pos += 1
                elif text.startswith('/*', pos):
                    end_comment = text.find('*/', pos + 2)
                    if end_comment < 0 or '\n' in text[pos:end_comment]:
                        break
                    pos = end_comment + 2
                else:
                    break
            if pos >= len(text) or text[pos] not in '<"':
                continue
            opening = text[pos]
            closing = '>' if opening == '<' else '"'
            end = text.find(closing, pos + 1)
            if end < 0 or '\n' in text[pos + 1:end] or end == pos + 1:
                continue
            result.append({'path': path, 'line': lines[directive.start()],
                           'target': text[pos + 1:end], 'form': 'quote' if opening == '"' else 'angle'})
    return result


def inventory(blobs):
    build = json.loads(blobs['src/source-build-manifest.json'])
    source = json.loads(blobs['src/source-manifest.json'])
    records = build['files']
    if len({x['destination'] for x in records}) != len(records):
        raise ValueError('duplicate build destination')
    for item in records:
        p = item['destination']
        if p not in blobs or digest(blobs[p]) != item['sha256']:
            raise ValueError('build file hash: ' + p)
    units = {x['curated_unit']: x['name'] for x in build['native_units'] + build['native_data_units'] + [build['opaque'], build['window']]}
    payload = json.loads(blobs['src/native/tx_candidate/full-image-payload.json'])
    ranges = []
    for item in payload['ranges']:
        raw = bytes.fromhex(item['hex'])
        if len(raw) != item['end'] - item['start'] or digest(raw) != item['sha256']:
            raise ValueError('opaque payload range hash')
        ranges.append({k: item[k] for k in ('start', 'end', 'sha256')})
    opaque = blobs[build['opaque']['curated_unit']].decode('utf-8')
    gaps = [{'symbol': m.group(1), 'start': int(m.group(2), 16), 'size': int(m.group(3))} for m in re.finditer(r'\b(tsl9_opaque_gap_([0-9a-f]+))\s*\[\s*(\d+)\s*\]', masked(opaque))]
    if not gaps:
        raise ValueError('opaque gaps missing')
    hits = findings(blobs)
    return {'manifest_files': len(records), 'source_manifest_files': len(source['files']),
            'units': units, 'asm_lexical': hits, 'include_references': include_references(blobs),
            'c_fragments_scanned': sorted(p for p in blobs if p.startswith('src/native/') and p.endswith('.inc')),
            'opaque_gaps': gaps, 'payload_ranges': ranges,
            'opaque_unit': build['opaque'], 'window_unit': build['window'],
            'object_dependencies': [
                {'path': HISTORICAL_OBJECT, 'role': 'historical symbol/section mapping input, not source implementation', 'evidence': 'scripts/verify-source-aggregate.py:42; scripts/verify-source-layout.py:27'},
                {'path': '<output>/opaque-provider-{c,cpp}.o', 'role': 'generated from assembly .byte providers, not imported C source', 'evidence': 'scripts/verify-conditional-full-payload-link.py:150-174'},
                {'path': '<output>/NOT-FLASHABLE-tx-composite-{c,cpp}.o', 'role': 'linked TX composite from entry, ordered body and return leaf objects', 'evidence': 'scripts/verify-source-aggregate.py:121-125'}],
            'numeric_witnesses': {'evidence': 'scripts/verify-source-layout.py:54-57,102-110', 'symbols': {
                'tsl9_boot_resident_40000': '0x40000', 'tsl9_incoming_external_14056': '0x14056',
                'tsl9_input_state_decoders_static_data_1ab48': '0x1ab48', 'tsl9_record_field_transitions_static_data_1a078': '0x1a078',
                'tsl9_registered_callbacks_static_data_1a638': '0x1a638', 'tsl9_settings_default_data_1a69c': '0x1a69c',
                '__tsl9v4160_data_2000b18c': '0x2000b18c'}}}


def guard_findings(blobs, expected):
    actual = digest(json.dumps(findings(blobs), sort_keys=True, separators=(',', ':')).encode())
    if actual != expected:
        raise ValueError('asm inventory drift')


def analyze(blobs, lock):
    if set(blobs) != set(lock['sha256']):
        raise ValueError('snapshot path set changed')
    for p, value in blobs.items():
        if digest(value) != lock['sha256'][p]:
            raise ValueError('snapshot pin: ' + p)
    guard_findings(blobs, lock['asm_sha256'])
    inv = inventory(blobs)
    if digest(json.dumps(inv, sort_keys=True, separators=(',', ':')).encode()) != lock['inventory_sha256']:
        raise ValueError('inventory drift')
    return inv


def main():
    try:
        lock = json.loads((HERE / 'snapshot.json').read_text(encoding='utf-8'))
        first = load()
        inv = analyze(first, lock)
        if load() != first:
            raise ValueError('input changed during read')
        print(json.dumps({'passed': False, 'snapshot_verified': True, 'inventory': inv,
                          'limitations': 'static lexical inventory; no preprocessor, compiler, link, target or hardware'}, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, UnicodeError) as exc:
        print(json.dumps({'passed': False, 'snapshot_verified': False, 'error': str(exc)}))
    return 1


if __name__ == '__main__':
    sys.exit(main())
