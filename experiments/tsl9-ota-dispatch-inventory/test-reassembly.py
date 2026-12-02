#!/usr/bin/env python3
"""Exercise the diagnostic's final reassembly guard without compiling firmware."""
import ast
from pathlib import Path

root = Path(__file__).resolve().parents[2]
tree = ast.parse((root / 'scripts/verify-conditional-full-payload-link.py').read_text(encoding='utf-8'))
guards = [node for node in ast.walk(tree) if isinstance(node, ast.If)
          and ast.unparse(node.test) == 'code != raw[0]'
          and any(isinstance(n, ast.Constant) and n.value == 'Reassembled dispatcher differs from carrier'
                  for n in ast.walk(node))]
if len(guards) != 1:
    raise AssertionError('Expected exactly one reassembly guard')
check = compile(ast.fix_missing_locations(ast.Module(body=guards, type_ignores=[])), '<guard>', 'exec')
original = bytes.fromhex('01020304')
exec(check, {'code': original, 'raw': [original]})
for changed in (original[:-1], original[2:] + original[:2], bytes([original[0] ^ 1]) + original[1:]):
    try:
        exec(check, {'code': changed, 'raw': [original]})
    except ValueError as exc:
        assert str(exc) == 'Reassembled dispatcher differs from carrier'
    else:
        raise AssertionError('Reassembly mutation accepted')
print('Reassembly guard rejects truncation, reordering and byte mutation.')
