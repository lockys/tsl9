"""Typed data-anchor gates; raw finite-domain/known-ingress recomputation, host only."""
def anchor_sx(x,n):return x-(1<<n) if x&(1<<(n-1)) else x

def anchor_flow(raw,pc):
    h=struct.unpack_from('<H',raw,pc-0x8000)[0];width=4 if h&3==3 else 2;w=int.from_bytes(raw[pc-0x8000:pc-0x8000+width],'little');d=direct_target(pc,width,w)
    if d:
        typ,target=d
        if typ in (16,44):return width,'conditional_branch',[target,pc+width],None
        link=((w>>7)&31) if width==4 else (1 if h>>13==1 else 0)
        if link:return width,'direct_call',[pc+width],dict(target=target,link_register=link,return_address=pc+width)
        return width,'direct_jump',[target],None
    if width==2 and h&0xe07f==0x8002:
        r=h>>7&31
        if h>>12&1:return width,'indirect_call',[pc+width],dict(register=r,link_register=1,return_address=pc+width)
        return width,('return' if r==1 else 'indirect_tail'),[],None
    if width==4 and w&127==0x67:
        rd=w>>7&31;rs=w>>15&31
        if rd:return width,'indirect_call',[pc+width],dict(register=rs,link_register=rd,return_address=pc+width)
        return width,('return' if rs==1 and anchor_sx(w>>20,12)==0 else 'indirect_tail'),[],None
    if w==0x30200073:return width,'mret',[],None
    return width,'linear',[pc+width],None

def anchor_consumer_core(raw):
    get=lambda p,n:raw[p-0x8000:p-0x8000+n];word=lambda p:struct.unpack_from('<I',raw,p-0x8000)[0]
    z=word(0xf9f2);need(z&0x707f==0x4003 and z>>7&31==14 and z>>15&31==15 and anchor_sx(z>>20,12)==0,'Anchor input is actual unsigned byte load')
    z=struct.unpack_from('<H',raw,0xf9f6-0x8000)[0];need(z&3==1 and z>>13==4 and z>>10&3==2 and 8+(z>>7&7)==14,'Actual ANDI register')
    mask=anchor_sx((z>>12&1)<<5|(z>>2&31),6);need(mask==7,'Actual raw mask7, no index8')
    z=struct.unpack_from('<H',raw,0xf9f8-0x8000)[0];need(z>>13==6 and 8+(z>>7&7)==14 and anchor_flow(raw,0xf9f8)[:3]==(2,'conditional_branch',[0xfa22,0xf9fa]),'Actual zero exit excludes index0')
    hi,lo=struct.unpack_from('<II',raw,0xf9fa-0x8000);need(hi&127==0x17 and hi>>7&31==13 and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==13,'Original base AUIPC own ADDI')
    base=(0xf9fa+anchor_sx(hi&0xfffff000,32)+anchor_sx(lo>>20,12))&0xffffffff;need(base==0x1ab58,'Exact original anchor base')
    need(get(0xfa02,2).hex()=='3697','Unscaled C.ADD a4,a3')
    z=word(0xfa04);need(z&0x707f==0x4003 and z>>7&31==15 and z>>15&31==14 and anchor_sx(z>>20,12)==0,'Actual LBU width1 at base plus index')
    expected={0xf9ec:'93874105',0xf9f0:'9c43',0xf9f2:'03c70700',0xf9f6:'1d8b',0xf9f8:'0dc7',0xf9fa:'97b60000',0xf9fe:'9386e615',0xfa02:'3697',0xfa04:'83470700'}
    need(all(get(pc,len(hx)//2).hex()==hx for pc,hx in expected.items()),'Critical raw operands exact')
    nodes={};pending=[0xf9ec]
    while pending:
        pc=pending.pop()
        if pc in nodes:continue
        need(0xf9ec<=pc<0xfa24,'Local bounded consumer CFG');width,kind,edges,call=anchor_flow(raw,pc);nodes[pc]=dict(PC=pc,bytes=width,raw_hex=get(pc,width).hex(),flow=kind,successors=edges,call=call)
        if kind=='direct_jump':need(edges==[0x13d48],'Only captured local tail')
        else:pending.extend(edges)
    pred={pc:set()for pc in nodes}
    for pc,n in nodes.items():
        for target in n['successors']:
            if target in pred:pred[target].add(pc)
    dom={pc:({0xf9ec}if pc==0xf9ec else set(nodes))for pc in nodes};changed=True
    while changed:
        changed=False
        for pc in nodes:
            if pc==0xf9ec:continue
            need(bool(pred[pc]),'Actual consumer node reachable');d={pc}|set.intersection(*(dom[p]for p in pred[pc]))
            if d!=dom[pc]:dom[pc]=d;changed=True
    need({0xf9f2,0xf9f6,0xf9f8,0xf9fa,0xf9fe,0xfa02}<=dom[0xfa04],'Mask/guard/base dominate actual read')
    domain=sorted({x&mask for x in range(256)if x&mask});need(domain==list(range(1,8)),'Derived byte index domain1..7')
    return dict(base=base,domain=domain,CFG=[nodes[p]for p in sorted(nodes)],dominators=sorted(dom[0xfa04]),nodes=set(nodes))

def anchor_norm(elf,row,allocations,addresses):
    sym=elf.symbols[row['symbol_index']]
    if sym['index']==0:base=addresses[sym['name']] if sym['name'] else 0
    elif sym['index']==0xfff1:base=sym['value']
    else:base=allocations[elf.sections[sym['index']]['name']]['originalVA']+sym['value']
    return (base+row['addend'])&0xffffffff

def anchor_check_known_ingress(rows,nodes):
    unsafe={p for p in nodes if 0xf9f8<=p<=0xfa04}
    need(not any(r['target']in unsafe for r in rows),'No known external guard bypass')

def anchor_validate_proof(proof,v,raw,baseline,base_obj,base_witness,new_sections):
    need(proof['schema']=='ID2966-existing-data-anchor-1AB58-bounded-consumer-contract-v1','Explicit typed data-anchor consumer schema')
    need(proof['source']['sha256']==sha(raw) and not proof['blocking_findings'],'Proof source identity and no blocking findings')
    need(v['name']=='__tsl9v4160_address_1ab58' and v['role']=='existing_RO_section_end_address_anchor_no_storage_or_original_object_claim','Narrow reviewed anchor identity/role')
    need((v['section'],v['originalVA'],v['offset'],v['elf_type'],v['size'])==('.rodata.tsl9v4160.readonly_view_1ab50',0x1ab58,8,0,0),'Exact RO section-end NOTYPE0 anchor')
    alloc=baseline['allocations'];need(len(alloc)==549 and len(base_obj.relocations)==6302 and len(baseline['modes']['c']['undefined_symbols'])==61,'Current reviewed baseline scope')
    core=anchor_consumer_core(raw);local=proof['local_consumer']
    need((local['entry'],local['end_exclusive'],local['mask_PC'],local['mask'],local['zero_guard_PC'],local['zero_exit'],local['base_materialization_PC'],local['ADD_PC'],local['read_PC'],local['read_width'],local['scale'])==(0xf9ec,0xfa24,0xf9f6,7,0xf9f8,0xfa22,0xf9fa,0xfa02,0xfa04,1,1),'Proof critical raw fields')
    need(local['index_domain']==core['domain'] and local['effective_addresses']==[0x1ab58+i for i in core['domain']] and local['CFG']==core['CFG'] and local['read_dominators']==core['dominators'],'Recomputed CFG/domain/dominators, not passed boolean')
    need(anchor_symbol_record(base_obj,v['name'])['other']==0,'Original canonical NOTYPE visibility unchanged')
    old=alloc[v['section']];section=base_obj.byname[v['section']];carrier=base_obj.symbol['__tsl9v4160_readonly_view_1ab50'];view=base_obj.symbol['__tsl9v4160_address_1ab50'];canonical=base_obj.symbol[v['name']]
    need((old['originalVA'],old['bytes'],section['type'],section['flags'],section['size'])==(0x1ab50,8,1,2,8),'Actual old RO8 carrier')
    need(section['data']==raw[0x1ab50-0x8000:0x1ab58-0x8000] and sha(section['data'])==old['sha256']==proof['old_carrier']['sha256'],'Old RO8 source bytes exact')
    need((carrier['index'],carrier['bind'],carrier['type'],carrier['size'],carrier['value'])==(section['index'],1,1,8,0) and (view['index'],view['type'],view['size'],view['value'])==(section['index'],0,0,0),'Original OBJECT8 and NOTYPE view remain real')
    need((canonical['index'],canonical['bind'],canonical['type'],canonical['size'],canonical['value'])==(0,1,0,0,0) and base_witness.symbol[v['name']]['value']==0x1ab58,'Only original true UND NOTYPE is resolved')
    a=proof['data_anchor_contract'];need((a['address_symbol'],a['originalVA'],a['section'],a['section_originalVA'],a['section_offset'],a['expected_symbol_type'],a['expected_binding'],a['expected_size'],a['own_storage_bytes'])==(v['name'],0x1ab58,v['section'],0x1ab50,8,0,1,0,0),'Proof anchor representation fields')
    need(a['known_read_offsets']==core['domain'] and a['forbidden_offsets']==[0,8] and a['read_width']==1 and not a['byte0_storage_proved'] and not a['original_C_same_object_proved'],'No byte0 or original same-object inference')
    frag=proof['observed_fragment'];need((frag['originalVA'],frag['end_exclusive'],frag['bytes'],frag['ELF_type_required'],frag['flags_required'],frag['OBJECT_size_required'])==(0x1ab59,0x1ab60,7,1,2,7),'Only observed7B fragment')
    need(frag['raw_hex']==raw[0x1ab59-0x8000:0x1ab60-0x8000].hex() and frag['sha256']==sha(bytes.fromhex(frag['raw_hex'])) and a['required_observed_fragment']==frag,'Actual observed7B original bytes')
    need(v['fragment_section']in new_sections,'Anchor has actual new fragment carrier');new=new_sections[v['fragment_section']]
    need((new['originalVA'],new['bytes'],new['kind'],new['sha256'])==(0x1ab59,7,'RO',frag['sha256']),'Fragment exact position/size/hash; no byte0')
    need(not any(s['kind']!='RAM' and s['originalVA']<=0x1ab58<s['originalVA']+s['bytes']for s in list(alloc.values())+list(new_sections.values())),'Byte0 gap has no section allocation')
    addresses={n:base_witness.symbol[n]['value']for n in baseline['modes']['c']['undefined_symbols']};norm=lambda r:anchor_norm(base_obj,r,alloc,addresses)
    canonical_refs=[r for r in base_obj.relocations if r['target']==v['name']];need(len(canonical_refs)==1,'All actual canonical references accounted for');hi=canonical_refs[0]
    need((hi['type'],hi['addend'],alloc[hi['section']]['originalVA']+hi['offset'])==(23,0,0xf9fa),'Actual consumer HI23 retained')
    lows=[r for r in base_obj.relocations if r['section']==hi['section']and r['offset']==hi['offset']+4];need(len(lows)==1 and lows[0]['type']==24 and lows[0]['addend']==0,'Actual own LOW24 retained');low=lows[0];anchor=base_obj.symbols[low['symbol_index']]
    need(anchor['index']==base_obj.byname[hi['section']]['index'] and anchor['value']==hi['offset'] and norm(hi)==0x1ab58 and norm(low)==0xf9fa,'Actual own-HIGH anchor semantics')
    refs=proof['actual_canonical_references'];need(len(refs)==1 and all(refs[0]['HI'][k]==hi[k] and refs[0]['LOW'][k]==low[k]for k in ('section','offset','type','target','addend')) and refs[0]['raw_pair_hex']==raw[0xf9fa-0x8000:0xfa02-0x8000].hex(),'Proof actual canonical HI/LOW ledger complete')
    numeric=[r for r in base_obj.relocations if norm(r)==0x1ab58];listed=proof['all_actual_numeric_base_references'];need(len(numeric)==len(listed)==1 and all(numeric[0][k]==listed[0][k]for k in ('section','offset','type','target','addend')),'All numeric-base references complete, no missing RELA')
    control_in=[];noncontrol_in=[]
    for r in base_obj.relocations:
        target=norm(r);pc=alloc[r['section']]['originalVA']+r['offset']
        if 0xf9ec<=target<0xfa24:
            row=dict(sourcePC=pc,target=target,type=r['type'])
            if r['type']in (16,17,44,45):
                width=4 if struct.unpack_from('<H',raw,pc-0x8000)[0]&3==3 else 2;bits=int.from_bytes(raw[pc-0x8000:pc-0x8000+width],'little');need(direct_target(pc,width,bits)==(r['type'],target),'Actual incoming control RELA agrees with original raw target');control_in.append(row)
            else:noncontrol_in.append(row)
    outside_control=[r for r in control_in if not 0xf9ec<=r['sourcePC']<0xfa24];need(outside_control==[dict(sourcePC=0xd022,target=0xf9ec,type=17)],'Actual known control ingress complete and guarded')
    need(all(r['type']==24 and r['target']==0xf9fa for r in noncontrol_in),'Only own-HI anchors are non-control references into consumer')
    anchor_check_known_ingress(outside_control,core['nodes'])
    direct=[];fall=[]
    for name,s in alloc.items():
        if s['kind']!='code':continue
        need(base_obj.byname[name]['data']==raw[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']],'Actual captured old code matches source for ingress scan');pc=s['originalVA'];end=pc+s['bytes']
        while pc<end:
            width,kind,edges,call=anchor_flow(raw,pc);targets=(edges if kind=='direct_jump'else edges[:1]if kind=='conditional_branch'else[])+([call['target']]if call and 'target'in call else[])
            for target in targets:
                if 0xf9ec<=target<0xfa24 and not 0xf9ec<=pc<0xfa24:direct.append(dict(sourcePC=pc,target=target,raw_hex=raw[pc-0x8000:pc-0x8000+width].hex(),flow=kind))
            if kind=='linear'and pc+width in core['nodes']and not 0xf9ec<=pc<0xfa24:fall.append(dict(sourcePC=pc,target=pc+width))
            pc+=width
        need(pc==end,'Captured ingress code has complete instructions')
    ingress=proof['current_known_ingress'];need(direct==ingress['raw_direct_instruction_scan_external_edges'] and fall==ingress['external_linear_fallthrough'] and len(direct)==1 and direct[0]['sourcePC']==0xd022 and direct[0]['target']==0xf9ec and not fall,'Recomputed all captured direct/linear ingress')
    anchor_check_known_ingress(direct,core['nodes'])
    plus=[r for r in base_obj.relocations if r['type']==35];minus=[r for r in base_obj.relocations if r['type']==39];need(len(plus)==len(minus)==len(ingress['relative_entries'])==534,'Every known relative32 entry retained')
    actual_relative=[]
    for r in plus:
        subs=[q for q in minus if q['section']==r['section']and q['offset']==r['offset']];need(len(subs)==1,'One actual relative32 SUB per ADD');base=norm(subs[0]);target=norm(r);word=struct.unpack_from('<I',raw,alloc[r['section']]['originalVA']+r['offset']-0x8000)[0];need((target-base)&0xffffffff==word,'Actual relative32 source delta');actual_relative.append(dict(section=r['section'],offset=r['offset'],raw_u32=word,raw_pre_JR_address=target,cleared_target=target&0xfffffffe,base=base,guard_bypass=False))
    key=lambda x:(x['section'],x['offset']);need(sorted(actual_relative,key=key)==sorted(ingress['relative_entries'],key=key),'All534 actual relative entry source/target ledger exact');anchor_check_known_ingress([dict(target=x['cleared_target'])for x in actual_relative],core['nodes'])
    selfedges=[dict(source=0x8556,target=0x855a+4*i,constraint='u32(a2)=='+str(15-i))for i in range(16)]+[dict(source=0x85b6,target=0x855a+4*i,constraint='u32(a5)=='+str(i+1))for i in range(15)]
    # Use numeric edge set after validating self-HIGH/JALR raw operands; proof carries original constraint text.
    need(raw[0x8550-0x8000:0x8554-0x8000].hex()=='97020000' and raw[0x85ae-0x8000:0x85b2-0x8000].hex()=='97020000','Known self-PC HIGH anchors original')
    need(ingress['self_PC_proof']['sha256']=='652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9','Previously sealed finite dispatch source certificate')
    need(raw[0x8556-0x8000:0x855a-0x8000].hex()=='6780a600' and raw[0x85b6-0x8000:0x85ba-0x8000].hex()=='e78086fa' and raw[0x8596-0x8000:0x8598-0x8000].hex()=='8280','Actual known self-PC JR/JALR/RET operands')
    computed={(0x8556,0x855a+4*i)for i in range(16)}|{(0x85b6,0x855a+4*i)for i in range(15)}|{(0x8596,0x85ba)}
    need({(x['source'],x['target'])for x in ingress['self_PC_computed_edges']}==computed and len(ingress['self_PC_computed_edges'])==32 and ingress['self_PC_computed_source_sites']==[0x8556,0x85b6],'All known finite self-PC edges complete');anchor_check_known_ingress([dict(target=t)for _,t in computed],core['nodes']);need(not ingress['known_guard_bypass'],'No reported known bypass')
    expected_kills={0x13d48:'4111',0x13d4a:'06c6',0x135e6:'4167',0x135e8:'9796ff1f',0xd026:'2244',0xd028:'b240',0xd02a:'4101',0x13c4e:'4167',0x13c50:'9796ff1f'}
    need(all(raw[p-0x8000:p-0x8000+len(hx)//2].hex()==hx for p,hx in expected_kills.items()),'Live pointer sink register kills before dereference, no ABI clobber assumption')
    need(anchor_flow(raw,0xfa1e)[2]==[0x13d48] and anchor_flow(raw,0x13d4c)[3]['target']==0x135e6 and anchor_flow(raw,0xd022)[3]['target']==0xf9ec and anchor_flow(raw,0xd02c)[2]==[0x13c4e],'Known tail/call/return continuation sink chain')
    sinks=proof['pointer_liveness_sinks'];need((sinks['tail_from_consumer']['sourcePC'],sinks['tail_from_consumer']['target'],sinks['tail_from_consumer']['first_direct_call_PC'],sinks['tail_from_consumer']['first_direct_call_target'],sinks['tail_from_consumer']['callee_kills_effective_pointer_PC'],sinks['tail_from_consumer']['callee_kills_base_PC'])==(0xfa1e,0x13d48,0x13d4c,0x135e6,0x135e6,0x135e8),'Tail sink fields bind original kills')
    need((sinks['return_from_consumer']['return_PC'],sinks['return_from_consumer']['only_known_direct_caller_PC'],sinks['return_from_consumer']['tail_PC'],sinks['return_from_consumer']['tail_target'],sinks['return_from_consumer']['kills_effective_pointer_PC'],sinks['return_from_consumer']['kills_base_PC'])==(0xfa22,0xd022,0xd02c,0x13c4e,0x13c4e,0x13c50),'Return sink fields bind original kills')
    need(not sinks['known_unbounded_callee_receives_live_base_without_prior_kill'] and not sinks['arbitrary_dynamic_callers_or_register_aliases_excluded'],'Current known bounded sinks only, arbitrary lifetime remains unknown')
    return dict(raw_domain=core['domain'],read_width=1,canonical_HI_refs=1,own_LOW_refs=1,actual_relative_entries=534,computed_edges=32,unknown_dynamic_callers_excluded=False)

def anchor_check_fragment(elf,plan):
    if not plan.get('existing_data_anchors'):return
    need(len(plan['sections'])==len(plan['defined_symbols'])==1 and not plan['relocations'] and not plan['expected_undefined_symbols'],'Data anchor module has only one dependency-free observed carrier')
    s=plan['sections'][0];need((s['originalVA'],s['bytes'],s['kind'],s['alignment'])==(0x1ab59,7,'RO',1),'Observed fragment excludes base byte0 and offset8')
    actual=elf.byname[s['name']];need((actual['type'],actual['flags'],actual['size'],actual['alignment'])==(1,2,7,1),'Actual observed RO7 type/flags/size/alignment')
    symbol=plan['defined_symbols'][0];need((symbol['originalVA'],symbol['elf_type'],symbol['size'])==(0x1ab59,1,7),'Observed carrier is actual OBJECT7 only')
    need(elf.symbol[symbol['name']]['bind']==1 and anchor_symbol_record(elf,symbol['name'])['other']==0,'Observed OBJECT default exported visibility')

def anchor_symbol_record(elf,name):
    found=[]
    for table in elf.sections:
        if table['type']!=2:continue
        strings=elf.sections[table['link']]['data']
        for offset in range(0,table['size'],16):
            start=struct.unpack_from('<I',table['data'],offset)[0]
            if strings[start:strings.index(0,start)].decode('ascii')==name:found.append(table['offset']+offset)
    need(len(found)==1,'Unique actual raw SYMTAB identity '+name);at=found[0]
    return dict(file_offset=at,other=elf.raw[at+13],info=elf.raw[at+12],value=struct.unpack_from('<I',elf.raw,at+4)[0],size=struct.unpack_from('<I',elf.raw,at+8)[0],shndx=struct.unpack_from('<H',elf.raw,at+14)[0])

def anchor_check_fields(elf,anchors,allocations,linked=False):
    for name,v in anchors.items():
        symbol=elf.symbol[name];section=elf.byname[v['section']];old=allocations[v['section']]
        need(anchor_symbol_record(elf,name)['other']==0,'Actual data-anchor default visibility st_other0')
        need(symbol['index']==section['index'] and symbol['bind']==1 and symbol['type']==0 and symbol['size']==0,'Actual data anchor is GLOBAL NOTYPE0 in exact old RO, never ABS/FUNC/OBJECT')
        need(section['type']==1 and section['flags']==2 and section['size']==old['bytes']==8,'Anchor does not change or replace old RO8 storage')
        need(symbol['value']==(v['originalVA']if linked else v['offset']) and v['offset']==8,'Exact section-end data anchor value')

        frag=elf.byname[v['fragment_section']];storage=allocations[v['fragment_section']]
        need((frag['type'],frag['flags'],frag['size'],frag['alignment'])==(1,2,7,1) and sha(frag['data'])==storage['sha256'],'Fresh actual observed fragment remains exact RO7')
        if linked:
            need(frag['address']==storage['originalVA']==0x1ab59,'Fresh observed fragment exact original position, never base byte0')
            need(not any(s['flags']&2 and s['address']<=0x1ab58<s['address']+s['size']for s in elf.sections),'No actual witness section covers base byte0; LOAD padding is separate')
        carrier=elf.symbol['__tsl9v4160_readonly_view_1ab50'];view=elf.symbol['__tsl9v4160_address_1ab50'];base=old['originalVA']if linked else 0
        need((carrier['index'],carrier['bind'],carrier['type'],carrier['size'],carrier['value'])==(section['index'],1,1,8,base),'Fresh actual old OBJECT8 unchanged')
        need((view['index'],view['bind'],view['type'],view['size'],view['value'])==(section['index'],1,0,0,base),'Fresh actual old NOTYPE view unchanged')
        need(anchor_symbol_record(elf,carrier['name'])['other']==anchor_symbol_record(elf,view['name'])['other']==0,'Fresh old carrier visibility unchanged')

def anchor_actual_countercases(elf,anchors,allocations,folder,linked=False):
    out=[]
    for name,v in anchors.items():
        record=anchor_symbol_record(elf,name);at=record['file_offset'];wrong=next(n for n,s in allocations.items()if s['kind']=='RO'and n!=v['section']and s['originalVA']<v['originalVA']);wrong_section=elf.byname[wrong]['index']
        cases=['ABS_same_numeric','wrong_section_same_numeric','offset7','offset9','TYPE_FUNC','TYPE_OBJECT','nonzero_size','wrong_visibility'] if not linked else ['wrong_section_same_numeric','wrong_visibility']
        for tag in cases:
            bad=bytearray(elf.raw)
            if tag=='ABS_same_numeric':struct.pack_into('<I',bad,at+4,v['originalVA']);struct.pack_into('<H',bad,at+14,0xfff1)
            elif tag=='wrong_section_same_numeric':struct.pack_into('<I',bad,at+4,v['originalVA']if linked else v['originalVA']-allocations[wrong]['originalVA']);struct.pack_into('<H',bad,at+14,wrong_section)
            elif tag.startswith('offset'):struct.pack_into('<I',bad,at+4,(v['originalVA']-8 if linked else 0)+int(tag[6:]))
            elif tag.startswith('TYPE_'):bad[at+12]=(bad[at+12]&0xf0)|(2 if tag=='TYPE_FUNC'else 1)
            elif tag=='nonzero_size':struct.pack_into('<I',bad,at+8,1)
            else:bad[at+13]=2
            path=folder/('COUNTERCASE-data-anchor-'+('witness-'if linked else'')+tag+'.elf');path.write_bytes(bad);fixture=ELF(path);rejected=False;reason=''
            try:anchor_check_fields(fixture,anchors,allocations,linked)
            except AssertionError as error:rejected=True;reason=str(error)
            need(rejected,'Same typed anchor gate rejects actual '+tag)
            out.append(dict(kind=tag,path=str(path),sha256=sha(path.read_bytes()),linked=linked,rejected=True,reason=reason,original_symbol=elf.symbol[name],mutated_symbol=fixture.symbol[name],original_raw_symbol=record,mutated_raw_symbol=anchor_symbol_record(fixture,name)))
    return out

def anchor_check_inherited_relative(elf,allocations,normalized,count):
    rows=[r for r in elf.relocations if r['type']in (35,39)];need(len(rows)==2*count,'All inherited relative32 records retained')
    for r in rows:
        sym=elf.symbols[r['symbol_index']];need(sym['index']not in (0,0xfff1),'Inherited relative operand still has actual section provider')
        section=elf.sections[sym['index']]['name'];storage=allocations[section]
        if r['type']==35:need(storage['kind']=='code'and 0<=sym['value']+r['addend']<storage['bytes'],'Inherited ADD target stays in real code')
        else:need(section==r['section']and storage['kind']=='RO'and normalized(elf,r)==storage['originalVA'],'Inherited SUB stays at real owning table base')
