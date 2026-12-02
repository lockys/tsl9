import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('probe', Path(__file__).with_name('probe.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def decode_load(payload, pc, gp):
    """Decode RV32 LUI/AUIPC + load, or gp-relative load, without policy tables."""
    word = int.from_bytes(payload[:4], 'little')
    base = gp
    load_at = 0
    if word & 0x7f in (0x17, 0x37):
        if (word >> 7) & 31 != 10:
            raise ValueError('upper rd')
        upper = word & 0xfffff000
        if upper & 0x80000000:
            upper -= 1 << 32
        base = upper + (pc if word & 0x7f == 0x17 else 0)
        load_at = 4
    load = int.from_bytes(payload[load_at:load_at+4], 'little')
    if load & 0x7f != 3 or (load >> 7) & 31 != 10:
        raise ValueError('load opcode/rd')
    if (load >> 15) & 31 != (10 if load_at else 3):
        raise ValueError('load rs1')
    imm = (load >> 20) & 0xfff
    if imm & 0x800:
        imm -= 0x1000
    if payload[load_at+4:] != bytes.fromhex('8280'):
        raise ValueError('return instruction')
    return (base + imm) & 0xffffffff, imm, (load >> 12) & 7


# Independent link-input fixture: order and absolute addresses are intentional.
WITNESSES = ((0x8440, 0x2000416c), (0xb1b0, 0x200040c4),
             (0xfa2a, 0x20004116), (0xfa36, 0x20004117))
MODES = ('missing', 'normal', 'pic', 'no-relax', 'linker-only',
         'witness+1', 'gp+1', 'shift', 'signed')


def expected_link(ld, stage, tag, address, mode):
    gp = 0x20004000 + (1 if mode == 'gp+1' else 0x100 if mode == 'shift' else 0)
    defs = [f'--defsym=__global_pointer$=0x{gp:x}']
    for leaf, value in WITNESSES:
        if mode == 'missing' and leaf == address:
            continue
        if leaf == address:
            value += 1 if mode == 'witness+1' else 0x100 if mode == 'shift' else 0
        defs.append(f'--defsym=witness_{leaf:x}=0x{value:x}')
    suffix = {'pic': '-pic', 'no-relax': '-no-relax', 'signed': '-signed'}.get(mode, '')
    relax = '--no-relax' if mode in ('no-relax', 'linker-only') else '--relax'
    return [str(ld), relax, '--relax-gp', '--gc-sections', '-e', f'leaf_{address:x}',
            *defs, '-T', str(stage / 'layout.ld'), '-o', str(stage / f'{tag}-{address:x}.elf'),
            str(stage / (tag + suffix + '.o'))]


class MutationTests(unittest.TestCase):
    def assert_link_trace(self, calls, stages):
        ld = p.TOOLS / ('ld.lld.exe' if p.os.name == 'nt' else 'ld.lld')
        ld_calls = [call for call in calls if call and call[0] == str(ld)]
        self.assertEqual(ld_calls.count([str(ld), '--version']), 1)
        links = [call for call in ld_calls if call != [str(ld), '--version']]
        if len(links) != 72:
            raise AssertionError(f'link call count: {len(links)} != 72')
        for index, (stage, tag) in enumerate(zip(stages, ('c', 'cpp'))):
            for leaf_index, (address, _) in enumerate(WITNESSES):
                for mode_index, mode in enumerate(MODES):
                    i = (index * 4 + leaf_index) * 9 + mode_index
                    expected = expected_link(ld, stage, tag, address, mode)
                    if links[i] != expected:
                        raise AssertionError(f'link argv mismatch at index {i}')

    def test_independent_instruction_oracle(self):
        # Independently specified witness addresses and offsets, not derived from policy tables.
        for address, witness, offset in [(0x8440, 0x2000416c, 364), (0xb1b0, 0x200040c4, 196),
                                         (0xfa2a, 0x20004116, 278), (0xfa36, 0x20004117, 279)]:
            normal = p.CASES[address][1]
            plus, minus, signed = p.CONTROL_BYTES[address]
            for label, code, gp, target, immediate, func3 in [
                ('normal', normal, 0x20004000, witness, offset, 4),
                ('witness+1', plus, 0x20004000, witness+1, offset+1, 4),
                ('gp+1', minus, 0x20004001, witness, offset-1, 4),
                ('shift', p.SHIFT_BYTES[address], 0x20004100, witness+0x100, offset, 4),
                ('signed', signed, 0x20004000, witness, offset, 0),
                ('pic', p.LONG_BYTES[address]['pic'], 0x20004000, witness, None, 4),
                ('no-relax', p.LONG_BYTES[address]['no-relax'], 0x20004000, witness, offset, 4),
            ]:
                with self.subTest(leaf=hex(address), control=label):
                    target_actual, imm, func = decode_load(bytes.fromhex(code), address, gp)
                    self.assertEqual((target_actual, func), (target, func3))
                    if immediate is not None:
                        self.assertEqual(imm, immediate)
                    else:
                        # AUIPC rounds its PC-relative displacement to a 4 KiB page.
                        delta = witness - address
                        self.assertEqual(imm, delta - ((delta + 0x800) & ~0xfff))

    def test_no_relax_compile_job_is_distinct(self):
        calls = []
        real_popen = subprocess.Popen

        def capture(argv, *args, **kwargs):
            calls.append(list(argv))
            return real_popen(argv, *args, **kwargs)

        with tempfile.TemporaryDirectory(prefix='matrix-test-') as tmp:
            # Keep all generated files outside the repository, including on Windows.
            with patch.object(tempfile, 'tempdir', tmp), patch.object(p.subprocess, 'Popen', side_effect=capture), \
                    patch.object(sys, 'argv', ['probe.py']), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(p.main(), 1)  # successful checks still fail closed
            compiles = [c for c in calls if '-c' in c]
            self.assertEqual(len(compiles), 8)
            stages = []
            for index, (lang, std, tag) in enumerate([('c', 'c11', 'c'), ('c++', 'c++17', 'cpp')]):
                group = compiles[index*4:index*4+4]
                stage = Path(group[0][-1]).parent
                stages.append(stage)
                self.assertEqual(stage.parent, Path(tmp))
                flags = [str(p.TOOLS / ('clang.exe' if p.os.name == 'nt' else 'clang')),
                         '--target=riscv32-unknown-elf', '-x', lang, '-std='+std,
                         '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding',
                         '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8']
                for command, extra, source, suffix in zip(group, [[], ['-fpic'], ['-mno-relax'], ['-DSIGNED_NEGATIVE']],
                                                          ['leaves.c', 'leaves.c', 'leaves.c', 'signed.c'],
                                                          ['', '-pic', '-no-relax', '-signed']):
                    self.assertEqual(command, flags + extra + ['-c', str(stage / source), '-o', str(stage / (tag+suffix+'.o'))])
            self.assert_link_trace(calls, stages)
            ld = str(p.TOOLS / ('ld.lld.exe' if p.os.name == 'nt' else 'ld.lld'))
            call_index = next(i for i, call in enumerate(calls)
                              if call and call[0] == ld and call != [ld, '--version'])
            original = calls[call_index]
            witness_index = next(i for i, arg in enumerate(original)
                                 if arg.startswith('--defsym=witness_b1b0='))
            for label in ('wrong witness', 'duplicate defsym'):
                mutated = [call.copy() for call in calls]
                if label == 'wrong witness':
                    mutated[call_index][witness_index] = '--defsym=witness_b1b0=0xdeadbeef'
                else:
                    mutated[call_index].insert(witness_index, original[witness_index])
                with self.subTest(mutation=label):
                    with self.assertRaises(AssertionError) as error:
                        self.assert_link_trace(mutated, stages)
                    self.assertEqual(str(error.exception), 'link argv mismatch at index 0')
            with self.assertRaises(AssertionError) as error:
                self.assert_link_trace(calls + [[ld, '-o', 'extra.elf']], stages)
            self.assertEqual(str(error.exception), 'link call count: 73 != 72')


    def test_exact_bytes_for_every_leaf_and_control(self):
        for address, (_, normal, _) in p.CASES.items():
            policies = dict(zip(('witness+1', 'gp+1', 'signed'), p.CONTROL_BYTES[address]))
            policies.update({'normal': normal, 'shift+0x100': p.SHIFT_BYTES[address], **p.LONG_BYTES[address]})
            for control, expected in policies.items():
                with self.subTest(leaf=hex(address), control=control):
                    payload = bytes.fromhex(expected)
                    p.check_bytes(f'leaf_{address:x}', control, payload, expected)
                    mutated = bytes([payload[0] ^ 1]) + payload[1:]
                    message = f'leaf_{address:x} {control}: bytes {mutated.hex()} != {expected}'
                    with self.assertRaises(ValueError) as error:
                        p.check_bytes(f'leaf_{address:x}', control, mutated, expected)
                    self.assertEqual(str(error.exception), message)
                    other = next(a for a in p.CASES if a != address and
                                 (p.LONG_BYTES[a][control] if control in ('pic', 'no-relax') else
                                  (dict(zip(('witness+1', 'gp+1', 'signed'), p.CONTROL_BYTES[a])).get(control, p.CASES[a][1]))) != expected)
                    wrong = (p.LONG_BYTES[other][control] if control in ('pic', 'no-relax') else
                             dict(zip(('witness+1', 'gp+1', 'signed'), p.CONTROL_BYTES[other])).get(control, p.CASES[other][1]))
                    with self.assertRaises(ValueError) as error:
                        p.check_bytes(f'leaf_{address:x}', control, bytes.fromhex(wrong), expected)
                    self.assertEqual(str(error.exception), f'leaf_{address:x} {control}: bytes {wrong} != {expected}')

    def test_missing_rejects_mixed_diagnostics(self):
        for address in p.CASES:
            name = f'leaf_{address:x}'
            obj = Path('object.o')
            stderr = (f'ld.lld: error: undefined hidden symbol: witness_{address:x}\n' +
                      f'>>> referenced by leaves.c\n>>>               {obj}:({name})\n' * 2)
            p.check_missing(SimpleNamespace(returncode=1, stdout='', stderr=stderr), name, obj)
            for mixed in (stderr + 'ld.lld: error: unrelated failure\n',
                          'ld.lld: warning: unrelated\n' + stderr):
                with self.subTest(leaf=name, mixed=mixed):
                    with self.assertRaises(ValueError) as error:
                        p.check_missing(SimpleNamespace(returncode=1, stdout='', stderr=mixed), name, obj)
                    self.assertEqual(str(error.exception), f'{name}: missing witness did not produce the expected undefined-symbol error: {mixed}')


if __name__ == '__main__':
    unittest.main()
