#!/usr/bin/env python3
"""Diagnostic direct dispatcher ET_REL insertion into selected aggregate graph."""
import json
from pathlib import Path
import re
import struct
import subprocess

import aggregate_insert_probe as aggregate
import dispatcher_full_direct as dispatcher
import dispatcher_pair_direct as pair
import selected_layout_inventory as inventory
import selected_link_defaults_probe as defaults
import selected_link_probe as selected

BASELINE = Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db')
ENTRY = 'tsl9_incoming_external_14056'


def graph_observer(frag_mode, fragments, internal, external, fragment_work, ELF, *, collect_image=None):
    def graph(mode, baseline, candidate, work, reader, linker, mapping):
        require = aggregate.require
        if mode != frag_mode:
            return {'skipped': 'profile objects differ'}
        previous = defaults.observe(mode, baseline, candidate, work, reader, linker, mapping)
        reference = aggregate.survey.load_helper().snapshot()['bin']
        if collect_image is not None:
            source = Path(__file__).resolve().parents[2] / 'experiments/tsl9-default-payload-literal/literal.c'
            default_section = '.literal_1a69c'
            default_obj = work / 'compiled-default.o'
            command = [str(pair.CLANG), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                       '-mabi=ilp32', '-mno-relax', '-x', 'c' if mode == 'c' else 'c++',
                       '-Dtsl9_literal_1a69c=' + defaults.DEFAULT, '-c', str(source), '-o', str(default_obj)]
        else:
            default_section = '.selected_default'
            data = reference[0x1a69c-0x8000:0x1a6a0-0x8000]
            require(len(data) == 4, 'default data length')
            (work / 'defaults.bin').write_bytes(data)
            source = work / 'defaults.S'
            source.write_text('.section .selected_default,"a",@progbits\n.globl ' + defaults.DEFAULT +
                              '\n.type ' + defaults.DEFAULT + ',@object\n' + defaults.DEFAULT +
                              ':\n.incbin "defaults.bin"\n.size ' + defaults.DEFAULT + ',.-' + defaults.DEFAULT + '\n', encoding='ascii')
            default_obj = work / 'defaults.o'
            command = [str(pair.CLANG), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                       '-mabi=ilp32', '-mno-relax', '-c', str(source), '-o', str(default_obj)]
        proc = subprocess.run(command, cwd=work, capture_output=True, text=True, timeout=120)
        require(proc.returncode == 0, 'default provider compilation')
        selection = inventory.plan(ELF(baseline).sections, mapping)['selected']
        selection += [{'name': default_section, 'start': 0x1a69c, 'size': 4}]
        selection += [{'name': f['section'], 'start': f['start'], 'size': f['size']} for f in fragments]
        selection.sort(key=lambda r:(r['start'],r['name']))
        require(len(selection) == 6364 and sum(r['size'] for r in selection) == 76800, 'full selected inventory')
        require(selection[0]['start'] == 0x8000 and selection[-1]['start']+selection[-1]['size'] == 0x1ac00 and
                all(a['start']+a['size']==b['start'] for a,b in zip(selection,selection[1:])), 'full selection coverage')
        require(len({r['name'] for r in selection}) == len(selection), 'section collision')
        aliases = dict(internal)
        for name, addr in external.items():
            require(name not in aliases, 'dispatcher alias collision')
            aliases[name] = addr
        for name, addr in selected.WITNESSES.items():
            if name not in (defaults.DEFAULT, ENTRY):
                require(name not in aliases or aliases[name] == addr, 'aggregate alias collision')
                aliases[name] = addr
        require(ENTRY not in aliases, 'entry alias collision')
        aliases[ENTRY] = dispatcher.START
        backed, assumed = {}, {}
        for name, addr in aliases.items():
            matches = [(i,r) for i,r in enumerate(selection) if r['start'] <= addr < r['start']+r['size']]
            require(len(matches) <= 1, 'ambiguous provider address')
            if matches:
                i, row = matches[0]
                backed[name] = (i, addr-row['start'], addr)
            else:
                assumed[name] = addr
        outputs = {}
        missing_tested, mutations_tested, alias_controls = {}, {}, {}
        for label, path in (('baseline',baseline), ('candidate',candidate)):
            aggregate_symbols = ELF(path).symbols
            global_definitions = {s['name'] for s in aggregate_symbols
                                  if s['name'] and s['info'] >> 4 in (1, 2) and s['index'] != 0}
            # Never override actual aggregate definitions with address aliases.
            # Their final section and value are checked below against the witness.
            existing_definitions = global_definitions & set(backed)
            fragment_definitions = set()
            for fragment in fragments:
                for symbol in ELF(fragment['obj']).symbols:
                    if symbol['name'] and symbol['info'] >> 4 in (1, 2) and symbol['index'] != 0:
                        require(symbol['name'] not in global_definitions and symbol['name'] not in fragment_definitions,
                                'duplicate graph definition')
                        fragment_definitions.add(symbol['name'])
            require(not (fragment_definitions & set(aliases)), 'fragment definition collides with alias')
            lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
            for i,row in enumerate(selection):
                name = inventory.LEAF if label == 'candidate' and row['name'] == inventory.TARGET else row['name']
                lines.append(' .graph%d 0x%x : SUBALIGN(1) { KEEP(*(%s)) } :NONE' % (i,row['start'],name))
            for name,(index,offset,_) in backed.items():
                if name not in existing_definitions:
                    lines.append(' %s = ADDR(.graph%d) + %d;' % (name,index,offset))
            lines.extend([' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }','}'])
            ldscript = work / ('full-graph-' + label + '.ld')
            ldscript.write_text('\n'.join(lines)+'\n',encoding='ascii')
            output = work / ('full-graph-' + label + '.elf')
            cmd = [str(linker),'--no-undefined','--no-relax','--error-limit=0','-T',str(ldscript),
                   str(path),str(default_obj),*[str(f['obj']) for f in fragments],
                   '--defsym=__global_pointer$=0x20004000',
                   *['--defsym='+name+'='+hex(addr) for name,addr in assumed.items()],'-o',str(output)]
            strict_cmd = [x for x in cmd if x != '--defsym=tsl9_boot_resident_40000=0x40000']
            strict = subprocess.run(strict_cmd, capture_output=True, text=True, timeout=120)
            missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', strict.stderr))
            require(strict.returncode != 0 and missing == {'tsl9_boot_resident_40000'}, 'combined undefined inventory')
            absent = list(cmd)
            absent.remove(str(fragments[-1]['obj']))
            p = subprocess.run(absent,capture_output=True,text=True,timeout=120)
            if p.returncode == 0:
                e = ELF(output)
                index = next(i for i,r in enumerate(selection) if r['name']==fragments[-1]['section'])
                s = e.byname.get('.graph%d'%index)
                require(s is None or s['size'] != fragments[-1]['size'], 'missing fragment not detected')
            missing_tested[label] = True
            p = subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            require(p.returncode == 0,'full selected link: '+p.stderr[:2000])
            e = ELF(output)
            raw = output.read_bytes()
            require(raw[:6] == b'\x7fELF\x01\x01','ELF32 LE')
            off=struct.unpack_from('<I',raw,28)[0]
            entsize,count=struct.unpack_from('<HH',raw,42)
            require(entsize>=32 and off+entsize*count<=len(raw),'program header bounds')
            require(all(struct.unpack_from('<I',raw,off+i*entsize)[0]!=1 for i in range(count)),'PT_LOAD')
            syms={s['name']:s for s in e.symbols if s['name']}
            for name,(i,_,address) in backed.items():
                sym=syms.get(name); sec=e.byname.get('.graph%d'%i)
                require(sym is not None and sec is not None and sym['index']==sec['index'] and sym['value']==address,
                        'section-backed alias '+name)
            default_index=next(i for i,r in enumerate(selection) if r['name']==default_section)
            ds=syms.get(defaults.DEFAULT)
            require(ds is not None and ds['index']==e.byname['.graph%d'%default_index]['index'] and
                    ds['value']==0x1a69c and ds['size']==4,'default provider symbol')
            snapshots=[]
            for i,row in enumerate(selection):
                sec=e.byname.get('.graph%d'%i)
                require(sec is not None and sec['address']==row['start'] and sec['size']==row['size'], 'graph section placement')
                snapshots.append((sec['type'],sec['flags'],sec['address'],sec['size'],e.data(sec)))
            compared=selected.compare_to_reference(selection,snapshots,reference)
            require(compared['different_bytes']==0,'selected graph differs from BIN')
            outputs[label]=snapshots
            fragment = fragments[-1]
            fragment_elf = ELF(fragment['obj'])
            source_sec = fragment_elf.byname[fragment['section']]
            modified = bytearray(fragment['obj'].read_bytes())
            modified[source_sec['offset']] ^= 1
            mutated_obj = work / ('mutated-' + label + '.o')
            mutated_obj.write_bytes(modified)
            mutation_cmd = [str(mutated_obj) if x == str(fragment['obj']) else x for x in cmd]
            mutation = subprocess.run(mutation_cmd, capture_output=True, text=True, timeout=120)
            require(mutation.returncode == 0, 'mutated fragment link')
            changed = ELF(output)
            index = next(i for i,r in enumerate(selection) if r['name'] == fragment['section'])
            sec = changed.byname.get('.graph%d' % index)
            require(sec is not None and changed.data(sec) != snapshots[index][4], 'fragment mutation not detected')
            mutations_tested[label] = True
            alias_controls[label] = {}
            for kind, name in (('internal', 'tsl9_dispatch27_reject_1491a'),
                               ('external', 'tsl9_dispatch_provider_13ba6')):
                require(name in backed and name not in existing_definitions, 'alias control setup')
                index, offset, _ = backed[name]
                line = ' %s = ADDR(.graph%d) + %d;' % (name, index, offset)
                changed_line = ' %s = ADDR(.graph%d) + %d;' % (name, index, offset + 2)
                text = ldscript.read_text(encoding='ascii')
                require(text.count(line) == 1, 'alias control script')
                bad_script = work / ('wrong-' + kind + '-' + label + '.ld')
                bad_script.write_text(text.replace(line, changed_line), encoding='ascii')
                bad_cmd = [str(bad_script) if x == str(ldscript) else x for x in cmd]
                bad = subprocess.run(bad_cmd, capture_output=True, text=True, timeout=120)
                require(bad.returncode == 0, 'wrong alias control link')
                bad_elf = ELF(output)
                altered = []
                for f in fragments:
                    i = next(j for j,r in enumerate(selection) if r['name'] == f['section'])
                    sec = bad_elf.byname.get('.graph%d' % i)
                    require(sec is not None, 'wrong alias fragment')
                    if bad_elf.data(sec) != snapshots[i][4]:
                        altered.append(f['section'])
                require(altered, 'wrong ' + kind + ' alias not detected')
                alias_controls[label][kind] = altered
        require(outputs['baseline']==outputs['candidate'],'graph candidate differs from baseline')
        if collect_image is not None:
            image = b''.join(row[4] for row in outputs['candidate'])
            require(image == reference and len(fragments) == 85, 'direct image assembly')
            collect_image(mode, image)
        return {'sections':len(selection),'selected_bytes':76800,'bin_different_bytes':0,
                'paired_sections_equal':True,'direct_dispatcher_fragments':len(fragments),
                'section_backed_aliases':len(backed),'assumed_addresses':assumed,
                'missing_fragment_detected':missing_tested, 'mutated_fragment_detected':mutations_tested,
                'wrong_alias_changed_fragments':alias_controls,
                'combined_undefined_inventory_checked':True, 'global_definition_collisions_checked':True,
                'existing_aggregate_definitions_preserved':len(existing_definitions),
                'zero_pt_load':True,
                'prior_selected_bytes':previous['selected_bytes'],
                'limitations':['address-derived aliases do not establish provider ABI or runtime semantics',
                               ('compiled four-byte literal; data semantics unverified' if collect_image is not None
                                else 'defaults copied from reference BIN, not independent reconstruction'),
                               'local-offset branches may cross objects without symbolic ownership',
                               'diagnostic comparison, not a loadable or flashable image']}
    return graph


def experiment(baseline=BASELINE, *, collect_image=None):
    def do_mode(mode,fragments,internal,external,work,ELF):
        result=aggregate.experiment(baseline,placed_observer=graph_observer(mode,fragments,internal,external,work,ELF,collect_image=collect_image))
        return result['cases'][mode]['placed_observation']
    result = dispatcher.experiment(placed_observer=do_mode)
    result['limitations'] = ['full selection is diagnostic, not a loadable or flashable image',
                             'address-backed aliases are not evidence of semantic provider identity or ABI',
                             'local-offset branches can cross objects without symbolic ownership',
                             ('compiled four-byte literal; data semantics unverified' if collect_image is not None
                              else 'default bytes copied from reference BIN'),
                             'baseline provenance and compiler/include transitive dependencies are not fully pinned',
                             'no runtime or installed ROM validation']
    return result


if __name__ == '__main__':
    try:
        print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,struct.error,subprocess.SubprocessError) as exc:
        print(json.dumps({'passed':False,'error':str(exc)}))
    raise SystemExit(1)
