"""Static raw operand/domain/CFG review; no CPU stepper or target execution."""
from pathlib import Path
import ast, hashlib, importlib.util, json, struct, subprocess, sys
sys.dont_write_bytecode = True
W = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
INPUT = W/'apk-analysis/tsl9-v4160-post-table-direct-triage-2026-10-20'
FW = W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DECODER = W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
ELFP = W/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/materialization-review/hostchecker.py'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA = lambda b: hashlib.sha256(b).hexdigest()
SX = lambda v,n: v-(1<<n) if v & (1<<(n-1)) else v


def main():
    seal=json.loads((INPUT/'seal.json').read_text())
    assert seal['passed'] and seal['writes_stopped']
    for name,h in seal['files'].items(): assert SHA((INPUT/name).read_bytes())==h
    t=json.loads((INPUT/'triage.json').read_text())
    rel=json.loads((INPUT/'relationships.json').read_text())
    follow=json.loads((INPUT/'followup-1069e-triage.json').read_text())
    image=FW.read_bytes()
    assert SHA(image)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    receipt_path=Path(t['baseline_receipt']); receipt=json.loads(receipt_path.read_text())
    assert SHA(receipt_path.read_bytes())==t['baseline_receipt_sha256']
    ps=importlib.util.spec_from_file_location('read_only_elf',ELFP)
    ep=importlib.util.module_from_spec(ps);ps.loader.exec_module(ep)
    obj=ep.elf(Path(t['baseline_actual_object']))
    assert obj['sha256']==t['baseline_actual_object_sha256']
    alloc=t['existing_allocations'];assert len(alloc)==226
    sections={s['name']:s for s in obj['sections']}
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX}
    mod=ast.parse(DECODER.read_text())
    exec(compile(ast.Module(body=[n for n in mod.body if isinstance(n,ast.FunctionDef) and n.name in('cj','flow')],type_ignores=[]),str(DECODER),'exec'),ns)
    flow=ns['flow']
    b=lambda pc,n:image[pc-0x8000:pc-0x8000+n]
    w=lambda pc:int.from_bytes(b(pc,4),'little')
    h=lambda pc:int.from_bytes(b(pc,2),'little')
    known, oldbytes, publics={}, {}, []
    for name,a in alloc.items():
        if a['kind']!='code':continue
        assert sections[name]['size']==a['bytes']
        pc=a['originalVA'];end=pc+a['bytes'];assert sections[name]['data']==image[pc-0x8000:end-0x8000]
        while pc<end:
            n=4 if h(pc)&3==3 else 2
            known[pc]=dict(origin='actual_old226',section=name,section_offset=pc-a['originalVA'],bytes=n)
            for at in range(pc,pc+n):oldbytes[at]=pc
            pc+=n
        assert pc==end
    for s in obj['symbols']:
        if s['info']>>4==1 and 0<s['shndx']<len(obj['sections']):
            name=obj['sections'][s['shndx']]['name']
            if name in alloc and alloc[name]['kind']=='code':publics.append(dict(name=s['name'],originalVA=alloc[name]['originalVA']+s['value'],section=name,offset=s['value'],ELF_type=s['info']&15,size=s['size']))
    originals=t['graphs']+[follow['graph']]
    known_boundary_proofs={}
    for g in originals:
        for r in g['instructions']:
            pc=r['va'];n=r['bytes'];assert b(pc,n).hex()==r['raw_hex']
            if pc in known: assert known[pc]['bytes']==n
            else:known[pc]=dict(origin='sealed69_plus1069E',bytes=n,owner_entries=[])
            known[pc].setdefault('owner_entries',[]).append(g['entry'])
            evidence_path=INPUT/('followup-1069e-triage.json' if g is follow['graph'] else 'triage.json')
            known_boundary_proofs.setdefault(pc,[]).append(dict(path=str(evidence_path),sha256=seal['files'][evidence_path.name],owner_root=g['entry'],raw_instruction=r))
            for at in range(pc,pc+n):assert at not in oldbytes or oldbytes[at]==pc;oldbytes[at]=pc
    specs=[
        dict(root=0xBD88,site=0xC158,limit_PC=0xC13E,limitreg=12,limit=17,guard=0xC144,high=0xC148,base_reg=12,base=0x19E08,shift=0xC150,add=0xC152,load=0xC154,addbase=0xC156,source=0xC12C,subtract=1),
        dict(root=0xBD88,site=0xC1BC,limit_PC=0xC1A0,limitreg=13,limit=10,guard=0xC1A8,high=0xC1AC,base_reg=13,base=0x19E50,shift=0xC1B4,add=0xC1B6,load=0xC1B8,addbase=0xC1BA,source=0xC19C,subtract=6),
        dict(root=0xBD88,site=0xC2A4,limit_PC=0xC288,limitreg=14,limit=10,guard=0xC290,high=0xC294,base_reg=14,base=0x19E7C,shift=0xC29C,add=0xC29E,load=0xC2A0,addbase=0xC2A2,source=0xC284,subtract=6),
        dict(root=0xDBCC,site=0xDBFE,limit_PC=0xDBE6,limitreg=14,limit=23,guard=0xDBEA,high=0xDBEE,base_reg=14,base=0x1A0DC,shift=0xDBF6,add=0xDBF8,load=0xDBFA,addbase=0xDBFC,source=0xDBD0,subtract=1),
    ]
    def cadd(pc,rd,rs2):
        v=h(pc);assert v&0xF003==0x9002 and v>>7&31==rd and v>>2&31==rs2
    def proof(image_arg,s):
        ww=lambda pc:int.from_bytes(image_arg[pc-0x8000:pc-0x8000+4],'little')
        hh=lambda pc:int.from_bytes(image_arg[pc-0x8000:pc-0x8000+2],'little')
        v=hh(s['limit_PC']);assert v&3==1 and v>>13==2 and v>>7&31==s['limitreg']
        limit=SX((v>>12&1)<<5|(v>>2&31),6);assert limit==s['limit']
        v=ww(s['guard']);assert v&127==0x63 and v>>12&7==6 and v>>15&31==s['limitreg'] and v>>20&31==15
        displacement=(v>>31)<<12|(v>>7&1)<<11|(v>>25&63)<<5|(v>>8&15)<<1
        escape=s['guard']+SX(displacement,13)
        a,lo=ww(s['high']),ww(s['high']+4);reg=s['base_reg']
        assert a&127==0x17 and a>>7&31==reg and lo&0x707F==0x13 and lo>>7&31==lo>>15&31==reg
        base=(s['high']+(a&0xFFFFF000)+SX(lo>>20,12))&0xFFFFFFFF;assert base==s['base']
        v=hh(s['shift']);assert v&3==2 and v>>13==0 and v>>7&31==15 and ((v>>12&1)<<5|(v>>2&31))==2
        for pc in(s['add'],s['addbase']):
            v=hh(pc);assert v&0xF003==0x9002 and v>>7&31==15 and v>>2&31==reg
        v=hh(s['load']);assert v&3==0 and v>>13==2 and 8+(v>>7&7)==15 and 8+(v>>2&7)==15
        assert (((v>>10&7)<<3)|((v>>6&1)<<2)|((v>>5&1)<<6))==0
        assert hh(s['site'])==0x8782
        source=ww(s['source']);assert source&127==3 and source>>12&7==4
        if s['source']!=0xDBD0:assert source>>7&31==15 and source>>15&31==18 and SX(source>>20,12)==16
        else:assert source>>7&31==13 and source>>15&31==13 and SX(source>>20,12)==930
        values=[((x-s['subtract'])&255)for x in range(256) if ((x-s['subtract'])&255)<=limit]
        assert set(values)==set(range(limit+1))
        # Separate raw normalization instructions, no assumption about earlier loads/writers.
        normalize={0xC158:((0xC138,2,'fd17'),(0xC13A,4,'93f7f70f')),
                   0xC1BC:((0xC1A2,2,'e917'),(0xC1A4,4,'93f7f70f')),
                   0xC2A4:((0xC28A,2,'e917'),(0xC28C,4,'93f7f70f')),
                   0xDBFE:((0xDBDA,4,'9387f6ff'),(0xDBE2,4,'93f7f70f'))}[s['site']]
        for pc,n,encoded in normalize:assert image_arg[pc-0x8000:pc-0x8000+n].hex()==encoded
        entries=[]
        for i in range(limit+1):
            raw=ww(base+4*i);pre=(base+raw)&0xFFFFFFFF;target=pre&~1
            assert 0x8000<=target<0x1AC00 and target&1==0
            assert target not in oldbytes or oldbytes[target]==target
            entries.append(dict(index=i,baseVA=base,wordVA=base+4*i,raw_u32=raw,signed_printing=SX(raw,32),raw_pre_JR_address=pre,target=target,cleared_target=target,ADD32_target_addend=pre-target,encoding_identity_verified=((target+(pre-target)-base)&0xFFFFFFFF)==raw))
        source_address=((0xDBCC+(ww(0xDBCC)&0xFFFFF000)+SX(source>>20,12))&0xFFFFFFFF)if s['source']==0xDBD0 else None
        if source_address is not None:assert source_address==0x2000BF6E
        return dict(**s,bytes=4*(limit+1),guard_escape=escape,guard_raw_hex=image_arg[s['guard']-0x8000:s['guard']-0x8000+4].hex(),guard_comparison='unsigned limit_register < index_a5 takes escape; fallthrough bounds index',guard_fallthrough_u32_domain=[0,limit],source_byte_accepted_values=[x for x in range(256)if ((x-s['subtract'])&255)<=limit],source_address=source_address,source_address_expression='u8[0x2000BF6E]'if source_address is not None else'u8[s2+16] from this actual LBU, not an earlier load',source_read_bytes=1,normalized_index_formula=f'(loaded_u8-{s["subtract"]})&255',materialization_raw_hex=image_arg[s['high']-0x8000:s['high']-0x8000+8].hex(),entries=entries,
                    raw_hex=image_arg[base-0x8000:base-0x8000+4*(limit+1)].hex(),sha256=SHA(image_arg[base-0x8000:base-0x8000+4*(limit+1)]),all_raw_pre_JR_targets_even=all(x['raw_pre_JR_address']&1==0 for x in entries),
                    writer_bound_not_required_for_this_local_guard=True,whole_original_object_extent_proved=False,source_C_ABI_proved=False)
    tables=[proof(image,s)for s in specs];assert sum(s['bytes']for s in tables)==256
    for s in tables:
        bypass=[]
        for pc in known:
            n,kind,edges,call=flow(pc)
            if kind in('direct_jump','conditional_branch'):
                for target in edges if kind=='direct_jump' else edges[:1]:
                    if s['high']<=target<=s['site']:bypass.append(dict(sourcePC=pc,target=target,flow=kind))
        s['known_direct_guard_bypass_hits']=bypass
        s['negative_scan_scope']='Known instruction starts of actual old226 plus sealed69 and1069E, not all raw image or arbitrary entry.'
        s['domain_limit']='Normal local guard-fallthrough, original table bytes, no code/register corruption. Unknown RAM writers can change a future source byte but do not remove this immediate unsigned guard.'
    negative=[]
    for s in specs:
        v=bytearray(image);pc=s['guard'];x=int.from_bytes(v[pc-0x8000:pc-0x8000+4],'little')^0x2000;v[pc-0x8000:pc-0x8000+4]=x.to_bytes(4,'little')
        try:proof(v,s)
        except AssertionError:negative.append(dict(site=s['site'],mutation='BLTU unsigned to BLT signed',rejected=True))
        else:raise AssertionError('signed guard mutation accepted')
    # Known input graph contexts of the ten original transfers.
    windows=set();ledger=[]
    for g in t['graphs']:
        rr=g['instructions']
        for i,x in enumerate(rr):
            if x['flow']not in('indirect_call','indirect_tail'):continue
            st=rr[max(0,i-13)]['va'];en=x['va']+x['bytes'];windows.add((st,en))
            ledger.append(dict(root=g['entry'],site=x['va'],flow=x['flow'],raw_hex=x['raw_hex'],context_start=st,context_end_exclusive=en,
                               classification='finite_relative_table_dispatch' if any(s['site']==x['va']for s in specs)else'unknown_ROM_slot_4004C' if x['va']!=0x10846 else'input_callback_no_finite_domain'))
    assert len(ledger)==10 and len({x['root']for x in ledger})==7
    # ROM sources: verify numeric address formation and exact pointer-load operand.
    for hi,lo,site,reg in((0x82A8,0x82AC,0x82CA,6),(0xA0D4,0xA0D8,0xA0E0,15),(0xD1D2,0xD1D6,0xD1E8,6),(0xD23A,0xD23E,0xD24E,15),(0xD2C0,0xD2C4,0xD2D4,15)):
        v=w(hi);assert v&127==0x37 and v>>7&31==15 and v&0xFFFFF000==0x40000
        if reg==6:v=w(lo);assert v&127==3 and v>>12&7==2 and v>>7&31==6 and v>>15&31==15 and SX(v>>20,12)==76
        else:v=h(lo);assert v&3==0 and v>>13==2 and 8+(v>>7&7)==15 and 8+(v>>2&7)==15 and (((v>>10&7)<<3)|((v>>6&1)<<2)|((v>>5&1)<<6))==76
        row=next(x for x in ledger if x['site']==site);row.update(pointer_LUI_PC=hi,pointer_load_PC=lo,numeric_pointer_slot=0x4004C,target_register=reg,slot_target_and_ABI_unknown=True,read_write_extent_proved=None)
    assert h(0x1083E)==0x87AA and h(0x10840)==0x852E and h(0x10846)==0x9782
    next(x for x in ledger if x['site']==0x10846).update(pointer_source='original a0 copied to a5 at1083E; original a1 copied to a0 at10840',link_RA=0x10848,finite_callback_domain_proved=False)
    argument_observations={
        0x82CA:dict(a0_a1='Flag at82C4 selects original a2 pointer versus RAMbase0x2000C1B8+12*original_a1; 32-bit index multiply has no local bound',a2=12),
        0xA0E0:dict(a0='sp+4',a1='s3',a2=12),
        0xD1E8:dict(a0=0x2000BF49,a1='original a0+8',a2=3),
        0xD24E:dict(a0=0x2000BF53,a1='original a0+4',a2=7),
        0xD2D4:dict(a0='s1+3',a1=0x1A0D8,a2=3)}
    for hi,lo,reg,target in((0x82B6,0x82BA,15,0x2000C1B8),(0xD1E0,0xD1E4,10,0x2000BF49),(0xD246,0xD24A,10,0x2000BF53),(0xD2CC,0xD2D0,11,0x1A0D8)):
        a,z=w(hi),w(lo)
        assert a&127==0x17 and a>>7&31==reg and z&0x707F==0x13 and z>>7&31==z>>15&31==reg
        assert (hi+(a&0xFFFFF000)+SX(z>>20,12))&0xFFFFFFFF==target
    for row in ledger:
        if row['site']in argument_observations:
            row['observed_arguments']=argument_observations[row['site']]
            row['argument_values_are_not_ROM_ABI_or_extent_proof']=True
    # Additional case CFG: old226 + every sealed69/followup instruction is reused.
    roots=sorted({r['target']for s in tables for r in s['entries']})
    allnodes,owners,graphs={}, {}, []
    for root in roots:
        lower,upper=(0xBD88,0xC35A)if root<0xD000 else(0xDBCC,0xDE82)
        pending=[root];nodes={};out=[];calls=[];limits=[]
        while pending:
            pc=pending.pop()
            if pc in nodes:continue
            if pc in known:out.append(dict(target=pc,kind='already_known_entry',identity=known[pc]));continue
            if not 0x8000<=pc<0x1AC00:limits.append(dict(PC=pc,reason='outside supplied image'));continue
            if len(nodes)>=4096:limits.append(dict(PC=pc,reason='node budget, not completeness'));break
            assert pc not in oldbytes,'entry inside known instruction'
            n,kind,edges,call=flow(pc);assert kind!='unsupported_or_invalid' and pc+n<=0x1AC00
            assert not any(a in oldbytes for a in range(pc,pc+n))
            row=dict(va=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=kind,successors=edges);nodes[pc]=row
            if call:calls.append(dict(site=pc,**call))
            for target in edges:
                if target in known:out.append(dict(sourcePC=pc,target=target,kind='known_code_edge',source_flow=kind,identity=known[target]))
                elif not lower<=target<upper and kind!='linear':out.append(dict(sourcePC=pc,target=target,kind='external_direct_control',source_flow=kind))
                else:pending.append(target)
        assert not limits,limits
        for pc,row in nodes.items():
            if pc in allnodes:assert allnodes[pc]==row
            allnodes[pc]=row;owners.setdefault(pc,[]).append(root)
        graphs.append(dict(entry=root,inventory_family=[lower,upper],family_is_not_original_function_extent=True,linear_fallthrough_not_hardcut=True,instructions=[nodes[x]for x in sorted(nodes)],outgoing=out,calls=calls,limits=limits,call_return_assumed_not_ABI_proved=True))
    occupancy={};runs=[]
    for pc,row in sorted(allnodes.items()):
        for at in range(pc,pc+row['bytes']):assert at not in occupancy or occupancy[at]==pc;occupancy[at]=pc
        if not runs or runs[-1]['end_exclusive']!=pc:runs.append(dict(originalVA=pc,end_exclusive=pc+row['bytes'],instruction_starts=[pc]))
        else:runs[-1]['end_exclusive']=pc+row['bytes'];runs[-1]['instruction_starts'].append(pc)
    for r in runs:r.update(bytes=r['end_exclusive']-r['originalVA'],raw_hex=b(r['originalVA'],r['end_exclusive']-r['originalVA']).hex(),sha256=SHA(b(r['originalVA'],r['end_exclusive']-r['originalVA'])));windows.add((r['originalVA'],r['end_exclusive']))
    for s in tables:
        for row in s['entries']:
            pc=row['target'];width=4 if h(pc)&3==3 else 2;windows.add((pc,pc+width));row['first_instruction_width']=width;row['known_before_cases']=known.get(pc)
    # Batch r2 reading; raw JSON decoder handles concatenated JSON arrays.
    windowlist=sorted(windows);cmd=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ 0x{a:X}'for a,z in windowlist)+'; q',str(FW)]
    result=subprocess.run(cmd,capture_output=True,check=True);text=result.stdout.decode();jdec=json.JSONDecoder();parts=[];pos=0
    while pos<len(text):
        while pos<len(text)and text[pos].isspace():pos+=1
        if pos==len(text):break
        part,pos=jdec.raw_decode(text,pos);parts.append(part)
    assert len(parts)==len(windowlist)
    rawcontexts=[];r2by={}
    for (start,end),rows in zip(windowlist,parts):
        pc=start
        for row in rows:
            n=4 if h(pc)&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex() and 'invalid'not in row['disasm']and'illegal'not in row['disasm'];r2by[pc]=row['disasm'];pc+=n
        assert pc==end;rawcontexts.append(dict(start=start,end_exclusive=end,sha256=SHA(b(start,end-start)),instructions=rows))
    for row in allnodes.values():row['disassembly']=r2by[row['va']]
    for g in graphs:
        for row in g['instructions']:row['disassembly']=r2by[row['va']]
        g['reachable_bytes']=sum(x['bytes']for x in g['instructions'])
    for s in tables:
        for row in s['entries']:row['first_instruction_disassembly']=r2by[row['target']]
    # Original known callback callers: only an observed subset, no whole-domain claim.
    callers=[]
    for pc,identity in sorted(known.items()):
        n,kind,edges,call=flow(pc)
        if call and call.get('target')==0x1083C:callers.append(dict(sourcePC=pc,raw_hex=b(pc,n).hex(),known_source_identity=identity,constant_callback_argument_not_inferred_without_def_use=True))
    allcalls={c['site']:c for g in graphs for c in g['calls']}
    outcomes={(e.get('sourcePC'),e['target']):e for g in graphs for e in g['outgoing']}
    targets=sorted({e['target']for e in outcomes.values()}|{c['target']for c in allcalls.values()if'target'in c})
    def identity(target):
        value=known.get(target)
        if value is None:return dict(target=target,kind='new_external_code_obligation',provider_or_ABI_proved=False)
        if value['origin']=='actual_old226':
            exact=[s for s in publics if s['originalVA']==target]
            bases=[s for s in publics if s['section']==value['section']and s['offset']<=value['section_offset']]
            return dict(target=target,**value,exact_public_symbols=exact,base_plus_addend_options=[dict(symbol=s['name'],base=s['originalVA'],addend=target-s['originalVA'])for s in bases],NOTYPE_section_view_if_missing_public=not exact)
        frag=[f for f in rel['proposed_physical_fragments']if f['start']<=target<f['end_exclusive']]
        return dict(target=target,**value,sealed69_fragment_base_offsets=[dict(base=f['start'],offset=target-f['start'],fragment_sha256=f['sha256'])for f in frag],boundary_CFG_evidence=known_boundary_proofs.get(target,[]),boundary_raw_hex=b(target,value['bytes']).hex(),provider_name_is_future_native_choice=True)
    pcrel=[]
    for pc,row in sorted(allnodes.items()):
        if row['bytes']!=4 or w(pc)&127!=0x17 or pc+4 not in allnodes:continue
        a,lo=w(pc),w(pc+4);reg=a>>7&31
        if lo&0x707F==0x13 and lo>>7&31==lo>>15&31==reg:pcrel.append(dict(highPC=pc,lowPC=pc+4,target=(pc+(a&0xFFFFF000)+SX(lo>>20,12))&0xFFFFFFFF,raw_hex=b(pc,8).hex(),role='materialized address only until direct consumer is proved'))
    report=dict(schema='ID2966-ten-indirect-transfer-review-v1',passed=True,source=dict(path=str(FW),sha256=SHA(image),bytes=len(image)),model_base=0x8000,input_seal=dict(path=str(INPUT/'seal.json'),sha256=SHA((INPUT/'seal.json').read_bytes()),files=seal['files']),baseline_actual_object=dict(path=t['baseline_actual_object'],sha256=obj['sha256']),baseline_receipt=dict(path=str(receipt_path),sha256=SHA(receipt_path.read_bytes())),original_indirect_ledger=ledger,finite_tables=tables,raw_guard_mutations_rejected=negative,known_callback_callers_subset=callers,callback_domain_complete=False,new_case_roots=roots,case_graphs=graphs,new_case_instructions=[allnodes[x]for x in sorted(allnodes)],new_physical_ranges=runs,new_unique_code_bytes=len(occupancy),new_instruction_count=len(allnodes),old_or_sealed_overlap=[],new_unresolved_indirect=[dict(PC=pc,flow=r['flow'])for pc,r in allnodes.items()if r['flow']in('indirect_call','indirect_tail')],raw_contexts=rawcontexts,r2=dict(path=str(R2),sha256=SHA(R2.read_bytes()),replay_command=cmd),decoder=dict(path=str(DECODER),sha256=SHA(DECODER.read_bytes())),inspect_script=dict(path=str(Path(__file__)),sha256=SHA(Path(__file__).read_bytes())),full_original_function_extent_or_ABI_proved=False,network=False,target_execution=False,CPU_stepper_or_emulation=False,hardware=False,native_provider_generated=False)
    prior_views=[dict(s,role='existing_code_section_relative_view_no_storage',allocate_new_bytes=False,ABS_allowed=False)for s in publics if s['name'].startswith('__tsl9v4160_existing_code_')]
    relationships=dict(schema='ID2966-post-table-indirect-case-relationships-v1',input_seal=report['input_seal'],baseline_receipt=report['baseline_receipt'],tables=tables,new_physical_ranges=runs,new_case_graphs=graphs,known_target_identities=[identity(x)for x in targets],known_code_edges=list(outcomes.values()),new_call_sites=list(allcalls.values()),new_PC_materializations=pcrel,original_ROM_callback_sites=[x for x in ledger if x['classification']!='finite_relative_table_dispatch'],prior_UND_identities=t['prior_undefined_symbol_identity'],preexisting_code_views_preserve_roles=prior_views,table_entry_fixup='raw_u32=(cleared_target+ADD32_target_addend-baseVA) modulo2^32; preserve every encoded word; not arbitrary-placement constants',existing_code_view_contract='Reuse actual old226 storage and preserve prior existing_code_section_relative_view_no_storage roles; sealed70 targets are same-component local code/fragment offsets, not new storage',inventory_policy='Only explicit outward control is an external obligation. All valid table targets are roots regardless old spans; linear fallthrough is never hardcut.',source_C_ABI_proved=False)
    (OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    (OUT/'relationships.json').write_text(json.dumps(relationships,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(finite_tables=len(tables),words=sum(len(s['entries'])for s in tables),RO_bytes=sum(s['bytes']for s in tables),case_targets=len(roots),new_code_bytes=len(occupancy),new_instructions=len(allnodes),ranges=[(hex(x['originalVA']),hex(x['end_exclusive']),x['bytes'])for x in runs],new_indirect=report['new_unresolved_indirect'],case_calls=len(allcalls),new_external_target_count=sum(identity(x)['kind']=='new_external_code_obligation'for x in targets if 'kind'in identity(x)))))


if __name__=='__main__':main()
