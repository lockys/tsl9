#!/usr/bin/env python3
"""Targeted read-only inventory. No project helper is executed."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIN = 'c3595203da699bba418a44d4b763b2a769fcc5a451ba695cfccc48621d4e3ea1'
LOCK = 'experiments/v4160-formal-pure-c-blockers-turn/snapshot.json'
IMAGE = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PAYLOAD = 'src/native/tx_candidate/full-image-payload.json'
GAPS = 'src/native/receive/opaque_allowed_gaps.c'
SCRIPTS = ['scripts/verify-source-aggregate.py', 'scripts/verify-source-layout.py', 'scripts/verify-conditional-full-payload-link.py', 'scripts/source-ota-epilogue.py']

def sha(data):
    return hashlib.sha256(data).hexdigest()

def mask(raw):
    text = re.sub(r'\\\r?\n', '', raw.decode('utf-8'))
    out = list(text)
    i = 0
    while i < len(text):
        start = i
        if text.startswith('//', i):
            end = text.find('\n', i + 2); i = len(text) if end < 0 else end
        elif text.startswith('/*', i):
            end = text.find('*/', i + 2)
            if end < 0: raise ValueError('unterminated comment')
            i = end + 2
        elif text[i] in "\"'":
            q = text[i]; i += 1
            while i < len(text) and text[i] != q:
                if text[i] in '\r\n': raise ValueError('unterminated literal')
                if text[i] == '\\': i += 1
                i += 1
            if i >= len(text): raise ValueError('unterminated literal')
            i += 1
        else:
            i += 1; continue
        for j in range(start, i):
            if text[j] not in '\r\n': out[j] = ' '
    return ''.join(out)

def asm(raw):
    s = mask(raw)
    return [{'line': s.count('\n', 0, m.start()) + 1, 'token': m.group(1)} for m in re.finditer(r'\b(asm|__asm|__asm__)\b\s*(?:(?:volatile|__volatile|__volatile__)\s*)?\(', s)]

def gaps(raw):
    s = mask(raw)
    out = []
    pat = r'\b(tsl9_opaque_gap_([0-9a-f]+))\s*\[\s*(\d+)\s*\][^;]*?=\s*\{([^}]*)\}'
    for m in re.finditer(pat, s, re.S):
        values = re.findall(r'0x[0-9a-fA-F]+|\b\d+\b', m.group(4))
        data = bytes(int(v, 0) for v in values)
        size = int(m.group(3)); start = int(m.group(2), 16)
        if len(data) != size: raise ValueError('gap length: ' + m.group(1))
        out.append({'symbol': m.group(1), 'start': start, 'end': start + size, 'length': size, 'sha256': sha(data)})
    if not out: raise ValueError('no gaps')
    return out

def ranges(raw, image):
    result = []
    for r in json.loads(raw)['ranges']:
        data = bytes.fromhex(r['hex']); start = r['start']; end = r['end']
        if start < 0x8000 or end <= start or end - 0x8000 > len(image) or len(data) != end-start: raise ValueError('payload length/range')
        if sha(data) != r['sha256'] or data != image[start-0x8000:end-0x8000]: raise ValueError('payload reference mismatch')
        result.append({'start': start, 'end': end, 'length': len(data), 'sha256': sha(data), 'reference_equal': True})
    if len(result) != 2: raise ValueError('payload count')
    return result

def load():
    lockraw = (ROOT / LOCK).read_bytes()
    if sha(lockraw) != PIN: raise ValueError('reviewed snapshot pin')
    pins = json.loads(lockraw)['sha256']
    paths = {p for p in pins if p.startswith('src/native/') and p.endswith(('.c', '.h', '.cpp', '.hpp', '.inc'))}
    paths.update([PAYLOAD, IMAGE, 'src/source-manifest.json', 'src/source-build-manifest.json'] + SCRIPTS)
    blobs = {}
    for p in sorted(paths):
        b = (ROOT / p).read_bytes()
        if sha(b) != pins[p]: raise ValueError('pin: ' + p)
        blobs[p] = b
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / 'src/native').rglob('*') if p.is_file() and p.suffix in ('.c','.h','.cpp','.hpp','.inc')}
    if actual != {p for p in paths if p.startswith('src/native/') and p.endswith(('.c','.h','.cpp','.hpp','.inc'))}: raise ValueError('native path set drift')
    return blobs

def inventory(b):
    native = [p for p in b if p.startswith('src/native/') and p.endswith(('.c','.h','.cpp','.hpp','.inc'))]
    hits = {p: asm(b[p]) for p in native}; hits = {p:v for p,v in hits.items() if v}
    g = gaps(b[GAPS]); r = ranges(b[PAYLOAD], b[IMAGE])
    return {'passed': False, 'scope': 'formal src base actual; no experiment replacement', 'counts': {'native_files_scanned': len(native), 'inc_files_scanned': sum(p.endswith('.inc') for p in native), 'asm_files': len(hits), 'asm_occurrences': sum(map(len,hits.values())), 'opaque_gaps': len(g), 'opaque_gap_bytes': sum(x['length'] for x in g), 'payload_ranges': len(r), 'payload_bytes': sum(x['length'] for x in r), 'experiment_replacements': 0}, 'asm': hits, 'gaps': g, 'payload': r, 'reference_sha256': sha(b[IMAGE]), 'build_support': [{'evidence':'scripts/verify-source-aggregate.py:42; scripts/verify-source-layout.py:27','role':'historical object symbol/section mapping input'}, {'evidence':'scripts/verify-conditional-full-payload-link.py:150-174','role':'generated assembly byte provider object'}, {'evidence':'scripts/verify-source-layout.py:54-57,102-110','role':'seven numeric link witnesses; strict undefined only'}, {'evidence':'scripts/source-ota-epilogue.py:176','role':'direct .inc reference'}]}

def main():
    try:
        b = load(); result = inventory(b)
        if load() != b: raise ValueError('input changed')
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, UnicodeError) as e:
        print(json.dumps({'passed': False, 'error': str(e)}))
    return 1

if __name__ == '__main__': sys.exit(main())
