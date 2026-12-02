#!/usr/bin/env python3
"""Real-link negative control: pre-encoded caller with its JAL relocation disabled.

The final four retained sections still match, so the same-object ET_REL audit
must reject the forged input. Not a whole-image or hardware test.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('adjacent', HERE / 'test_adjacent_placement.py')
adj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adj)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--eight', type=Path, required=True)
    p.add_argument('--seven', type=Path, default=adj.base.ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal')
    p.add_argument('--ld', type=Path, default=adj.base.LD)
    args = p.parse_args()
    image = adj.base.BIN.read_bytes()
    adj.base.need(hashlib.sha256(image).hexdigest() == adj.base.BIN_HASH, 'BIN identity')
    elf = runpy.run_path(str(args.eight / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
    with tempfile.TemporaryDirectory(prefix='tsl9-preencoded-control-') as temp:
        d = Path(temp)
        (d / 'layout.ld').write_text(adj.SCRIPT, encoding='ascii')
        for lang in ('c', 'cpp'):
            name = f'NOT-FLASHABLE-candidate-aliases-{lang}.o'
            path = args.eight / 'aggregate' / name
            original = path.read_bytes()
            obj = elf(path)
            baseline = elf(args.seven / 'aggregate' / name)
            adj.audit.check(obj, baseline, True)
            caller = obj.byname['.text.tsl9_events_139a6']
            rel = obj.byname['.rela.text.tsl9_events_139a6']
            adj.base.need(rel['size'] == 12 and obj.data(caller).hex() == '231ea100ef000000', 'unexpected input shape')
            data = bytearray(original)
            data[caller['offset'] + 4:caller['offset'] + 8] = image[0x139aa - 0x8000:0x139ae - 0x8000]
            # R_RISCV_NONE leaves the pre-encoded instruction untouched.
            data[rel['offset'] + 4] = 0
            mutant = d / f'{lang}-mutant.o'
            mutant.write_bytes(data)
            try:
                adj.audit.check(elf(mutant), baseline, True)
            except ValueError as exc:
                adj.base.need(str(exc) in ('nonleaf alloc section mismatch', 'caller relocation inventory'), 'unexpected audit failure')
            else:
                raise ValueError('audit accepted pre-encoded fake caller')
            out = d / f'{lang}.elf'
            subprocess.run([str(args.ld.resolve()), '-m', 'elf32lriscv', '--relax', '--relax-gp', '--no-undefined',
                            '-e', 'tsl9_events_139a6', '--defsym=__global_pointer$=0x20004000',
                            '--defsym=tsl9_witness_10408=0x20004052', '--defsym=tsl9_callback_guard_828c=0x828c',
                            '-T', str(d / 'layout.ld'), str(mutant), '-o', str(out)], check=True, capture_output=True)
            adj.verify(elf(out), image)
            adj.base.need(path.read_bytes() == original, 'input changed')
            print(f'PASS {lang}: forged input produces matching placed bytes but ET_REL audit rejects it')
    print('LIMIT: synthetic counterexample; local tools/parser and numeric witness assumptions')


if __name__ == '__main__':
    main()
