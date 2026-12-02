"""Isolated diagnostic relinks of captured bridge inputs, not a production gate."""
import argparse
import hashlib
import re
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE.parent / 'v4160-dispatch-live-jal-next' / 'observe.py'))
STOCK = 'tsl9_dispatch23_filter_8a56'
DIRECT = 'tsl9_filter_external_8a56'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_dispatch_relocation(e, name):
    owner = e.byname['.tsl9_ota_dispatch23']['index']
    sites = []
    for sec in e.sections:
        if sec['type'] not in (4, 9) or sec['info'] != owner:
            continue
        require(sec['type'] == 4 and sec['entry_size'] == 12 and sec['size'] % 12 == 0,
                'dispatcher relocation format')
        table = e.symbol_tables[sec['link']]
        for site, info, addend in struct.iter_unpack('<IIi', e.data(sec)):
            if site == 0x1e:
                sym = table[info >> 8]
                sites.append((info & 255, addend, sym['index'], sym['name']))
    require(sites == [(17, 0, 0, name)], 'unexpected dispatcher JAL relocation')


def probe(*, mode, label, elf, dest, script, aggregate, command, backed, rows,
          fragments, image, tools, audit, validate_sections, validate_loads):
    profile_label = label
    stock, source, cmd = aggregate, script.read_text(encoding='ascii'), command
    original = dest.read_bytes()
    require('--no-undefined' in cmd and '--no-relax' in cmd, 'unexpected diagnostic flags')
    i, offset, addr = backed[STOCK]
    require((rows[i]['name'], offset, addr) == ('.text.tx', 0, 0x8a56), 'unexpected alias owner')
    alias = f' {STOCK} = ADDR(.graph{i}) + 0;\n'
    require(source.count(alias) == 1, 'unexpected alias assignment')
    fragments = [f['obj'] for f in fragments if f['section'] == '.tsl9_ota_dispatch23']
    require(len(fragments) == 1, 'missing unique dispatcher object')
    frag = fragments[0]
    before = {p: hashlib.sha256(p.read_bytes()).digest() for p in (dest, stock, script, frag)}

    def run(args):
        return subprocess.run(args, capture_output=True, encoding='utf-8', errors='replace', timeout=120)

    def copy_object(src, output, option):
        p = run([str(tools / 'llvm-objcopy.exe'), option, str(src), str(output)])
        require(p.returncode == 0, 'object copy failed: ' + p.stderr[-1000:])

    with tempfile.TemporaryDirectory(prefix='tx-direct-', dir=dest.parent) as tmp:
        d = Path(tmp)
        modified, hidden = d / 'dispatcher.o', d / 'hidden.o'
        copy_object(frag, modified, f'--redefine-sym={STOCK}={DIRECT}')
        check_dispatch_relocation(elf(frag), STOCK)
        check_dispatch_relocation(elf(modified), DIRECT)
        copy_object(stock, hidden, f'--localize-symbol={DIRECT}')
        hidden_defs = [s for s in elf(hidden).symbols if s['name'] == DIRECT and s['index'] != 0]
        require(len(hidden_defs) == 1 and hidden_defs[0]['info'] >> 4 == 0, 'provider still exported')
        tx_row = f' .graph{i} 0x8a56 : SUBALIGN(1) {{ KEEP(*(.text.tx)) }} :NONE\n'
        require(source.count(tx_row) == 1, 'unexpected TX placement')
        for label, text, provider, expected in (
            ('direct', source.replace(alias, ''), stock, None),
            ('hidden', source.replace(alias, ''), hidden, DIRECT),
            ('discard-tx', source.replace(alias, '').replace(tx_row, ''), stock, DIRECT),
        ):
            layout, output = d / f'{label}.ld', d / f'{label}.elf'
            layout.write_text(text, encoding='ascii')
            changes = {str(frag): str(modified), str(script): str(layout), str(stock): str(provider), str(dest): str(output)}
            require(all(cmd.count(old) == 1 for old in changes), 'unexpected link arguments')
            p = run([changes.get(x, x) for x in cmd])
            if expected:
                require(p.returncode != 0 and not output.exists() and expected in p.stderr, f'{label} failure attribution: ' + p.stderr[-2000:])
                if label == 'hidden':
                    require(set(re.findall(r'undefined symbol: ([^\r\n]+)', p.stderr)) == {expected}, 'unexpected undefined inventory')
                    require(modified.name + ':' in p.stderr, 'modified dispatcher not named by linker')
                print(f'{mode}/{profile_label} {label}: rejected ({expected})')
                continue
            require(p.returncode == 0, 'positive relink failed: ' + p.stderr[-2000:])
            linked = elf(output)
            graph = [s for s in linked.sections if s['name'].startswith('.graph')]
            require(len(graph) == len(rows), 'graph section count')
            require(validate_sections(linked, rows) == image and len(image) == 76800, 'graph bytes mismatch')
            symbols = [s for s in linked.symbols if s['name'] == DIRECT and s['index'] != 0]
            require(len(symbols) == 1 and symbols[0]['index'] == linked.byname[f'.graph{i}']['index'] and
                    symbols[0]['value'] == 0x8a56 and not any(s['name'] == STOCK for s in linked.symbols), 'final binding')
            require(OLD['observation'](output.read_bytes(), audit)['audit_ok'], 'JAL audit failed')
            validate_loads(output.read_bytes())
            print(f'{mode}/{profile_label} {label}: {len(graph)} sections, 76800 bytes unchanged; alias absent')
    require(all(hashlib.sha256(p.read_bytes()).digest() == digest for p, digest in before.items()) and
            dest.read_bytes() == original, 'captured input/output changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--tool-dir', type=Path, required=True)
    args = parser.parse_args()
    tools = args.tool_dir.resolve()
    sys.path.insert(0, str(OLD['BRIDGE']))
    import placement_next as bridge
    audit = OLD['load_audit']()
    events = []

    def observe(**kwargs):
        probe(**kwargs, tools=tools, audit=audit, validate_sections=bridge.validate_sections,
              validate_loads=bridge.validate_loads)
        events.append((kwargs['mode'], kwargs['label']))

    result = bridge.run(args.baseline.resolve(), tools, diagnostic_observer=observe)
    require(len(events) == 4 and set(events) == {(m, l) for m in ('c', 'cpp') for l in ('baseline', 'candidate')}, 'incomplete probe')
    require(result['passed'] is False and result['flashable'] is False and len(result['parent_comparison_failures']) == 6,
            'parent diagnostics changed')
    print('Parent gate unchanged: six failures; not flashable.')


if __name__ == '__main__':
    main()
