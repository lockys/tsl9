#!/usr/bin/env python3
"""Independent, offline input-identity experiment; never a production gate."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'v4160-fresh-tx-dispatch-bridge-next'))
import placement_next as bridge

ELF = runpy.run_path(str(bridge.full.aggregate.PARSER))['ELF']
P = runpy.run_path(str(HERE.parent / 'v4160-symbolic-direct-full-next/strip_tx_probe.py'))
NAME = '__tsl9v4160_data_2000b18c'
SECTION = '.bss.tsl9_tx_storage'
SOURCE = (ROOT / 'src/native/tx_candidate/conditional_storage.c').resolve()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def provider(path):
    obj = ELF(Path(path))
    require(obj.kind == 1, 'provider is not ET_REL')
    sections = [s for s in obj.sections if s['name'] == SECTION]
    require(len(sections) == 1, 'provider section inventory')
    sec = sections[0]
    require((sec['type'], sec['flags'], sec['size'], sec['alignment']) == (8, 3, 2124, 4), 'provider section shape')
    syms = [s for s in obj.symbols if s['name'] == NAME]
    require(len(syms) == 1, 'provider symbol inventory')
    s = syms[0]
    require((s['index'], s['value'], s['size'], s['info'], s['other']) == (sec['index'], 0, 2124, 17, 0), 'provider symbol shape')
    return digest(path)


def no_competitor(path):
    obj = ELF(Path(path))
    require(obj.kind == 1, 'other input is not ET_REL')
    require(not any(s['name'] == SECTION for s in obj.sections), 'competing storage section')
    require(not any(s['name'] == NAME and s['index'] != 0 for s in obj.symbols), 'competing RAM definition')


def identity(actual, trusted):
    require(actual == trusted, 'provider identity mismatch')


def final_ram(path):
    e = ELF(Path(path))
    ram = bridge.validate_ram(e)
    syms = [s for s in e.symbols if s['name'] == NAME]
    require(len(syms) == 1 and (syms[0]['index'], syms[0]['value'], syms[0]['size'], syms[0]['info'], syms[0]['other']) == (ram['index'], 0x2000b18c, 2124, 17, 0) and ram['flags'] & 3 == 3, 'final RAM symbol')


def run(baseline, tools):
    original = subprocess.run
    clang = str((tools / 'clang.exe').resolve())
    linker = str((tools / 'ld.lld.exe').resolve())
    source_sha = digest(SOURCE)
    tree = ast.parse(P['COMPAT']['PROFILE'].read_text(encoding='utf-8'))
    assigns = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assigns['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assigns['common']), '<profile>', 'eval'), env)
    compiles, receipts, alternatives, finals = {}, {}, {}, {}
    with tempfile.TemporaryDirectory(prefix='ram-owner-next-') as temp:
        temp = Path(temp)
        alt_source = temp / 'alternate.c'
        alt_source.write_bytes(SOURCE.read_bytes() + b'\n__asm__(".ident \\"ram-owner-alternate\\"");\n')

        def wrapped(args, *a, **kw):
            cmd = list(map(str, args))
            # The parent compile is identified by its exact compiler, source and output role.
            if '-c' in cmd and '-o' in cmd and str(SOURCE) in cmd:
                require(cmd[0] == clang and cmd.count(str(SOURCE)) == 1, 'provider compiler identity')
                require(digest(SOURCE) == source_sha, 'provider source changed')
                require('-x' in cmd and cmd[cmd.index('-x') + 1] in ('c', 'c++'), 'provider language')
                mode = 'cpp' if cmd[cmd.index('-x') + 1] == 'c++' else 'c'
                out = Path(cmd[cmd.index('-o') + 1])
                flags = [*common, '-x', 'c++' if mode == 'cpp' else 'c', '-std=c++17' if mode == 'cpp' else '-std=c11'] + (['-fno-exceptions'] if mode == 'cpp' else [])
                require(cmd == [clang, *flags, '-c', str(SOURCE), '-o', str(out)], 'provider compile command mismatch')
                require(out.name == 'fresh-ram.o' and mode not in compiles, 'provider compile inventory')
                result = original(args, *a, **kw)
                require(result.returncode == 0, 'provider compile failed')
                trusted = provider(out)
                alt = temp / (mode + '-alternate.o')
                altcmd = [str(alt_source) if x == str(SOURCE) else str(alt) if x == str(out) else x for x in cmd]
                q = original(altcmd, capture_output=True, text=True, timeout=120)
                require(q.returncode == 0, 'alternate compile: ' + q.stderr)
                alternate = provider(alt)
                require(alternate != trusted, 'alternate provider bytes identical')
                compiles[mode] = {'path': str(out), 'sha256': trusted, 'command': cmd, 'source_sha256': source_sha, 'alternate_path': str(alt), 'alternate_sha256': alternate}
                return result
            if len(cmd) == 7 and cmd[1] == '-r' and cmd[-2] == '-o' and Path(cmd[4]).name == 'fresh-ram.o' and Path(cmd[-1]).name in ('baseline-combined.o', 'candidate-combined.o'):
                require(cmd[0] == linker, 'partial linker identity')
                matches = [(m, c) for m, c in compiles.items() if c['path'] == cmd[4]]
                require(len(matches) == 1, 'unbound provider compile')
                mode, c = matches[0]
                label = Path(cmd[-1]).name.split('-')[0]
                key = mode + '.' + label
                require(key not in receipts, 'duplicate partial link')
                identity(provider(cmd[4]), c['sha256'])
                for p in cmd[2:4]:
                    no_competitor(p)
                P['check_ram_relocations'](ELF(Path(cmd[3])), False)
                input_hashes = [digest(p) for p in cmd[2:5]]
                result = original(args, *a, **kw)
                require(result.returncode == 0, 'partial link failed')
                require([digest(p) for p in cmd[2:5]] == input_hashes, 'partial inputs changed')
                combined = digest(cmd[-1])
                P['check_ram_relocations'](ELF(Path(cmd[-1])), True)
                altout = temp / (key + '-combined.o')
                altcmd = cmd[:]
                altcmd[4], altcmd[-1] = c['alternate_path'], str(altout)
                alt_hashes = [*input_hashes[:2], c['alternate_sha256']]
                require([digest(p) for p in altcmd[2:5]] == alt_hashes, 'alternate partial inputs changed')
                q = original(altcmd, capture_output=True, text=True, timeout=120)
                require(q.returncode == 0, 'alternate partial link: ' + q.stderr)
                require([digest(p) for p in altcmd[2:5]] == alt_hashes, 'alternate partial inputs changed')
                P['check_ram_relocations'](ELF(altout), True)
                try:
                    identity(provider(c['alternate_path']), c['sha256'])
                except ValueError as exc:
                    require(str(exc) == 'provider identity mismatch', 'unexpected identity rejection')
                else:
                    raise ValueError('alternate provider accepted')
                receipts[key] = {'command': cmd, 'input_sha256': input_hashes, 'combined_sha256': combined, 'alternate_command': altcmd, 'alternate_combined_sha256': digest(altout), 'identity_rejection': 'provider identity mismatch'}
                alternatives[combined] = (key, altout)
                return result
            # Replay the actual bridge command with only the captured combined input replaced.
            if '-T' in cmd and '--no-undefined' in cmd and '-o' in cmd:
                candidates = [(i, alternatives[digest(p)]) for i, p in enumerate(cmd) if p.endswith('-combined.o') and Path(p).is_file() and digest(p) in alternatives]
                if len(candidates) == 1 and Path(cmd[cmd.index('-T') + 1]).name == 'bridge-next.ld' and candidates[0][1][0] not in finals:
                    i, (key, altout) = candidates[0]
                    require(digest(cmd[i]) == receipts[key]['combined_sha256'], 'combined handoff mismatch')
                    altcmd = cmd[:]
                    altcmd[i] = str(altout)
                    alt_dest = temp / (key + '-final.elf')
                    altcmd[altcmd.index('-o') + 1] = str(alt_dest)
                    alt_sha = receipts[key]['alternate_combined_sha256']
                    require(digest(altout) == alt_sha, 'alternate combined handoff mismatch')
                    q = original(altcmd, capture_output=True, text=True, timeout=120)
                    require(q.returncode == 0, 'alternate final link: ' + q.stderr[-2000:])
                    require(digest(altout) == alt_sha, 'alternate combined handoff mismatch')
                    final_ram(alt_dest)
                    finals[key] = {'command': altcmd, 'sha256': digest(alt_dest), 'ram_structural_pass': True}
                    require(digest(cmd[i]) == receipts[key]['combined_sha256'], 'combined handoff mismatch')
                    result = original(args, *a, **kw)
                    require(digest(cmd[i]) == receipts[key]['combined_sha256'], 'combined handoff mismatch')
                    return result
            return original(args, *a, **kw)

        subprocess.run = wrapped
        try:
            parent = bridge.run(baseline, tools)
        finally:
            subprocess.run = original
        keys = {m + '.' + label for m in ('c', 'cpp') for label in ('baseline', 'candidate')}
        require(set(receipts) == keys and set(finals) == keys, 'missing link observations')
        require(parent['status'] == 'INFORMATIONAL_FAIL_CLOSED', 'parent not informational fail closed')
        return {'status': 'INFORMATIONAL_FAIL_CLOSED', 'passed': False, 'flashable': False, 'provider_compiles': compiles, 'partial_links': receipts, 'alternate_final_links': finals, 'parent_comparison_failures': parent['parent_comparison_failures']}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--tool-dir', type=Path, required=True)
    a = p.parse_args()
    try:
        result = run(a.baseline, a.tool_dir)
    except Exception as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'flashable': False, 'error': str(exc), 'error_type': type(exc).__name__}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
