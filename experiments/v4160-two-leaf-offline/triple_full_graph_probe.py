#!/usr/bin/env python3
"""Direct dispatcher fragments and both leaf candidates: diagnostic placement only."""
import json
import re
import struct
import subprocess
import sys
from pathlib import Path
import dual_aggregate_probe as ab
import triple_aggregate_probe as triple
v=ab.d.v

sys.path.insert(0,str(v.ROOT/'experiments/v4160-105c4-real-object-contract-next'))
import dispatcher_full_direct as dispatcher
import dispatcher_pair_direct as pair
import selected_layout_inventory as inventory
import selected_link_defaults_probe as defaults
import selected_link_probe as selected
sys.path.insert(0,str(v.ROOT/'experiments/v4160-ab68-offline'))
import caller_sites

ENTRY='tsl9_incoming_external_14056'
DATA=ab.DATA
PCS=(0xab72,0xb3da)
CALLERS=((0x13af0,bytes.fromhex('ef702f88'),0xab72),
         (0x13a2e,bytes.fromhex('ef70df9a'),0xb3da))


def need(ok,message):
    if not ok: raise ValueError(message)


def run(args,success=True,cwd=None):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=120,cwd=cwd)
    need((p.returncode==0)==success,'unexpected command '+p.stderr[:1400]); return p


def verify_candidate_aliases(elf, mapping):
    # A dict keyed only by name would silently discard a forged duplicate.
    syms={}
    for symbol in elf.symbols:
        if symbol['name']:
            syms.setdefault(symbol['name'],[]).append(symbol)
    count=0
    for alias,target_name in mapping['candidate_aliases'].items():
        left,right=syms.get(alias,[]),syms.get(target_name,[])
        need(len(left)==len(right)==1,'placed candidate alias symbol multiplicity '+alias)
        left,right=left[0],right[0]
        need(left['info']>>4 in (1,2) and right['info']>>4 in (1,2) and
             (left['index'],left['value'])==(right['index'],right['value']),
             'placed candidate alias '+alias)
        count+=1
    return count


def graph_observer(frag_mode,fragments,internal,external):
    def graph(mode,baseline,candidate,work,ELF,linker,mapping,negative):
        if mode!=frag_mode: return {'skipped':'different profile'}
        reference=v.IMAGE.read_bytes()
        need(ab.d.owner.sha(reference)==v.verify.IMAGE_SHA256,'image pin')
        (work/'defaults.bin').write_bytes(reference[0x1a69c-0x8000:0x1a6a0-0x8000])
        src=work/'defaults.S'; default=work/'defaults.o'
        src.write_text('.section .selected_default,"a",@progbits\n.globl '+defaults.DEFAULT+
                       '\n.type '+defaults.DEFAULT+',@object\n'+defaults.DEFAULT+
                       ':\n.incbin "defaults.bin"\n.size '+defaults.DEFAULT+',.-'+defaults.DEFAULT+'\n',encoding='ascii')
        run([pair.CLANG,'--target=riscv32-unknown-elf','-march=rv32imac_zicsr',
             '-mabi=ilp32','-mno-relax','-c',src,'-o',default],cwd=work)
        a=inventory.plan(ELF(baseline).sections,mapping)
        renames=dict(zip(ab.d.LEAF_SECTIONS,ab.d.ORIGINAL_SECTIONS))
        renames[triple.THIRD_LEAF]=triple.THIRD_ORIGINAL
        bsections=[dict(s,name=renames.get(s['name'],s['name'])) for s in ELF(candidate).sections]
        b=inventory.plan(bsections,mapping)
        need(a['selected']==b['selected'] and sorted(a['discarded_allocated_names'])==
             sorted(b['discarded_allocated_names']),'selection or discarded inventory changed')
        rows=list(a['selected'])+[{'name':'.selected_default','start':0x1a69c,'size':4}]
        rows += [{'name':f['section'],'start':f['start'],'size':f['size']} for f in fragments]
        rows.sort(key=lambda r:(r['start'],r['name']))
        need(len(rows)==6364 and sum(x['size'] for x in rows)==76800 and
             rows[0]['start']==0x8000 and rows[-1]['start']+rows[-1]['size']==0x1ac00 and
             all(x['start']+x['size']==y['start'] for x,y in zip(rows,rows[1:])),'graph coverage')
        need(len({x['name'] for x in rows})==len(rows),'section collision')
        targets=[]
        for section,pc,size in zip((*ab.d.ORIGINAL_SECTIONS,triple.THIRD_ORIGINAL),(*PCS,0x105c4),(10,10,12)):
            indexes=[i for i,x in enumerate(rows) if x['name']==section]
            need(len(indexes)==1 and rows[indexes[0]]['start']==pc and rows[indexes[0]]['size']==size,'target layout '+section)
            targets.append(indexes[0])
        aliases=dict(internal)
        for name,addr in external.items():
            need(name not in aliases,'external alias collision'); aliases[name]=addr
        for name,addr in selected.WITNESSES.items():
            if name not in (defaults.DEFAULT,ENTRY):
                need(name not in aliases or aliases[name]==addr,'witness collision'); aliases[name]=addr
        need(ENTRY not in aliases and not set(DATA)&set(aliases),'reserved alias'); aliases[ENTRY]=dispatcher.START
        backed,assumed={},{}
        for name,addr in aliases.items():
            found=[(i,r) for i,r in enumerate(rows) if r['start']<=addr<r['start']+r['size']]
            need(len(found)<=1,'ambiguous alias')
            if found:
                i,r=found[0]; backed[name]=(i,addr-r['start'],addr)
            else: assumed[name]=addr
        results={}; snapshots={}
        for label,path in (('baseline',baseline),('candidate',candidate)):
            agg=ELF(path)
            definitions={s['name'] for s in agg.symbols if s['name'] and s['info']>>4 in (1,2) and s['index']!=0}
            existing=definitions & set(backed); fragment_defs=set()
            for f in fragments:
                for s in ELF(f['obj']).symbols:
                    if s['name'] and s['info']>>4 in (1,2) and s['index']!=0:
                        need(s['name'] not in definitions and s['name'] not in fragment_defs,'duplicate fragment')
                        fragment_defs.add(s['name'])
            need(not (fragment_defs & set(aliases)),'fragment alias collision')
            lines=['OUTPUT_ARCH(riscv)','PHDRS { evidence PT_NULL FLAGS(0); }','SECTIONS {']
            for i,r in enumerate(rows):
                leaf_names=(*ab.d.LEAF_SECTIONS,triple.THIRD_LEAF)
                name=leaf_names[targets.index(i)] if label=='candidate' and i in targets else r['name']
                lines.append(' .graph%d 0x%x : SUBALIGN(1) { KEEP(*(%s)) } :NONE'%(i,r['start'],name))
            for name,(idx,off,_) in backed.items():
                if name not in existing: lines.append(' %s = ADDR(.graph%d) + %d;'%(name,idx,off))
            lines.extend([' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }','}'])
            script=work/(label+'-graph.ld'); script.write_text('\n'.join(lines)+'\n',encoding='ascii')
            output=work/(label+'-graph.elf')
            cmd=[linker,'--no-undefined','--no-relax','--error-limit=0','-T',script,
                 path,default,*[f['obj'] for f in fragments],'--defsym=__global_pointer$=0x20004000',
                 *['--defsym='+name+'='+hex(addr) for name,addr in assumed.items()]]
            witnesses=['--defsym='+name+'='+addr for name,addr in zip(DATA,('0x2000bee7','0x2000bef6'))]
            if label=='candidate': cmd.extend(witnesses)
            strict=[x for x in cmd if str(x) not in ['--defsym=tsl9_boot_resident_40000=0x40000',*witnesses]]
            p=run([*strict,'-o',output],False)
            unresolved=set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)',p.stderr))
            expected={'tsl9_boot_resident_40000'}|(set(DATA) if label=='candidate' else set())
            need(unresolved==expected,'strict undefined inventory '+str(unresolved))
            run([*cmd,'-o',output]); elf=ELF(output); raw=output.read_bytes()
            off=struct.unpack_from('<I',raw,28)[0]; entsize,count=struct.unpack_from('<HH',raw,42)
            need(raw[:6]==b'\x7fELF\x01\x01' and entsize>=32 and off+entsize*count<=len(raw),'program headers')
            need(all(struct.unpack_from('<I',raw,off+i*entsize)[0]!=1 for i in range(count)),'unexpected PT_LOAD')
            syms={s['name']:s for s in elf.symbols if s['name']}
            for name,(idx,_,addr) in backed.items():
                sec=elf.byname.get('.graph%d'%idx); sym=syms.get(name)
                need(sec is not None and sym is not None and (sym['index'],sym['value'])==(sec['index'],addr),'alias '+name)
            verified_candidate_aliases=verify_candidate_aliases(elf,mapping)
            for target,pc,name,alias in zip(targets,PCS,ab.d.NAMES,ab.ALIASES):
                target_sec=elf.byname['.graph%d'%target]
                for symbol in (name,alias):
                    sym=syms.get(symbol)
                    need(sym is not None and (sym['index'],sym['value'])==(target_sec['index'],pc),'target binding '+symbol)
            third_sec=elf.byname['.graph%d'%targets[2]]; third=syms.get(triple.THIRD)
            need(third is not None and (third['index'],third['value'],third['size'])==
                 (third_sec['index'],0x105c4,12),'third target binding')
            snap=[]
            for i,r in enumerate(rows):
                s=elf.byname.get('.graph%d'%i)
                need(s is not None and s['address']==r['start'] and s['size']==r['size'],'section placement')
                snap.append((s['type'],s['flags'],s['address'],s['size'],elf.data(s),s['alignment']))
            compared=selected.compare_to_reference(rows,snap,reference)
            need(compared['different_bytes']==0,'graph differs from BIN')
            for pc,expected_code,destination in CALLERS:
                owners=[i for i,r in enumerate(rows) if r['start']<=pc and pc+4<=r['start']+r['size']]
                need(len(owners)==1,'caller placement'); i=owners[0]
                code=snap[i][4][pc-rows[i]['start']:pc+4-rows[i]['start']]
                need(code==expected_code and caller_sites.decode_jal(pc,code)==destination,'caller JAL')
            for section,offset,pc in triple.caller_pairs.CALLERS:
                indices=[i for i,r in enumerate(rows) if r['name']==section]
                need(len(indices)==1 and rows[indices[0]]['start']+offset==pc,'third caller section')
                code=snap[indices[0]][4][offset:offset+8]
                ref=reference[pc-0x8000:pc-0x8000+8]
                need(code==ref and triple.caller_pairs.decode_pcrel_pair(code,pc)==0x105c4,'third caller destination')
            snapshots[label]=snap
            results[label]={'sections':len(snap),'bytes':sum(r['size'] for r in rows),
                            'bin_different_bytes':0,'zero_pt_load':True,'undefined_without_witnesses':sorted(expected),
                            'target_bytes':[elf.data(elf.byname['.graph%d'%i]).hex() for i in targets],
                            'caller_jals':['0x13af0 -> 0xab72','0x13a2e -> 0xb3da'],
                            'third_callers':['0x1094c -> 0x105c4','0x10be4 -> 0x105c4'],
                            'placed_candidate_aliases_verified':verified_candidate_aliases}
            if label=='candidate':
                for target,leaf,witness,incorrect in zip(targets,ab.d.LEAF_SECTIONS,witnesses,('0x2000bee9','0x2000bef8')):
                    target_sec=elf.byname['.graph%d'%target]
                    wrong=[witness.rsplit('=',1)[0]+'='+incorrect if str(x)==witness else x for x in cmd]
                    run([*wrong,'-o',output]); altered=ELF(output)
                    need(altered.data(altered.byname['.graph%d'%target])!=elf.data(target_sec),'wrong address undetected '+leaf)
                    mutant=bytearray(path.read_bytes()); sec=agg.byname[leaf]; mutant[sec['offset']+8]^=1
                    bad=work/'candidate-mutated.o'; bad.write_bytes(mutant)
                    mutated=[bad if x==path else x for x in cmd]
                    run([*mutated,'-o',output]); altered=ELF(output)
                    need(altered.data(altered.byname['.graph%d'%target])!=elf.data(target_sec),'mutation undetected '+leaf)
                third_mutant=bytearray(path.read_bytes()); third_input=agg.byname[triple.THIRD_LEAF]
                third_mutant[third_input['offset']]^=1
                bad_third=work/'candidate-mutated-third.o'; bad_third.write_bytes(third_mutant)
                run([*[bad_third if x==path else x for x in cmd],'-o',output]); altered=ELF(output)
                need(altered.data(altered.byname['.graph%d'%targets[2]])!=elf.data(third_sec),'third mutation undetected')
                results[label]['third_target_mutation_detected']=True
                # Link the separately compiled wrong predicate and compare through the
                # same complete section snapshot and BIN checker as the valid graph.
                neg_cmd=[negative if x==path else x for x in cmd]
                run([*neg_cmd,'-o',output]); neg_elf=ELF(output); neg_snap=[]
                for i,r in enumerate(rows):
                    sec=neg_elf.byname.get('.graph%d'%i)
                    need(sec is not None and sec['address']==r['start'] and sec['size']==r['size'],
                         'wrong predicate section placement')
                    neg_snap.append((sec['type'],sec['flags'],sec['address'],sec['size'],
                                     neg_elf.data(sec),sec['alignment']))
                differences=selected.compare_to_reference(rows,neg_snap,reference)
                changed=[i for i,(x,y) in enumerate(zip(snapshots['baseline'],neg_snap)) if x!=y]
                need(differences['different_bytes']>0 and changed==[targets[2]],
                     'wrong predicate not isolated by graph/BIN comparisons')
                results[label]['wrong_predicate_graph_detected']=True
                results[label]['wrong_predicate_different_bytes']=differences['different_bytes']
                # Mutate the real placed ELF's B3DA alias value, not merely a synthetic row.
                bad_alias=bytearray(raw); matches=[]
                for table in elf.sections:
                    if table['type']!=2: continue
                    strings=elf.data(elf.sections[table['link']])
                    for pos in range(table['offset'],table['offset']+table['size'],16):
                        name,value=struct.unpack_from('<II',bad_alias,pos)
                        if elf.string(strings,name)==ab.ALIASES[1]: matches.append((pos,value))
                need(len(matches)==1,'alias mutation symbol inventory')
                pos,value=matches[0]; struct.pack_into('<I',bad_alias,pos+4,(value+2)&0xffffffff)
                bad_alias_path=work/'bad-alias.elf'; bad_alias_path.write_bytes(bad_alias)
                try: verify_candidate_aliases(ELF(bad_alias_path),mapping)
                except ValueError: pass
                else: raise ValueError('placed alias mutation not detected')
                # Clone the alias name onto another real symbol. The old dict-based
                # checker could silently pick one duplicate and ignore the other.
                duplicate=bytearray(raw); alias_pos=matches[0][0]
                name_index=struct.unpack_from('<I',duplicate,alias_pos)[0]
                table=next(s for s in elf.sections if s['type']==2 and
                           s['offset']<=alias_pos<s['offset']+s['size'])
                other=next(pos for pos in range(table['offset']+16,table['offset']+table['size'],16)
                           if pos!=alias_pos)
                struct.pack_into('<I',duplicate,other,name_index)
                duplicate_path=work/'duplicate-alias.elf'; duplicate_path.write_bytes(duplicate)
                try: verify_candidate_aliases(ELF(duplicate_path),mapping)
                except ValueError as error:
                    need('multiplicity' in str(error),'duplicate rejected for unrelated reason')
                else: raise ValueError('duplicate placed alias not detected')
                # Independently mutate a real selected non-target caller byte and rerun the
                # same whole-selection comparison and baseline/candidate snapshot equality.
                bad_raw=bytearray(path.read_bytes()); caller_sec=agg.byname['.text.tsl9_events_13a2a']
                bad_raw[caller_sec['offset']]^=1
                bad_input=work/'candidate-mutated-caller.o'; bad_input.write_bytes(bad_raw)
                bad_cmd=[bad_input if x==path else x for x in cmd]
                run([*bad_cmd,'-o',output]); bad_elf=ELF(output); bad_snap=[]
                for i in range(len(rows)):
                    sec=bad_elf.byname['.graph%d'%i]
                    bad_snap.append((sec['type'],sec['flags'],sec['address'],sec['size'],
                                     bad_elf.data(sec),sec['alignment']))
                bad_diff=selected.compare_to_reference(rows,bad_snap,reference)
                need(bad_diff['different_bytes']>0 and bad_snap!=snapshots['baseline'],
                     'selected non-target mutation not detected by both graph checks')
                results[label]['wrong_data_and_mutated_target_detected']=True
                results[label]['placed_alias_mutation_detected']=True
                results[label]['duplicate_placed_alias_detected']=True
                results[label]['selected_nontarget_mutation_detected']=True
        need(snapshots['baseline']==snapshots['candidate'],'baseline candidate graph mismatch')
        return {'paired_sections_equal':True,'direct_fragments':len(fragments),
                'section_backed_aliases':len(backed),'assumed_addresses':assumed,
                'discarded_allocated_names':sorted(a['discarded_allocated_names']),'cases':results}
    return graph


def experiment():
    def mode_run(mode,fragments,internal,external,work,ELF):
        result=triple.experiment(observer=graph_observer(mode,fragments,internal,external))
        return result['cases'][mode]['observer_result']
    result=dispatcher.experiment(placed_observer=mode_run)
    result['limitations']=['diagnostic graph has zero PT_LOAD and is not flashable',
       'default bytes are BIN-derived; address-backed aliases are assumptions',
       'RAM data address is a numeric witness, not device evidence',
       'unselected allocated sections are inventoried, not semantically verified',
       'symbol/relocation metadata, provider ABI and runtime are not fully proved',
       'saved baseline and compiler dependency provenance incomplete']
    return result

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,struct.error,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
