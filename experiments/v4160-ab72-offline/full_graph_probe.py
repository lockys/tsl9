#!/usr/bin/env python3
"""Direct 85-fragment full graph with an AB72 candidate; offline evidence only."""
import json
import re
import struct
import subprocess
import sys
from pathlib import Path
import aggregate_split_probe as ab
import dispatcher_full_direct as dispatcher
import dispatcher_pair_direct as pair
import selected_layout_inventory as inventory
import selected_link_defaults_probe as defaults
import selected_link_probe as selected
sys.path.insert(0,str(ab.ROOT/'experiments/v4160-ab68-offline'))
import caller_sites

ENTRY='tsl9_incoming_external_14056'
DATA='tsl9_ab72_data'

def need(value,message):
    if not value: raise ValueError(message)

def graph_observer(frag_mode,fragments,internal,external,frag_work,ELF):
    def graph(mode,baseline,candidate,work,reader,linker,mapping):
        if mode!=frag_mode: return {'skipped':'different profile'}
        reference=ab.v.IMAGE.read_bytes()
        need(ab.owner.sha(reference)==ab.v.verify.IMAGE_SHA256,'BIN pin')
        (work/'defaults.bin').write_bytes(reference[0x1a69c-0x8000:0x1a6a0-0x8000])
        src=work/'defaults.S'; default_obj=work/'defaults.o'
        src.write_text('.section .selected_default,"a",@progbits\n.globl '+defaults.DEFAULT+
                       '\n.type '+defaults.DEFAULT+',@object\n'+defaults.DEFAULT+
                       ':\n.incbin "defaults.bin"\n.size '+defaults.DEFAULT+',.-'+defaults.DEFAULT+'\n',encoding='ascii')
        proc=subprocess.run([str(pair.CLANG),'--target=riscv32-unknown-elf','-march=rv32imac_zicsr',
                             '-mabi=ilp32','-mno-relax','-c',str(src),'-o',str(default_obj)],
                            cwd=work,capture_output=True,text=True,timeout=120)
        need(proc.returncode==0,'default build '+proc.stderr[:500])
        baseline_plan=inventory.plan(ELF(baseline).sections,mapping)
        candidate_sections=[dict(s, name=ab.ORIGINAL_SECTION if s['name']==ab.LEAF_SECTION else s['name'])
                            for s in ELF(candidate).sections]
        candidate_plan=inventory.plan(candidate_sections,mapping)
        need(baseline_plan['selected']==candidate_plan['selected'] and
             sorted(baseline_plan['discarded_allocated_names'])==sorted(candidate_plan['discarded_allocated_names']),
             'selection or discarded inventory changed')
        selection=baseline_plan['selected']
        selection += [{'name':'.selected_default','start':0x1a69c,'size':4}]
        selection += [{'name':f['section'],'start':f['start'],'size':f['size']} for f in fragments]
        selection.sort(key=lambda r:(r['start'],r['name']))
        need(len(selection)==6364 and sum(r['size'] for r in selection)==76800,'graph inventory')
        need(selection[0]['start']==0x8000 and selection[-1]['start']+selection[-1]['size']==0x1ac00 and
             all(a['start']+a['size']==b['start'] for a,b in zip(selection,selection[1:])), 'graph coverage')
        need(len({r['name'] for r in selection})==len(selection),'section collision')
        target=[i for i,r in enumerate(selection) if r['name']==ab.ORIGINAL_SECTION]
        need(len(target)==1 and selection[target[0]]['start']==0xab72 and selection[target[0]]['size']==10,
             'AB72 original layout')
        aliases=dict(internal)
        for name,addr in external.items():
            need(name not in aliases,'external alias collision'); aliases[name]=addr
        for name,addr in selected.WITNESSES.items():
            if name not in (defaults.DEFAULT,ENTRY):
                need(name not in aliases or aliases[name]==addr,'witness collision'); aliases[name]=addr
        need(ENTRY not in aliases and DATA not in aliases,'reserved alias collision'); aliases[ENTRY]=dispatcher.START
        backed,assumed={},{}
        for name,addr in aliases.items():
            matches=[(i,r) for i,r in enumerate(selection) if r['start']<=addr<r['start']+r['size']]
            need(len(matches)<=1,'ambiguous address')
            if matches:
                i,row=matches[0]; backed[name]=(i,addr-row['start'],addr)
            else: assumed[name]=addr
        results={}; snapshots={}
        for label,path in (('baseline',baseline),('candidate',candidate)):
            agg=ELF(path)
            definitions={s['name'] for s in agg.symbols if s['name'] and s['info']>>4 in (1,2) and s['index']!=0}
            existing=definitions & set(backed)
            fragdefs=set()
            for fragment in fragments:
                for s in ELF(fragment['obj']).symbols:
                    if s['name'] and s['info']>>4 in (1,2) and s['index']!=0:
                        need(s['name'] not in definitions and s['name'] not in fragdefs,'duplicate definition')
                        fragdefs.add(s['name'])
            need(not (fragdefs & set(aliases)),'fragment alias collision')
            lines=['OUTPUT_ARCH(riscv)','PHDRS { evidence PT_NULL FLAGS(0); }','SECTIONS {']
            for i,row in enumerate(selection):
                name=ab.LEAF_SECTION if label=='candidate' and i==target[0] else row['name']
                lines.append(' .graph%d 0x%x : SUBALIGN(1) { KEEP(*(%s)) } :NONE'%(i,row['start'],name))
            for name,(idx,offset,_) in backed.items():
                if name not in existing: lines.append(' %s = ADDR(.graph%d) + %d;'%(name,idx,offset))
            lines.extend([' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }','}'])
            script=work/(label+'-graph.ld'); script.write_text('\n'.join(lines)+'\n',encoding='ascii')
            output=work/(label+'-graph.elf')
            cmd=[str(linker),'--no-undefined','--no-relax','--error-limit=0','-T',str(script),
                 str(path),str(default_obj),*[str(f['obj']) for f in fragments],
                 '--defsym=__global_pointer$=0x20004000',
                 *['--defsym='+name+'='+hex(addr) for name,addr in assumed.items()]]
            if label=='candidate': cmd.append('--defsym='+DATA+'=0x2000bee7')
            cmd+=['-o',str(output)]
            strict=[x for x in cmd if x not in ('--defsym=tsl9_boot_resident_40000=0x40000','--defsym='+DATA+'=0x2000bee7')]
            p=subprocess.run(strict,capture_output=True,text=True,timeout=120)
            undefined=set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)',p.stderr))
            expected={'tsl9_boot_resident_40000'}|({DATA} if label=='candidate' else set())
            need(p.returncode!=0 and undefined==expected,'strict undefined inventory '+str(undefined))
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            need(p.returncode==0,'full graph link '+p.stderr[:1500]); elf=ELF(output)
            raw=output.read_bytes(); off=struct.unpack_from('<I',raw,28)[0]; entsize,count=struct.unpack_from('<HH',raw,42)
            need(raw[:6]==b'\x7fELF\x01\x01' and entsize>=32 and off+entsize*count<=len(raw),'ELF program headers')
            need(all(struct.unpack_from('<I',raw,off+i*entsize)[0]!=1 for i in range(count)),'unexpected PT_LOAD')
            syms={s['name']:s for s in elf.symbols if s['name']}
            for name,(i,_,addr) in backed.items():
                sec=elf.byname.get('.graph%d'%i); s=syms.get(name)
                need(sec is not None and s is not None and (s['index'],s['value'])==(sec['index'],addr),
                     'address-backed symbol '+name)
            target_sec=elf.byname['.graph%d'%target[0]]
            for name in (ab.NAME,ab.ALIAS):
                s=syms.get(name)
                need(s is not None and (s['index'],s['value'])==(target_sec['index'],0xab72),'AB72 symbol '+name)
            snap=[]
            for i,row in enumerate(selection):
                s=elf.byname.get('.graph%d'%i)
                need(s is not None and s['address']==row['start'] and s['size']==row['size'],'placed section')
                snap.append((s['type'],s['flags'],s['address'],s['size'],elf.data(s),s['alignment']))
            compared=selected.compare_to_reference(selection,snap,reference)
            need(compared['different_bytes']==0,'graph differs from BIN')
            callers=[i for i,r in enumerate(selection) if r['start']<=0x13af0 and 0x13af4<=r['start']+r['size']]
            need(len(callers)==1,'caller placement')
            i=callers[0]; offset=0x13af0-selection[i]['start']; jal=snap[i][4][offset:offset+4]
            need(jal==bytes.fromhex('ef702f88') and caller_sites.decode_jal(0x13af0,jal)==0xab72,
                 'AB72 caller JAL')
            snapshots[label]=snap
            results[label]={'sections':len(snap),'bytes':sum(r['size'] for r in selection),
                            'bin_different_bytes':0,'zero_pt_load':True,'undefined_without_witnesses':sorted(expected),
                            'target_bytes':elf.data(target_sec).hex(),'alias_address':'0xab72',
                            'caller_jal':'0x13af0 -> 0xab72'}
            if label=='candidate':
                wrong=[('--defsym='+DATA+'=0x2000bee8' if x=='--defsym='+DATA+'=0x2000bee7' else x) for x in cmd]
                p=subprocess.run(wrong,capture_output=True,text=True,timeout=120)
                need(p.returncode==0,'wrong data link failed unexpectedly')
                wrong_elf=ELF(output); wrong_sec=wrong_elf.byname['.graph%d'%target[0]]
                need(wrong_elf.data(wrong_sec)!=elf.data(target_sec),'wrong data witness not detected')
                mutated=bytearray(path.read_bytes()); input_sec=agg.byname[ab.LEAF_SECTION]
                mutated[input_sec['offset']+8]^=1
                bad=work/'candidate-mutated.o'; bad.write_bytes(mutated)
                bad_cmd=[str(bad) if x==str(path) else x for x in cmd]
                p=subprocess.run(bad_cmd,capture_output=True,text=True,timeout=120)
                need(p.returncode==0,'mutated target link failed unexpectedly')
                bad_elf=ELF(output); bad_sec=bad_elf.byname['.graph%d'%target[0]]
                need(bad_elf.data(bad_sec)!=elf.data(target_sec),'target mutation not detected')
                results[label]['wrong_data_and_mutated_target_detected']=True
        need(snapshots['baseline']==snapshots['candidate'],'baseline candidate graph mismatch')
        return {'paired_sections_equal':True,'direct_fragments':len(fragments),
                'discarded_allocated_names':sorted(baseline_plan['discarded_allocated_names']),
                'section_backed_aliases':len(backed),'assumed_addresses':assumed,'cases':results}
    return graph

def experiment():
    def run_mode(mode,fragments,internal,external,work,ELF):
        result=ab.experiment(placed_observer=graph_observer(mode,fragments,internal,external,work,ELF))
        return result['cases'][mode]['placed_observation']
    result=dispatcher.experiment(placed_observer=run_mode)
    result['limitations']=['diagnostic graph has zero PT_LOAD and is not flashable',
       'default bytes derived from reference BIN; address-backed aliases are assumptions',
       'candidate RAM data address is a numeric witness, not device evidence',
       'local-offset branches do not establish cross-object ownership or provider ABI',
       'discarded allocated sections are inventoried but not placed or semantically verified',
       'complete non-target symbol table equivalence is not checked',
       'baseline and compiler dependency provenance is incomplete; no runtime validation']
    return result

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,struct.error,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
