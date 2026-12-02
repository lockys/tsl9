#!/usr/bin/env python3
"""Bounded lexical inventory of two pinned source fragments, not a preprocessor."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = {
    'target': ('src/native/receive/ota_dispatch_145a0.inc', 'fcb305974375114c1a45a3ac1264427e342ef061080e5f6e2266856934b8984c'),
    'adjacent': ('src/native/receive/ota_dispatch_145e6.inc', '73b633043299fc857568eb17e770fdf022a59de11214ea6c70aee7699cc9f0fd'),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def lex(raw):
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        raise ValueError('invalid UTF-8') from None
    # Physical line mapping survives C phase-2 backslash-newline deletion.
    chars, lines = [], []
    i, line = 0, 1
    while i < len(text):
        if text[i] == '\\' and text[i+1:i+2] == '\n':
            i += 2; line += 1; continue
        if text[i] == '\\' and text[i+1:i+3] == '\r\n':
            i += 3; line += 1; continue
        c = text[i]
        if c == '\r' and text[i+1:i+2] == '\n':
            i += 1; c = '\n'
        require(c != '\r', 'unsupported newline')
        chars.append(c); lines.append(line)
        if c == '\n': line += 1
        i += 1
    s = ''.join(chars)
    tokens = []
    i, bol, directive = 0, True, False
    while i < len(s):
        c = s[i]
        if c == '\n':
            bol, directive = True, False; i += 1; continue
        if c in ' \t\v\f': i += 1; continue
        if s.startswith('//', i):
            end = s.find('\n', i + 2); i = len(s) if end < 0 else end; continue
        if s.startswith('/*', i):
            end = s.find('*/', i + 2)
            require(end >= 0, 'unterminated comment')
            if '\n' in s[i:end+2]: bol, directive = True, False
            i = end + 2; continue
        # Maximal munch: ## and %:%: are single preprocessing tokens, not
        # directive introducers. Phase-2 splicing has already happened.
        if bol and (c == '#' and not s.startswith('##', i) or
                    s.startswith('%:', i) and not s.startswith('%:%:', i)):
            directive = True
        bol = False
        start = i
        if s.startswith('%:%:', i):
            i += 4; kind = 'punct'
        elif s.startswith('##', i) or s.startswith('%:', i):
            i += 2; kind = 'punct'
        elif c in "\"'":
            quote = c; i += 1
            while i < len(s) and s[i] != quote:
                require(s[i] != '\n', 'unterminated literal')
                if s[i] == '\\':
                    i += 1
                    require(i < len(s) and s[i] != '\n', 'unterminated literal')
                i += 1
            require(i < len(s), 'unterminated literal')
            i += 1; kind = 'literal'
        elif c.isascii() and (c.isalpha() or c == '_'):
            i += 1
            while i < len(s) and s[i].isascii() and (s[i].isalnum() or s[i] == '_'): i += 1
            kind = 'identifier'
        elif c.isascii() and (c.isdigit() or (c == '.' and i + 1 < len(s) and s[i+1].isascii() and s[i+1].isdigit())):
            i += 1
            while i < len(s) and s[i].isascii() and (s[i].isalnum() or s[i] in '_.' or (s[i] in '+-' and s[i-1] in 'eEpP')): i += 1
            kind = 'number'
        else:
            require(c.isascii(), 'non-ASCII code token')
            i += 1; kind = 'punct'
        tokens.append((kind, s[start:i], lines[start], directive))
    return tokens


def inventory(raw):
    t = lex(raw)
    words = [(i, x) for i, x in enumerate(t) if x[0] == 'identifier' and x[1] in ('asm', '__asm__')]
    statements, directives = [], []
    for i, token in words:
        if token[3]: directives.append(token[2]); continue
        j = i + 1
        while j < len(t) and t[j][1] in ('volatile', '__volatile__', 'inline', '__inline__', 'goto') and not t[j][3]: j += 1
        require(j < len(t) and t[j][1] == '(' and not t[j][3], 'asm missing opening parenthesis')
        depth = 0
        while j < len(t):
            require(not t[j][3], 'directive in asm')
            if t[j][0] == 'punct' and t[j][1] == '(': depth += 1
            if t[j][0] == 'punct' and t[j][1] == ')':
                depth -= 1
                if depth == 0: break
            j += 1
        require(j < len(t), 'unterminated asm')
        require(j + 1 < len(t) and t[j+1][1] == ';' and not t[j+1][3], 'asm missing semicolon')
        statements.append({'line': token[2], 'end_line': t[j+1][2]})
    return {'asm_statements': statements, 'directive_asm_lines': directives}


def check_content(name, raw):
    result = inventory(raw)
    expected = {'target': [{'line': 8, 'end_line': 38}], 'adjacent': [{'line': 8, 'end_line': 42}]}
    require(result['asm_statements'] == expected[name], name + ' asm inventory')
    require(not result['directive_asm_lines'], name + ' directive asm inventory')
    if name == 'target':
        # This is a source-text boundary check, not an instruction decoder.
        literals = [x[1] for x in lex(raw) if x[0] == 'literal']
        expected_ops = ['.option push', '.option rvc', '.Ldispatch17:',
                        'lbu a5, 40(sp)', 'lbu a4, 41(sp)', '.2byte 0x1050',
                        'c.slli a5, 8', 'c.slli a4, 16', 'c.add a5, a4',
                        'lbu a4, 39(sp)', 'c.li a1, 5', 'c.li a0, 1',
                        'c.add a5, a4', 'lbu a4, 42(sp)', 'c.slli a4, 24',
                        'c.add a5, a4', 'c.swsp a5, 52(sp)', 'lbu a4, 45(sp)',
                        'lbu a5, 44(sp)', 'c.slli a4, 16', 'c.slli a5, 8',
                        'c.add a5, a4', 'lbu a4, 43(sp)', 'c.add a5, a4',
                        'lbu a4, 46(sp)', 'c.slli a4, 24', 'c.add a5, a4',
                        'c.swsp a5, 56(sp)', 'jal ra, tsl9_dispatch17_feature_82a8', '.option pop']
        require(literals[2:] == ['"' + op + '\\n"' for op in expected_ops], 'target boundary listing')
    return result


def read_pinned(name):
    path, pin = FILES[name]
    try: data = (ROOT / path).read_bytes()
    except OSError: raise ValueError(name + ' read failed') from None
    require(digest(data) == pin, name + ' hash mismatch')
    return data


def audit():
    before = {}
    try:
        for name in FILES: before[name] = read_pinned(name)
        return {name: check_content(name, before[name]) for name in FILES}
    finally:
        # Always postcheck both files, even after a failed read or content check.
        errors = []
        for name, (path, pin) in FILES.items():
            try:
                after = (ROOT / path).read_bytes()
            except OSError:
                errors.append(name + ' posthash read failed')
                continue
            if digest(after) != pin or (name in before and before[name] != after):
                errors.append(name + ' posthash mismatch')
        require(not errors, '; '.join(errors))


def main():
    result = {'passed': False, 'local_checks_passed': False, 'scope': 'two pinned fragments only; lexical, not preprocessing or full CFG'}
    try:
        result['inventory'] = audit()
        result['local_checks_passed'] = True
    except ValueError as exc:
        result['error'] = str(exc)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
