#!/usr/bin/env python3
"""Conservative lexical survey, not a preprocessor or build approval."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / 'experiments/v4160-nine-leaf-tree-delta-proof/audit.py'
HELPER_PIN = '8fbadedbfc6f3b0249ffca248e19744cf0d8ed769266a4234725a18d4f816175'


def load_model():
    # The helper's stdlib import closure and already-loaded modules are not
    # pinned against path/sys.modules shadowing. Never execute it in-process.
    raise ValueError('import closure unresolved; candidate helper disabled')


def snapshot():
    model = load_model()
    raw = model.INV.read_bytes()
    model.require(model.sha(raw) == model.PIN, 'inventory pin')
    inv = model.strict(raw)
    prep_raw = model.PREP.read_bytes()
    model.require(model.sha(prep_raw) == model.PREP_PIN, 'source prep pin')
    prep = model.parse_prep(prep_raw)
    tree = model.read_tree(model.BASE)
    model.validate_baseline(tree, inv)
    eight = tree[prep['SOURCE']].replace(prep['OLD_10408'], prep['NEIGHBOR'], 1)
    model.require(model.sha(eight) == prep['EIGHT_SOURCE_SHA'], 'eight source pin')
    candidate = model.model(tree, prep)
    mapping = model.units(tree, candidate, prep)
    model.require(len(candidate) == 442, 'candidate count')
    return candidate, mapping


def directives(raw):
    # Phase 2 line splices precede comment removal. Replace comments and literals
    # with spaces, except header strings on directive lines need original text.
    text = raw.decode('latin1')
    trigraph = bool(re.search(r'\?\?[=/\'()!<>-]', text))
    text = text.replace('\\\r\n', '').replace('\\\n', '')
    trigraph = trigraph or bool(re.search(r'\?\?[=/\'()!<>-]', text))
    token = re.compile(r'/\*.*?\*/|(?P<bad_comment>/\*.*\Z)|//[^\n]*|"(?:\\[^\r\n]|[^"\\\r\n])*"|\'(?:\\[^\r\n]|[^\'\\\r\n])*\'|(?P<bad>"(?:\\[^\r\n]|[^"\\\r\n])*\\?|\'(?:\\[^\r\n]|[^\'\\\r\n])*\\?)', re.S)
    malformed = []
    def strip(m):
        s = m.group()
        if s.startswith(('/*', '//')):
            if m.group('bad_comment') is not None:
                malformed.append(('unknown', 'unterminated comment'))
            return ''.join('\n' if c == '\n' else ' ' for c in s)
        if m.group('bad') is not None:
            malformed.append(('unknown', 'unterminated literal'))
        return s
    text = token.sub(strip, text)
    # Any exotic preprocessing syntax is unresolved, never silently accepted.
    found = ([('unknown', 'trigraph')] if trigraph else []) + malformed
    for line in text.splitlines():
        m = re.match(r'^\s*(?:#|%:)\s*([A-Za-z_]\w*)(.*)$', line)
        if m:
            op, arg = m.group(1), m.group(2).strip()
            if op in ('include', 'include_next', 'import'):
                if re.fullmatch(r'"[^"\n]+"|<[^>\n]+>', arg):
                    found.append((op, arg))
                else:
                    found.append(('unknown', line))
            elif op in ('if', 'ifdef', 'ifndef', 'elif', 'elifdef', 'elifndef', 'else', 'endif'):
                found.append((op, arg))
                if re.search(r'[A-Za-z_\'"\\]', arg):
                    found.append(('unknown', line))
            else:
                found.append(('unknown', line))
        elif re.match(r'^\s*(?:#|%:)', line):
            found.append(('unknown', line))
    return found


def survey(tree, mapping):
    rows = []
    for name, path in sorted(mapping.items()):
        ds = directives(tree[path])
        includes = [arg for op, arg in ds if op in ('include', 'include_next', 'import')]
        conditional = [op for op, arg in ds if op in ('if', 'ifdef', 'ifndef', 'elif', 'elifdef', 'elifndef', 'else', 'endif')]
        other = [op for op, arg in ds if op not in ('include', 'include_next', 'import', 'if', 'ifdef', 'ifndef', 'elif', 'elifdef', 'elifndef', 'else', 'endif')]
        # A direct include, even an apparently local one, is not treated as
        # resolved without proving search order, macro state and generated input.
        rows.append({'name': name, 'source': path, 'sha256': hashlib.sha256(tree[path]).hexdigest(),
                     'direct_includes': includes, 'conditionals': conditional,
                     'other_directives': other, 'lexically_include_free': not includes and not other,
                     'independent': False,
                     'unresolved': (['unknown preprocessing syntax'] if other else []) + ['external macros and compiler builtins', 'forced includes and include search flags', 'generated data and toolchain environment']})
    return rows


def main():
    result = {'passed': False}
    try:
        tree, mapping = snapshot()
        rows = survey(tree, mapping)
        result.update(candidate_files=len(tree), unique_units=len(rows),
                      include_free_count=sum(r['lexically_include_free'] for r in rows),
                      independent_count=0, independent_inventory=[], units=rows,
                      reason='FAIL-CLOSED: static source scan cannot establish external flags, macros, generated data or compiler builtins')
    except (ValueError, OSError, KeyError, TypeError, SyntaxError) as exc:
        result['reason'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
