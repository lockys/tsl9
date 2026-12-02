"""Source-bound command/dataflow audit. No packets, original execution, emulation or I/O."""
from pathlib import Path
import ast,hashlib,json,re,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;A=W/'apk-analysis'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BOOT=A/'tsl9-server-current/TSL9-boot-api-payload.bin';OLD=A/'tsl9-server-current/TSL9-runtime-api-payload.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_bytes())

def main():
    image=FW.read_bytes();boot=BOOT.read_bytes();old=OLD.read_bytes()
    assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'and SHA(boot)=='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'and SHA(old)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
    b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little')
    retained=[]
    for name,raw,base in [('boot-ota-dispatch.txt',boot,0x1000),('boot-secondary-ota-dispatch.txt',boot,0x1000),('runtime-ota-dispatch.txt',old,0x8000)]:
        p=A/'tsl9-reconstruction-analysis'/name;count=0
        for line in p.read_text().splitlines():
            m=re.match(r'^([0-9a-fA-F]{8})\s+([0-9a-fA-F]+)\s+',line)
            if not m:continue
            pc=int(m[1],16);bits=bytes.fromhex(m[2]);assert raw[pc-base:pc-base+len(bits)]==bits;count+=1
        retained.append(dict(path=str(p),sha256=SHA(p.read_bytes()),instruction_rows_checked=count,source_sha256=SHA(raw),applies_to='retained_BOOT_only'if base==0x1000 else'old_Runtime_V4.1.00_only'))
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');windows=[(0x9C4A,0x9E5C),(0x9B8E,0x9C0A),(0x9C0A,0x9C4A),(0x92BA,0x9334),(0x89E0,0x89F6),(0x14056,0x140BA),(0x13F66,0x13F7E),(0x13E98,0x13EB4)]
    def disasm(path,raw,base,ranges):
        cmd=[str(r2),'-a','riscv','-b','32','-m',hex(base),'-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in ranges)+'; q',str(path)]
        text=subprocess.run(cmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[]
        for a,z in ranges:
            while pos<len(text)and text[pos].isspace():pos+=1
            rows,pos=jd.raw_decode(text,pos);pc=a
            for row in rows:
                n=4 if int.from_bytes(raw[pc-base:pc-base+2],'little')&3==3 else 2
                assert row['addr']==pc and row['size']==n and row['bytes']==raw[pc-base:pc-base+n].hex()and'invalid'not in row['disasm'];pc+=n
            assert pc==z;contexts.append(dict(start=a,end_exclusive=z,sha256=SHA(raw[a-base:z-base]),instructions=rows))
        return cmd,contexts
    cmd,contexts=disasm(FW,image,0x8000,windows);bcmd,bcontexts=disasm(BOOT,boot,0x1000,[(0x2AA0,0x2AD0),(0x1848,0x192C)])
    nodes={x['addr']:x for c in contexts for x in c['instructions']}
    dec=A/'tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(dec.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b'
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(dec.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(dec),'exec'),ns)
    handler={x['addr']:x for x in contexts[0]['instructions']};graph={};calls=[]
    for pc,row in handler.items():
        n,k,edges,call=ns['flow'](pc);assert n==row['size'];graph[pc]=dict(flow=k,successors=edges,call=call,raw_hex=row['bytes'])
        if call:calls.append(dict(PC=pc,**call))
    reached=set();pending=[0x9C4A]
    while pending:
        pc=pending.pop()
        if pc in reached:continue
        assert pc in graph;reached.add(pc);pending.extend(graph[pc]['successors'])
    assert reached==set(handler)
    critical={0x9C9C:'83c7910a',0x9CA2:'93072040',0x9CA6:'e39af6fc',0x9CAA:'034a0600',0x9CAE:'83471600',0x9CB2:'b7040200',0x9CBC:'9104',0x9CC0:'aa04',0x9CC2:'37f7fff7',0x9CC6:'9d67',0x9CCA:'938707f0',0x9CCE:'e3e6e7fa',0x9CD2:'93052600',0x9CD6:'93f73500',0x9CDA:'b389f540',0x9CE6:'13060040',0x9CEC:'8297',0x9CFC:'13040410',0x9D00:'2937',0x9D10:'9042',0x9D16:'9442',0x9D18:'631dd612',0x9D22:'5286',0x9D36:'a384010a',0x9D9A:'eff08fd5',0x9DA6:'a384910a',0x9DBA:'a384010a',0x9DCE:'c147',0x9DD0:'e395f6ea',0x9DD4:'b945',0x9DF4:'693b',0x9E00:'bd47',0x9E02:'e39cf6e6',0x9E0A:'e39807e6',0x9E0E:'b945',0x9E2C:'a384010a',0x9E52:'1306f00f',0x9BA6:'13052040',0x9BAE:'8297',0x9BB6:'a3009500',0x9BBA:'2300f500',0x9BCC:'13060040',0x9BDC:'93062040',0x9BE8:'03238906',0x9BF8:'0283',0x89E0:'93060041',0x89E4:'63e6e600',0x13F68:'a307c100',0x13F6C:'8546',0x14094:'ef507fbb'}
    def raw_guard(im):
        for pc,h in critical.items():assert im[pc-0x8000:pc-0x8000+len(h)//2].hex()==h
        return True
    raw_guard(image);negative=[]
    for pc,h in[(0x9E00,'b947'),(0x9CA2,'93073040'),(0x9BBA,'23009500')]:
        m=bytearray(image);m[pc-0x8000:pc-0x8000+len(h)//2]=bytes.fromhex(h)
        try:raw_guard(m)
        except AssertionError:negative.append(dict(PC=pc,replacement_hex=h,rejected=True));continue
        raise AssertionError('static mutant accepted')
    def pair(pc):
        hi,lo=word(pc),word(pc+4);assert hi&127==0x17 and lo&0x707f==0x13 and hi>>7&31==lo>>15&31==lo>>7&31
        return(pc+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff
    schedules=[]
    for hi,call,target,amount,command in[(0x9D52,0x9D5A,0x8E18,200,'U'),(0x9D66,0x9D6E,0x9EE0,400,'U'),(0x9E24,0x9E30,0x8E18,200,'E'),(0x9E3C,0x9E44,0x99E8,400,'E')]:
        assert pair(hi)==target and ns['flow'](call)[3]['target']==0x9124;schedules.append(dict(command=command,HI_PC=hi,call_PC=call,callee=0x9124,a0_callback=target,a1=0,a2_numeric_delay=amount,a3=0,real_delay_or_execution_proved=False))
    origin=((0x20000+4)<<10)&0xffffffff;limit=0x7000-256;accepted=[p for p in range(65536)if(origin+1024*p+0xF7FFF000)&0xffffffff<=limit];assert accepted==list(range(28))and origin==0x08001000
    new_contract=dict(entry=0x9C4A,end_exclusive=0x9E5C,bytes=530,entry_registers=dict(a0='connection/context',a1='command',a2='payload address',a3='payload length'),active_byte_gp_offset=169,commands=dict(U=dict(command=0x55,UID_call_PC=0x9D3A,UID_helper=0x92F2,UID_pointer='payload+1',UID_length_argument='uint8(n-1)',clear_active_before_UID_PC=0x9D36,mode_one_schedules_then_all_UID_success_modes_reply_status1=True,status_call_PC=0x9D7A,response_helper=0x13F66,response_payload_bytes=1,status_value=1),S=dict(command=0x53,mode_first_read_PC=0x9D80,UID_call_PC=0x9D9A,UID_helper=0x92F2,UID_length_argument='uint8(n-1)',UID_pointer='payload+1',accepted_mode=0,set_active_PC=0x9DA6,failure_clear_PC=0x9DBA,response_call_PC=0x9DB4,response_helper=0x13E98,response_payload_bytes=2,response_success='[requested_mode,1]',response_failure='[255,1]',no_schedule_or_metadata_call_in_this_branch=True),W=dict(command=0x57,requires_active=True,exact_payload_bytes=1026,length_guard_PC=0x9CA6,page_big_endian_load_PCs=[0x9CAA,0x9CAE],page_domain=[0,27],origin=origin,address_formula='uint32((0x20004+BE16(payload[0:2]))<<10)',unsigned_start_offset_limit=limit,bound_branch_PC=0x9CCE,success_page_echo_call_PC=0x9DF4,success_page_echo_helper=0x9B8E,readback_mismatch_PC=0x9D18,mismatch_target_PC=0x9E52,mismatch_status_byte=255,mismatch_helper_call_PC=0x9D7A,mismatch_response_helper=0x13F66),R=dict(command=0x52,requires_active=True,exact_payload_bytes=16,length_guard_PC=0x9DD0,UID_helper=0x92F2,UID_call_PC=0x9DDA,UID_pointer='payload+2',UID_length_argument=14,page_read_after_UID=True,page_domain_in_this_body=[0,65535],no_local_W_page_bound_in_this_branch=True,reply_helper=0x9B8E,reply_call_PC=0x9DF4),E=dict(command=0x45,requires_active=True,exact_payload_bytes=15,length_guard_PC=0x9E02,accepted_mode=0,mode_guard_PC=0x9E0A,UID_helper=0x92F2,UID_call_PC=0x9E14,UID_pointer='payload+1',UID_length_argument=14,invalid_length_mode_UID_does_not_reach_clear=True,clear_active_PC=0x9E2C,response_helper=0x13E98,response_call_PC=0x9DB4,response_payload_pointer=0,response_payload_bytes=0)),schedules=schedules,UID_values_read_or_generated=False,UID_acceptance_verified=False)
    page_worker=dict(entry=0x9C0A,bytes=64,original_SNVCB_197BE_not_used=True,CSR=0x800,CSR_mask=136,clear_CSR_PC=0x9C1A,restore_CSR_PC=0x9C3C,calls=[dict(PC=p,callee=ns['flow'](p)[3]['target'])for p in(0x9C1E,0x9C26,0x9C2C,0x9C34,0x9C38)],status_argument_49_PC=0x9C22,unknown_hardware_poll_and_memory_results_preserved=True)
    write_readback=dict(alignment=dict(source='payload+2',source_assignment_PC=0x9CD2,misalignment_formula='source&3',misalignment_PC=0x9CD6,destination='source-(source&3)',destination_PC=0x9CDA,copy_only_if_misaligned=True,copy_call_PC=0x9CEC,nominal_copy_slot=0x4004C,copy_registers=dict(a0='aligned-down destination',a1='original payload+2 source',a2=1024),overlap_semantics_and_saved_registers_unknown=True),program=dict(call_PC=0x9D00,helper=0x9C0A,offsets=[0,256,512,768],a0='alias Flash base+offset',a1='aligned source+offset',loop_progresses_only_if_calls_return=True),readback=dict(first_read_PC=0x9D10,first_read='Flash word intoa2',second_read_PC=0x9D16,second_read='source word intoa3',bytes_each=4,offsets=list(range(0,1024,4)),compare_PC=0x9D18,stop_on_first_mismatch=True,all_match_required_for_echo=True))
    echo=dict(entry=0x9B8E,end_exclusive=0x9C0A,bytes=124,allocator_slot=0x40070,allocator_load_PC=0x9B96,allocator_call_PC=0x9BAE,allocation_bytes=1026,allocation_fail_returns_without_TX=True,allocation_fail_epilog_PC=0x9BFA,BE16_index_store_PCs=[0x9BB6,0x9BBA],copy_slot=0x4004C,copy_call_PC=0x9BD4,copy_registers=dict(a0='allocated buffer+2',a1='uint32((0x20004+index)<<10)',a2=1024),copy_reads_actual_numeric_flash_alias_not_original_download_bytes=True,TX_call_PC=0x9BE0,TX_helper=0x8A56,TX_registers=dict(a0='original context',a1='original W orR command',a2='allocated buffer',a3=1026),free_slot=0x40068,free_load_PC=0x9BE8,free_tail_PC=0x9BF8,free_a0='allocated buffer',free_and_caller_return_not_locally_normalized=True,copy_allocation_TX_effects_and_ABI_unknown=True)
    apk=A/'miniapp/appservice.app.js';ab=apk.read_bytes();assert SHA(ab)=='98d0959f26747f9ec867dab56efe32cb3dfaa2769dd6aa32fd48679c3870a188';snips=[]
    for start,end in[(b'prepare:function',b',rxCallback:function'),(b'rxCallback:function',b',Read:function'),(b'SendRead:function',b',UpgradeEnd:function'),(b'UpgradeEnd:function',b',Verify:function'),(b'getUidUint8Array:function',b',getItemIdx:function')]:
        a=ab.index(start);z=ab.index(end,a);part=ab[a:z];snips.append(dict(start_byte=a,end_exclusive=z,sha256=SHA(part),source=part.decode('utf-8')))
    assert b'TxSend(69,new Uint8Array([this.is_app].concat(t(this.GetUidUint8Array()))))'in ab
    assert b'TxSend(82,new Uint8Array([this.index>>>8&255,255&this.index].concat(t(this.GetUidUint8Array()))))'in ab and b't.length>=18?t.slice(4,18):new Uint8Array(14)'in ab
    apk_contract=dict(path=str(apk),sha256=SHA(ab),snippets=snips,UID_helper_returns14_bytes=True,E_payload='mode is_app +14-byte context',E_payload_bytes=15,R_payload='BE16 index +14-byte context',R_payload_bytes=16,W_receive_accepts='onebyte0 OR full PageSize equal Verify',S_two_byte_second1_enables_read_except_local_hw20_or_admin_override=True,no_real_identifier_values_or_control_frames_created=True)
    boot_contract=dict(source_sha256=SHA(boot),runtime_write_direction='BOOT writes APP/Runtime',W_payload_bytes=1026,W_pages=[0,95],W_alias_origin=0x08008000,S_mode=1,UID_bytes=14,E_requires_active_only_in_retained_body=True,E_does_not_have_new_Runtime_strict15_mode0_UID_guards=True,W_success_call_registers=dict(command=0x57,payload_pointer=0,payload_length=0),W_success_original_PCs=[0x2294,0x2296,0x2298,0x229C],W_empty_path='22FE->2AA0->1848, frame length n+6',W_response_is_not_automatically_onebyte_status0=True,saved_BOOT_actual_installation_for_ID2966_not_proved=True,secondary_UART_contract_not_GATT_equivalent=True)
    parser=dict(Runtime_limit_PC=0x89E0,Runtime_branch_PC=0x89E4,Runtime_reject_target=0x89F0,Runtime_max_payload=1040,W_payload=1026,W_frame_overhead=6,W_frame_bytes=1032,TX_max_payload_at_8A56=1039,no_page_packing_or_75page_checksum_reperformed=True)
    priorbase=A/'tsl9-function-hardware/candidate-ota-compatibility';inputs=[priorbase/'README.md',priorbase/'completion-ledger.md',priorbase/'receiver-review/review.json',priorbase/'receiver-review/parser-review.json',priorbase/'apk-review/apk-static-audit.json']
    classification=[dict(evidence='75page candidate/API byte/checksum identity',scope='old32639d Runtime only; not an ID2966 artifact proof'),dict(evidence='retained BOOT bounds/modes/source',scope='same retained650cbb bytes; no installedBOOT or hardware association proved'),dict(evidence='APK1.2.7 control layout and W/S parsing',scope='unchanged retainedAPK source; static format comparison can be reused, not live session proof'),dict(evidence='old Runtime U/S/W/E PC/state/response contract',scope='version-specific; independently replaced by new9C4A command proof'),dict(evidence='old initializer/lookup272B/strict2UND candidate profile',scope='old native build obligations; not the newer614 native scope or new lookup domains')]
    report=dict(schema='ID2966-new-runtime-retainedBOOT-andAPK-OTA-command-review-v1',passed=True,blocking_findings=[],sources=[dict(path=str(p),sha256=SHA(p.read_bytes()),bytes=p.stat().st_size)for p in(FW,BOOT,OLD)],retained_instruction_text=retained,prior_scope_inputs=[dict(path=str(p),sha256=SHA(p.read_bytes()))for p in inputs],applicability=classification,new_Runtime=new_contract,original_handler_CFG=dict(root=0x9C4A,all_instruction_starts_reachable_from_root=True,instruction_count=len(handler),graph=graph,direct_calls=calls,not_whole_GATT_physical_reachability_proof=True),W_alignment_program_readback=write_readback,OTA_page_worker=page_worker,page_echo=echo,APK=apk_contract,retained_BOOT=boot_contract,parser=parser,retained_BOOT_vs_APK_static_gap=dict(conditional_on='ordinary PageSize1026 and this savedBOOT path reaches empty W frame',emptyW_payload_length=0,APK_W_receive_acceptance=False,static_retry_without_index_increment=True,actual_live_incompatibility_not_measured=True,no_otherBOOT_variant_inferred=True),C_CPP_semantic_gaps=['New version-specific U/S/W/R/E decoder with exact guard and state/read ordering; do not modify old Runtime model.','Numeric RAM alignment/copy, 4x256 worker, Flash-before-source readback, allocator/TX/free echo effects must remain explicit provider operations.','Model9C0A CSR/status49 OTA worker separately from197BE SNV callback.','Do not give R the W page bound, omit UID/mode guards, turn echo into page-only ACK, or normalize unknown free/ROM returns.'],raw_r2_contexts=contexts,BOOT_helper_r2_contexts=bcontexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),new_command=cmd,BOOT_command=bcmd),raw_flow_decoder=dict(path=str(dec),sha256=SHA(dec.read_bytes())),negative_static_fixtures=negative,checker_sha256=SHA(Path(__file__).read_bytes()),limits=['This is a local source-bound command body and router edge proof; resident invocation, BLE connection ownership, pointer validity and physical route remain conditional.','UID helper fields/lengths are checked, never actual identifier values or successful hardware comparison.','Unknown allocator/copy/TX/free, register preservation, callback scheduling, Flash results and reset/handoff effects remain unknown.','No full-image count/hash/sequence acceptance is invented; neither GATT body nor static APK analysis proves OTA installation.'],native_generated=False,wire_frames_created=False,candidate_pack_created=False,target_execution=False,emulation=False,network=False,hardware=False,flash_write_performed=False,target_ready=False,ota_verified=False)
    (OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,handler_bytes=530,handler_instructions=len(handler),Runtime_W_pages=[0,27],BOOT_W_pages=[0,95],E_strict_bytes=15,R_strict_bytes=16,new_W_echo_bytes=1026,retainedBOOT_emptyW_static_APK_gap=True)))
if __name__=='__main__':main()
