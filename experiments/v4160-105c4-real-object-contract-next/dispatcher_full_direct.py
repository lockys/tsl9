#!/usr/bin/env python3
"""Direct section-backed co-link of all dispatcher fragment ET_REL objects."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import tempfile

import aggregate_insert_probe as aggregate
import dispatcher_pair_direct as pair

START, END = 0x14056, 0x14c8a


def experiment(placed_observer=None):
    require = aggregate.require
    # Capture every receive include, including helpers' direct inputs. This is not
    # a complete compiler/transitive dependency closure or trusted manifest.
    paths = [*pair.SOURCES, pair.CLANG, pair.LINKER,
             *sorted((pair.ROOT / 'src/native/receive').glob('*.inc'))]
    pins = {str(p): pair.digest(p) for p in paths}
    require(pins[str(pair.CLANG)] == '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'compiler identity')
    require(pins[str(pair.LINKER)] == 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', 'linker identity')
    ref = aggregate.survey.load_helper().snapshot()['bin']
    require(hashlib.sha256(ref).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'reference identity')
    ELF = runpy.run_path(str(aggregate.PARSER))['ELF']
    helpers = runpy.run_path(str(pair.SOURCES[0]))
    # The existing helpers validate each ET_REL layout and independently link
    # relocation-bearing objects at their original PC before returning bytes.
    jobs = [('entry', 'compile_entry'), ('epilogue', 'compile_fragment'),
            ('more', 'compile_more'), ('ae', 'compile_ae'), ('ad', 'compile_ad'),
            *[(('dispatch' + (str(i) if i > 1 else '')),
               ('compile_dispatch' + (str(i) if i > 1 else ''))) for i in range(1, 81)]]
    results = {}
    with tempfile.TemporaryDirectory(prefix='tsl9-full-direct-') as tmp:
        out = Path(tmp)
        for mode in ('c', 'cpp'):
            fragments, witnesses = [], {}
            definitions, undefined_globals = {}, set()
            for key, fn in jobs:
                individual = helpers[fn](pair.TOOL_DIR, out, mode, ELF)
                obj = out / ('ota-' + key + '-' + mode + '.o')
                elf = ELF(obj)
                for symbol in elf.symbols:
                    if not symbol['name'] or symbol['info'] >> 4 not in (1, 2):
                        continue
                    require(symbol['info'] >> 4 != 2, 'unexpected weak symbol')
                    if symbol['index'] == 0:
                        undefined_globals.add(symbol['name'])
                    else:
                        require(symbol['name'] not in definitions, 'duplicate global definition')
                        definitions[symbol['name']] = key
                secs = [s for s in elf.sections if s['flags'] & 6 == 6 and s['size']]
                require(len(secs) == 1, 'fragment executable section inventory')
                sec = secs[0]
                syms = [s for s in elf.symbols if s['index'] == sec['index'] and s['info'] >> 4 == 1]
                require(len(syms) == 1 and syms[0]['value'] == 0 and syms[0]['size'] == sec['size'], 'fragment symbol')
                match = re.search(r'_([0-9a-f]{5})$', syms[0]['name'])
                require(match is not None, 'fragment PC name')
                address = int(match.group(1), 16)
                require(len(individual) == sec['size'] and individual == ref[address-0x8000:address-0x8000+sec['size']], 'independent reference mismatch')
                fragment = {'obj': obj, 'section': sec['name'], 'start': address, 'size': sec['size'], 'bytes': individual}
                linked = out / ('NOT-FLASHABLE-' + key + '-' + mode + '.elf')
                undefined = {r['symbol']['name'] for r in elf.relocations if r['symbol']['index'] == 0}
                if undefined:
                    require(linked.is_file(), 'independent link missing')
                    symbols = {s['name']: s for s in ELF(linked).symbols if s['name']}
                    for name in undefined:
                        symbol = symbols.get(name)
                        require(symbol is not None and symbol['index'] == 0xfff1, 'independent witness binding')
                        value = symbol['value']
                        require(name not in witnesses or witnesses[name] == value, 'conflicting witnesses')
                        witnesses[name] = value
                fragments.append(fragment)
            fragments.sort(key=lambda x: x['start'])
            require(len(fragments) == 85 and fragments[0]['start'] == START and
                    fragments[-1]['start'] + fragments[-1]['size'] == END and
                    all(a['start'] + a['size'] == b['start'] for a, b in zip(fragments, fragments[1:])), 'fragment coverage')
            require(len({x['section'] for x in fragments}) == 85, 'duplicate fragment section')
            require(len(witnesses) == 69 and undefined_globals == set(witnesses), 'witness inventory')
            require(not (set(definitions) & set(witnesses)), 'witness collides with definition')
            internal = {n:v for n,v in witnesses.items() if START <= v < END}
            external = {n:v for n,v in witnesses.items() if not START <= v < END}
            def layout(bad_alias=False):
                lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
                for i, f in enumerate(fragments):
                    lines.append(' .piece%d 0x%x : { KEEP(*(%s)) } :NONE' % (i, f['start'], f['section']))
                for name, addr in internal.items():
                    matches = [(i,f) for i,f in enumerate(fragments) if f['start'] <= addr < f['start'] + f['size']]
                    require(len(matches) == 1, 'internal target coverage')
                    i, owner = matches[0]
                    offset = addr - owner['start'] + (2 if bad_alias and name == 'tsl9_dispatch27_reject_1491a' else 0)
                    lines.append(' %s = ADDR(.piece%d) + %d;' % (name, i, offset))
                lines.extend([' /DISCARD/ : { *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}'])
                return '\n'.join(lines) + '\n'
            ldscript = out / ('full-direct-' + mode + '.ld')
            ldscript.write_text(layout(), encoding='ascii')
            def link(tag, objects, witness_set, script=ldscript):
                dest = out / (mode + '-' + tag + '.elf')
                cmd = [str(pair.LINKER), '--no-undefined', '--no-relax', '--error-limit=0', '-T', str(script),
                       *[str(o) for o in objects], *['--defsym='+n+'='+hex(v) for n,v in witness_set.items()], '-o', str(dest)]
                return subprocess.run(cmd, capture_output=True, text=True, timeout=120), dest
            objects = [f['obj'] for f in fragments]
            strict, _ = link('missing', objects, {})
            missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', strict.stderr))
            require(strict.returncode != 0 and missing == set(external), 'strict external inventory')
            p, dest = link('full', objects, external)
            require(p.returncode == 0, 'direct link: ' + p.stderr[:1000])
            def check_output(path, require_reference=True):
                elf = ELF(path)
                raw = path.read_bytes()
                require(raw[:6] == b'\x7fELF\x01\x01', 'ELF32 LE')
                phoff = struct.unpack_from('<I', raw, 28)[0]
                entsize, count = struct.unpack_from('<HH', raw, 42)
                require(entsize >= 32 and phoff + entsize * count <= len(raw), 'program header bounds')
                require(all(struct.unpack_from('<I', raw, phoff + i * entsize)[0] != 1 for i in range(count)), 'PT_LOAD')
                data=[]
                for i, f in enumerate(fragments):
                    section=elf.byname.get('.piece%d' % i)
                    require(section is not None and section['address']==f['start'] and section['size']==f['size'] and section['flags']&6==6, 'fragment placement')
                    data.append(elf.data(section))
                if require_reference:
                    require(data == [f['bytes'] for f in fragments], 'direct fragments differ from independent links')
                    require(b''.join(data) == ref[START-0x8000:END-0x8000], 'direct dispatcher reference mismatch')
                return elf, b''.join(data)
            elf, content = check_output(dest)
            byname = {s['name']:s for s in elf.symbols if s['name']}
            for name, addr in internal.items():
                owner = next(i for i,f in enumerate(fragments) if f['start'] <= addr < f['start']+f['size'])
                symbol = byname.get(name)
                require(symbol is not None and symbol['value'] == addr and symbol['index'] == elf.byname['.piece%d' % owner]['index'], 'internal symbol binding')
            missing_obj, missing_path = link('missing-object', objects[:-1], external)
            if missing_obj.returncode == 0:
                try:
                    check_output(missing_path)
                except ValueError:
                    pass
                else:
                    raise ValueError('missing fragment not detected')
            bad = out / ('bad-' + mode + '.ld')
            bad.write_text(layout(bad_alias=True), encoding='ascii')
            p, bad_elf = link('wrong-internal-alias', objects, external, bad)
            require(p.returncode == 0 and check_output(bad_elf, False)[1] != content, 'wrong alias not detected')
            results[mode] = {'fragments': len(fragments), 'bytes': len(content),
                             'independent_and_reference_equal': True,
                             'global_definitions': len(definitions),
                             'internal_section_backed_symbols': len(internal),
                             'external_numerical_witnesses': len(external),
                             'strict_external_control': True, 'missing_fragment_control': True,
                             'wrong_internal_alias_control': True, 'zero_pt_load': True}
            if placed_observer is not None:
                results[mode]['placed_observation'] = placed_observer(mode, fragments, internal, external, out, ELF)
    require(all(pair.digest(Path(p)) == h for p,h in pins.items()), 'source or tool changed')
    return {'isolated_checks_passed': True, 'passed': False, 'profiles': results,
            'limitations': ['fixed local-offset branches are not symbolic inter-object references',
                            'external providers are numerical witnesses derived from independent helper links',
                            'not integrated into selected full-image graph', 'not runtime, ROM or ABI validation',
                            'compiler and include transitive dependencies are not fully pinned']}


if __name__ == '__main__':
    try:
        print(json.dumps(experiment(), indent=2))
    except (OSError, ValueError, KeyError, struct.error, subprocess.SubprocessError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}))
    raise SystemExit(1)
