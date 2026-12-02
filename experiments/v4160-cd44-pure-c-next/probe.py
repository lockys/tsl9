"""Offline, static RV32 compile/link probe. Never executes target code."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HELPER = ROOT / 'experiments/v4160-18e90-formal-profile-next/probe.py'
HELPER_SHA256 = '52a17f55f28b498d09ee1d07a835fbde4eaac048e04e8a6bf7496e48820ab8c6'

def load_helper(path):
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != HELPER_SHA256:
        raise ValueError('elf helper identity')
    spec = importlib.util.spec_from_file_location('elf_helper', path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module

h = load_helper(HELPER)
h.SYMBOL = 'candidate_cd44'
ADDR = 0xcd44

def need(condition, message):
    if not condition:
        raise ValueError(message)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def identity(p):
    return {'path': str(p), 'sha256': digest(p.read_bytes()), 'size': p.stat().st_size}

def run(args, cwd):
    env = dict(os.environ, TEMP=str(cwd), TMP=str(cwd))
    p = subprocess.run([str(x) for x in args], cwd=cwd, env=env, capture_output=True, timeout=60)
    result = {'argv': [str(x) for x in args], 'returncode': p.returncode,
              'stdout': p.stdout.decode(errors='replace'), 'stderr': p.stderr.decode(errors='replace')}
    need(p.returncode == 0, 'command failed: ' + repr(result))
    return result

def decode(b, pc):
    # Deliberately strict decoder for the emitted 32-bit LUI/AUIPC, LBU and c.jr ra.
    need(len(b) == 10, 'instruction length')
    a, load, ret = struct.unpack('<IIH', b)
    opcode, rd = a & 127, (a >> 7) & 31
    need(opcode in (0x17, 0x37) and rd == 10, 'address instruction')
    need(load & 127 == 3 and (load >> 12) & 7 == 4 and (load >> 7) & 31 == 10 and (load >> 15) & 31 == 10, 'byte load instruction')
    need(ret == 0x8082, 'return instruction')
    imm = (load >> 20) & 0xfff
    if imm & 0x800: imm -= 0x1000
    base = ((pc if opcode == 0x17 else 0) + (a & 0xfffff000)) & 0xffffffff
    return {'address_instruction': 'auipc a0' if opcode == 0x17 else 'lui a0',
            'base': hex(base), 'load': 'lbu a0, %d(a0)' % imm,
            'target': hex((base + imm) & 0xffffffff), 'return': 'c.jr ra',
            'effect': 'one unsigned byte load into a0; return to ra'}

def validate_candidate(result):
    need(result['decoded']['target'] == '0x2000bf26', 'candidate target')

def main():
    need(len(sys.argv) == 3 and sys.argv[2] in ('0', '1'), 'usage: probe.py NEW_OUTPUT_NAME EXPECTED_OPTIMIZE_0_OR_1')
    need(sys.flags.optimize == int(sys.argv[2]), 'Python optimization mode')
    out = (HERE / sys.argv[1]).resolve()
    need(out.parent == HERE and not out.exists(), 'output must be new direct child')
    image = h.BIN.read_bytes()
    need(len(image) == 76800 and digest(image) == h.PINS['bin'], 'reference identity')
    ref = image[ADDR - 0x8000:ADDR - 0x8000 + 10]
    need(ref.hex() == '17f5ff1f0345251e8280', 'reference window')
    manbytes = h.MANIFEST.read_bytes()
    need(digest(manbytes) == h.PINS['manifest'], 'manifest identity')
    manifest = json.loads(manbytes)
    units = [u for u in manifest['native_units'] if u['name'] == 'callback-read-leaves']
    need(len(units) == 1 and units[0]['curated_unit'] == 'src/native/receive/callback_read_leaves.c' and units[0]['profile'] == 'queue-consumer-a0-a5', 'profile selection')
    for p, name in [(h.CLANG, 'clang'), (h.LD, 'ld')]:
        need(digest(p.read_bytes()) == h.PINS[name], name + ' identity')
    src = (HERE / 'candidate.c').read_bytes()
    out.mkdir()
    flags = manifest['code_profiles'][units[0]['profile']]
    results = []
    def build(label, source, lang, address=ADDR):
        d = out / label; d.mkdir()
        inp, obj, elf = d / 'input.c', d / 'code.o', d / 'code.elf'
        inp.write_bytes(source)
        cmds = [run([h.CLANG, *flags[lang], '-c', inp, '-o', obj], d),
                run([h.LD, '-m', 'elf32lriscv', '--no-relax', '-Ttext=' + hex(address), '-e', h.SYMBOL, obj, '-o', elf], d)]
        ob, ex = obj.read_bytes(), elf.read_bytes()
        obcode, _ = h.text(ob, 1, address)
        code, _ = h.text(ex, 2, address)
        need(obcode == code, 'object/link bytes')
        return {'label': label, 'language': lang, 'source': identity(inp), 'object': identity(obj), 'elf': identity(elf),
                'commands': cmds, 'bytes': code.hex(), 'size': len(code), 'matches_10_bytes': code == ref,
                'decoded': decode(code, address)}, ob, ex
    for lang in ('c', 'cpp'):
        r, ob, ex = build(lang, src, lang)
        validate_candidate(r)
        results.append(r)
        if lang == 'c': baseob, baseex = ob, ex
    wrong = src.replace(b'0x2000bf26', b'0x2000bf27')
    need(wrong != src, 'negative source')
    neg, _, _ = build('wrong-target', wrong, 'c')
    need(neg['decoded']['target'] == '0x2000bf27' and neg['bytes'] != results[0]['bytes'], 'wrong target control setup')
    try:
        validate_candidate(neg)
    except ValueError as e:
        need(str(e) == 'candidate target', 'unexpected wrong-target error')
    else: raise ValueError('wrong target accepted')
    neg['rejection'] = 'candidate target'
    wrong_vma, _, wrongex = build('wrong-vma', src, 'c', ADDR + 4)
    try:
        h.text(wrongex, 2, ADDR)
    except ValueError as e:
        need(str(e) == 'function address', 'unexpected wrong-vma error')
    else: raise ValueError('wrong VMA accepted')
    wrong_vma['rejection'] = 'function address'
    altered = bytearray(baseex); _, off = h.text(baseex, 2, ADDR); altered[off] ^= 1
    try:
        need(h.text(baseob, 1, ADDR)[0] == h.text(altered, 2, ADDR)[0], 'object/link bytes')
    except ValueError as e:
        need(str(e) == 'object/link bytes', 'unexpected mutation error')
    else: raise ValueError('mutation accepted')
    report = {'inputs': {k: identity(p) for k, p in {'bin': h.BIN, 'manifest': h.MANIFEST, 'candidate': HERE / 'candidate.c', 'formal_source': ROOT / units[0]['curated_unit'], 'elf_helper': HELPER, 'probe': HERE / 'probe.py', 'clang': h.CLANG, 'ld': h.LD}.items()},
              'python': sys.version, 'python_optimize': sys.flags.optimize, 'python_argv': sys.orig_argv, 'profile': units[0]['profile'], 'flags': flags,
              'versions': [run([h.CLANG, '--version'], out), run([h.LD, '--version'], out)],
              'reference': {'base': '0x8000', 'address': hex(ADDR), 'offset': hex(ADDR - 0x8000), 'bytes': ref.hex(), 'decoded': decode(ref, ADDR)},
              'results': results, 'negative_controls': {'compiled_wrong_target': neg, 'wrong_vma': wrong_vma, 'one_sided_elf_mutation': 'rejected: object/link bytes'}}
    (out / 'summary.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'reference': report['reference'], 'results': [{k: r[k] for k in ('label', 'bytes', 'matches_10_bytes', 'decoded')} for r in results], 'negative_controls': 'passed'}, indent=2))

if __name__ == '__main__':
    main()
