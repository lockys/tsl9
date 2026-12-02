"""Read-only raw/actual-ELF registry contracts and explicitly separate SDK candidate context."""
from pathlib import Path
import ast,hashlib,json,re,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;A=W/'apk-analysis';ROOT=W/'experiments/tsl9-v4160-startup'
BUILD=ROOT/'build/data-anchor-extension-ecb8f64d6d3640f2b8d2d6f6f6ad776e'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    image=FW.read_bytes();assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little')
    rp=BUILD/'verification.json';assert SHA(rp.read_bytes())=='df90a9590431a62c937231117675a308feac9887a9aebce5825ee9bc76d86c09';receipt=load(rp);alloc=receipt['allocations'];assert len(alloc)==614
    sp=ROOT/'evidence/conditional-runtime-integration.json';spec=load(sp);assert SHA(sp.read_bytes())==receipt['source_files']['evidence\\conditional-runtime-integration.json']
    parser=A/'tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py';assert SHA(parser.read_bytes())=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    ns={'Path':Path,'struct':struct,'SHA':SHA};tree=ast.parse(parser.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(parser),'exec'),ns)
    ranges=[(0x901A,0x907A),(0x907A,0x90B0),(0x9124,0x9250),(0x13D0C,0x13D24),(0x13E98,0x13F36),(0x186AA,0x18734),(0x8180,0x818A)]
    modes={}
    for mode,m in receipt['modes'].items():
        e=ns['elf'](m['integrated_object']);assert e['sha256']==m['integrated_sha256']=='8fb03b3812de21f08e6f6bf47d3dd504e74c28a5db0f6a8dfb254aa185209cbe'and len(e['relocations'])==7238
        und={s['name']:s for s in e['symbols']if s['index']==0 and s['name']};assert len(und)==31 and set(und)==set(spec['expected_undefined_symbols'])
        assert und['__tsl9v4160_address_901a']['type']==und['__tsl9v4160_address_901a']['size']==0
        storage=[]
        for a,z in ranges:
            sections=[(name,v)for name,v in alloc.items()if v['kind']=='code'and v['originalVA']<z and v['originalVA']+v['bytes']>a]
            covered=set()
            for name,v in sections:
                sec=e['byname'][name];assert sec['type']==1 and sec['flags']==6 and sec['data']==b(v['originalVA'],v['bytes'])
                covered.update(range(max(a,v['originalVA']),min(z,v['originalVA']+v['bytes'])))
                syms=[s for s in e['symbols']if s['name']and s['index']==sec['index']and v['originalVA']+s['value']in(0x901A,0x9124,0x13EB4)]
                storage.append(dict(section=name,originalVA=v['originalVA'],bytes=v['bytes'],sha256=SHA(sec['data']),type=sec['type'],flags=sec['flags'],entry_symbols=syms))
            assert covered==set(range(a,z))
        norm=lambda r:ns['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        canonical_refs=[];ROM=[]
        for r in e['relocations']:
            if r['target']not in('__tsl9v4160_address_901a','__tsl9v4160_rom_entry'):continue
            pc=alloc[r['section']]['originalVA']+r['offset'];v=norm(r)
            item=dict(PC=pc,target_VA=v,relocation=r)
            if r['target']=='__tsl9v4160_address_901a':
                assert pc==0x909A and r['type']==23 and v==0x901A
                low=next(x for x in e['relocations']if x['section']==r['section']and x['offset']==r['offset']+4 and x['type']==24)
                anchor=e['symbols'][low['symbol_index']];assert anchor['index']==e['byname'][r['section']]['index']and anchor['value']==r['offset']and low['addend']==0
                item.update(own_LOW=low,anchor=anchor);canonical_refs.append(item)
            else:assert pc==0x18730 and r['type']==17 and v==0x40000;ROM.append(item)
        assert len(canonical_refs)==len(ROM)==1
        modes[mode]=dict(path=m['integrated_object'],sha256=e['sha256'],allocations=614,RELA_count=7238,UND_count=31,canonical_901A_UND=und['__tsl9v4160_address_901a'],canonical_materialization=canonical_refs,reset_resident_transfer=ROM,selected_true_storage=storage,no_current_storage_at_ROM_slot_or_lowRAM_jump_word=[not any(a['originalVA']<=p<a['originalVA']+a['bytes']for a in alloc.values())for p in(0x40080,0x20000000)])
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in ranges)+'; q',str(FW)]
    text=subprocess.run(cmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[];instructions={}
    for a,z in ranges:
        while pos<len(text)and text[pos].isspace():pos+=1
        rows,pos=jd.raw_decode(text,pos);pc=a
        for row in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2
            assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and'invalid'not in row['disasm'];instructions[pc]=row;pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,sha256=SHA(b(a,z-a)),instructions=rows))
    def pair(pc):
        h,l=word(pc),word(pc+4);assert h&127==0x17 and l&0x707f==0x13 and h>>7&31==l>>7&31==l>>15&31
        return(pc+(h&0xfffff000)+SX(l>>20,12))&0xffffffff
    assert pair(0x9034)==pair(0x908C)==pair(0x9132)==pair(0x9188)==0x2000BE08 and pair(0x909A)==0x901A and pair(0x13D18)==0x13EB4
    assert pair(0x186AA)==0x20004000 and pair(0x186E2)==0x2000C958
    critical={0x9022:'0144',0x9024:'3d47',0x9026:'b3d78540',0x902A:'858b',0x9030:'3307f402',0x9040:'d443',0x9042:'81ce',0x9048:'8847',0x9050:'23a20700',0x9054:'23a40700',0x9058:'8296',0x905A:'0545',0x9060:'258d',0x9062:'4205',0x9064:'4181',0x9072:'e31ae4fa',0x9076:'0145',0x9086:'1306400b',0x908A:'8145',0x9094:'8297',0x9096:'83270408',0x90A2:'8297',0x90A8:'2383a10a',0x9166:'c8c3',0x9168:'23800700',0x916C:'94c7',0x9174:'03a30705',0x9178:'03c5610a',0x917E:'0283',0x91C8:'23808700',0x91CC:'23a44701',0x91D0:'9307803e',0x91D4:'3386f902',0x91DA:'93071027',0x91E0:'3356f602',0x91F6:'03a3c722',0x91FC:'0283',0x921C:'c8c3',0x922E:'8297',0x9230:'13351500',0x924C:'0545',0x13EB4:'41c1',0x13F02:'83460400',0x13F28:'03a38706',0x13F2E:'0283',0x18730:'6f70120d'}
    def check_raw(im):
        for pc,h in critical.items():assert im[pc-0x8000:pc-0x8000+len(h)//2].hex()==h
        return True
    check_raw(image);negatives=[]
    for pc,replacement in[(0x9058,'8297'),(0x9024,'4147'),(0x90A8,'2382a10a')]:
        changed=bytearray(image);changed[pc-0x8000:pc-0x8000+len(replacement)//2]=bytes.fromhex(replacement)
        try:check_raw(changed)
        except AssertionError:negatives.append(dict(PC=pc,replacement_hex=replacement,rejected=True));continue
        raise AssertionError('raw contract mutant was accepted')
    # Static bit-vector identities only, not original-instruction execution.
    algebra=[]
    for mask in(0,1,3,0x4000,0x8000,0xFFFF,0x10001):
        chosen=next((i for i in range(15)if mask>>i&1),None);result=0 if chosen is None else(mask^(1<<chosen))&0xFFFF
        algebra.append(dict(input_register_a1=mask,selected_low15_index=chosen,returned_a0_formula=result,callback_return_value_is_ignored=True))
    actual=dict(local_table=dict(base=0x2000BE08,entries=15,stride=12,bytes=180,callback_offset=4,payload_offset=8,retention_flag_offset=0,original_C_record_type_unknown=True),initializer=dict(entry=0x907A,nominal_fill_slot=0x40048,fill_call_PC=0x9094,a0=0x2000BE08,a1=0,a2=180,actual_fill_effect_proved=False,registration_HI_PC=0x909A,registration_LOW_PC=0x909E,nominal_register_slot=0x40080,register_call_PC=0x90A2,returned_register_a0_low8_stored_PC=0x90A8,stored_address_gp_offset=166,stored_address_assuming_known_gp=0x200040A6,slot_base_preservation_after_prior_call_unknown=True),dispatcher=dict(entry=0x901A,input_a0_not_used_before_overwrite=True,input_a1_role='low15 selection bits; no source C parameter type inferred',first_selected_slot_only=True,loaded_callback_PC=0x9040,loaded_payload_to_a0_PC=0x9048,clear_callback_and_payload_before_call_when_flag_byte_zero=[0x9050,0x9054],callback_indirect_PC=0x9058,callback_target_register=13,known_callback_argument_a0='slot payload word at offset8',other_callback_argument_registers_not_typed=True,callback_return_is_overwritten_PC=0x905A,return_formula='first selected i in0..14: low16(a1 XOR (1<<i)); no low15 bit:0',bit15_only_returns_zero=True,algebra_fixtures=algebra),registration_9124=dict(entry=0x9124,zero_a2_path='find free slot; store a0 at+4,a3 at+8,flag byte0; tail nominal40050 with a0=taskByte,a1=low16(1<<i)',nonzero_a2_path='search matching a0 callback field; optionally pass old payload to40068; otherwise create free slot; store low8(a1) flag and a3 payload',interval_formula='DIVU(low32(input_a2 *1000),625)',full_width_a1_branch_not_identical_to_low8_stored_flag=True,one_shot_a1_zero_path='call nominal40058 then SEQZ its a0 return',repeat_a1_nonzero_path='tail nominal4022C; local caller return delegated',full_no_matching_or_free_slot_return=1,status_success_semantics_not_proved_without_resident=True),callback_13eb4=dict(registry_input_HI_PC=0x13D18,registry_call_PC=0x13D20,registered_pointer=0x13EB4,payload_input_a3='s0',callback_input_a0_matches_stored_payload=True,null_payload_immediate_ret_PC=0x13F34,nonzero_payload_byte_read_PC=0x13F02,nonzero_payload_plus1_passed_to_13e98=True,local_index_iterations=[0,1],final_tail_PC=0x13F2E,nominal_final_slot=0x40068,tail_a0='original nonzero payload',tail_return_and_deallocation_semantics_unknown=True,no_original_function_signature_claim=True),resident_initialization=dict(reset_clear_PC=0x186EE,clear_start=0x20004080,clear_end_exclusive=0x2000C958,table_in_numeric_clear_interval=True,clear_occurs_before_clock_and_jump_to_resident=True,no_post_resident_table_zero_lifetime_invariant=True,reset_resident_jump_PC=0x18730,resident_entry=0x40000,resident_entry_body_unavailable=True,application_does_not_supply_slot40080_word_or_lowRAM20000000_word=True,selected_families_read_slots_not_initialize_resident_jump_table=True))
    # Reuse local saved SDK evidence only; never fetch/import its network-enabled module.
    hp=A/'tsl9-function-hardware/hardware/wchble_rom.h';header=hp.read_text(encoding='latin1');assert SHA(hp.read_bytes())=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e'
    assert 'typedef uint8_t                 tmosTaskID;'in header and 'typedef uint16_t                tmosEvents;'in header and 'typedef tmosEvents (*pTaskEventHandlerFn)( tmosTaskID taskID, tmosEvents event );'in header
    hlines=[dict(line=i+1,text=line)for i,line in enumerate(header.splitlines())if any(s in line for s in('typedef uint8_t                 tmosTaskID','typedef uint16_t                tmosEvents','pTaskEventHandlerFn','FUNCITON_BASE_ADDRESSS','BLE_LIB_JT(n)','BLE_LIB_RAM_JT(n)','TMOS_ProcessEventRegister','tmos_start_task','tmos_set_event','tmos_start_reload_task'))]
    cp=A/'tsl9-function-hardware/tenth-round/rom/candidate-rom.py';assert SHA(cp.read_bytes())=='0dbe0aad06e472f80db04d979d29e103a77d0e7bb5abb31689a8e400ffb39249'
    cn={'subprocess':subprocess,'re':re,'R2':str(r2)};tree=ast.parse(cp.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('xwchc','decode')],type_ignores=[]),str(cp),'exec'),cn)
    sources=[(A/'tsl9-function-hardware/eleventh-round/rom/public-data-evidence.json','f74ea8859e56a4fe77da31b6d9b72ac7f45a56b74e425b3b663759559783038f'),(A/'tsl9-function-hardware/eleventh-round/rom/fresh-candidate-decode.json','7b7f242178e43e01e3d82867fc060a4384d98e470076fff47fa9fd4f2dba0549'),(A/'tsl9-function-hardware/tenth-round/rom/fresh-candidate-decode.json','5cb4fdfc6ee1a8c2831d39c79283db41fcdb60b48b68111d0d67f52f56c13da7')]
    documents=[]
    for p,h in sources:assert SHA(p.read_bytes())==h;documents.append(load(p))
    tab=next(x for x in documents[0]['regions']if x['rom_address']==0x40000);tb=bytes.fromhex(tab['raw_hex']);assert SHA(tb)==tab['sha256'];ptr=struct.unpack_from('<I',tb,0x80)[0];assert ptr==0x43AFE
    rg=next(x for x in documents[1]['regions']if x['label']=='timer-start-reload-stop-helpers');raw=bytes.fromhex(rg['raw_hex']);assert SHA(raw)==rg['sha256'];register=raw[0x43AFE-rg['rom_address']:0x43B2E-rg['rom_address']];assert len(register)==48
    decoded,stderr=cn['decode'](register,0x43AFE);assert not stderr
    corrected={x['address']:x.get('candidate_xwchc_opcode',x['opcode'])for x in decoded}
    assert corrected[0x43B06]=='qk.c.lbu a5, 1(a4)'and corrected[0x43B08]=='qk.c.lbu a3, 2(a4)'and corrected[0x43B1A]=='qk.c.sb a2, 1(a4)'and corrected[0x43B22]=='sw a0, 0(a4)'
    sy=next(x for x in documents[2]['regions']if x['label']=='TMOS_SystemProcess');sr=bytes.fromhex(sy['raw_hex']);assert SHA(sr)==sy['sha256'];selection=[]
    for row in sy['records']:
        pc=row['address'];off=pc-sy['linked_virtual_address'];assert sr[off:off+row['size']].hex()==row['bytes']
        if 0x200008E4<=pc<0x2000092A:
            correction=cn['xwchc'](int.from_bytes(bytes.fromhex(row['bytes']),'little'))if row['size']==2 else None
            selection.append(dict(**row,validated_candidate_opcode=correction or row['opcode']))
    ss={x['address']:x['validated_candidate_opcode']for x in selection}
    assert ss[0x200008E8]=='qk.c.lhu a1, 0(a4)'and ss[0x200008EE]=='lbu a0, 76(s0)'and ss[0x20000904]=='lw a5, 0(a5)'and ss[0x2000090A]=='jalr a5'and ss[0x20000928]=='qk.c.sh a0, 0(a4)'
    candidate=dict(target_identity_proved=False,header=dict(path=str(hp),sha256=SHA(hp.read_bytes()),version='V1.40',selected_lines=hlines,signature_is_candidate_not_original_ABI=True),saved_region_files=[dict(path=str(p),sha256=h)for p,h in sources],profile='WCH64be955 V1.30, not original TSL9 V1.3 identity',pointer_table_slot=dict(slot=0x40080,pointer=ptr,table_raw_sha256=SHA(tb)),registration_body=dict(start=0x43AFE,end_exclusive=0x43B2E,bytes=48,sha256=SHA(register),instructions=decoded,fields=dict(count=0x2000304D,capacity=0x2000304E,handlers_array_pointer=0x20003074),effect='if count<capacity: handlers[count]=inputa0; count++; returnoldcount; else return255; null input not locally rejected',not_original_provider=True),candidate_scheduler_fragment=dict(source_ROM=sy['rom_address'],linked_RAM=sy['linked_virtual_address'],source_region_sha256=SHA(sr),instructions=selection,call_PC=0x2000090A,input_a0='u8 current task index',input_a1='u16 pending events loaded and cleared',target='handlers[current_task]',returned_a0_consumed_as='u16((returned & ~suppression) | newly_pending)',not_complete_scheduler_or_original_resident_proof=True),native_application_table_is_separate_from_candidate_task_arrays=True,vendor_instruction_decoder=dict(path=str(cp),sha256=SHA(cp.read_bytes()),AST_functions_only=['xwchc','decode'],fetch_not_called=True),r2_default_floating_labels_not_treated_as_valid_vendor_semantics=True)
    report=dict(schema='ID2966-registry-and-resident-ABI-bounded-review-v1',passed=True,blocking_findings=[],source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(rp),sha256=SHA(rp.read_bytes())),specification=dict(path=str(sp),sha256=SHA(sp.read_bytes())),ELF_reader=dict(path=str(parser),sha256=SHA(parser.read_bytes())),modes=modes,actual_original_contract=actual,SDK_candidate_context=candidate,raw_r2_contexts=contexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),negative_static_fixtures=negatives,checker_sha256=SHA(Path(__file__).read_bytes()),conclusion=dict(canonical_901A_still_actual_UND=True,local_registry_payload_value_flow_proved_conditionally=True,original_resident_callback_invocation_and_ABI_closed=False,slot40080_original_pointer_word_available=False,original_slot_table_initialization_proved=False,no_global_absence_of_indirect_slot_writes_claim=True,same_numeric_VA_not_used_as_provider_identity=True),limits=['Runtime original bits prove register operations, local table storage and indirect/tail transfers, not the behavior of missing resident bodies.','Reset zeroes the local-table numeric interval before resident handoff; this is not a post-handoff or global lifetime invariant.','Header V1.40 and retained candidate V1.30 are cross-check context; neither proves target V1.3 resident binary identity, clobbers, callback conventions or RAM initialization.','Unknown ROM may preserve, change, retain or invoke pointers; nominal slots whose saved base crosses calls require explicit preservation assumptions.','No whole-image writer/alias/IRQ closure or physical return/timing/OTA behavior is claimed.'],provider_generated=False,ROOT_modified=False,target_execution=False,emulation=False,network=False,hardware=False,BIN_generated=False,target_ready=False)
    (OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,actual_allocations=614,actual_RELA=7238,actual_UND=31,canonical901A_UND=True,candidate_register_bytes=48,new_providers=0)))
if __name__=='__main__':main()
