"""Bounded raw-bit protocol proof. Static disassembly, never a CPU stepper."""
import argparse, hashlib, importlib.util, json, struct, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];BASE=0x8000
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
RECEIPT=W/'experiments/tsl9-v4160-startup/build/data-anchor-extension-674b00a38c9f45b1a783ca47e4a38b4a/verification.json'
PARSER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
sha=lambda x:hashlib.sha256(x).hexdigest()
def need(x,s):
    if not x:raise ValueError(s)
def signed(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def mainproof():
    b=FW.read_bytes();need(sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667' and len(b)==76800,'Fixed-original-ID2966')
    need(sha(RECEIPT.read_bytes())=='e6fa3ef7ea0fc3263a4f9c41659a0936cde86f9cc3aadf501c3e1f3b6f523325','Actual-current620-receipt')
    need(sha(PARSER.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pinned-independent-ELF-reader')
    spec=importlib.util.spec_from_file_location('gatt_raw_elf',PARSER);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    r=json.loads(RECEIPT.read_bytes());e=helper.ELF32(r['modes']['c']['integrated_object']);need(sha(e.raw)==r['modes']['c']['integrated_sha256'],'Actual-object-pin')
    witness=helper.ELF32(RECEIPT.parent/'c/ADDRESS-WITNESS-ONLY.elf');need(sha(witness.raw)==r['modes']['c']['numeric_witness_sha256'],'Actual-original-placement-witness-pin')
    need(len(r['allocations'])==620 and all(r['modes'][x]['integrated_sha256']==sha(e.raw) for x in ('c','cpp')),'Current620-both-language-object-identity')
    raw=lambda pc,n:b[pc-BASE:pc-BASE+n]
    word=lambda pc:int.from_bytes(raw(pc,4),'little')
    checked=[]
    def exact(pc,h):need(raw(pc,len(bytes.fromhex(h))).hex()==h,f'Critical-raw-{pc:x}');checked.append(dict(PC=pc,raw_hex=h))
    essential={0x888c:'03c88500',0x8890:'13780802',0x8894:'631f081a',0x8898:'83c80500',0x889c:'0948',0x889e:'63840801',0x88a2:'0145',0x88a4:'8280',0x88a6:'03a84500',0x88aa:'8d68',0x88ac:'93882890',0x88b0:'03580800',0x88ba:'63181801',0x88be:'b7070400',0x88c2:'03a34714',0x88c6:'8547',0x88c8:'0283',0x88ca:'13870100',0x88ce:'5853',0x88d0:'03570700',0x88d4:'e317e8fc',0x88d8:'03d7a500',0x88dc:'83d7a102',0x88e0:'e311f7fc',0x8900:'aa89',0x8902:'328a',0x8904:'3689',0x8906:'6d30',0x8908:'9387010a',0x890c:'9c43',0x890e:'1307b012',0x8912:'b307f540',0x8916:'6374f700',0x891a:'238e0108',0x891e:'23a0a10a',0x8938:'93170401',0x893c:'c183',0x893e:'63e22703',0x895c:'0145',0x8960:'8280',0x8962:'b3078a00',0x8966:'03c7c109',0x896a:'83c70700',0x8970:'13075005',0x8974:'639ce70c',0x897a:'238ef108',0x897e:'0504',0x8986:'1307f007',0x8990:'238ef108',0x8994:'a382010a',0x899e:'0d47',0x89a0:'238ee108',0x89a4:'2382f10a',0x89a8:'03c70400',0x89ac:'ba97',0x89ae:'a382f10a',0x89b8:'1147',0x89be:'13978700',0x89c2:'2397e108',0x89cc:'23950108',0x89d0:'03d70d00',0x89d4:'5d8f',0x89d6:'2397e108',0x89dc:'1947',0x89e0:'93060041',0x89e4:'63e6e600',0x89f0:'238e0108',0x89fa:'03d6a108',0x89fe:'1307f040',0x8a02:'6365c704',0x8a06:'13071600',0x8a0e:'2395e108',0x8a12:'97360020',0x8a16:'938666fc',0x8a1a:'b296',0x8a1c:'2380f600',0x8a20:'83d6e108',0x8a24:'e362d7f8',0x8a2e:'03c7510a',0x8a32:'631df700',0x8a36:'83d6e108',0x8a3a:'17360020',0x8a3e:'1306e6f9',0x8a42:'83c5410a',0x8a46:'4e85',0x8a48:'efb0e060',0x8a4c:'238e0108',0x8a52:'2145',0x8a54:'8280',0x81b0:'b7070400',0x81b4:'fc5f',0x81ba:'8297',0x81bc:'a947',0x81be:'3305f502',0x81c6:'1181',0x14062:'93075005',0x1406c:'6381f502',0x14070:'63ebb702',0x14074:'93075004',0x14078:'638bf500',0x1407c:'63eff502',0x14080:'9387e5fa',0x14084:'93f7f70f',0x14088:'0547',0x1408a:'6368f702',0x1408e:'ca86',0x14090:'2286',0x14092:'2685',0x14094:'ef507fbb',0x140a4:'8280',0x140a6:'9307800a',0x140aa:'638cf506',0x140ae:'63e7b702',0x140b2:'93077005',0x140b6:'e38cf5fc'}
    for pc,h in essential.items():exact(pc,h)
    def i(pc,op,rd,rs,f3,imm):
        v=word(pc);need((v&127,(v>>7)&31,(v>>15)&31,(v>>12)&7,signed(v>>20,12))==(op,rd,rs,f3,imm),'Raw-I-register-immediate')
    def branch(pc,rs1,rs2,f3,target):
        v=word(pc);need((v&127,(v>>15)&31,(v>>20)&31,(v>>12)&7)==(0x63,rs1,rs2,f3),'Raw-branch-register-comparator');need(helper.direct(pc,4,v)==(16,target),'Raw-branch-target')
    i(0x888c,3,16,11,4,8);i(0x8890,0x13,16,16,7,32);branch(0x8894,16,0,1,0x8a52)
    i(0x8898,3,17,11,4,0);branch(0x889e,17,16,0,0x88a6)
    branch(0x88e0,14,15,1,0x88a2);branch(0x8916,14,15,7,0x891e)
    branch(0x893e,15,18,6,0x8962);branch(0x89e4,13,14,6,0x89f0);branch(0x8a02,14,12,6,0x8a4c);branch(0x8a24,14,13,6,0x89a8);branch(0x8a32,14,15,1,0x8a4c)
    need(helper.direct(0x8906,2,int.from_bytes(raw(0x8906,2),'little'))==(45,0x81b0) and helper.direct(0x8a48,4,word(0x8a48))==(17,0x14056) and helper.direct(0x14094,4,word(0x14094))==(17,0x9c4a),'True-call-chain-raw-immediates')
    def pair(hi,lo):
        v,z=word(hi),word(lo);need(v&127==0x17 and z&127==0x13 and (v>>7)&31==(z>>15)&31,'Normal-address-AUIPC-ADDI');return (hi+signed(v&0xfffff000,32)+signed(z>>20,12))&0xffffffff
    need(pair(0x8a12,0x8a16)==pair(0x8a3a,0x8a3e)==0x2000b9d8,'Same-real-payload-buffer-address')
    def storage(start,end):
        out=[]
        for n,x in r['allocations'].items():
            low=max(start,x['originalVA']);high=min(end,x['originalVA']+x['bytes'])
            if low>=high:continue
            sec=e.bysection[n];need((sec['size'],sec['flags'])==(x['bytes'],x['flags']),'Actual-section-metadata');offset=low-x['originalVA']
            if x['kind']!='RAM':need(sec['data'][offset:offset+high-low]==raw(low,high-low),'Actual-storage-original-raw-subspan')
            syms=[dict(name=s['name'],type=s['type'],binding=s['binding'],size=s['size'],value=s['value'],visibility=s['other']) for s in e.symbols if s['index']==sec['index'] and s['name'] and s['binding']]
            linked=witness.bysection[n];need(linked['address']==x['originalVA'] and linked['flags']==sec['flags'] and linked['size']==sec['size'],'Actual-witness-original-section-placement')
            if x['kind']!='RAM':need(linked['data'][offset:offset+high-low]==raw(low,high-low),'Actual-witness-original-subspan')
            relocs=[dict(offset=z['offset'],type=z['type'],symbol=z['symbol']['name'],addend=z['addend']) for z in e.relocations if z['section']==n and offset<=z['offset']<offset+high-low]
            out.append(dict(section=n,section_originalVA=x['originalVA'],section_bytes=x['bytes'],section_type=sec['type'],section_flags=sec['flags'],section_alignment=sec['align'],section_sha256=sha(sec['data']),witness_section_address=linked['address'],overlap_start=low,overlap_end=high,offset=offset,bytes=high-low,symbols=syms,actual_overlapping_RELA=relocs))
        return out
    # This is static disassembler output, not execution of the instructions or ESIL.
    ranges=[('gatt_parser',0x888c,0x8a56),('time_wrapper',0x81b0,0x81ca),('OTA_router_slice',0x14056,0x140ba),('dispatch126E6',0x126a0,0x126e8),('dispatch1452C',0x14512,0x1452e),('copy_callsite',0x155ae,0x155c4),('copy_helper',0x19bf0,0x19ca6)]
    source_map=[];allrows={}
    for name,start,end in ranges:
        command=[str(R2),'-q','-a','riscv','-b','32','-m','0x8000','-e','scr.color=0','-c',f'pDj {end-start} @ {start}; q',str(FW)]
        result=subprocess.run(command,capture_output=True,timeout=25,check=False);need(result.returncode==0,'Static-r2-exit');rows=json.loads(result.stdout);pc=start;mapped=[]
        for x in rows:
            h=x['bytes'];need(x['addr']==pc and x['size']==len(bytes.fromhex(h)) and h==raw(pc,x['size']).hex() and x['type']!='ill','Independent-r2-raw-partition')
            mapped.append(dict(PC=pc,bytes=x['size'],raw_hex=h,disassembly=x['opcode']));allrows[pc]=mapped[-1];pc+=x['size']
        need(pc==end,'No-hardcut-partial-instruction')
        source_map.append(dict(name=name,originalVA=start,end_exclusive=end,bytes=end-start,sha256=sha(raw(start,end-start)),instructions=mapped,current620_storage=storage(start,end)))
    parser_rows={x['PC']:x for x in source_map[0]['instructions']};seen=set();pending=[0x888c];cfg_edges=[];indirects=[]
    while pending:
        pc=pending.pop()
        if pc in seen:continue
        need(pc in parser_rows,'Every-parser-successor-inside-complete-source-map');seen.add(pc);row=parser_rows[pc];v=int.from_bytes(bytes.fromhex(row['raw_hex']),'little');d=helper.direct(pc,row['bytes'],v);j=helper.indirect(pc,row['bytes'],v)
        if d:
            call=(d[0]==17 and (v>>7)&31!=0)or(d[0]==45 and v&0xe003==0x2001)
            targets=[pc+row['bytes']] if call else [d[1],pc+row['bytes']] if d[0]in(16,44) else[d[1]]
            cfg_edges.append(dict(PC=pc,kind='call'if call else'branch'if d[0]in(16,44)else'jump',encoded_target=d[1],local_successors=targets))
        elif j:
            indirects.append(j);targets=[pc+row['bytes']]if j['kind']=='indirect-call'else[]
        else:targets=[pc+row['bytes']]
        pending.extend(targets)
    need(seen==set(parser_rows),'All458-parser-bytes-reachable-without-first-RET-cutoff')
    parser_cfg=dict(entry=0x888c,bytes=458,instruction_starts=len(seen),direct_edges=cfg_edges,indirect_transfers=indirects,all_local_successors_checked=True,arbitrary_indirect_domains_closed=False)
    def route(cmd):
        if cmd==85:return True
        if cmd>85:return cmd==87
        if cmd==69:return True
        if cmd<69:return False
        return ((cmd-82)&255)<=1
    accepted=[c for c in range(256) if route(c)];need(accepted==[69,82,83,85,87],'Raw-branch-derived-byte-command-domain')
    tables=[]
    for name,base,n,hi,lo,guard,src,loadpc,addpc,jump,domain in [('dispatch126E6',0x1a58c,7,0x126b8,0x126bc,0x126b4,0x126a8,0x126c4,0x126dc,0x126e6,'(LBU(input)-1)&255 <= 6'),('dispatch1452C',0x1a6a4,5,0x1451c,0x14520,0x14518,0x14512,0x14528,0x1452a,0x1452c,'LBU(payload) <= 4')]:
        need(pair(hi,lo)==base,'Raw-dispatch-table-base')
        branch(guard,14,15,6,0x128fc if n==7 else 0x14098)
        i(src,3,15,11 if n==7 else 8,4,0);need(raw(loadpc,2).hex()=='9c43' and raw(addpc,2).hex()=='ba97' and raw(jump,2).hex()=='8287','Raw-word-load-add-tablebase-JR')
        if n==7:
            exact(0x126ac,'1947');exact(0x126ae,'fd17');i(0x126b0,0x13,15,15,7,255);exact(0x126c0,'8a07');indices=sorted({(x-1)&255 for x in range(256) if ((x-1)&255)<=6})
        else:exact(0x14516,'1147');exact(0x14524,'8a07');indices=[x for x in range(256) if x<=4]
        need(indices==list(range(n)),'Guard-derived-complete-finite-index-domain')
        vals=struct.unpack('<'+'I'*n,raw(base,n*4));entries=[]
        for index,v in enumerate(vals):
            prejr=(base+signed(v,32))&0xffffffff;target=prejr&0xfffffffe;need(prejr==target,'Every-original-table-preJR-address-even')
            targetraw=raw(target,4 if int.from_bytes(raw(target,2),'little')&3==3 else 2)
            result=subprocess.run([str(R2),'-q','-a','riscv','-b','32','-m','0x8000','-e','scr.color=0','-c',f'pDj {len(targetraw)} @ {target}; q',str(FW)],capture_output=True,timeout=25,check=False);t=json.loads(result.stdout);need(result.returncode==0 and len(t)==1 and t[0]['bytes']==targetraw.hex() and t[0]['type']!='ill','Fresh-table-target-original-entry-instruction-decode')
            entries.append(dict(index=index,raw_u32=v,signed_delta=signed(v,32),base_originalVA=base,raw_pre_JR_address=prejr,target=target,target_first_instruction_raw_hex=targetraw.hex(),target_first_instruction_disassembly=t[0]['opcode'],current620_storage=storage(target,target+len(targetraw)),full_case_CFG_proved_here=False))
        tables.append(dict(name=name,JR_PC=jump,guard_PC=guard,guard_domain=domain,index_domain=indices,base_originalVA=base,bytes=n*4,raw_hex=raw(base,n*4).hex(),sha256=sha(raw(base,n*4)),formula='target=(base+sign_extend_32(LW(base+4*index))) & 0xfffffffe',entries=entries,current620_storage=storage(base,base+n*4),new_ADD_SUB_RELA_proved=False,arbitrary_relocation_safe=False,full_cases_closed=False))
    # Guard-domain counterexamples are checked against the same fixed guard predicate.
    need(not (((0-1)&255)<=6) and not (((8-1)&255)<=6) and not (5<=4),'Out-of-domain-indices-rejected')
    copyproof=W/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/copy-source-proof.json';cp=json.loads(copyproof.read_bytes());need(cp['passed'] and cp['helper']['bytes']==182 and sha(raw(0x19bf0,182))==cp['helper']['sha256'],'Retained-copy-helper-proof-matches-current-original-bits')
    need(pair(0x155b0,0x155b4)==0x19dd4 and raw(0x155ae,2).hex()=='3146' and helper.direct(0x155ba,4,word(0x155ba))==(17,0x19bf0),'Actual-fixed12-copy-request')
    sdk=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
    closurepath=HERE.parent/'native/raw-closure.json';need(sha(closurepath.read_bytes())=='7913d87fcf8d180e9cc7c4d867c17a823282b72303df15ae4a7444c893949251','Frozen-producer-raw-graph-only-no-circular-native-plan')
    closure=json.loads(closurepath.read_bytes());newrows={x['va']:bytes.fromhex(x['raw_hex']) for x in closure['instructions']}
    need(len(newrows)==2422 and sum(map(len,newrows.values()))==7224,'Exact-frozen-producer-raw-snapshot')
    currentrows={}
    for name,section in r['allocations'].items():
        if section['kind']!='code':continue
        data=e.bysection[name]['data'];off=0
        while off<len(data):
            pc=section['originalVA']+off;z=4 if int.from_bytes(data[off:off+2],'little')&3==3 else 2;need(data[off:off+z]==raw(pc,z),'All-current620-code-original-raw-partition');currentrows[pc]=data[off:off+z];off+=z
    need(not(set(currentrows)&set(newrows)),'Raw-snapshot-has-no-old-code-duplication')
    for pc,z in newrows.items():need(z==raw(pc,len(z)),'Each-new-graph-instruction-original-source')
    whole={**currentrows,**newrows};direct=[];linear=[]
    for pc,z in whole.items():
        v=int.from_bytes(z,'little');d=helper.direct(pc,len(z),v);j=helper.indirect(pc,len(z),v)
        if d:direct.append(dict(sourcePC=pc,target=d[1],type=d[0]))
        call=d and((d[0]==17 and(v>>7)&31!=0)or(d[0]==45 and v&0xe003==0x2001))
        if not d and not j or d and(d[0]in(16,44)or call)or j and j['kind']=='indirect-call':linear.append(dict(sourcePC=pc,target=pc+len(z)))
    oldspec=json.loads((W/'experiments/tsl9-v4160-startup/evidence/ota-handler-integration.json').read_bytes());addresses=dict(oldspec['expected_undefined_symbols'])
    for k in ('new_providers','existing_code_views','existing_data_anchors'):addresses.update({n:x['originalVA']for n,x in r[k].items()})
    review=helper.Review(W);materialized=[dict(sourcePC=r['allocations'][z['section']]['originalVA']+z['offset'],target=review.normalize(e,z,r['allocations'],addresses))for z in e.relocations if z['type']==23]
    for z in closure['normal_PCREL_pairs']:
        if z['low_type']=='I':
            v,u=word(z['highPC']),word(z['lowPC']);value=(z['highPC']+signed(v&0xfffff000,32)+signed(u>>20,12))&0xffffffff
        else:
            v,u=word(z['highPC']),word(z['lowPC']);value=(z['highPC']+signed(v&0xfffff000,32)+signed(((u>>25)<<5)|((u>>7)&31),12))&0xffffffff
        need(value==z['target'],'Every-producer-pair-original-address-value');materialized.append(dict(sourcePC=z['highPC'],target=value))
    relative=[dict(sourcePC=r['allocations'][z['section']]['originalVA']+z['offset'],target=review.normalize(e,z,r['allocations'],addresses)) for z in e.relocations if z['type']==35]
    need(len(relative)==534,'Actual-old534-ADD32-code-target-operands')
    selfpath=W/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json';selfdata=json.loads(selfpath.read_bytes());selfedges=selfdata['current_known_ingress']['self_PC_computed_edges'];need(len(selfedges)==32,'Old32-proved-self-PC-linked-return-edges')
    finite=[dict(sourcePC=t['JR_PC'],target=z['target']) for t in tables for z in t['entries']]
    ingress=[]
    for start,end in [(0x126a0,0x126e8),(0x14512,0x1452e)]:
        incoming=[x for x in direct if start<=x['target']<end and not start<=x['sourcePC']<end];falls=[x for x in linear if start<=x['target']<end and not start<=x['sourcePC']<end];ptrs=[x for x in materialized if start<=x['target']<end]
        special=[dict(kind=k,**x)for k,items in [('actual_relative_ADD32',relative),('retained_self_PC',selfedges),('new_two_finite_tables',finite)]for x in items if start<=x['target']<end]
        bypass=[dict(kind=k,**x) for k,items in [('direct',incoming),('linear',falls),('materialized',ptrs)]for x in items if x['target']!=start]+[x for x in special if x['target']!=start]
        need(not bypass,'No-current-known-guard-interior-bypass')
        ingress.append(dict(guard_entry=start,end_exclusive=end,direct_entries=incoming,linear_entries=falls,materialized_entries=ptrs,known_computed_entries=special,known_interior_guard_bypasses=bypass,arbitrary_indirect_alias_or_writer_entry_closed=False))
    for table in tables:
        for entry in table['entries']:
            target=entry['target'];need(target in newrows and newrows[target].hex()==entry['target_first_instruction_raw_hex'],'Each-finite-target-is-real-instruction-boundary-in-pinned-full-producer-map');entry['producer_raw_instruction_boundary']=True
    ingressproof=dict(current620_object_sha256=sha(e.raw),producer_raw_graph=str(closurepath),producer_raw_graph_sha256=sha(closurepath.read_bytes()),current_code_instructions=len(currentrows),new_code_instructions=len(newrows),old_relative_targets_checked=len(relative),retained_self_PC_edges_checked=len(selfedges),new_finite_targets_checked=len(finite),retained_self_PC_proof=dict(path=str(selfpath),sha256=sha(selfpath.read_bytes())),guards=ingress,scope='Current620 code plus frozen7224B raw producer graph; no arbitrary-indirect/global-alias claim')
    fields=[dict(name=n,GP_offset=o,address=0x20004000+o,width=z) for n,o,z in [('count',138,2),('payload_length',142,2),('state',156,1),('last_time',160,4),('command',164,1),('sum',165,1)]]
    return dict(schema='ID2966-GATT-ingress-static-protocol-proof-v1',passed=True,source=dict(path=str(FW),sha256=sha(b),bytes=len(b),model_base=BASE),current620=dict(receipt=str(RECEIPT),receipt_sha256=sha(RECEIPT.read_bytes()),actual_object=str(e.path),actual_object_sha256=sha(e.raw),numeric_witness_sha256=sha(witness.raw),allocation_sections=620),r2=dict(path=str(R2),sha256=sha(R2.read_bytes()),use='pDj static disassembly only; no ESIL or execution'),reader=dict(path=str(PARSER),sha256=sha(PARSER.read_bytes())),sdk_candidate=dict(path=str(sdk),sha256=sha(sdk.read_bytes()),match=['gattAttrType_t uint8 len / RV32 pointer+4','gattAttribute_t permissions+8 / handle+10','candidate write callback args connHandle,attr,value,len,offset,method','candidate CCC helper BLE_LIB_JT(68)=nominal400144'],target_ABI_proved=False),critical_raw_checks=checked,source_map=source_map,parser_CFG=parser_cfg,contract=dict(entry=dict(PC=0x888c,registers={'a0':'current context value; saved for router','a1':'attribute-like pointer; raw dereferences require valid readable memory','a2':'chunk source pointer','a3':'raw full RV32 length; ordinary finite model requires 0..65535','a4':'not checked on ordinary parser path; forwarded to CCC tail','a5':'ordinary unused; replaced by1 for CCC tail'},resident_calls_this_callback_proved=False),early_guards=[dict(PC=0x8894,condition='LBU(attr+8)&32 != 0',effect='return a0=8; no parser/time update'),dict(PC=0x889e,condition='LBU(attr+0) != 2',effect='return a0=0; no parser/time update'),dict(PC=0x88ba,condition='LHU(LW(attr+4)) == 0x2902',effect='tail *(nominal400144); original a0..a4, a5=1; provider return/effects unknown'),dict(PC=0x88d4,condition='LHU(LW(attr+4)) != LHU(LW(gp+36))',effect='return0'),dict(PC=0x88e0,condition='LHU(attr+10) != LHU(gp+42)',effect='return0')],time=dict(call_PC=0x8906,wrapper=0x81b0,slot_address=0x4007c,formula='now=(low32(slot_return*10))>>4',time_unit_unknown=True,timeout_condition='u32(now-LW(gp+160)) > 299',on_timeout='SB0(gp+156) only',always_after_ordinary_guard='SW(now,gp+160), including zero-length chunk',provider_effects_unknown=True,raw_slot_inputs='a0=context,a1=attr,a2=chunk,a3=length,a4=matched handle; no resident prototype proved'),fields=fields,payload_buffer=dict(address=0x2000b9d8,capacity_guard=1040,last_byte_address=0x2000bde7,allocated_in_RAM_carrier=True),state_machine=[dict(state=0,input='0x55',success='state=1',failure='state=0; discard byte'),dict(state=1,input='0x7F',success='state=2; sum=0',failure='state=0; discard byte'),dict(state=2,input='command',success='state=3; command=byte; sum+=byte mod256'),dict(state=3,input='length_hi',success='state=4; length=byte<<8; sum+=byte mod256'),dict(state=4,input='length_lo',success='count=0; length|=byte; length0=>state6,1..1040=>state5,>1040=>state0; all paths then sum+=byte mod256'),dict(state=5,input='payload byte',success='oldcount<=1039: count=u16(oldcount+1); buffer[oldcount]=byte; if count>=live length state=6; then sum+=byte mod256',failure='oldcount>1039: state0; no store or sum update'),dict(state=6,input='checksum',success='if byte==live sum, call router(context,command,buffer,live length); then state0 regardless router return',failure='state0; no router'),dict(state='other',input='any byte',success='state0; discard byte')],checksum=dict(formula='u8(command + length_hi + length_lo + each accepted payload byte)',excluded=['55','7F','received checksum'],comparison_PC=0x8a32),fragmentation=dict(cross_call_state_retained=True,single_shared_GP_state=True,context_saved_in_persistent_state=False,uses_checksum_chunk_context=True,multiple_frames_in_one_chunk=True,invalid_byte_reprocessed=False,only_state_cleared_on_failure=True,other_fields_and_payload_not_zeroed=True,offset_arg_not_used_for_reassembly=True,no_concurrency_or_alias_invariant_proved=True),router=dict(entry=0x14056,scope_end_exclusive=0x140ba,scope='OTA-command selection slice only; other command bodies remain outgoing obligations',byte_commands=accepted,dispatch_PC=0x14094,target=0x9c4a,args='a0=context,a1=command,a2=buffer,a3=live u16 length',return_effect='router preserves handler a0 result on OTA path; parser ignores it, writes state0, eventually returns0'),return_and_partial_effects=['Ordinary matched path returns0 after processing; no frame-level success status.','CCC tail returns unknown provider result.','UID/OTA/ROM/TX effects are outside this ingress proof.','Callback/clock/router can mutate live numeric RAM; caller-saved and memory side effects cannot be replaced by a pure frame abstraction.'],finite_loop_condition='for normal entry a3<=65535, raw low16(index)<a3 visits exactly 0..a3-1; a3>65535 has no finite bound proved and must not be silently narrowed'),finite_dispatches=tables,known_guard_ingress=ingressproof,copy_request=dict(source=0x19dd4,length=12,destination='SP+4',call_PC=0x155ba,helper=0x19bf0,helper_bytes=182,retained_proof_sha256=sha(copyproof.read_bytes()),source_raw_hex=raw(0x19dd4,12).hex(),source_sha256=sha(raw(0x19dd4,12)),current620_storage=storage(0x19dd4,0x19de0),bounded_read_under_conditions='Under a valid nonwrapping RAM destination and ordinary helper entry: aligned destination uses3 LW at source+0,+4,+8; other destination residues use12 LBU. No source overread needed for this N12.',original_stack_validity_or_C_object_extent_proved=False),limits=['Original numeric model only; no resident entry/ABI, hardware, physical RAM, timing units, concurrency or arbitrary aliases proved.','The two finite tables prove source words/guards/targets, not full case closure or new relocations.','Existing literal carrier is not silently retyped into a relocated table; any future ADD/SUB semantics require explicit separate integration proof.'],target_executed=False,CPU_stepper=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();need(a.write!=a.check,'Choose-mode')
    if a.write:need(not(HERE/'seal.json').exists(),'Do-not-write-sealed-scope')
    r=mainproof();data=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
    if a.write:(HERE/'contract.json').write_bytes(data)
    else:need((HERE/'contract.json').read_bytes()==data,'Readonly-byte-exact-contract')
    print(json.dumps(dict(passed=True,readonly_byte_exact=a.check,contract_sha256=sha(data),source_map_bytes=sum(x['bytes'] for x in r['source_map']),dispatch_entries=sum(len(x['entries']) for x in r['finite_dispatches']))))
if __name__=='__main__':main()
