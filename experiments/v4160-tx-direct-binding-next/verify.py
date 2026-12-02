"""Two-input diagnostic link; never modifies the source tree or produces firmware."""
import argparse
import hashlib
from pathlib import Path
import re
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
ORIG = 'tsl9_dispatch23_filter_8a56'
DIRECT = 'tsl9_filter_external_8a56'
RAM = '__tsl9v4160_data_2000b18c'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
LAYOUT = '''PHDRS { none PT_NULL; }
SECTIONS {
  .text.tx 0x8a56 : { *(.text.tx) } :NONE
  .dispatch 0x1471a : { *(.tsl9_ota_dispatch23) } :NONE
}
'''


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-dir', type=Path, required=True)
    tools = parser.parse_args().tool_dir.resolve()

    def run(exe, *args):
        return subprocess.run([str(tools / (exe + '.exe')), *map(str, args)],
                              capture_output=True, encoding='utf-8', errors='replace')

    image = (ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == SHA, 'reference identity')
    elf = runpy.run_path(str(ROOT / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
    fragment = (ROOT / 'src/native/receive/ota_dispatch_1471a.inc').read_text(encoding='utf-8')
    tx = ROOT / 'experiments/v4160-tx-symbolic-overlay-next/tx.c'
    require(fragment.count(ORIG) == 1, 'expected one input symbol reference')
    lanes = (
        ('stock + TX', fragment, ORIG, True, False),
        ('stock + numeric alias, no TX', fragment, None, False, True),
        ('direct + TX', fragment.replace(ORIG, DIRECT), None, True, False),
        ('direct, no TX', fragment.replace(ORIG, DIRECT), DIRECT, False, False),
    )
    with tempfile.TemporaryDirectory(prefix='tsl9-tx-provider-') as temp:
        d = Path(temp)
        script = d / 'layout.ld'
        script.write_text(LAYOUT, encoding='ascii')
        for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
            def build(src, out):
                p = run('clang', '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                        '-mabi=ilp32', '-mno-relax', '-Oz', '-ffreestanding', '-x', lang,
                        '-std=' + std, '-c', src, '-o', out)
                require(p.returncode == 0, p.stderr)

            target = d / 'tx.o'
            build(tx, target)
            for index, (label, body, missing, has_tx, alias) in enumerate(lanes):
                src, obj, output = d / 'dispatch.c', d / 'dispatch.o', d / f'{std}-{index}.elf'
                src.write_text(body, encoding='utf-8')
                build(src, obj)
                opts = [f'--defsym={RAM}=0x2000b18c'] if has_tx else []
                if alias:
                    opts.append(f'--defsym={ORIG}=0x8a56')
                p = run('ld.lld', '--no-relax', '--no-undefined', '-e', 'tsl9_ota_dispatch_1471a',
                        '-T', script, obj, *([target] if has_tx else []), *opts, '-o', output)
                if missing:
                    errors = set(re.findall(r'undefined symbol: ([^\r\n]+)', p.stderr))
                    require(p.returncode != 0 and not output.exists() and errors == {missing}, p.stderr)
                    print(f'{std} {label}: rejected, missing {missing}')
                    continue
                require(p.returncode == 0, p.stderr)
                linked = elf(output)
                sections = {s['name']: s for s in linked.sections}

                def check(name, address, size):
                    s = sections[name]
                    require((s['address'], s['size']) == (address, size), 'placement ' + name)
                    require(linked.raw[s['offset']:s['offset'] + size] ==
                            image[address - 0x8000:address - 0x8000 + size], 'BIN bytes ' + name)

                check('.dispatch', 0x1471a, 36)
                require(('.text.tx' in sections) == has_tx, 'TX section presence')
                if has_tx:
                    check('.text.tx', 0x8a56, 280)
                print(f'{std} {label}: dispatcher bytes match; TX section present={has_tx}')


if __name__ == '__main__':
    main()
