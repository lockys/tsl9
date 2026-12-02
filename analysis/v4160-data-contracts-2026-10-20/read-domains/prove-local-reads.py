"""Original raw/actual ELF local read domains, never target execution or emulation."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;ROOT=W/'experiments/tsl9-v4160-startup';BUILD=ROOT/'build/data-anchor-extension-de76ad7bf40a4255b34fffe96032ec85'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    OUT.mkdir(parents=True,exist_ok=True);image=FW.read_bytes();assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little')
    rp=BUILD/'verification.json';assert SHA(rp.read_bytes())=='acb8df0bcef0e3d104c9c2b79735811d664fa6a8c44d0e7742b23127f77c8865';receipt=load(rp);alloc=receipt['allocations'];assert len(alloc)==598
    specpath=ROOT/'evidence/materialized-callbacks-integration.json';spec=load(specpath);assert SHA(specpath.read_bytes())==receipt['source_files']['evidence\\materialized-callbacks-integration.json']
    parser=W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py';assert SHA(parser.read_bytes())=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f';ns={'Path':Path,'struct':struct,'SHA':SHA};t=ast.parse(parser.read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(parser),'exec'),ns)
    decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(decoder.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b';fn={'B':image,'BASE':0x8000,'struct':struct,'S':SX};t=ast.parse(decoder.read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(decoder),'exec'),fn);flow=fn['flow']
    spans={'CB32_family':(0xC94E,0xCC54),'CF5A_family':(0xCEDC,0xCF96)};graphs={}
    for name,(a,z)in spans.items():
        nodes={};pc=a
        while pc<z:
            n,k,edges,call=flow(pc);nodes[pc]=dict(PC=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=k,successors=edges,call=call);pc+=n
        assert pc==z;graphs[name]=nodes
    def dominators(nodes,entry,restricted=None):
        successors=lambda p:restricted[p]if restricted and p in restricted else nodes[p]['successors']
        reached=set();pending=[entry]
        while pending:
            pc=pending.pop()
            if pc in reached or pc not in nodes:continue
            reached.add(pc);pending.extend(successors(pc))
        preds={p:set()for p in reached}
        for p in reached:
            for q in successors(p):
                if q in preds:preds[q].add(p)
        dom={p:({entry}if p==entry else set(reached))for p in reached};change=True
        while change:
            change=False
            for p in reached:
                if p==entry:continue
                assert preds[p];d={p}|set.intersection(*(dom[q]for q in preds[p]))
                if d!=dom[p]:dom[p]=d;change=True
        return dom
    cb=graphs['CB32_family'];cf=graphs['CF5A_family'];assert flow(0xCB14)[:3]==(4,'conditional_branch',[0xCC3E,0xCB18])
    da=dominators(cb,0xC94E,{0xCB14:[0xCB18]});db=dominators(cb,0xC94E,{0xCB14:[0xCC3E]});dc=dominators(cf,0xCEDC)
    assert {0xCAFA,0xCAFE,0xCB02,0xCB04,0xCB06,0xCB0C,0xCB10,0xCB14,0xCB1C,0xCB20,0xCB22,0xCB24,0xCB26,0xCB2E,0xCB30}<=da[0xCB32]
    assert {0xCAFA,0xCB02,0xCB04,0xCB06,0xCB0C,0xCB10,0xCB14,0xCC3E,0xCC40,0xCC44,0xCC46,0xCC48,0xCC4A,0xCC4E,0xCC52,0xCB2E,0xCB30}<=db[0xCB32]
    assert {0xCF3A,0xCF3E,0xCF40,0xCF44,0xCF4E,0xCF52,0xCF56,0xCF58}<=dc[0xCF5A]
    critical={0xCAFA:'83474400',0xCAFE:'93861700',0xCB02:'bd8a',0xCB04:'c19b',0xCB06:'d58f',0xCB0C:'13f7070c',0xCB10:'13f60703',0xCB14:'63150712',0xCB18:'11c2',0xCB1A:'2947',0xCB1C:'83475400',0xCB20:'bd8b',0xCB22:'3e97',0xCB24:'1207',0xCB26:'97d70000',0xCB2A:'9387273b',0xCB2E:'ba97',0xCB30:'b697',0xCB32:'83c70700',0xCC3E:'0147',0xCC40:'11c2',0xCC42:'0d47',0xCC44:'9983',0xCC46:'ba97',0xCC48:'9207',0xCC4A:'17d70000',0xCC4E:'1307e73c',0xCC52:'f1bd',0xCF0A:'03473703',0xCF3A:'83474500',0xCF3E:'1207',0xCF40:'93861700',0xCF44:'bd8a',0xCF4E:'97d70000',0xCF52:'9387a712',0xCF56:'3e97',0xCF58:'3697',0xCF5A:'83470700',0xCF7A:'0147',0xCF7C:'93767700',0xCF80:'9206'}
    def rawcheck(im):
        bb=lambda p,n:im[p-0x8000:p-0x8000+n]
        for p,h in critical.items():assert bb(p,len(h)//2).hex()==h
        for pc,rd,rs,imm in[(0xCAFA,15,8,4),(0xCB1C,15,8,5),(0xCB32,15,15,0),(0xCF0A,14,14,51),(0xCF3A,15,10,4),(0xCF5A,15,14,0)]:
            z=int.from_bytes(bb(pc,4),'little');assert z&0x707f==0x4003 and z>>7&31==rd and z>>15&31==rs and SX(z>>20,12)==imm
        for pc,reg,addr in[(0xCB26,15,0x19ED8),(0xCC4A,14,0x1A018),(0xCF4E,15,0x1A078)]:
            h,l=struct.unpack('<II',bb(pc,8));assert h&127==0x17 and h>>7&31==reg and l&0x707f==0x13 and l>>7&31==l>>15&31==reg and(pc+(h&0xfffff000)+SX(l>>20,12))&0xffffffff==addr
        # CF7C AND7 writesa3, not thea4 subsequently scaled atCF3E.
        z=int.from_bytes(bb(0xCF7C,4),'little');assert z&0x707f==0x7013 and z>>7&31==13 and z>>15&31==14 and SX(z>>20,12)==7
        return True
    rawcheck(image)
    # Reaching definitions over a small static CFG, not instruction execution.
    def writes_a4(pc,row):
        v=int.from_bytes(b(pc,row['bytes']),'little')
        if row['bytes']==4:return v&127 in(3,0x13,0x17,0x37,0x33,0x6f,0x67)and v>>7&31==14
        q=v&3;f=v>>13
        if q==0:return f in(0,2)and 8+(v>>2&7)==14
        if q==1:
            if f in(0,2,3):return v>>7&31==14
            if f==4:return 8+(v>>7&7)==14
            return False
        if q==2 and f in(0,2):return v>>7&31==14
        if q==2 and f==4 and v>>2&31:return v>>7&31==14
        return False
    preds={p:set()for p in cf}
    for p,row in cf.items():
        for q in row['successors']:
            if q in preds:preds[q].add(p)
    before={p:set()for p in cf};after={p:({p}if writes_a4(p,r)else set())for p,r in cf.items()};change=True
    while change:
        change=False
        for p,row in cf.items():
            new=set().union(*(after[q]for q in preds[p]))if preds[p]else{-1};out={p}if writes_a4(p,row)else new
            if new!=before[p]or out!=after[p]:before[p]=new;after[p]=out;change=True
    assert before[0xCF3E]=={0xCF0A,0xCF7A}
    first=set();second=set()
    for p4 in range(256):
        idx=(p4+1)&15;updated=(p4&0xf0)|idx;middle=updated&0x30;high=updated&0xc0
        if high:
            second.add(16*((updated>>6)+(3 if middle else 0))+idx)
        else:
            for p5 in range(256):first.add(16*((10 if middle else 0)+(p5&15))+idx)
    third={16*q+((p4+1)&15)for q in range(256)for p4 in range(256)}
    assert first==set(range(416))and second==set(range(16,112))and third==set(range(4096))
    modes={};roots_report=None
    for mode,m in receipt['modes'].items():
        e=ns['elf'](m['integrated_object']);assert e['sha256']==m['integrated_sha256']and len(e['relocations'])==6672
        for name,a in alloc.items():
            if a['kind']=='code':assert e['byname'][name]['data']==b(a['originalVA'],a['bytes'])
        norm=lambda r:ns['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        ingress={key:[]for key in spans};materialized={key:[]for key in spans};relative=[norm(r)&0xfffffffe for r in e['relocations']if r['type']==35];assert len(relative)==534
        for key,(a,z)in spans.items():
            for r in e['relocations']:
                v=norm(r);pc=alloc[r['section']]['originalVA']+r['offset']
                if a<=v<z and not a<=pc<z and r['type']in(16,17,44,45,1,23,35):
                    rr=dict(sourcePC=pc,numeric_target=v,**r);(ingress[key]if r['type']in(16,17,44,45)else materialized[key]).append(rr)
            assert not materialized[key]and not any(a<=v<z for v in relative)
        assert[(r['sourcePC'],r['numeric_target'])for r in ingress['CB32_family']]==[(0x150EA,0xC94E)]and[(r['sourcePC'],r['numeric_target'])for r in ingress['CF5A_family']]==[(0x150CC,0xCEDC)]
        refs=[]
        for addr,pc in[(0x19ED8,0xCB26),(0x1A018,0xCC4A),(0x1A078,0xCF4E),(0x1AAE8,0x1783A),(0x1AB48,0xA14E)]:
            sym=f'__tsl9v4160_address_{addr:x}';rr=[r for r in e['relocations']if r['target']==sym];assert len(rr)==1 and rr[0]['type']==23 and rr[0]['addend']==0 and alloc[rr[0]['section']]['originalVA']+rr[0]['offset']==pc
            h=rr[0];l=next(r for r in e['relocations']if r['section']==h['section']and r['offset']==h['offset']+4 and r['type']==24);anchor=e['symbols'][l['symbol_index']];assert l['addend']==0 and anchor['index']==e['byname'][h['section']]['index']and anchor['value']==h['offset'];refs.append(dict(address=addr,HI_PC=pc,LOW_PC=pc+4,HI=h,LOW=l,anchor=anchor))
        modes[mode]=dict(actual_object=m['integrated_object'],object_sha256=e['sha256'],all6672_RELA_scanned=True,canonical_refs=refs,external_control_ingress=ingress,external_materializations_into_families=materialized,current534_relative_targets=relative)
        if roots_report is None:roots_report=ingress
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
    raw_ingress={k:[]for k in spans}
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,k,edges,call=flow(pc);targets=(edges if k=='direct_jump'else edges[:1]if k=='conditional_branch'else[])+([call['target']]if call and'target'in call else[])
            for key,(lo,hi)in spans.items():
                for target in targets:
                    if lo<=target<hi and not lo<=pc<hi:raw_ingress[key].append(dict(sourcePC=pc,target=target,raw_hex=b(pc,n).hex()))
                if k=='linear'and lo<=pc+n<hi and not lo<=pc<hi:raise AssertionError('external linear entry')
            pc+=n
        assert pc==end
    assert[(r['sourcePC'],r['target'])for r in raw_ingress['CB32_family']]==[(0x150EA,0xC94E)]and[(r['sourcePC'],r['target'])for r in raw_ingress['CF5A_family']]==[(0x150CC,0xCEDC)]
    selfproof=W/'apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/dispatch-review/proof.json';assert SHA(selfproof.read_bytes())=='652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9';selfedges=load(selfproof)['computed_CFG_edges'];assert len(selfedges)==32 and not any(a<=r['target']<z for a,z in spans.values()for r in selfedges)
    union=set(0x19ED8+x for x in first)|set(0x1A018+x for x in second);assert union==set(range(0x19ED8,0x1A088))
    overlap=[dict(section=n,**a)for n,a in alloc.items()if 0x19ED8<a['originalVA']+a['bytes']and a['originalVA']<0x1A088];assert not overlap
    carrier=dict(originalVA=0x19ED8,end_exclusive=0x1A088,bytes=432,raw_hex=b(0x19ED8,432).hex(),sha256=SHA(b(0x19ED8,432)),ELF_type=1,flags=2,align=1,OBJECT_size=432,role='observed_readonly_union_not_original_whole_object',canonical_views=[dict(name='__tsl9v4160_address_19ed8',offset=0,type=0,size=0,binding=1),dict(name='__tsl9v4160_address_1a018',offset=320,type=0,size=0,binding=1)],excluded_canonical_symbols=['__tsl9v4160_address_1a078'],third_reader_first16bytes_only_captured_incidentally=True,current598_overlap=[])
    negatives=[]
    for pc,h in[(0xCB02,'bd8b'),(0xCB20,'3d8b'),(0xCC42,'1147'),(0xCF7C,'13777700'),(0xCF5A,'83570700')]:
        im=bytearray(image);im[pc-0x8000:pc-0x8000+len(h)//2]=bytes.fromhex(h);reject=False
        try:rawcheck(im)
        except AssertionError:reject=True
        assert reject;negatives.append(dict(PC=pc,replacement_hex=h,rejected=True))
    # Check post-read live basea4 on the secondary path, without assuming caller-clobber ABI.
    for pc,h in[(0xCC38,'a301f400'),(0xCC3C,'a5b3'),(0xC9A4,'2285'),(0x81AA,'03c5710a'),(0x81AE,'8280'),(0x12A16,'03570400'),(0x821E,'93874105'),(0x8222,'9c43'),(0x8224,'03c74700')]:assert b(pc,len(h)//2).hex()==h
    assert flow(0xC9A6)[3]['target']==0x12A08 and flow(0x12A10)[3]['target']==0x81AA and flow(0x12A22)[3]['target']==0x821E
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');wins=[spans['CB32_family'],spans['CF5A_family'],(0xC9A4,0xC9B2),(0x12A08,0x12A28),(0x81AA,0x81B0),(0x821E,0x8228)];cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in wins)+'; q',str(FW)];text=subprocess.run(cmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[]
    for a,z in wins:
        while pos<len(text)and text[pos].isspace():pos+=1
        rows,pos=jd.raw_decode(text,pos);pc=a
        for rr in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert rr['addr']==pc and rr['size']==n and rr['bytes']==b(pc,n).hex()and'invalid'not in rr['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    domains=[dict(base=0x19ED8,read_PC=0xCB32,width=1,case='CB14 highbits==0',formula='16*((updated_packet4&0x30)?10:0 + (packet5&15)) + ((packet4+1)&15)',offsets_inclusive=[0,415],bytes_required=416,source_available=True,closed_local_domain=True,dominators=sorted(da[0xCB32])),dict(base=0x1A018,read_PC=0xCB32,width=1,case='CB14 highbits!=0',formula='16*((updated_packet4>>6)+((updated_packet4&0x30)?3:0)) + ((packet4+1)&15)',offsets_inclusive=[16,111],bytes_required_for_observed_offsets=96,source_available=True,closed_local_domain=True,dominators=sorted(db[0xCB32])),dict(base=0x1A078,read_PC=0xCF5A,width=1,formula='16*fresh_U8_a4 + ((fresh_packet4+1)&15)',offsets_inclusive=[0,4095],bytes_required=4096,source_bytes_available=0x1AC00-0x1A078,missing_bytes=4096-(0x1AC00-0x1A078),required_end_exclusive=0x1B078,closed_local_domain=False,reason='AND7 atCF7C writesa3; addressrow isa4 shiftedCF3E. No rowlifetime<=7 assumption.',row_reaching_definitions_before_CF3E=sorted(before[0xCF3E]),dominators=sorted(dc[0xCF5A]),keep_canonical_UND=True),dict(base=0x1AAE8,read_PC=0x17844,width=4,bytes_required=1024,source_bytes_available=280,missing_bytes=744,closed_local_domain=False,reason='Prior firstfreshU8index read precedesREM7/writeback; unchanged original code, no newwriterinvariant.',keep_canonical_UND=True),dict(base=0x1AB48,read_PC=0xA158,width=2,bytes_required=512,source_bytes_available=184,missing_bytes=328,closed_local_domain=False,reason='PriorA146freshLBU gp+176 scalesby2; earlierotherpathAND3 is no lifetimeinvariant.',keep_canonical_UND=True)]
    for d in domains:d['finite_numeric_domain_proved']=True;d['source_storage_closed']=d.pop('closed_local_domain')
    domains[0]['formula']='16*(((updated_packet4&0x30)?10:0)+(packet5&15))+((packet4+1)&15)'
    inherited_raw={0x17832:'83c72117',0x17836:'13962700',0x1783A:'97360000',0x1783E:'9386e62a',0x17842:'b296',0x17844:'9442',0xA146:'83c7010b',0xA14A:'13971700',0xA14E:'97170100',0xA152:'9387a79f',0xA156:'ba97',0xA158:'83d70700'}
    for p,h in inherited_raw.items():assert b(p,len(h)//2).hex()==h
    oldwriter=W/'apk-analysis/tsl9-v4160-code-continuation-2026-10-20/index-writer-review/review.json';ow=load(oldwriter);assert ow['source_sha256']==SHA(image)and ow['conclusion']['first_index_0_to_6_proved_for_original']is False and ow['conclusion']['all_lifetime_writers_known']is False
    prior=W/'apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/materialized-review/review.json';assert SHA(prior.read_bytes())=='e3a52835ccec2cc2f64dec016a4b42104a7000844684bafbebf71c0e4663131d'
    inherited=dict(full_prior_writer_proof=dict(path=str(oldwriter),sha256=SHA(oldwriter.read_bytes())),prior_materialized_domain_record=dict(path=str(prior),sha256=SHA(prior.read_bytes())),current_raw_rechecks=[dict(PC=p,raw_hex=h)for p,h in sorted(inherited_raw.items())],current_canonical_RELA_rechecked_in_both_modes=True,no_new_lifetime_bound_assumed=True)
    out=dict(schema='ID2966-five-local-data-read-domains-v1',passed=True,blocking_findings=[],source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(rp),sha256=SHA(rp.read_bytes())),specification=dict(path=str(specpath),sha256=SHA(specpath.read_bytes())),modes=modes,reader_domains=domains,minimal_carrier_proposal=carrier,complete_local_CFG={k:[v[p]for p in sorted(v)]for k,v in graphs.items()},critical_raw_fields=[dict(PC=p,raw_hex=h)for p,h in sorted(critical.items())],raw_direct_current598_ingress=raw_ingress,current534relative_and_2selfPC_no_midbody_entry=True,self_PC_proof=dict(path=str(selfproof),sha256=SHA(selfproof.read_bytes())),negative_raw_fixtures=negatives,raw_r2_contexts=contexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),ELF_reader=dict(path=str(parser),sha256=SHA(parser.read_bytes())),decoder=dict(path=str(decoder),sha256=SHA(decoder.read_bytes())),postread_secondary_base_liveness=dict(base_register=14,base_overwrite_on_helper_result_zero_PC=0x12A16,other_branch_helper=0x821E,other_branch_overwrite_PC=0x8224,no_live_base_to_opaque_callee_under_known_paths=True,ABI_clobber_assumed=False),inherited_missing_domain_evidence=inherited,checker_sha256=SHA(Path(__file__).read_bytes()),limits=['Exactcurrentlycaptured598/6672RELA entry inventory; unknownarbitrarydynamicincoming and unrepresentedaliases remainoutsideproof.','432B isunionofobservedreadbytes, notoriginalC objectextent.','Do not resolve1A078 merelybecauseitsfirst16bytesfallinsideanotherreader carrier. Missing1144B remainunknown.','No post-readmask or partialwriterconstant is used toshrink freshsourceU8 domains.','Originalimageimmutability, validinputmemory and ordinaryregister/context behavior areconditions; no physicalRAM/ROM/IRQ/OTA contract is proved.'],provider_generated=False,generic_modified=False,target_execution=False,emulation=False,network=False,hardware=False,native_bin=False,target_ready=False,ota_verified=False)
    (OUT/'local-read-proof.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,closed_bases=['19ED8','1A018'],carrier_bytes=432,canonical1A018_offset=320,keep_UND_missing={'1A078':1144,'1AAE8':744,'1AB48':328})))
if __name__=='__main__':main()
