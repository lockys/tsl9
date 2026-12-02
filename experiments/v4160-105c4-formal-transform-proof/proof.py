#!/usr/bin/env python3
"""In-memory source split only; never builds or changes formal inputs."""
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
NAME = 'tsl9_feature_state_records_provider_105c4'
FILES = {
    'source': ('src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'manifest': ('src/source-manifest.json', '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479'),
    'build_manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
    'spec': ('scripts/generate-source-build-manifest.py', '7c1fd60502256a51bd2807e5b95b0969dc801095765d04293815b5ffe25e52ae'),
    'reference': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
    'candidate_basis': ('experiments/v4160-105c4-formal-split-candidate/README.md', '037251d00f68a741a1baf5f5b9520fdc9816666b60b8fe3dcb77208a39ad4ee4'),
    'leaf': ('experiments/v4160-105c4-formal-transform-proof/leaf.c', 'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead'),
}
DECL = ('\n#ifdef __cplusplus\nextern "C"\n#endif\nextern uint32_t ' + NAME + '(const volatile uint8_t *p);\n')

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def mask_c(s):
    """Mask strings/comments, preserving offsets and newlines; fail on unterminated text."""
    out = list(s); i = 0
    while i < len(s):
        start = i
        if s.startswith('//', i):
            end = s.find('\n', i); i = len(s) if end < 0 else end
        elif s.startswith('/*', i):
            end = s.find('*/', i + 2); need(end >= 0, 'unterminated comment'); i = end + 2
        elif s[i] in "\"'":
            quote = s[i]; i += 1
            while i < len(s) and s[i] != quote:
                if s[i] == '\\': i += 1
                i += 1
            need(i < len(s), 'unterminated literal'); i += 1
        else:
            i += 1; continue
        for j in range(start, i):
            if s[j] != '\n': out[j] = ' '
    return ''.join(out)

def logical_c(s):
    # Translation phase 2 precedes comment recognition. Keep original offsets.
    chars = []; offsets = []; i = 0
    while i < len(s):
        if s.startswith('\\\r\n', i):
            i += 3; continue
        if s.startswith('\\\n', i):
            i += 2; continue
        chars.append(s[i]); offsets.append(i); i += 1
    return ''.join(chars), offsets

def span(s, name):
    logical, offsets = logical_c(s)
    masked = mask_c(logical)
    directives = list(re.finditer(r'(?m)^[ \t\r\f\v]*#[^\n]*', masked))
    scan = list(masked)
    for directive in directives:
        scan[directive.start():directive.end()] = ' ' * (directive.end() - directive.start())
    scan = ''.join(scan)
    pat = r'(?m)^REGION\s+void\s+' + re.escape(name) + r'\s*\(void\)\s*\{'
    matches = list(re.finditer(pat, scan))
    need(len(matches) != 0, 'missing target' if name == NAME else 'missing neighbor')
    need(len(matches) == 1, 'duplicate target' if name == NAME else 'duplicate neighbor')
    m = matches[0]; pos = m.end() - 1; depth = 0; conditional = 0
    for directive in directives:
        if directive.start() >= m.start(): break
        kind = re.match(r'\s*#\s*(\w+)', directive.group())
        if kind and kind.group(1) in ('if', 'ifdef', 'ifndef'): conditional += 1
        elif kind and kind.group(1) == 'endif': conditional -= 1
        need(conditional >= 0, 'ambiguous directive boundary')
    need(conditional == 0, 'ambiguous directive boundary')
    need(not any(m.start() <= d.start() < pos for d in directives), 'directive in function')
    for i in range(pos, len(scan)):
        if any(d.start() <= i < d.end() for d in directives):
            raise ValueError('directive in function')
        if scan[i] == '{': depth += 1
        elif scan[i] == '}':
            depth -= 1
            if depth == 0: return offsets[m.start()], offsets[i] + 1
    raise ValueError('unbalanced function')

def transform(source, baseline):
    # Definitions are located before identity guards so negative controls exercise real guards.
    start, end = span(source, NAME)
    bs, be = span(baseline, NAME)
    logical, _ = logical_c(source)
    need(not re.search(r'(?m)^[ \t]*#\s*define\b[^\n]*\b' + NAME + r'\b', mask_c(logical)), 'alias or macro use')
    need(source.count(NAME) == 3, 'alias or unexpected name use')
    for neighbor in ('tsl9_feature_state_records_block_105c0', 'tsl9_feature_state_records_provider_105d0'):
        a, b = span(source, neighbor); x, y = span(baseline, neighbor)
        need(source[a:b] == baseline[x:y], 'neighbor changed')
    need(source[start:end] == baseline[bs:be], 'target changed')
    need(source[:start] == baseline[:bs] and source[end:] == baseline[be:], 'surrounding changed')
    derived = source[:start] + source[end:] + DECL
    need(derived == baseline[:bs] + baseline[be:] + DECL, 'unexpected transformation')
    return derived

def snapshots():
    result = {}
    for key, (path, digest) in FILES.items():
        data = (ROOT / path).read_bytes()
        need(sha(data) == digest, key + ' pin mismatch')
        result[key] = data
    return result

def run():
    data = snapshots(); source = data['source'].decode('utf-8')
    derived = transform(source, source)
    leaf = data['leaf'].decode('utf-8')
    need(leaf.count(NAME) == 1 and 'asm' not in leaf and '#define' not in leaf, 'leaf identity')
    need(data['reference'][0x105c4-0x8000:0x105d0-0x8000].hex() == '034535007115133515008280', 'reference leaf mismatch')
    manifest = json.loads(data['manifest']); json.loads(data['build_manifest'])
    # A proposal, not input to a generator and not a guard modification.
    model = {'base_manifest_sha256': sha(data['manifest']), 'source_sha256': sha(derived.encode()),
             'leaf_sha256': sha(data['leaf']), 'new_unit': 'feature_state_records_105c4.c',
             'status': 'data model only; provenance and formal guard deltas unresolved'}
    need(manifest == copy.deepcopy(manifest), 'manifest copy')
    start, end = span(source, NAME)
    nstart, nend = span(source, 'tsl9_feature_state_records_block_105c0')
    alias_pos = source.index(NAME, end)
    alias_line_start = source.rfind('\n', 0, alias_pos) + 1
    alias_line_end = source.index('\n', alias_pos)
    mutants = {
        'missing target': source[:start] + source[end:],
        'duplicate target': source + '\n' + source[start:end],
        'surrounding changed': '/* mutation */\n' + source,
        'neighbor changed': source[:nstart] + source[nstart:nend].replace('REGS;', 'REGS; /* mutation */', 1) + source[nend:],
        'alias or macro use': source[:alias_line_start] + '#define alias ' + NAME + source[alias_line_end:],
    }
    negatives = {}
    for reason, mutant in mutants.items():
        need(mutant != source, reason + ' mutation did not apply')
        if reason == 'alias or macro use':
            need(mutant.count(NAME) == source.count(NAME), 'alias count changed')
        try: transform(mutant, source)
        except ValueError as exc:
            need(str(exc) == reason, reason + ': unexpected rejection: ' + str(exc)); negatives[reason] = str(exc)
        else: raise ValueError(reason + ': accepted')
    return {'passed': False, 'transformation_checks_passed': True, 'baseline_sha256': sha(data['source']),
            'candidate_sha256': sha(derived.encode()), 'removed_sha256': sha(source[start:end].encode()),
            'removed_offsets': [start, end], 'appended_declaration': DECL, 'non_target_bytes_exact': True,
            'input_pins': {k: sha(v) for k, v in data.items()}, 'candidate_manifest_model': model,
            'negative_guards': negatives,
            'limitations': ['candidate is a source proposal, not validated machine code', 'reference and caller coverage is limited',
                            'ET_REL provenance, ABI compatibility, layout and formal integration remain unproved',
                            'token-paste aliases are unresolved',
                            'no generator, compiler, target or hardware executed']}

def main():
    try: result = run()
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
        result = {'passed': False, 'transformation_checks_passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2)); return 1

if __name__ == '__main__':
    sys.exit(main())
