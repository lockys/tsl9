#!/usr/bin/env python3
"""Offline bounded combined-link experiment. Generated ELFs are never executed."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BD = 'tsl9_record_helpers_provider_bd46'
FLAG = 'record_flag_bd46'
ADDR = 0xbd46
VALUE = 0x2000bf11
BASE = 0x8000
REFERENCE = bytes.fromhex('170500201305b51c8280')
BIN_SIZE = 76800
ELF_LIMIT = 4 * 1024 * 1024


def need(ok, message):
    if not ok:
        raise ValueError(message)


def bounded_read(path, limit, exact=False):
    with path.open('rb') as f:
        raw = f.read(limit + 1)
    need(len(raw) == limit if exact else len(raw) <= limit,
         'file size outside bound: ' + str(path))
    return raw


def parse_bounded_elf(ref, pinned_reader, path):
    raw = bounded_read(path, ELF_LIMIT)
    # The old parser entry reads this immutable snapshot, not the file again.
    snapshot = types.SimpleNamespace(read_bytes=lambda: raw)
    return ref.parse_elf(pinned_reader, snapshot)


def load(path, digest, name):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == digest, name + ' hash mismatch')
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def one(items, name):
    found = [s for s in items if s['name'] == name]
    need(len(found) == 1, 'missing/duplicate ' + name)
    return found[0]


def jal_target(raw, pc):
    need(len(raw) == 4, 'JAL width')
    w = int.from_bytes(raw, 'little')
    need(w & 0x7f == 0x6f and (w >> 7) & 31 == 1, 'expected JAL ra')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return pc + imm


def final_checks(ref, elf, regions, image, witness):
    need(len(regions) == 68 and sum(r['bytes'] for r in regions) == 910, 'selected inventory')
    need(set(witness).isdisjoint({BD}) and len(witness) == 19 and witness.get(FLAG) == VALUE,
         'ABS witness inventory')
    extra = {'name': BD, 'start': ADDR, 'end': ADDR + 10, 'bytes': 10}
    need(all(r['end'] <= ADDR or r['start'] >= ADDR + 10 for r in regions), 'bd46 overlaps selected')
    # Historical reporter checks the 68 regions and the extra provider as ordinary
    # non-ABS FUNC/PROGBITS code, and checks every supplied ABS witness.
    totals = ref.final_report(elf, regions + [extra], image, BASE, witness)
    need(totals == (920, 0, 0), 'total mismatch')
    func = one(elf.symbols, BD)
    sec = one(elf.sections, '.text.' + BD)
    need((func['info'], func['other'], func['index'], func['value'], func['size']) ==
         (0x12, 0, sec['index'], ADDR, 10), 'bd46 function identity')
    flag = one(elf.symbols, FLAG)
    need((flag['info'], flag['other'], flag['index'], flag['value'], flag['size']) ==
         (0x10, 0, 0xfff1, VALUE, 0), 'flag ABS identity')
    expected_globals = {r['name'] for r in regions} | set(witness) | {BD}
    globals_ = [s['name'] for s in elf.symbols if s['info'] >> 4 == 1]
    need(len(globals_) == len(expected_globals) and set(globals_) == expected_globals,
         'global symbol inventory')
    need(not any(s['type'] in (4, 9, 11, 19) for s in elf.sections), 'forbidden final section')
    refbytes = image[ADDR-BASE:ADDR-BASE+10]
    need(refbytes == REFERENCE and elf.data(sec) == refbytes, 'bd46 bytes')
    owners = [s for s in elf.sections if s['flags'] & 2 and s['address'] <= 0xf034 and s['address'] + s['size'] >= 0xf038]
    need(len(owners) == 1, 'f034 owner')
    owner = owners[0]
    off = 0xf034 - owner['address']
    insn = elf.data(owner)[off:off+4]
    orig = image[0xf034-BASE:0xf038-BASE]
    need(insn == orig and jal_target(insn, 0xf034) == ADDR and jal_target(orig, 0xf034) == ADDR,
         'f034 JAL mismatch or target')
    comparisons = []
    for r in regions + [extra]:
        section = one(elf.sections, '.text.' + r['name'])
        actual = elf.data(section)
        expected = image[r['start']-BASE:r['end']-BASE]
        need(len(actual) == len(expected) == r['bytes'] and actual == expected, 'receipt comparison mismatch')
        comparisons.append({'name': r['name'], 'start': r['start'], 'size': r['bytes'],
                            'elf_hex': actual.hex(), 'reference_hex': expected.hex(),
                            'matched': len(actual), 'mismatched': 0, 'missing': 0})
    phoff = struct.unpack_from('<I', elf.raw, 28)[0]
    phnum = struct.unpack_from('<H', elf.raw, 44)[0]
    headers = [dict(zip(('type', 'offset', 'vaddr', 'paddr', 'filesz', 'memsz', 'flags', 'align'),
                        struct.unpack_from('<8I', elf.raw, phoff + 32*i))) for i in range(phnum)]
    unresolved = [s for s in elf.symbols if s['index'] == 0 and s['name']]
    return {'sha256': hashlib.sha256(elf.raw).hexdigest(), 'kind': elf.kind, 'flags': elf.flags,
            'entry': struct.unpack_from('<I', elf.raw, 24)[0], 'sections': elf.sections,
            'symbols': elf.symbols, 'program_headers': headers,
            'forbidden_sections': {name: [s['name'] for s in elf.sections if s['type'] == typ]
                                   for name, typ in (('REL', 9), ('RELA', 4), ('RELR', 19), ('DYNSYM', 11))},
            'relocations': elf.relocations, 'unresolved': unresolved,
            'target_func': func, 'data_witness': flag, 'comparisons': comparisons,
            'totals': {'matched': totals[0], 'mismatched': totals[1], 'missing': totals[2]},
            'jal_f034': {'bytes': insn.hex(), 'target': jal_target(insn, 0xf034)}}


def script_for(ref, strict, regions):
    script = ref.script_for(strict, regions)
    needle = '\n}'
    need(script.count(needle) == 1, 'linker script shape')
    return script.replace(needle, '\n  .text.' + BD + ' 0xbd46 : { KEEP(*(.leaf)) } :NONE\n}', 1)


def run_mode(mode, root, env, ref, bdcheck, ELF, q, strict, p, reader, flags, unit,
             src, split, leaf, bdsrc, names, regions, image, witness, clang, lld):
    folder = root / mode
    folder.mkdir()
    for name, data in (('original', src), ('split', split), ('leaf', leaf), ('bd46', bdsrc)):
        path = folder / (name + '.c')
        with path.open('xb') as f:
            f.write(data)
        need(path.read_bytes() == data, 'temporary source mismatch')
        if name == 'bd46':
            lang, standard = ('c', 'c11') if mode == 'c' else ('c++', 'c++17')
            args = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32',
                    '-mcmodel=medany', '-mno-relax', '-fno-pic', '-ffreestanding', '-fno-stack-protector',
                    '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-Oz', '-Wall', '-Wextra',
                    '-Werror', '-x', lang, '-std=' + standard]
        else:
            args = [*flags(unit, mode), *(q.EXTRA if name == 'leaf' else [])]
        strict.invoke(q, clang, q.CLANG_SHA, [*args, '-c', path, '-o', folder / (name + '.o')], folder, env)
        raw = bounded_read(folder / (name + '.o'), ELF_LIMIT)
        ref.preflight_elf(raw)
        if name == 'bd46':
            bdobj = ELF(raw)
            anchor_facts = bdcheck.check_object(bdobj)
            bd_receipt = {'sha256': hashlib.sha256(raw).hexdigest(), 'header': bdobj.header,
                          'sections': bdobj.sections, 'symbols': bdobj.symbols,
                          'program_headers': bdobj.program_headers, 'relocations': bdobj.relocations,
                          'checked_anchor': anchor_facts}
        else:
            reader(folder / (name + '.o'))
    for inputs, output in ((['original.o'], 'baseline.o'), (['split.o', 'leaf.o'], 'combined.o'), (['leaf.o'], 'leaf_partial.o')):
        strict.invoke(q, lld, q.LLD_SHA, ['-r', '--no-relax', *(folder / x for x in inputs), '-o', folder / output], folder, env)
    combined = reader(folder / 'combined.o')
    q.compare(p, reader(folder / 'baseline.o'), combined, reader(folder / 'leaf.o'), reader(folder / 'leaf_partial.o'), names)
    strict.check_object(combined, regions)
    empty = [s for s in combined.sections if s['flags'] & 2 and s['size'] == 0]
    need(len(empty) <= 1 and all(s['name'] == '.text' and s['type'] == 1 and s['flags'] == 6 and s['address'] == 0 for s in empty), 'unexpected empty section')
    # The combined object still refers to bd46; it is resolved by the separately
    # verified object, never a --defsym. Its inventory is checked before link.
    ref.check_inventory(strict, combined, {**{k: v for k, v in witness.items() if k != FLAG}, BD: ADDR})
    unresolved = strict.undefined_inventory(combined)
    script = folder / 'selected.ld'
    with script.open('x', encoding='ascii') as f:
        f.write(script_for(ref, strict, regions))
    args = ['--no-relax', '--error-limit=0', '-T', script, *ref.defsym_args(witness), '-e', '0',
            folder / 'combined.o', folder / 'bd46.o', '-o', folder / 'final.elf']
    result = strict.invoke(q, lld, q.LLD_SHA, args, folder, env, True)
    need(result.returncode == 0 and not result.stdout and not result.stderr, 'final linker failed or emitted diagnostics')
    final = final_checks(ref, reader(folder / 'final.elf'), regions, image, witness)
    print(mode + ': selected facts and combined link PASS', flush=True)
    return {'mode': mode, 'bd46_et_rel': bd_receipt, 'combined_unresolved_references': unresolved,
            'final_elf': final}


def run(clang, lld):
    decoded = load(ROOT / 'experiments/v4160-b0b0-decoded-reference-link/verify.py', '43e58a75ed24b59eef371ff675c743d51aeab6e52511e56835ff55c680181479', 'decoded')
    ref = decoded.load_pinned(decoded.REFERENCE, decoded.REFERENCE_SHA, 'reference')
    decoder = decoded.load_pinned(decoded.DECODER, decoded.DECODER_SHA, 'decoder')
    need(ref.EXTERNAL == decoded.EXTERNAL and ref.STRICT_SHA == decoded.STRICT_SHA,
         'reference identities differ')
    strict = decoded.load_pinned(ref.STRICT, decoded.STRICT_SHA, 'strict')
    bdcheck = load(ROOT / 'experiments/v4160-bd46-symbolic-c/verify.py', '7ac1fbac0030863ce2114789816528eb33d8bc2b2c9f42a0273618b5fb3f6f88', 'bdcheck')
    q = strict.load(strict.PARTIAL, strict.PARTIAL_SHA, 'partial')
    layout = strict.load(strict.LAYOUT, strict.LAYOUT_SHA, 'layout')
    p = q.load_previous()
    q.checked(q.COMMENT_GUARD.read_bytes(), q.COMMENT_GUARD_SHA, 'comment guard')
    p.checked(p.RELA_GUARD.read_bytes(), p.RELA_GUARD_SHA, 'RELA guard')
    q.tool(clang, q.CLANG_SHA); q.tool(lld, q.LLD_SHA)
    src = (ROOT / p.SOURCE).read_bytes()
    unit = p.manifest_check(layout.parse_spec(p.MANIFEST.read_bytes()), src, (ROOT / p.ORIGIN).read_bytes())
    split = p.split(src)
    leaf = q.checked(q.LEAF.read_bytes(), q.LEAF_SHA, 'leaf')
    bdsrc = bdcheck.pinned(ROOT / 'experiments/v4160-bd46-symbolic-c/candidate.c', bdcheck.SOURCE_SHA)
    spec_data = layout.SPEC_PATH.read_bytes()
    image = bounded_read(layout.BIN_PATH, BIN_SIZE, exact=True)
    need(hashlib.sha256(image).hexdigest() == bdcheck.BIN_SHA, 'BIN identity')
    result = decoder.verify(spec_data, image)
    layout.verify(spec_data, src, image)
    spec = decoder.parse_spec(spec_data)
    regions = layout.validate_windows(spec['regions'], image, BASE)
    names = set(layout.source_inventory(src, regions))
    decoded_witness = decoded.decoded_witness(result, ref.witnesses(spec, image, BASE))
    need(decoded_witness[BD] == ADDR, 'decoded bd46 target')
    witness = {k: v for k, v in decoded_witness.items() if k != BD}
    need(FLAG not in witness, 'flag collision')
    witness[FLAG] = VALUE
    need(set(witness) == (decoded.EXTERNAL - {BD}) | {'destination', FLAG} and
         witness['destination'] == 0x2000beeb and len(set(witness.values())) == 19,
         'final witness inventory')
    flags = p.load_pinned(p.FLAGS_SCRIPT, p.FLAGS_SHA, 'flags').flags
    pinned_reader = p.load_pinned(p.PARSER, p.PARSER_SHA, 'reader').ELF
    reader = lambda path: parse_bounded_elf(ref, pinned_reader, path)
    ELF = bdcheck.reader_class()
    # Pins below identify bytes successfully checked by the indicated loaders or
    # guard prechecks above; they are not a claim about unrecorded dependencies.
    dependencies = {
        'decoded_verifier': (ROOT / 'experiments/v4160-b0b0-decoded-reference-link/verify.py', '43e58a75ed24b59eef371ff675c743d51aeab6e52511e56835ff55c680181479'),
        'reference_verifier': (decoded.REFERENCE, decoded.REFERENCE_SHA),
        'decoder': (decoded.DECODER, decoded.DECODER_SHA),
        'strict_verifier': (ref.STRICT, decoded.STRICT_SHA),
        'bd46_verifier': (ROOT / 'experiments/v4160-bd46-symbolic-c/verify.py', '7ac1fbac0030863ce2114789816528eb33d8bc2b2c9f42a0273618b5fb3f6f88'),
        'partial_verifier': (strict.PARTIAL, strict.PARTIAL_SHA),
        'layout_verifier': (strict.LAYOUT, strict.LAYOUT_SHA),
        'split_verifier': (q.PREVIOUS, q.PREVIOUS_SHA),
        'comment_guard': (q.COMMENT_GUARD, q.COMMENT_GUARD_SHA),
        'rela_guard': (p.RELA_GUARD, p.RELA_GUARD_SHA),
        'flags': (p.FLAGS_SCRIPT, p.FLAGS_SHA),
        'elf_parser': (p.PARSER, p.PARSER_SHA),
        'bd46_elf_parser': (bdcheck.READER, bdcheck.READER_SHA),
    }
    dependencies = {name: {'path': str(path), 'checked_sha256': sha}
                    for name, (path, sha) in dependencies.items()}
    verifier_observed = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='.combined-bd46-', dir=HERE) as tmp:
        root = Path(tmp)
        need(clang.resolve() != lld.resolve() and all(root.resolve() not in path.resolve().parents for path in (clang, lld)), 'tool path inside temp')
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        receipts = []
        def run_one(mode):
            receipts.append(run_mode(mode, root, env, ref, bdcheck, ELF, q, strict, p,
                reader, flags, unit, src, split, leaf, bdsrc, names, regions, image, witness, clang, lld))
        # Historical diagnostics go to stderr; stdout is one machine-readable receipt.
        with contextlib.redirect_stdout(sys.stderr):
            failed = ref.run_modes(run_one)
    need(not failed, 'one or more language modes failed')
    need(len(receipts) == 2 and [r['mode'] for r in receipts] == ['c', 'cpp'], 'incomplete receipts')
    report = {'schema': 'combined-bd46-replay-v1', 'passed': True,
              'python': sys.version, 'optimize': sys.flags.optimize,
              'inputs': {'bin_sha256': hashlib.sha256(image).hexdigest(), 'bin_base': BASE,
                         'spec_sha256': hashlib.sha256(spec_data).hexdigest(),
                         'source_sha256': hashlib.sha256(src).hexdigest(),
                         'bd46_source_sha256': hashlib.sha256(bdsrc).hexdigest(),
                         'b0b0_leaf_sha256': hashlib.sha256(leaf).hexdigest(),
                         'verifier_file_observed_sha256': verifier_observed,
                         'checked_dependencies': dependencies,
                         'clang': str(clang), 'clang_sha256': q.CLANG_SHA,
                         'lld': str(lld), 'lld_sha256': q.LLD_SHA},
              'witnesses': witness, 'modes': receipts}
    print(json.dumps(report, sort_keys=True, separators=(',', ':')), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--clang', required=True, type=Path)
    ap.add_argument('--lld', required=True, type=Path)
    args = ap.parse_args()
    try:
        run(args.clang, args.lld)
    except Exception as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
