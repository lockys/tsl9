#!/usr/bin/env python3
"""Lexical inventory of candidate manifest source forms; not a semantic classifier."""
import argparse
import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Mask comments without changing offsets or newlines. Strings are kept intact.
LEX = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*[\s\S]*?\*/|//[^\n]*')
DIRECTIVE = re.compile(r'(?<![\w.])\.(byte|2byte|4byte|word|short|long|insn)\b')
ARRAY = re.compile(r'\b(?:u?int(?:8|16|32|64)_t|unsigned\s+char|char)\s+\w+\s*\[[^\]]*\][^;{}]*=\s*\{')
ASM = re.compile(r'\b(?:__asm__|__asm|asm|PORT)\s*(?:volatile\s*)?\(')
STRING = re.compile(r'"(?:\\.|[^"\\])*"')


def mask_comments(text):
    def mask(m):
        s = m.group()
        return re.sub(r'[^\n]', ' ', s) if s.startswith(('//', '/*')) else s
    return LEX.sub(mask, text)


def scan(text):
    clean = mask_comments(text)
    strings = list(STRING.finditer(clean))
    results = []
    for m in DIRECTIVE.finditer(clean):
        inside = next((s for s in strings if s.start() <= m.start() < s.end()), None)
        # A quoted directive is only an assembly candidate, not proof it is emitted.
        results.append((m.start(), 'quoted-directive' if inside else 'directive', m.group()))
    for m in ARRAY.finditer(clean):
        if not any(s.start() <= m.start() < s.end() for s in strings):
            results.append((m.start(), 'array-initializer', m.group().split('[')[0].strip()))
    for m in ASM.finditer(clean):
        if not any(s.start() <= m.start() < s.end() for s in strings):
            results.append((m.start(), 'inline-asm-or-port', m.group().strip()))
    return [{'line': text.count('\n', 0, pos) + 1, 'kind': kind, 'text': value}
            for pos, kind, value in sorted(results)]


def fragment_inputs(root):
    """Resolve the explicit compile_* calls in the candidate builder to helper inputs.

    This intentionally accepts only the current literal ROOT/'...inc' form; a
    changed builder/helper must be reviewed and the pinned inventory refreshed.
    """
    builder = ast.parse((root / 'scripts/build-v4160-source-candidate.py').read_text(encoding='utf-8'))
    helper = ast.parse((root / 'scripts/source-ota-epilogue.py').read_text(encoding='utf-8'))
    called = {n.func.id for n in ast.walk(builder) if isinstance(n, ast.Call)
              and isinstance(n.func, ast.Name) and n.func.id.startswith('compile_')}
    functions = {n.name: n for n in helper.body if isinstance(n, ast.FunctionDef)}
    paths = set()
    for called_name in sorted(called):
        name = 'compile_fragment' if called_name == 'compile_epilogue' else called_name
        if name not in functions:
            raise ValueError('unknown fragment compiler: ' + name)
        found = {n.right.value for n in ast.walk(functions[name])
                 if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div)
                 and isinstance(n.left, ast.Name) and n.left.id == 'ROOT'
                 and isinstance(n.right, ast.Constant) and isinstance(n.right.value, str)
                 and n.right.value.endswith('.inc')}
        if len(found) != 1:
            raise ValueError('expected one literal fragment for ' + name)
        paths.update(found)
    if not paths:
        raise ValueError('no fragment inputs found')
    return sorted(paths)


def inventory(root):
    manifest = json.loads((root / 'src/source-build-manifest.json').read_text(encoding='utf-8'))
    pinned = json.loads((root / 'scripts/candidate-fragment-snapshot.json').read_text(encoding='utf-8'))
    for path, digest in pinned['build_scripts'].items():
        if hashlib.sha256((root / path).read_bytes()).hexdigest() != digest:
            raise ValueError('fragment build script hash mismatch: ' + path)
    paths = fragment_inputs(root)
    if paths != sorted(pinned['fragments']):
        raise ValueError('fragment dependency inventory mismatch')
    entries = [(x['destination'], x['sha256'], 'manifest') for x in manifest['files']]
    entries += [(path, pinned['fragments'][path], 'builder-fragment') for path in paths]
    files = []
    for path, digest, origin in entries:
        data = (root / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('source hash mismatch: ' + path)
        files.append({'path': path, 'sha256': digest, 'origin': origin,
                      'matches': scan(data.decode('utf-8'))})
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    args = p.parse_args()
    root = args.root
    files = inventory(root)
    print(json.dumps({'scope': 'manifest files and directly compiled OTA fragments; lexical candidates, not emitted bytes or semantics',
                      'uncovered': ['other transitive includes', 'postpass and build scripts', 'JSON reference carriers', 'generated sources', 'compiler and system headers'],
                      'files': files}, indent=2))


if __name__ == '__main__':
    main()
