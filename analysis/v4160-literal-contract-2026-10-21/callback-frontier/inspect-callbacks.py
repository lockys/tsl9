"""Bounded original-ID2966 callback frontier review; static only."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, runpy, struct, subprocess, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
W=OUT.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
HEADER=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
BODY_CONTRACT=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/reconstruction-contract/contract.json'
FLOW_SOURCE=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
TARGETS=[0x1979a,0x197be,0x197f0,0x1995c]

def need(ok,message):
    if not ok:raise AssertionError(message)

def ref(p):
    return dict(path=p.relative_to(W).as_posix() if p.is_relative_to(W) else str(p),bytes=p.stat().st_size,sha256=SHA(p.read_bytes()))

def load(p):return json.loads(p.read_text(encoding='utf-8'))

def derive():
    raw=FW.read_bytes();need(len(raw)==76800 and SHA(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','original source')
    need(SHA(RECEIPT.read_bytes())=='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29','current640 baseline')
    need(SHA(BODY_CONTRACT.read_bytes())=='43f05e3ff4c0b0dad51c2e8b3455f919c5e2b0a1573ceaf33164f4539b3cad67','sealed conditional-storage admission contract')
    receipt=load(RECEIPT);alloc=receipt['allocations'];need(len(alloc)==640,'640 real allocations')
    ELF=runpy.run_path(str(ROOT/'verify.py'))['ELF']
    spec=importlib.util.spec_from_file_location('existing_static_flow',FLOW_SOURCE)
    decoder=importlib.util.module_from_spec(spec);spec.loader.exec_module(decoder);decoder.B=raw
    bodies={0x1979a:(0x1979a,0x197b8),0x197be:(0x197be,0x197f0),0x197f0:(0x197f0,0x1995c),0x1995c:(0x1995c,0x199e2)}
    regions={}
    def disasm(start,end):
        p=subprocess.run([str(R2),'-n','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {end-start} @ {start}','-c','q',str(FW)],capture_output=True,encoding='utf-8',timeout=35,check=True)
        rows=[]
        for x in json.loads(p.stdout):
            va=x.get('addr',x.get('offset'));b=raw[va-0x8000:va-0x8000+x['size']]
            need(b.hex()==x['bytes'],'fresh r2 original bytes')
            rows.append(dict(VA=va,bytes=x['size'],raw_hex=b.hex(),disassembly=x['opcode']))
        need(sum(x['bytes'] for x in rows)==end-start and rows[0]['VA']==start,'full bounded partition')
        need(all(a['VA']+a['bytes']==b['VA'] for a,b in zip(rows,rows[1:])),'no physical holes')
        regions[f'{start:x}']=dict(start=start,end_exclusive=end,bytes=end-start,sha256=SHA(raw[start-0x8000:end-0x8000]),instructions=rows)
        return rows
    for a,b in bodies.values():disasm(a,b)
    disasm(0x199e2,0x19b16);disasm(0x19b16,0x19b56);disasm(0x18f56,0x18f88)
    word=lambda va:struct.unpack_from('<I',raw,va-0x8000)[0]
    pcrel=lambda hi,lo:(hi+(word(hi)&0xfffff000)+SX(word(lo)>>20,12))&0xffffffff
    pair_specs={0x1979a:(0x19a76,0x19a7a,14,0x19a7e,72),0x197be:(0x19a80,0x19a84,14,0x19a88,76),
                0x197f0:(0x19a92,0x19a96,15,0x19a9e,60),0x1995c:(0x19b26,0x19b2a,10,None,None)}
    modes={}
    for mode in ['c','cpp']:
        object_path=Path(receipt['modes'][mode]['integrated_object']);e=ELF(object_path)
        witness_path=object_path.parent/'ADDRESS-WITNESS-ONLY.elf';wit=ELF(witness_path)
        need(SHA(object_path.read_bytes())==receipt['modes'][mode]['integrated_sha256'],'actual object identity')
        need(SHA(witness_path.read_bytes())==receipt['modes'][mode]['numeric_witness_sha256'],'actual witness identity')
        und=sorted(x['name'] for x in e.symbols if x['name'] and x['index']==0)
        need(len(e.relocations)==8107 and len(und)==31 and und==sorted(receipt['modes'][mode]['undefined_symbols']),'actual31 UND and8107 RELA')
        def symbol_VA(s):
            if 0<s['index']<len(e.sections):
                n=e.sections[s['index']]['name']
                if n in alloc:return alloc[n]['originalVA']+s['value']
            return None
        normalized=[]
        for r in e.relocations:
            s=e.symbols[r['symbol_index']];v=symbol_VA(s)
            if s['index']==0 and s['name'].startswith('__tsl9v4160_address_'):
                try:v=int(s['name'].split('_')[-1],16)
                except ValueError:pass
            normalized.append(dict(PC=alloc[r['section']]['originalVA']+r['offset'],type=r['type'],
                S_plus_A=None if v is None else v+r['addend'],symbol=s['name'],addend=r['addend'],section=r['section'],symbol_index=r['symbol_index']))
        callbacks=[]
        for va in TARGETS:
            name=f'__tsl9v4160_address_{va:x}';canonical=e.symbol[name]
            need((canonical['index'],canonical['type'],canonical['size'],canonical['value'],canonical['bind'])==(0,0,0,0,1),'canonical truly NOTYPE UND')
            hi,lo,reg,store,offset=pair_specs[va];need(pcrel(hi,lo)==va,'raw original AUIPC/ownLOW')
            h=word(hi);l=word(lo)
            need(h&127==0x17 and (h>>7)&31==reg and l&127==0x13 and (l>>12)&7==0 and ((l>>7)&31,(l>>15)&31)==(reg,reg),'HI/LOW same integer register')
            references=[r for r in normalized if r['S_plus_A']==va and r['type'] in [1,16,17,20,23,35,39,44,45]]
            need(len(references)==1 and references[0]['PC']==hi and references[0]['type']==23 and references[0]['symbol']==name,'all current semantic references are one materialization')
            rr=next(r for r in e.relocations if alloc[r['section']]['originalVA']+r['offset']==lo and r['type'] in [24,25])
            anchor=e.symbols[rr['symbol_index']]
            need(rr['type']==24 and rr['addend']==0 and symbol_VA(anchor)==hi,'LOW belongs to actual own HI')
            helper=e.symbol[f'__tsl9v4160_conditional_code_{va:x}']
            need(helper['type']==0 and helper['size']==0 and helper['bind']==1 and symbol_VA(helper)==va,'separate real conditional NOTYPE storage label')
            sec=e.sections[helper['index']];owner=alloc[sec['name']];start,end=bodies[va];section_offset=start-owner['originalVA']
            expected=raw[start-0x8000:end-0x8000]
            need(sec['data'][section_offset:section_offset+len(expected)]==expected,'actual conditional body bytes')
            ws=wit.byname[sec['name']]
            need(ws['address']==owner['originalVA'] and ws['data'][section_offset:section_offset+len(expected)]==expected,'actual original-VA witness')
            callbacks.append(dict(canonical=name,address=va,canonical_UND=True,canonical_type=0,canonical_size=0,
                high_PC=hi,own_LOW_PC=lo,register=reg,raw_pair_hex=raw[hi-0x8000:lo-0x8000+4].hex(),
                actual_semantic_references=references,LOW_anchor_symbol=anchor['name'],LOW_anchor_originalVA=hi,
                store_PC=store,SP_store_offset=offset,record_SP_base=16 if store else None,record_field_offset=offset-16 if store else None,
                private_storage_label=helper['name'],private_label_is_canonical_provider=False,
                storage_section=sec['name'],section_originalVA=owner['originalVA'],section_bytes=owner['bytes'],section_offset=section_offset,
                captured_body_bytes=len(expected),body_sha256=SHA(expected),direct_entry_ref_found=False,
                original_resident_callback_invocation_proved=False,canonical_closure_admissible=False))
        # Check caller/consumer ranges against actual original code in this stage too.
        for region in regions.values():
            start,end=region['start'],region['end_exclusive'];cursor=start
            while cursor<end:
                owners=[(n,a) for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=cursor<a['originalVA']+a['bytes']]
                need(len(owners)==1,'unique actual captured region owner')
                n,a=owners[0];tail=min(end,a['originalVA']+a['bytes']);off=cursor-a['originalVA'];data=raw[cursor-0x8000:tail-0x8000]
                need(e.byname[n]['data'][off:off+len(data)]==data and wit.byname[n]['data'][off:off+len(data)]==data,'all source-bound original caller/body/witness bytes')
                cursor=tail
        modes[mode]=dict(object=ref(object_path),witness=ref(witness_path),actual_UND=und,callbacks=callbacks)
    need(modes['c']['callbacks']==modes['cpp']['callbacks'],'C/C++ role ledgers match')
    # Independent raw-bit pass over real allocated code boundaries. This is
    # instruction-field parsing, not an interpreter or a scan of arbitrary
    # data as executable code. It also covers edges not selected by a prefix.
    boundaries={}
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            h=struct.unpack_from('<H',raw,pc-0x8000)[0];size=4 if h&3==3 else 2
            need(pc+size<=end and h!=0 and not(size==4 and h&31==31),'captured code has supported length boundary')
            need(pc not in boundaries,'no duplicate physical code')
            boundaries[pc]=dict(section=name,bytes=size)
            pc+=size
    direct_hits=[];materialization_hits=[]
    for pc,row in boundaries.items():
        size,kind,edges,call=decoder.flow(pc)
        need(size==row['bytes'],'independent actual code width')
        found=([call['target']] if call and 'target' in call else [])
        if kind in ['direct_jump','conditional_branch']:found+=edges[:1]
        for target in found:
            if target in TARGETS:direct_hits.append(dict(PC=pc,target=target,kind=kind))
        if row['bytes']!=4 or pc+4 not in boundaries or boundaries[pc+4]['bytes']!=4:continue
        hi=word(pc);lo=word(pc+4);rd=(hi>>7)&31
        if hi&127!=0x17 or lo&127!=0x13 or (lo>>12)&7!=0 or ((lo>>7)&31,(lo>>15)&31)!=(rd,rd):continue
        target=pcrel(pc,pc+4)
        if target in TARGETS:materialization_hits.append(dict(high_PC=pc,LOW_PC=pc+4,register=rd,target=target))
    need(not direct_hits,'no raw directcontrol entry edge to these four')
    need(sorted((x['high_PC'],x['target']) for x in materialization_hits)==sorted((pair_specs[t][0],t) for t in TARGETS),'all actual-code AUIPC/ADDI matches accounted')
    absolute_patterns=[]
    for target in TARGETS:
        needle=struct.pack('<I',target);start=0
        while True:
            off=raw.find(needle,start)
            if off<0:break
            absolute_patterns.append(dict(file_offset=off,originalVA=off+0x8000,target=target,
                                          pattern_is_semantic_pointer_proof=False))
            start=off+1
    # Decode the three actual stack stores, independently of candidate struct names.
    for va,(hi,lo,reg,pc,off) in pair_specs.items():
        if pc is None:continue
        data=raw[pc-0x8000:pc-0x8000+(2 if pc in [0x19a7e,0x19a88] else 2)]
        h=int.from_bytes(data,'little');decoded_off=((h>>9)&15)<<2|((h>>7)&3)<<6
        need(h&3==2 and h>>13==6 and ((h>>2)&31)==reg and decoded_off==off,'actual C.SWSP record field')
    need(word(0x19ae2)&0xfffff000==0x40000,'resident table base')
    x=word(0x19ae6);need(x&127==3 and (x>>12)&7==2 and SX(x>>20,12)==0xa4,'resident slot400A4 LW')
    need(raw[0x11aea:0x11aee].hex()=='08088297','record SP+16 materialized and passed to JALR a5')
    need(raw[0x11aac:0x11aae].hex()=='2800','18F56 actual a0 is SP+8, not recordSP+16')
    need(decoder.flow(0x19ab4)[3]['target']==0x18f56,'actual local helper call')
    need(raw[0x11b1e:0x11b22].hex()=='83a70408','event registration actual load40080')
    need(raw[0x11b2e:0x11b30].hex()=='8297' and raw[0x11b34:0x11b38].hex()=='2300a400','event registrar call and low-byte result store')
    # Minimal input adapter: confirm exact original transformations and saved RA.
    adapter=regions['1979a'];need(adapter['bytes']==30,'minimal original adapter extent')
    need(raw[0x117a2:0x117ae].hex()=='328706c613962500aa853a85','input a2->a4, saveRA, a1<<2, a0->a1, a4->a0')
    need(raw[0x117b0:0x117b8].hex()=='b240014541018280','restoreRA, return0, restoreSP16, RET')
    direct={};indirect={}
    for va,(start,end) in bodies.items():
        dr=[];ind=[]
        for row in regions[f'{start:x}']['instructions']:
            width,kind,edges,call=decoder.flow(row['VA'])
            need(width==row['bytes'],'raw flow width')
            if call and 'target' in call:dr.append(dict(PC=row['VA'],target=call['target'],return_PC=call['return_address']))
            elif call:ind.append(dict(PC=row['VA'],kind=kind,register=call['register'],return_PC=call['return_address']))
        direct[f'{va:x}']=dr;indirect[f'{va:x}']=ind
    need(not direct['1979a'] and [x['PC'] for x in indirect['1979a']]==[0x197ae],'minimal adapter delegates only through original slot')
    need([x['target'] for x in direct['197be']]==[0x18e98,0x18ec4,0x18ef2,0x18eb6,0x19764],'actual flash wrapper calls')
    entries=load(BODY_CONTRACT)['entry_contracts']
    admission=[x for x in entries if x['entry'] in TARGETS]
    need(len(admission)==4 and all(x['canonical_closure_allowed'] is False for x in admission),'prior captured storage was not callback closure')
    report=dict(schema='ID2966-four-callback-frontier-bounded-contract-review-v1',passed=True,
      sources=[ref(FW),ref(RECEIPT),ref(BODY_CONTRACT),ref(FLOW_SOURCE),ref(ROOT/'verify.py'),ref(HEADER)],tools=[ref(R2)],
      scope=dict(callback_frontier_count_stated_by_parent=10,original_roots_reviewed=TARGETS,other_six_exhaustively_audited=False,
        current_allocations=640,current_RELA=8107,current_true_UND=31,proposed_canonical_closures=[],proposed_native_stage=False),
      actual_modes=modes,original_source_regions=regions,direct_calls_by_body=direct,indirect_calls_by_body=indirect,
      bounded_raw_reference_scan=dict(allocated_code_instruction_boundaries=len(boundaries),
        direct_entry_hits=direct_hits,AUIPC_own_ADDI_matches=materialization_hits,
        exact_u32_patterns_any_alignment_in_original_76800B=absolute_patterns,
        arbitrary_RAM_or_resident_writers_excluded=False,whole_physical_flash_scanned=False),
      minimal_candidate=dict(address=0x1979a,bytes=30,role='conditional argument adapter stored at config-like field+56',
        original_input_relation=dict(slot=0x4004c,out_a0='input a2',out_a1='input a0',out_a2='uint32(input a1 << 2)'),
        stack=dict(frame_bytes=16,saved_RA_offset=12,normal_return_restores_SP=True),
        return_value_on_normal_return=0,return_zero_is_success_proof=False,
        integer_registers_modified=['a0','a1','a2','a4','a5','ra','sp'],
        word_count_no_wrap_bound_proved=False,buffer_extent_proved=False,
        caller_return_and_stack_preservation_assumption='slot4004C returns to197B0 with expected SP and saved-RA word intact',
        canonical_closure_admissible=False,
        shortest_missing_edge='original resident reads the original SP+16 record field+56 and invokes it: actual site/registers, count/buffer domain, return handling and IRQ/task context are absent'),
      registration_contract=dict(record_base_expression='SP+16 in199E2 frame96',fields=[
        dict(original_target=0x1979a,store_PC=0x19a7e,SP_offset=72,record_offset=56),
        dict(original_target=0x197be,store_PC=0x19a88,SP_offset=76,record_offset=60),
        dict(original_target=0x197f0,store_PC=0x19a9e,SP_offset=60,record_offset=44)],
        terminal_call_PC=0x19aec,loaded_slot=0x400a4,actual_called_body_captured_in_original_image=False,
        passed_a0='SP+16',return_zero_gate_PC=0x19aee,nonzero_return_selfloop=0x19af0,
        original_resident_copy_of_record_proved=False,record_lifetime_after_return_proved=False,
        record_field_to_indirect_call_chain_proved=False,IRQ_context_proved=False,
        local_18F56_is_not_dispatcher=dict(call_PC=0x19ab4,input_a0='SP+8',writes_offsets=[0,1,2,3,4,5],
          no_callback_field_read_in_this_helper=True,following_copy_destination='SP+40..45 MAC-like bytes',
          not_a_callback_consumer=True)),
      write_wrapper_additional_obligation=dict(entry=0x197be,input_a1_count_used_by_local_wrapper=False,
        source_arg_a0='address saved in s0',source_arg_a2='buffer saved at frame+12',
        programming_callee=0x18ef2,calling_domain_num64_or_buffer256_not_proved_here=True,
        no_assumption_that_prototype_alone_proves_callee_count_domain=True),
      event_callback=dict(entry=0x1995c,materialization_PC=0x19b26,registrar_slot=0x40080,registrar_call_PC=0x19b2e,
        original_return_low_byte_store_PC=0x19b34,GP_relative_result_address=0x20004184,
        resident_callback_dispatch_site_and_input_regs_proved=False,local_901A_timer_callback_dispatch_is_same_registration_path_proved=False),
      candidate_header_only=dict(readFlashCB_record_offset=56,writeFlashCB_record_offset=60,tsCB_record_offset=44,
        source_header_version='V1.40',original_installed_resident_equivalence_proved=False,
        no_candidate_or_same_address_substitution_for_original_dispatch=True),
      decision='No canonical closure recommended for the four reviewed roots. Keep their true UND status and separate conditional storage labels.',
      raw_captured_body_is_callback_contract_closure=False,ABS_or_stub_or_alias_provider_generated=False,
      target_executed=False,emulation=False,network=False,hardware=False,ROOT_modified=False,D_modified=False)
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();result=derive()
    path=OUT/'review.json';b=(json.dumps(result,indent=2)+'\n').encode('utf-8')
    if a.check:
        need(path.read_bytes()==b,'readonly rederived review')
        if (OUT/'seal.json').exists():
            seal=load(OUT/'seal.json')
            for name,row in seal['files'].items():
                fp=OUT/name;need(fp.parent==OUT and fp.stat().st_size==row['bytes'] and SHA(fp.read_bytes())==row['sha256'],'sealed member')
    else:path.write_bytes(b)
    print(json.dumps(dict(passed=True,check=a.check,reviewed_callbacks=4,proposed_canonical_closures=0,minimal_candidate_bytes=30,actual_UND_preserved=31)))

if __name__=='__main__':main()
