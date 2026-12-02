"""Bounded raw/ELF data consumer evidence. No target execution or emulation."""
from pathlib import Path
import ast, hashlib, json, struct, subprocess, sys
sys.dont_write_bytecode = True
W = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
ROOT = W/'experiments/tsl9-v4160-startup'
BUILD = ROOT/'build/data-anchor-extension-96064cc66aec4f5e9fc950f985ed0530'
FW = W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = lambda b: hashlib.sha256(b).hexdigest()
SX = lambda v,n: v-(1<<n) if v & (1<<(n-1)) else v
load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
TARGETS = {0x19DE0:[0x887A],0x19DEC:[0x8DB4,0x8EE8],0x19DFC:[0x8FBC],0x1A0D8:[0xD2CC],0x1A69C:[0x131AA],0x1AB1C:[0x199FC]}

def main():
    image=FW.read_bytes(); assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    b=lambda p,n:image[p-0x8000:p-0x8000+n]
    word=lambda p:int.from_bytes(b(p,4),'little')
    rp=BUILD/'verification.json'; assert SHA(rp.read_bytes())=='fac5f7b420cf6666539a9c460affa20e48f7d01131634f4e4ac69331607db40b'
    receipt=load(rp); alloc=receipt['allocations']; assert len(alloc)==599
    sp=ROOT/'evidence/data-contracts-integration.json'; spec=load(sp)
    assert SHA(sp.read_bytes())==receipt['source_files']['evidence\\data-contracts-integration.json']
    parser=W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py'
    assert SHA(parser.read_bytes())=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    ns={'Path':Path,'struct':struct,'SHA':SHA}; tree=ast.parse(parser.read_text())
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('elf','normalized')],type_ignores=[]),str(parser),'exec'),ns)
    modes={}; canonical_refs=None; code_boundaries={}; all_his=None
    neighborhoods=[(0x19DE0,0x19ED8),(0x1A0D8,0x1A430),(0x1A69C,0x1A6B8),(0x1AB1C,0x1AB48)]
    inside=lambda x:any(a<=x<z for a,z in neighborhoods)
    for mode,m in receipt['modes'].items():
        e=ns['elf'](m['integrated_object']); assert e['sha256']==m['integrated_sha256'] and len(e['relocations'])==6672
        assert len([s for s in e['symbols'] if s['index']==0 and s['name']])==23
        for name,a in alloc.items():
            if a['kind']=='code':
                assert e['byname'][name]['data']==b(a['originalVA'],a['bytes'])
                pc=a['originalVA']; end=pc+a['bytes']
                while pc<end:
                    n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2
                    assert pc+n<=end; code_boundaries[pc]=dict(section=name,bytes=n); pc+=n
                assert pc==end
        norm=lambda r:ns['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        refs=[]; his=[]; related=[]; self_PC=[]
        for r in e['relocations']:
            v=norm(r); pc=alloc[r['section']]['originalVA']+r['offset']
            if r['type']==23:
                if pc in (0x8550,0x85AE):
                    assert v==pc;self_PC.append(dict(PC=pc,relocation=r));continue
                hi,lo=word(pc),word(pc+4); rd=hi>>7&31; op=lo&127
                assert hi&127==0x17 and op in(3,0x13,0x23) and lo>>15&31==rd,(hex(pc),hex(hi),hex(lo),r)
                imm=SX((lo>>25)<<5|(lo>>7&31),12) if op==0x23 else SX(lo>>20,12)
                assert (pc+(hi&0xfffff000)+imm)&0xffffffff==v
                low=[x for x in e['relocations'] if x['section']==r['section'] and x['offset']==r['offset']+4 and x['type']==(25 if op==0x23 else 24)]
                assert len(low)==1
                anchor=e['symbols'][low[0]['symbol_index']]
                assert anchor['index']==e['byname'][r['section']]['index'] and anchor['value']==r['offset'] and low[0]['addend']==0
                item=dict(HI_PC=pc,LOW_PC=pc+4,numeric_target=v,register=rd,low_opcode=op,low_funct3=lo>>12&7,raw_hex=b(pc,8).hex(),HI=r,own_LOW=low[0],anchor=anchor)
                his.append(item)
                if v in TARGETS: refs.append(item)
            if inside(v) and r['type'] not in (24,25):related.append(dict(PC=pc,numeric_target=v,relocation=r))
        for addr,pcs in TARGETS.items():
            name=f'__tsl9v4160_address_{addr:x}'; s=e['symbol'][name]
            assert (s['index'],s['type'],s['size'],s['value'])==(0,0,0,0)
            rr=[r for r in refs if r['numeric_target']==addr]
            assert sorted(r['HI_PC'] for r in rr)==pcs and all(r['HI']['target']==name and r['HI']['addend']==0 and r['low_opcode']==0x13 for r in rr)
            assert all(r['type']==23 for r in e['relocations'] if r['target']==name)
        if canonical_refs is None: canonical_refs=refs; all_his=his
        else: assert canonical_refs==refs and all_his==his
        modes[mode]=dict(object=m['integrated_object'],sha256=e['sha256'],RELA_count=6672,actual_UND_count=23,all_normal_HI_own_LOW_count=len(his),self_PC_HI_references=self_PC,numeric_neighborhood_references=related)
    # Independently bounded syntactic scan at all represented instruction starts.
    # This is NOT a CPU stepper, nonadjacent constant propagation, or a global alias proof.
    adjacent_absolute=[]; represented_HI_PCs={r['HI_PC'] for r in all_his}|{0x8550,0x85AE}; unrepresented_HIs=[]
    for pc,info in sorted(code_boundaries.items()):
        if info['bytes']!=4:continue
        hi=word(pc); op=hi&127
        if op==0x17 and pc not in represented_HI_PCs:unrepresented_HIs.append(dict(PC=pc,raw_hex=b(pc,4).hex()))
        if op!=0x37 or pc+4 not in code_boundaries or code_boundaries[pc+4]['bytes']!=4:continue
        lo=word(pc+4); lop=lo&127
        if lop not in (3,0x13,0x23) or lo>>15&31!=hi>>7&31:continue
        imm=SX((lo>>25)<<5|(lo>>7&31),12) if lop==0x23 else SX(lo>>20,12)
        value=((hi&0xfffff000)+imm)&0xffffffff
        if inside(value):adjacent_absolute.append(dict(PC=pc,numeric_target=value,raw_hex=b(pc,8).hex(),low_opcode=lop))
    assert adjacent_absolute==[]
    constants=[]
    for addr in TARGETS:
        needle=struct.pack('<I',addr); positions=[]; start=0
        while True:
            p=image.find(needle,start)
            if p<0:break
            positions.append(p+0x8000); start=p+1
        constants.append(dict(address=addr,exact_little_endian_u32_occurrences=[dict(VA=p,in_current_storage=[dict(section=n,**a) for n,a in alloc.items() if a['originalVA']<=p and p+4<=a['originalVA']+a['bytes']]) for p in positions],interpretation='Byte-pattern search only; no code, pointer, registration or object identity inferred.'))
    # Exact source-to-call blocks. No dereference/copy/registration store is present here.
    paths=[
      dict(address=0x19DE0,HI_PC=0x887A,call_PC=0x8884,pointer_register=12,slot_load_PC=0x8876,slot_base_register=15,slot_offset=420,base_definition_PC=0x8872,base_definition_crosses_earlier_calls=False,arguments={'a1':0,'a2':'19DE0','a0':'existing register; no length inferred'}),
      dict(address=0x19DEC,HI_PC=0x8DB4,call_PC=0x8DC2,pointer_register=12,slot_load_PC=0x8DB0,slot_base_register=18,slot_offset=372,base_definition_PC=0x8DAC,base_definition_crosses_earlier_calls=False,arguments={'a0':774,'a1':13,'a2':'19DEC'}),
      dict(address=0x19DEC,HI_PC=0x8EE8,call_PC=0x8EF6,pointer_register=12,slot_load_PC=0x8EE4,slot_base_register=8,slot_offset=372,base_definition_PC=0x8E8C,base_definition_crosses_earlier_calls=True,arguments={'a0':774,'a1':13,'a2':'19DEC'}),
      dict(address=0x19DFC,HI_PC=0x8FBC,call_PC=0x8FCC,pointer_register=13,slot_load_PC=0x8FB8,slot_base_register=8,slot_offset=304,base_definition_PC=0x8F5E,base_definition_crosses_earlier_calls=True,arguments={'a0':'gp','a1':4,'a2':16,'a3':'19DFC'}),
      dict(address=0x1A0D8,HI_PC=0xD2CC,call_PC=0xD2D4,pointer_register=11,slot_load_PC=0xD2C4,slot_base_register=15,slot_offset=76,base_definition_PC=0xD2C0,base_definition_crosses_earlier_calls=False,arguments={'a0':'saved input +3','a1':'1A0D8','a2':3}),
      dict(address=0x1A69C,HI_PC=0x131AA,call_PC=0x131B4,pointer_register=11,slot_load_PC=0x131A6,slot_base_register=9,slot_offset=76,base_definition_PC=0x1316E,base_definition_crosses_earlier_calls=True,arguments={'a0':'load(gp+84)+12','a1':'1A69C','a2':4}),
      dict(address=0x1AB1C,HI_PC=0x199FC,call_PC=0x19A04,pointer_register=11,slot_load_PC=0x199F4,slot_base_register=8,slot_offset=60,base_definition_PC=0x199F0,base_definition_crosses_earlier_calls=False,arguments={'a0':'load32(40034)','a1':'1AB1C','a2':21})]
    windows=[(0x8872,0x888C),(0x8DAC,0x8DC4),(0x8E88,0x8EB8),(0x8EE4,0x8EF8),(0x8F5E,0x8F66),(0x8FB8,0x8FCE),(0xD2C0,0xD2E4),(0x1316A,0x131C2),(0x199E2,0x19A0A),(0xDBCC,0xDC00),(0xC130,0xC15A),(0x8F32,0x8F5E)]
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
    command=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}' for a,z in windows)+'; q',str(FW)]
    run=subprocess.run(command,capture_output=True,check=True); txt=run.stdout.decode(); decoder=json.JSONDecoder(); pos=0; contexts=[]; instructions={}
    for a,z in windows:
        while pos<len(txt) and txt[pos].isspace():pos+=1
        rows,pos=decoder.raw_decode(txt,pos); pc=a
        for row in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2
            assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex() and 'invalid' not in row['disasm'],(hex(a),hex(z),hex(pc),row)
            assert pc in code_boundaries; instructions[pc]=row; pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows,raw_sha256=SHA(b(a,z-a))))
    critical={0x8882:'8145',0x8DBC:'b545',0x8DBE:'13056030',0x8EF0:'b545',0x8EF2:'13056030',0x8FC4:'4146',0x8FC6:'9145',0x8FC8:'13850100',0xD2CA:'0d46',0x131A8:'1146',0x131B2:'3105',0x199FA:'5546'}
    for pc,raw in critical.items():assert b(pc,len(raw)//2).hex()==raw
    for row in paths:
        pc=row['base_definition_PC'];n=code_boundaries[pc]['bytes'];v=int.from_bytes(b(pc,n),'little')
        assert n==4 and v&127==0x37 and v>>7&31==row['slot_base_register'] and v&0xfffff000==0x40000
        lp=row['slot_load_PC']; lr=instructions[lp]; v=int.from_bytes(bytes.fromhex(lr['bytes']),'little')
        if lr['size']==4:
            assert v&0x707f==0x2003 and v>>7&31==15 and v>>15&31==row['slot_base_register'] and SX(v>>20,12)==row['slot_offset']
        else:
            assert v&3==0 and v>>13==2 and 8+(v>>2&7)==15 and 8+(v>>7&7)==row['slot_base_register']
            assert (((v>>5&1)<<6)|((v>>10&7)<<3)|((v>>6&1)<<2))==row['slot_offset']
        assert b(row['call_PC'],2).hex()=='8297'
        pc=row['HI_PC']+8;local=[]
        while pc<row['call_PC']:
            ins=instructions[pc]; v=int.from_bytes(bytes.fromhex(ins['bytes']),'little')
            # Here the actual blocks contain only LI, MV, ADDI. No memory/control instruction.
            if ins['size']==4:assert v&127==0x13
            else:assert (v&3==1 and v>>13 in (0,2)) or (v&3==2 and v>>13==4)
            local.append(ins);pc+=ins['size']
        assert pc==row['call_PC']
        row.update(nominal_numeric_ROM_slot=0x40000+row['slot_offset'],resident_slot_number_conditional_on_saved_base_preservation=row['base_definition_crosses_earlier_calls'],local_pointer_dereference_before_call=False,local_register_operations=local,raw_pair=next(r for r in canonical_refs if r['HI_PC']==row['HI_PC']),callee_body_captured=False,ABI_and_read_length_unknown=True,pointer_may_be_retained_or_transformed_by_unknown_callee=True)
    ledger=[]
    for addr in TARGETS:
        overlap=[dict(section=n,**a)for n,a in alloc.items()if a['originalVA']<=addr<a['originalVA']+a['bytes']]
        assert overlap==[]
        ledger.append(dict(address=addr,canonical_symbol=f'__tsl9v4160_address_{addr:x}',actual_UND_NOTYPE_size0=True,references=[r for r in paths if r['address']==addr],direct_read_domain=None,finite_extent_proved=False,carrier_proposed=False,image_remaining_bytes=0x1AC00-addr,in_current_storage=overlap,classification='confirmed_pointer_argument_to_unknown_indirect_callee; data object type/extent unknown'))
    nearby=[]
    for base,other,pc,width,count,reason in [(0x19DFC,0x19E08,0xC154,4,18,'Independent PCREL at C148 plus unsigned index<=17 guard C144.'),(0x1A0D8,0x1A0DC,0xDBFA,4,24,'Independent PCREL at DBEE plus masked index and unsigned index<=23 guard DBEA.'),(0x1AB1C,0x1AB34,0x8F4E,1,3,'Independent PCREL at 8F44; AND3 plus branch excluding index3 before signed byte read.')]:
        storage=[dict(section=n,**a,raw_sha256=SHA(b(a['originalVA'],a['bytes'])))for n,a in alloc.items()if a['originalVA']<=other and other+width*count<=a['originalVA']+a['bytes']]
        assert len(storage)==1
        assert instructions[pc]['disasm'].startswith('lw ' if width==4 else 'lb ')
        sn=storage[0]['section']; sec=e['byname'][sn]; sym=e['symbol'][f'__tsl9v4160_address_{other:x}']
        assert sec['type']==1 and sec['flags']==2 and sym['index']==sec['index'] and sym['type']==sym['size']==0
        assert storage[0]['originalVA']+sym['value']==other
        guards={0x19E08:{0xC13A:'93f7f70f',0xC13E:'4546',0xC144:'6368f604'},0x1A0DC:{0xDBE2:'93f7f70f',0xDBE6:'5d47',0xDBEA:'636cf702'},0x1AB34:{0x8F38:'0d47',0x8F3E:'8d8b',0x8F40:'638fe700'}}[other]
        for gp,gh in guards.items():assert b(gp,len(gh)//2).hex()==gh
        nearby.append(dict(opaque_base=base,independently_materialized_address=other,numeric_difference=other-base,read_PC=pc,read_raw_hex=instructions[pc]['bytes'],guard_instructions=[instructions[p]for p in guards],own_HI_LOW=next(x for x in all_his if x['numeric_target']==other),known_neighbor_read_width=width,known_neighbor_local_index_count=count,actual_existing_storage=storage,actual_section=dict(index=sec['index'],type=sec['type'],flags=sec['flags'],size=sec['size'],actual_object_bytes_sha256=SHA(sec['data'])),actual_canonical_view=sym,section_relative_offset=sym['value'],observation=reason,no_def_use_chain_from_opaque_pointer=True,does_not_prove_opaque_header_or_object_extent=True,carrier_for_opaque_base_proposed=False))
    report=dict(schema='ID2966-six-opaque-data-consumers-current599-v1',passed=True,blocking_findings=[],source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(rp),sha256=SHA(rp.read_bytes())),specification=dict(path=str(sp),sha256=SHA(sp.read_bytes())),ELF_reader=dict(path=str(parser),sha256=SHA(parser.read_bytes())),modes=modes,allocated_count=599,captured_code_bytes=sum(a['bytes']for a in alloc.values()if a['kind']=='code'),instruction_start_count=len(code_boundaries),canonical_HI_own_LOW_references=canonical_refs,ledger=ledger,independent_neighbor_reads_not_opaque_domains=nearby,scan=dict(scope='All original instruction starts in current599 allocated code for represented HI/ownLOW and adjacent LUI+32-bit LOW patterns; exact raw U32 byte patterns across source image. Not an all-alias/global-lifetime proof.',numeric_neighborhoods=[dict(start=a,end_exclusive=z,not_object_extent=True)for a,z in neighborhoods],adjacent_absolute_constant_patterns=adjacent_absolute,unrepresented_AUIPC_instructions=unrepresented_HIs,raw_u32_constants=constants),r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=command),raw_r2_contexts=contexts,checker_sha256=SHA(Path(__file__).read_bytes()),conclusion=dict(new_finite_carriers=0,all_six_canonical_UND_preserved=True,ROM_ABI_proved=False,registration_record_or_self_describing_format_proved=False,absence_of_arbitrary_alias_reads_proved=False),limits=['Numeric neighborhoods are search partitions, never original object boundaries.','The nominal ROM slot for an s0/s1 base crossing earlier unknown calls requires preservation of that register; no hidden ABI assumption closes it.','Register constants 3/4/13/16/21 are not a read length without actual callee behavior.','Unknown callees can dereference, retain, transform or register the pointer; source image appearance and adjacent sections do not determine its extent.','Only represented code and syntactic patterns were inspected; nonadjacent constants, computed aliases, uncaptured paths, ROM, IRQ and external mutations remain unknown.','BF88 earlier proof is not rerun or changed.'],provider_generated=False,ROOT_modified=False,target_execution=False,emulation=False,network=False,hardware=False,BIN_generated=False,target_ready=False,ota_verified=False)
    (OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,canonical_addresses=6,actual_refs=len(canonical_refs),normal_pairs=len(all_his),allocated=599,code_bytes=report['captured_code_bytes'],new_carriers=0,unrepresented_AUIPC=len(unrepresented_HIs))))
if __name__=='__main__':main()
