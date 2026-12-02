"""Static 10630 byte-read domain and old/new storage partition, no CPU execution."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;ROOT=W/'experiments/tsl9-v4160-startup'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    ledger=load(OUT/'raw-ledger.json');image=Path(ledger['firmware']['path']).read_bytes();assert SHA(image)==ledger['firmware']['sha256'];receipt=load(ledger['baseline_receipt']['path']);assert SHA(Path(ledger['baseline_receipt']['path']).read_bytes())=='7a679a95e4a07e12d3a72e1b1a363780801940d517c621774f843bd7eda3b4dc'
    reader=W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py';assert SHA(reader.read_bytes())=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    ns={'Path':Path,'struct':struct,'SHA':SHA};t=ast.parse(reader.read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(reader),'exec'),ns)
    dec=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(dec.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b'
    fn={'B':image,'BASE':0x8000,'struct':struct,'S':SX};t=ast.parse(dec.read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(dec),'exec'),fn);flow=fn['flow'];b=lambda p,n:image[p-0x8000:p-0x8000+n]
    critical={0x1063A:'17c7ff1f',0x1063E:'0347e797',0x10648:'3337e000',0x1064C:'c547',0x1064E:'b307f702',0x10652:'17a70000',0x10656:'130727ea',0x1066C:'3e97',0x1066E:'83470700',0x10676:'83c70600',0x1067A:'3e97',0x1067C:'03471700',0x10684:'8507',0x10686:'bd8b'}
    def rawcheck(im):
        for pc,h in critical.items():assert im[pc-0x8000:pc-0x8000+len(h)//2].hex()==h
        word=lambda pc:int.from_bytes(im[pc-0x8000:pc-0x8000+4],'little')
        z=word(0x10648);assert z&127==0x33 and z>>7&31==14 and z>>15&31==0 and z>>20&31==14 and z>>12&7==3 and z>>25==0 #SLTU a4,zero,a4.
        z=word(0x1064E);assert z&127==0x33 and z>>7&31==15 and z>>15&31==14 and z>>20&31==15 and z>>12&7==0 and z>>25==1
        hi,lo=word(0x10652),word(0x10656);assert hi&127==0x17 and hi>>7&31==14 and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==14
        assert(0x10652+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff==0x1A4F4
        for pc,rd,rs,imm in[(0x1066E,15,14,0),(0x10676,15,13,0),(0x1067C,14,14,1)]:
            z=word(pc);assert z&0x707f==0x4003 and z>>7&31==rd and z>>15&31==rs and SX(z>>20,12)==imm
        return True
    rawcheck(image);assert 0x10676<0x1067C<0x10686
    cfg=[];pc=0x10630
    while pc<0x1069E:
        n,k,edges,call=flow(pc);cfg.append(dict(PC=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=k,successors=edges,call=call));assert k in('linear','direct_call','return')
        if call:assert pc==0x10694 and call['target']==0x12A08
        pc+=n
    assert pc==0x1069E and cfg[-1]['flow']=='return'
    first={17*(v!=0)for v in range(256)};second={17*(boolean!=0)+counter+1 for boolean in range(256)for counter in range(256)};alloffsets=first|second
    assert first=={0,17}and second==set(range(1,274))and alloffsets==set(range(274))
    alloc=receipt['allocations'];overlaps=[dict(section=n,**a)for n,a in alloc.items()if 0x1A4F4<a['originalVA']+a['bytes']and a['originalVA']<0x1A606]
    assert sorted((a['originalVA'],a['bytes'])for a in overlaps)==[(0x1A518,15),(0x1A528,15),(0x1A538,15)]
    specpath=ROOT/'evidence/data-anchor-integration.json';spec=load(specpath);modes={};oldstorage=None
    for mode,m in receipt['modes'].items():
        e=ns['elf'](m['integrated_object']);assert e['sha256']==m['integrated_sha256'];norm=lambda r:ns['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        numeric=[dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],numeric_target=norm(r),**r)for r in e['relocations']if norm(r)==0x1A4F4];assert not numeric
        ownerrefs=[dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],numeric_target=norm(r),**r)for r in e['relocations']if 0x10630<=norm(r)<0x1069E]
        assert len(ownerrefs)==1 and ownerrefs[0]['numeric_target']==0x10630 and ownerrefs[0]['type']==23 and ownerrefs[0]['sourcePC']==0x107AA
        existing=[]
        actual_relative_targets=[norm(r)&0xfffffffe for r in e['relocations']if r['type']==35]
        assert len(actual_relative_targets)==534 and not any(0x10630<t<0x1069E for t in actual_relative_targets)
        for a in overlaps:
            section=e['byname'][a['section']];obj=e['symbol'][f"__tsl9v4160_readonly_view_{a['originalVA']:x}"]
            assert(section['type'],section['flags'],section['size'])==(1,2,15)and section['data']==b(a['originalVA'],15)and SHA(section['data'])==a['sha256']
            assert(obj['index'],obj['type'],obj['binding'],obj['size'],obj['value'])==(section['index'],1,1,15,0)
            existing.append(dict(section=a['section'],originalVA=a['originalVA'],bytes=15,type=section['type'],flags=section['flags'],align=section['align'],raw_hex=section['data'].hex(),sha256=SHA(section['data']),OBJECT=obj,reuse_without_reallocation=True))
        modes[mode]=dict(actual_object=m['integrated_object'],object_sha256=e['sha256'],new_base_current_numeric_references=numeric,current_owner_entry_references=ownerrefs,actual_relative534_targets=actual_relative_targets,required_existing_readonly_storage=existing)
        if oldstorage is None:oldstorage=existing
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
    new=[]
    for a,z in[(0x1A4F4,0x1A518),(0x1A527,0x1A528),(0x1A537,0x1A538),(0x1A547,0x1A606)]:
        assert all(not(a<x['originalVA']+x['bytes']and x['originalVA']<z)for x in alloc.values())
        new.append(dict(originalVA=a,end_exclusive=z,bytes=z-a,raw_hex=b(a,z-a).hex(),sha256=SHA(b(a,z-a)),kind='RO',ELF_type=1,flags=2,OBJECT_size=z-a,canonical_NOTYPE0_at_start='__tsl9v4160_address_1a4f4'if a==0x1A4F4 else None,observed_read_fragment_not_original_object=True))
    union=sorted([dict(start=a['originalVA'],end_exclusive=a['originalVA']+a['bytes'],bytes=a['bytes'],source='existing',section=a['section'])for a in oldstorage]+[dict(start=a['originalVA'],end_exclusive=a['end_exclusive'],bytes=a['bytes'],source='new')for a in new],key=lambda x:x['start'])
    assert sum(x['bytes']for x in new)==229 and sum(x['bytes']for x in oldstorage)==45 and len(union)==7
    assert union[0]['start']==0x1A4F4 and union[-1]['end_exclusive']==0x1A606 and all(a['end_exclusive']==z['start']for a,z in zip(union,union[1:]))
    direct=[]
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,k,edges,call=flow(pc);targets=(edges if k=='direct_jump'else edges[:1]if k=='conditional_branch'else[])+([call['target']]if call and'target'in call else[])
            for target in targets:
                if 0x10630<target<0x1069E:direct.append(dict(sourcePC=pc,target=target))
            pc+=n
        assert pc==end
    assert not direct
    earlierpath=W/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json';assert SHA(earlierpath.read_bytes())=='e1cdfc1a97429c24c3fbdbbf058ed32c46d3d39f865575a9513d73b92a22d707';earlier=load(earlierpath);relative=earlier['current_known_ingress']['relative_entries'];selfedges=earlier['current_known_ingress']['self_PC_computed_edges'];assert len(relative)==534
    assert sorted(x['cleared_target']for x in relative)==sorted(modes['c']['actual_relative534_targets'])
    assert not any(0x10630<x['cleared_target']<0x1069E for x in relative)and not any(0x10630<x['target']<0x1069E for x in selfedges)
    negatives=[]
    for pc,h in[(0x1064C,'c147'),(0x1066E,'83570700'),(0x1067C,'03571700'),(0x10676,'83d70600')]:
        im=bytearray(image);im[pc-0x8000:pc-0x8000+len(h)//2]=bytes.fromhex(h);reject=False
        try:rawcheck(im)
        except AssertionError:reject=True
        assert reject;negatives.append(dict(PC=pc,replacement_hex=h,rejected=True))
    assert 17+255+1==273 and (255+1)&15==0
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; pDj 110 @ 0x10630; q',ledger['firmware']['path']];rows=json.loads(subprocess.run(cmd,capture_output=True,check=True).stdout.decode());pc=0x10630
    for row in rows:
        n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and'invalid'not in row['disasm'];pc+=n
    assert pc==0x1069E
    result=dict(schema='ID2966-10630-1A4F4-finite-read-union-proof-v1',passed=True,blocking_findings=[],source=ledger['firmware'],baseline_receipt=ledger['baseline_receipt'],modes=modes,new_body_base_not_old59_UND=True,new_canonical_symbol='__tsl9v4160_address_1a4f4',owner_entry=0x10630,owner_end_exclusive=0x1069E,owner_body_SHA256=SHA(b(0x10630,110)),local_CFG=cfg,critical_raw_fields=[dict(PC=p,raw_hex=h)for p,h in sorted(critical.items())],read_domain=dict(base=0x1A4F4,first_bool_source_PC=0x1063E,boolean_normalizer_PC=0x10648,boolean_domain=[0,1],scale_PC=0x1064E,scale=17,first_read_PC=0x1066E,first_offsets=[0,17],counter_source_PC=0x10676,counter_numeric_address=0x20004148,counter_sampled_domain=[0,255],second_read_PC=0x1067C,second_formula='base+17*bool+sampled_u8_counter+1',second_offsets_interval_inclusive=[1,273],read_width=1,union_offsets_interval_inclusive=[0,273],union_bytes=274,read_precedes_counter_AND15_PC=0x10686,lifetime_counter_le15_assumed=False,source_no_wrap=True,source_image_has_all_observed_bytes=True,normalizer_and_address_formation_dominate_reads_under_normal_entry=True,base_register14_overwritten_by_loaded_byte_PC=0x1067C,no_live_base_at_next_direct_call_PC=0x10694),required_existing_readonly_storage=oldstorage,new_fragments=new,observed_readonly_domains=[dict(originalVA=0x1A4F4,end_exclusive=0x1A606,bytes=274,physical_partition=union,new_bytes=229,reused_existing_bytes=45)],new_one_byte_fragments_are_actual_possible_reads_not_padding=True,known_ingress=dict(current550_raw_direct_interior_edges=direct,current_actual_entry_materialization_PC=0x107AA,current_actual_entry_only=True,relative534_interior_targets=[],two_selfPC_dispatch_interior_targets=[],new_other_candidate_bodies_need_additional_ingress_audit=True),negative_raw_fixtures=negatives,counter255_witness=dict(boolean=1,sampled_counter=255,second_read_offset=273,subsequent_written_counter=0),raw_r2_context=rows,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),checker_sha256=SHA(Path(__file__).read_bytes()),limits=['274B is an observed conservative localbyte-read union, not an originalC objectextent.','All originalU8 values are kept; post-readAND15 is never used to shrink the firstcounter sample.','Current550 knownreferences are bounded; newcaptured bodies must becheckedagain forentrybypasses.','Unknownarbitrarydynamicincoming, registercorruption/IRQ, runtimecodemutation and globalaliases remainoutsideproof.','Existing45B must retainsection/type/flags/bytes/providers withno duplicateallocation.'],provider_generated=False,target_execution=False,emulation=False,network=False,hardware=False)
    (OUT/'literal-proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,total_read_domain=274,old_reused=45,new_fragments=[x['bytes']for x in new],new_bytes=229,new_address_not_old_UND=True)))
if __name__=='__main__':main()
