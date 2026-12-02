"""Independent actual conditional-dispatcher review; --check never writes."""
import argparse, importlib.util, json, re, struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
prep=module('conditional_preparation',HERE/'prepare.py');guard=module('inherited_guard_checker',HERE/'inherited_guard_audit.py')
need,sha=prep.need,prep.sha;helper=prep.helper
SCOPE=Path('apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21')
ROOT_ID='data-anchor-extension-a137702d5f1041ec919699a600e75a60';ROOT_SHA='b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515'
NATIVE_ID='233af79e49174195bd75b99ae67e4f3c';NATIVE_SHA='2f3e974cd4e5c997c929acfbe39ea7b2b8ebb824529e818850af2d26e798f8f2'
PINS=['029eb3e204265de59ec1d8aa0459e4b079467d45262a477d8b06a699045c587c','1682e8e955cb3b06172649c3d24209782d5491b893f505b713d83505c25e2cc7','f750dfc421ba9bd3f9333121327d1c8e4c9f5a22db2430c9992da4f93a1b6bb1','b4b3583cfd319c53ab78ee9331c08606c5acfb146cf4d65ae89e7d1363b667c5']
OPAQUE=[0x901a,0xb0d0,0x11442,0x119c8,0x17476,0x174ee,0x1979a,0x197be,0x197f0,0x1995c,0x19de0,0x19dec,0x19dfc,0x1a0d8,0x1a69c,0x1ab1c]


def decode(pc,raw):
    """Static operand decoder for this actual RV32IMAC subset, not execution."""
    v=int.from_bytes(raw,'little');f3=(v>>12)&7
    if len(raw)==4:
        op=v&127;rd=(v>>7)&31;a=(v>>15)&31;b=(v>>20)&31;f7=v>>25;imm=helper.signed(v>>20,12)
        if op==0x33:
            name={(5,32):'SRA',(0,1):'MUL',(1,0):'SLL'}.get((f3,f7));need(name,'Supported-original-32-bit-register-operation');return dict(op=name,rd=rd,rs1=a,rs2=b)
        if op==0x17:return dict(op='AUIPC',rd=rd,immediate=helper.signed(v&0xfffff000,32))
        if op==0x13:
            name={0:'ADDI',7:'ANDI'}.get(f3);need(name,'Supported-original-I-operation');return dict(op=name,rd=rd,rs1=a,immediate=imm)
        if op==3:need(f3==4,'Only-actual-LBU-format');return dict(op='LBU',rd=rd,base=a,offset=imm)
        if op==0x23:need(f3==2,'Only-actual-SW-format');return dict(op='SW',rs=b,base=a,offset=helper.signed(((v>>25)<<5)|((v>>7)&31),12))
        if op==0x63:need(f3==1,'Actual-BNE-format');return dict(op='BNE',rs1=a,rs2=b,target=helper.direct(pc,4,v)[1])
        raise ValueError('Unsupported-original-32-bit-instruction')
    f3=(v>>13)&7;q=v&3;rd=(v>>7)&31;rs2=(v>>2)&31;smallrd=8+((v>>7)&7);imm=helper.signed((((v>>12)&1)<<5)|((v>>2)&31),6)
    if q==1 and f3 in(0,2):need(rd!=0,'Nonreserved-compressed-immediate');return dict(op='ADDI'if f3==0 else'LI',rd=rd,immediate=imm)
    if q==2 and f3==6:return dict(op='SW',rs=rs2,base=2,offset=(((v>>9)&15)<<2)|(((v>>7)&3)<<6))
    if q==2 and f3==2:need(rd!=0,'Nonreserved-C-LWSP');return dict(op='LW',rd=rd,base=2,offset=(((v>>12)&1)<<5)|(((v>>4)&7)<<2)|(((v>>2)&3)<<6))
    if q==0 and f3==2:return dict(op='LW',rd=8+((v>>2)&7),base=smallrd,offset=(((v>>10)&7)<<3)|(((v>>6)&1)<<2)|(((v>>5)&1)<<6))
    if q==1 and f3 in(6,7):return dict(op='BEQZ'if f3==6 else'BNEZ',rs=smallrd,target=helper.direct(pc,2,v)[1])
    if q==1 and f3==5:return dict(op='J',target=helper.direct(pc,2,v)[1])
    if q==1 and f3==4:
        sub=(v>>10)&3
        if sub==2:return dict(op='ANDI',rd=smallrd,immediate=imm)
        if sub==0:need(not v&0x1000,'RV32-C-SRLI-valid-shamt');return dict(op='SRLI',rd=smallrd,shift=(v>>2)&31)
        need(sub==3 and not v&0x1000 and(v>>5)&3==1,'Actual-C-XOR-format');return dict(op='XOR',rd=smallrd,rs=8+((v>>2)&7))
    if q==2 and f3==0:need(rd!=0 and not v&0x1000,'RV32-C-SLLI-valid-register-shamt');return dict(op='SLLI',rd=rd,shift=(v>>2)&31)
    if q==2 and(v>>12)in(8,9):
        need(rd!=0,'Nonreserved-C-register-operation')
        if rs2:return dict(op='ADD'if v&0x1000 else'MV',rd=rd,rs=rs2)
        return dict(op='JALR'if v&0x1000 else'JR',rs=rd)
    raise ValueError('Unsupported-original-compressed-instruction')


class Audit(guard.Audit):
    def proofs(self):
        out={}
        pins={'native':'a5db19163b4f3eb113fbafa7e680c8b15722ae667905f3fcc06f96a5d77e72e2','body-triage':'a40e5356484cc80ae8e011e46e1dcf56af4368e94ad45f5939421198efc2a39b','data-consumers':'dea5206e6431329629925e3756667d9d6b357c87176a35a0a4df2defe04984a6','reconstruction-contract':'f09d824727efc50156678a899d40844af65ca88f3cf2f4677ce1812e076218b6'}
        for name,digest in pins.items():
            folder=self.workspace/SCOPE/name;need(sha(self.read(folder/'seal.json'))==digest,'Exact-terminal-producer-seal-'+name);s=self.json(folder/'seal.json');need(s['passed']and(s.get('sealed')or s.get('writes_complete')),'Producer-scope-terminal-'+name);count=0
            for field in('files','members'):
                members=s.get(field,{})
                if isinstance(members,dict):
                    for path,h in members.items():need(sha(self.read(folder/path))==h,'Sealed-producer-member-'+name);count+=1
                else:
                    for x in members:
                        raw=self.read(folder/x['path']);need(len(raw)==x['bytes']and sha(raw)==x['sha256'],'Sealed-producer-member-'+name);count+=1
            out[name]=dict(seal_sha256=digest,members=count)
        return out

    def module_gate(self,e,plan):
        alloc={x['name']:dict(x,flags=6)for x in plan['sections']};defs={x['name']:x for x in plan['defined_symbols']};self.allocations(e,alloc);self.providers(e,defs,alloc);need(e.und()=={'__tsl9v4160_ram'},'Only-true-RAM-module-dependency')
        need({s['name']for s in e.symbols if s['name']and s['binding']and s['index']!=0}==set(defs),'Exact-one-private-global-no-canonical-alias-or-ABS');sym=e.symbol('__tsl9v4160_conditional_code_901a');need((sym['type'],sym['size'],sym['binding'],sym['other'])==(0,0,1,0),'NOTYPE0-size0-default-visible-storage-identity-never-FUNC')
        need(not any(s['name'].startswith('__tsl9v4160_address_')for s in e.symbols),'No-original-canonical-declaration-definition-or-local-alias-in-module')
        need(not any(s['type']==2 for s in e.symbols),'No-new-local-or-global-FUNC-symbol')
        expected=Counter((x['section'],x['offset'],x['type_number'],x['target_originalVA']+x['addend'])for x in plan['relocations']);need(self.canonical(e,alloc,{'__tsl9v4160_ram':0x20004000})==expected,'Exact-seven-original-semantic-RELA-Counter')

    def native(self,plan):
        folder=self.workspace/SCOPE/'native';path=folder/'build'/NATIVE_ID/'verification.json';need(sha(self.read(path))==NATIVE_SHA,'Final-native-receipt-not-superseded-f1a8');r=self.json(path)
        for n,h in r['source_files'].items():need(sha(self.read(folder/n))==h,'Every-native-source-script-pin')
        for n,h in r['tools'].items():self.pin_file(n,h)
        modes={}
        for mode in('c','cpp'):
            meta=r['modes'][mode];e=self.elf(meta['object']);w=self.elf(meta['numeric_witness']);need(sha(e.raw)==meta['object_sha256']and sha(w.raw)==meta['numeric_witness_sha256'],'Actual-native-object-witness-hashes');self.module_gate(e,plan);partial=self.elf(meta['partial_object']);combined=self.elf(meta['combined_actual_object']);cw=self.elf(meta['combined_numeric_witness']);need(sha(partial.raw)==meta['partial_sha256']and sha(combined.raw)==meta['combined_actual_object_sha256']and sha(cw.raw)==meta['combined_numeric_witness_sha256'],'Native-partial-and-combined-diagnostic-hashes');fixtures=[]
            for x in meta['negative_fixture_records']:
                bad=self.elf(x['path']);need(sha(bad.raw)==x['sha256'],'Every-actual-negative-file-readback');reason=None
                try:self.module_gate(bad,plan)
                except ValueError as error:reason=str(error)
                need(reason is not None,'All-actual-ELF-countercases-rejected-independently')
                for field,source in(('original_raw_symbol',e),('mutated_raw_symbol',bad)):
                    if field in x:
                        t=x[field];sym=next(s for s in source.symbols if s['record_offset']==t['file_offset']);need((sym['value'],sym['size'],sym['binding']*16+sym['type'],sym['other'],sym['index'])==(t['value'],t['size'],t['info'],t['other'],t['shndx']),'Negative-symbol-record-metadata-matches-actual-file')
                if 'actual_canonical_symbol'in x:
                    t=x['actual_canonical_symbol'];a=bad.symbol(t['name']);need(all(a[k]==v for k,v in t.items()),'Actual-forbidden-canonical-same-section-alias-verified')
                fixtures.append(dict(case=x['case'],sha256=sha(bad.raw),path=x['path'],independent_rejection=reason))
            need(len(fixtures)==13,'Thirteen-actual-negatives-per-language');log=self.read(path.parent/mode/'strict.log');need({x.decode()for x in re.findall(rb'undefined symbol: (\w+)',log)}=={'__tsl9v4160_ram'},'Native-strict-only-real-RAM-not-canonical-dummy')
            modes[mode]=dict(object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),partial_sha256=sha(partial.raw),combined_actual_object_sha256=sha(combined.raw),combined_witness_sha256=sha(cw.raw),actual_negative_count=len(fixtures),fixtures=fixtures)
        need({k:v for k,v in modes['c'].items()if k!='fixtures'}=={k:v for k,v in modes['cpp'].items()if k!='fixtures'},'Native-C-CPP-byte-metadata-equality')
        return dict(receipt=str(path),receipt_sha256=NATIVE_SHA,modes=modes,actual_negative_count=26,producer_executed=False)

    def dispatcher(self,e,w,alloc,addresses,snapshot,plan,cfg):
        a=plan['sections'][0];name=a['name'];data=e.bysection[name]['data'];entry=0x901a;rows={};offset=0;decoded=[];controls=[]
        expected_instr={x['va']:x for x in cfg['instructions']}
        while offset<len(data):
            width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2;pc=entry+offset;raw=data[offset:offset+width];need(raw==self.raw[pc-0x8000:pc-0x8000+width]and expected_instr[pc]['raw_hex']==raw.hex()and expected_instr[pc]['bytes']==width,'Every-original96B-instruction-and-proof-row');rows[pc]=raw;decoded.append(dict(PC=pc,bytes=width,raw_hex=raw.hex(),operands=decode(pc,raw)));offset+=width
            d=helper.direct(pc,width,int.from_bytes(raw,'little'))
            if d:controls.append((pc,d[0],d[1]))
        need(len(rows)==38 and set(rows)==set(expected_instr)and len(controls)==5,'Exact38-instructions-five-raw-controls');seen=set();pending=[entry];edges=[]
        while pending:
            pc=pending.pop()
            if pc in seen:continue
            need(pc in rows,'Conditional-CFG-no-span-hole-or-outward-tail');seen.add(pc);raw=rows[pc];v=int.from_bytes(raw,'little');d=helper.direct(pc,len(raw),v);j=helper.indirect(pc,len(raw),v)
            targets=[pc+len(raw)]if j and j['kind']=='indirect-call'else[]if j else[d[1],pc+len(raw)]if d and d[0]in(16,44)else[d[1]]if d else[pc+len(raw)]
            need(set(targets)==set(expected_instr[pc]['successors']),'Every-actual-original-CFG-successor');pending+=targets;edges.append(dict(sourcePC=pc,targets=targets))
        need(seen==set(rows),'All38-nodes-reachable-no-next-symbol-or-first-RET-guess')
        rels=[r for r in e.relocations if r['section']==name];wanted=Counter((x['offset'],x['type_number'],x['target_originalVA']+x['addend'])for x in plan['relocations']);actual=Counter((x['offset'],x['type'],self.normalize(e,x,alloc,addresses))for x in rels);need(actual==wanted and len(rels)==7,'All-seven-actual-new-control-and-pair-semantics')
        for pc,t,target in controls:
            rs=[r for r in rels if(r['offset'],r['type'],self.normalize(e,r,alloc,addresses))==(pc-entry,t,target)];need(len(rs)==1 and rs[0]['symbol']['index']==e.bysection[name]['index'],'Each-branch-has-one-real-same-section-label-no-UND-or-ABS')
        hi=next(r for r in rels if r['offset']==0x9034-entry);low=next(r for r in rels if r['offset']==0x9038-entry);ram=e.symbol('__tsl9v4160_ram');need((hi['type'],hi['symbol']['name'],hi['addend'],low['type'],low['addend'])==(23,'__tsl9v4160_ram',0x7e08,24,0)and ram['type']==1 and ram['size']==35160 and ram['index']==e.bysection['.bss.tsl9v4160.ram']['index']and low['symbol']['index']==e.bysection[name]['index']and low['symbol']['value']==hi['offset'],'True-old-RAM35160-plus7E08-and-own-HI-LOW-anchor')
        hw,lw=(int.from_bytes(rows[p],'little')for p in(0x9034,0x9038));need((0x9034+helper.signed(hw&0xfffff000,32)+helper.signed(lw>>20,12))&0xffffffff==0x2000be08,'Original-pair-numeric-registry-base')
        incoming=[x for x in snapshot['direct_edges']if entry<=x['target']<0x907a and not entry<=x['sourcePC']<0x907a];need(not incoming,'No-known-external-direct-entry-into-new-conditional-region');linear=[]
        for pc,raw in snapshot['rows'].items():
            if entry<=pc<0x907a or not entry<=pc+len(raw)<0x907a:continue
            d=helper.direct(pc,len(raw),int.from_bytes(raw,'little'));j=helper.indirect(pc,len(raw),int.from_bytes(raw,'little'))
            if d is None and j is None or d and d[0]in(16,44)or j and j['kind']=='indirect-call':linear.append(pc)
        need(not linear,'No-unproved-existing-linear-entry-into-conditional-code')
        pointers=[]
        for r in e.relocations:
            target=self.normalize(e,r,alloc,addresses)
            if r['type']in(16,17,44,45)or not entry<=target<0x907a:continue
            source=alloc[r['section']]['originalVA']+r['offset'];pointers.append(dict(sourcePC=source,target=target,type=r['type'],symbol=r['symbol']['name']))
            need((source,r['type'],target,r['symbol']['name'])in[(0x909a,23,entry,'__tsl9v4160_address_901a'),(0x9038,24,0x9034,'.Lconditional_dispatcher_00009034')],'Only-original-opaque-materialization-and-new-ownLOW-not-canonical-closure')
        need(len(pointers)==2 and not any(entry<=x['target_originalVA']+x['target_addend']<0x907a for x in self.expressions),'No-known-relative-case-entry-into-conditional-region')
        contract=self.json(self.workspace/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json');selfedges=contract['current_known_ingress']['self_PC_computed_edges'];need(len(selfedges)==32 and not any(entry<=x['target']<0x907a for x in selfedges),'No-known-selfPC-midbody-entry')
        identities=[]
        for address in OPAQUE:
            s=e.symbol(f'__tsl9v4160_address_{address:x}');need((s['index'],s['type'],s['size'],s['binding'],s['other'],s['value'])==(0,0,0,1,0,0),'All16-original-opaque-canonicals-stay-exact-NOTYPE0-UND');identities.append(dict(name=s['name'],UND=True,type=0,size=0,other=0))
        need(rows[0x9040].hex()=='d443'and helper.direct(0x9042,2,int.from_bytes(rows[0x9042],'little'))==(44,0x905a)and helper.direct(0x904e,2,int.from_bytes(rows[0x904e],'little'))==(44,0x9058)and rows[0x9050].hex()=='23a20700'and rows[0x9054].hex()=='23a40700'and rows[0x9058].hex()=='8296','Null-callback-skips-slot-clear-and-call-mode0-clears-only-after-nonzero-check')
        return dict(passed=True,known_guard_bypass=[],allocation_sections=len(alloc),integrated_object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),source_proof_sha256=PINS[3],entry=entry,bytes=96,static_instruction_count=len(rows),static_instruction_operands=decoded,CFG_edges=sorted(edges,key=lambda x:x['sourcePC']),actual_RELA=7,raw_direct_control_sites=5,RAM_highPC=0x9034,RAM_lowPC=0x9038,RAM_carrier_addend=0x7e08,known_external_direct_entries=incoming,known_external_linear_entries=linear,materializations=pointers,relative_targets_checked=len(self.expressions),known_selfPC_edges_checked=len(selfedges),canonical_retained_UND=True,opaque_identity_matrix=identities,private_helper_elf_type=0,private_helper_size=0,original_ROM_entry_or_ABI_proved=False,callback_null_path='Skip9050/9054slotclears and9058call; return16bitflags with selectedbitcleared.',mode0_slot_clear_condition='Only when selectedslot callback is nonzero and its modebyte==0.',new_indirect_call=dict(PC=0x9058,target_register=13,original_target_domain_closed=False),limits=['Normal entry and ordinary context remain premises.','Slot writers/alias/IRQ/ROM ordering and arbitrary indirect targets are not closed.'])

    def run(self):
        baseline=prep.prepare(self.workspace)
        for x in baseline['inputs']:self.inputs[x['path']]=x
        seals=self.proofs();path=self.project/'build'/ROOT_ID/'verification.json';need(sha(self.read(path))==ROOT_SHA,'Final-current-ROOT-receipt');self.chain(path);r=self.json(path);spec=self.json(self.project/'evidence/conditional-dispatcher-integration.json');oldspec=self.json(self.project/'evidence/data-contracts-integration.json');m=spec['modules'][-1]
        need(spec['modules'][:-1]==oldspec['modules']and[m[k]for k in('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==PINS,'Only-exact-new-conditional-module-fourpins');plan=self.json(self.project/m['plan']);cfg=self.json(self.project/m['cfg_evidence'])
        need(len(plan['sections'])==len(plan['defined_symbols'])==1 and(plan['sections'][0]['originalVA'],plan['sections'][0]['bytes'],plan['sections'][0]['kind'])==(0x901a,96,'code')and(plan['defined_symbols'][0]['name'],plan['defined_symbols'][0]['elf_type'],plan['defined_symbols'][0]['size'])==('__tsl9v4160_conditional_code_901a',0,0),'One-exact-conditional-NOTYPE0-fragment-no-FUNC')
        for x in cfg['evidence_pins']:need(sha(self.read(x['path']))==x['sha256'],'Every-new-CFG-source-pin')
        callback=self.json(self.project/'evidence/callback-bodies-integration.json');self.spec=callback;self.plan=plan;self.expressions=[];contracts=[]
        for oldmodule in callback['modules']:
            p=self.json(self.project/oldmodule['plan']);self.expressions+=p.get('relative32_expressions',[]);contracts+=p.get('fixed_layout_fallthrough_contracts',[])
        need(len(self.expressions)==534 and len(contracts)==6,'Full-old534-relative-and-six-fixed-layout-contracts');analysis=guard.domains.analyze(self.workspace);native=self.native(plan);previous=self.json(baseline['receipt']);alloc=r['allocations'];added={x['name']:dict(x,flags=6)for x in plan['sections']};defs={x['name']:x for x in plan['defined_symbols']}
        need(set(alloc)-set(previous['allocations'])==set(added)and all(alloc[n]==v for n,v in previous['allocations'].items()),'All599-old-allocation-records-and-one-new96B')
        need(all(r['new_providers'][n]==v for n,v in previous['new_providers'].items())and set(r['new_providers'])-set(previous['new_providers'])==set(defs)and r['existing_code_views']==previous['existing_code_views']and r['existing_data_anchors']==previous['existing_data_anchors'],'All-old626providers-views-anchor-plus-one-conditional-label')
        need(spec['expected_undefined_symbols']==oldspec['expected_undefined_symbols'],'Canonical-frontier-not-shrunk-by-sameVA-storage');addresses=dict(spec['expected_undefined_symbols'])
        for key in('new_providers','existing_code_views','existing_data_anchors'):addresses.update({n:v['originalVA']for n,v in r[key].items()})
        delta=Counter((x['section'],x['offset'],x['type_number'],x['target_originalVA']+x['addend'])for x in plan['relocations']);modes={};certificates={}
        for mode in('c','cpp'):
            meta=r['modes'][mode];folder=path.parent/mode;e=self.elf(meta['integrated_object']);w=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(previous['modes'][mode]['integrated_object']);need(sha(e.raw)==meta['integrated_sha256']and sha(w.raw)==meta['numeric_witness_sha256'],'Final-current-object-witness-pins')
            preserved=self.preserve_prior(before,e);intervals=self.allocations(e,alloc);self.allocations(w,alloc,True);self.providers(e,r['new_providers'],alloc);self.providers(w,r['new_providers'],alloc,True);self.relative(e,alloc,addresses);self.anchor(e);self.anchor(w,True);self.code_views(e,r['existing_code_views'],alloc,before);self.ram(e,meta['RAM_views'],alloc);need(meta['RAM_views']==previous['modes'][mode]['RAM_views'],'No-new-RAM-view');self.fixed_layout(e,w,alloc,contracts)
            old=self.canonical(before,alloc,addresses);now=self.canonical(e,alloc,addresses);need(not(old-now)and now-old==delta and sum(old.values())==6672 and sum(delta.values())==7,'Complete-old6672-plus-only-seven-new-semantic-records')
            for n in e.und():
                a,b=before.symbol(n),e.symbol(n);need((a['type'],a['size'],a['binding'],a['other'],a['value'])==(b['type'],b['size'],b['binding'],b['other'],b['value'])==(0,0,1,0,0),'Every-original23UND-type-size-bind-other-value-unchanged')
            need(e.und()==before.und()==set(spec['expected_undefined_symbols']),'Same23-real-UND-even-901A-allocated-conditionally')
            snapshot=self.control_snapshot(e,alloc,addresses,before);conditional=self.dispatcher(e,w,alloc,addresses,snapshot,plan,cfg);local,anchor=self.ingress(e,w,alloc,addresses,snapshot,analysis)
            for cert in(local,anchor):cert['new_unknown_indirect_sites']=[dict(PC=0x9058,target_register=13,known_target_domain_closed=False)]
            certificates[mode]=dict(conditional_dispatcher=conditional,local_read_domains=local,current_anchor_ingress=anchor)
            roles=Counter()
            for n in e.und():
                types={x['type']for x in e.relocations if x['symbol']['name']==n};need(types,'Every-actual-UND-used');d=bool(types&{16,17,44,45});roles['ROM'if n=='__tsl9v4160_rom_entry'else'mixed'if d and 23 in types else'direct_only'if d else'materialized_only']+=1
            need(roles==Counter(materialized_only=22,ROM=1),'Actual-reference-roles-still22matROM1');log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists()and {x.decode()for x in re.findall(rb'undefined symbol: (\w+)',log)}==e.und(),'Exact-strict23-fatal-and-no-ELF')
            globals_=[s for s in e.symbols if s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];locals_=[s for s in e.symbols if not s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];ind=Counter(x['kind']for x in snapshot['indirect_transfers'])
            need(ind==Counter({'indirect-call':179,'non-return-indirect-jump':56,'return-via-ra':476}),'Actual-current-added9058call-and906Ereturn-counts');modes[mode]=dict(object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),old_preservation=preserved,file_backed_sections=len(intervals),allocated_globals=len(globals_),allocated_full_locals=len(locals_),allocated_named_locals=sum(bool(s['name'])for s in locals_),allocated_unnamed_SECTION_locals=sum(not s['name']and s['type']==3 for s in locals_),old_semantic_RELA=sum(old.values()),new_semantic_RELA=sum(delta.values()),semantic_RELA=sum(now.values()),indirect_counts=dict(ind),undefined_roles=dict(roles),strict_no_ELF=True)
        need(modes['c']==modes['cpp']and certificates['c']==certificates['cpp'],'Actual-C-CPP-byte-metadata-and-all-three-certificates-equal');c=modes['c'];ind=c['indirect_counts'];counts=dict(allocation_sections=len(alloc),file_backed_sections=c['file_backed_sections'],code_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='code'),RO_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='RO'),allocated_global_symbols=c['allocated_globals'],allocated_local_symbols=c['allocated_full_locals'],allocated_named_local_symbols=c['allocated_named_locals'],allocated_unnamed_SECTION_symbols=c['allocated_unnamed_SECTION_locals'],old_semantic_relocations=c['old_semantic_RELA'],new_semantic_relocations=c['new_semantic_RELA'],semantic_relocations=c['semantic_RELA'],module_providers=len(r['new_providers']),existing_code_views=2,existing_data_anchors=1,data_anchor_storage_bytes=0,RAM_views=27,RAM_NOBITS_bytes=35160,relative32_expressions=534,known_local_computed_dispatch_sites=16,indirect_call_sites=ind['indirect-call'],indirect_tail_sites=ind['non-return-indirect-jump'],return_sites=ind['return-via-ra'],undefined_symbols=23,undefined_roles=c['undefined_roles'],new_code_bytes=96,new_RO_bytes=0,new_module_providers=1,new_FUNC_symbols=0,new_conditional_NOTYPE_storage_labels=1,opaque_canonical_contracts_closed=0,native_actual_negative_cases=26)
        docs=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/CONDITIONAL-DISPATCHER.md']+[str(SCOPE/x).replace('\\','/')for x in('README.md','NEXT-WORK.md','native/README.md','body-triage/README.md','data-consumers/README.md','reconstruction-contract/README.md')];docpins={n:sha(self.read(self.workspace/n))for n in docs};helpers={n:sha(self.read(self.workspace/n))for n in('scripts/stage-v4160-conditional-dispatcher.py','scripts/deliver-v4160-conditional-dispatcher.py')}
        return dict(schema='ID2966-independent-conditional-dispatcher-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=ROOT_SHA,baseline_receipt=baseline['receipt'],baseline_receipt_sha256=prep.RECEIPT_SHA,counts=counts,modes=modes,**certificates['c'],sealed_source_proofs=seals,standalone_native_review=native,reviewed_document_hashes=docpins,reviewed_delivery_helper_hashes=helpers,inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['Only a conditional original machine-code storage label is supplied; canonical901A and other16 opaque identities stay UND.','No original ROM-entry/callback ABI, arbitrary caller, slotwriter/alias/IRQ ordering or original C prototype is proved.','Known guard-ingress certificates remain conditional; new9058 dynamic target domain is open.','Diagnostic numeric witnesses are not firmware; physical memory/BOOT/ROM/OTA remain unproved.'],target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=prep.W);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();need(a.workspace.is_absolute()and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-review-write')
    r=Audit(a.workspace.resolve()).run();raw=(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    if a.write:(HERE/'review.json').write_bytes(raw)
    else:
        need((HERE/'review.json').read_bytes()==raw,'Native-readonly-byte-exact-final-review');seal=json.loads((HERE/'final-audit.json').read_bytes());need(seal['passed']and seal['sealed']and seal['review_sha256']==sha(raw),'Final-review-seal')
        for x in seal['members']:
            b=(HERE/x['path']).read_bytes();need(len(b)==x['bytes']and sha(b)==x['sha256'],'Every-sealed-transitive-parser-helper')
    print(json.dumps(dict(passed=True,readonly_byte_exact=bool(a.check),receipt=r['receipt'],receipt_sha256=ROOT_SHA,review_sha256=sha(raw),counts=r['counts']),sort_keys=True))

if __name__=='__main__':
    try:main()
    except Exception as error:print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
