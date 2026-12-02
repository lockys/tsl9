"""Static domain and CFG inventory, never executes the original instructions."""
from pathlib import Path
import ast,hashlib,importlib.util,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
INPUT=W/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/triage'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DEC=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
def main():
    image=FW.read_bytes();assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    b=lambda pc,n:image[pc-0x8000:pc-0x8000+n]
    h=lambda pc:int.from_bytes(b(pc,2),'little');w=lambda pc:int.from_bytes(b(pc,4),'little')
    t=json.loads((INPUT/'triage.json').read_text());rel=json.loads((INPUT/'relationships.json').read_text())
    assert rel['triage_sha256']==SHA((INPUT/'triage.json').read_bytes())
    if (INPUT/'seal.json').exists():
        seal=json.loads((INPUT/'seal.json').read_text())
        for filename,expected in seal['files'].items():assert SHA((INPUT/filename).read_bytes())==expected
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};mod=ast.parse(DEC.read_text())
    exec(compile(ast.Module(body=[n for n in mod.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(DEC),'exec'),ns);flow=ns['flow']
    known={};occupied={}
    for name,a in t['existing_allocations'].items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n=4 if h(pc)&3==3 else 2;assert pc+n<=end
            known[pc]=dict(origin='actual453',section=name,section_offset=pc-a['originalVA'],bytes=n)
            for x in range(pc,pc+n):assert x not in occupied;occupied[x]=pc
            pc+=n
    for g in t['graphs']:
        for row in g['instructions']:
            pc=row['va'];assert b(pc,row['bytes']).hex()==row['raw_hex']
            if pc in known:continue
            known[pc]=dict(origin='new84',entry=g['entry'],bytes=row['bytes'],triage_sha256=SHA((INPUT/'triage.json').read_bytes()))
            for x in range(pc,pc+row['bytes']):assert x not in occupied or occupied[x]==pc;occupied[x]=pc
    followups=[]
    for filename in('followup-10022-triage.json','followup-1805a-triage.json','followup-f47e-triage.json','followup-f9a4-triage.json'):
        path=INPUT/filename;j=json.loads(path.read_text());g=j['graph'];assert j['passed']
        followups.append(dict(path=str(path),sha256=SHA(path.read_bytes()),graph=g))
        for row in g['instructions']:
            pc=row['va'];assert b(pc,row['bytes']).hex()==row['raw_hex']
            if pc in known:continue
            known[pc]=dict(origin='new_followup',entry=g['entry'],bytes=row['bytes'],source_path=str(path),source_sha256=SHA(path.read_bytes()))
            for x in range(pc,pc+row['bytes']):assert x not in occupied or occupied[x]==pc;occupied[x]=pc
    # Each checked sequence supplies an immediate unsigned guard and all operations through JR.
    specs=[dict(site=0x1808E,base=0x1AB04,guard=0x18072,limitPC=0x18066,limit=5,indexreg=14,limitreg=12,high=0x18076,baseReg=12,shift=0x1807E,addr=0x18080,load=0x18082,addbase=0x1808A,loadedreg=14,normalized='fresh unsigned LBU a4 at18062 followed by unsigned guard<=5; later REM6 is not used to narrow earlier index',extra={0x1805E:'1757ff1f',0x18062:'0347878c',0x18068:'9757ff1f',0x1806C:'83c7d78b',0x18070:'0145',0x18084:'93f61700',0x18088:'0145',0x1808C:'898b'})]
    def proof(im,s):
        hh=lambda pc:int.from_bytes(im[pc-0x8000:pc-0x8000+2],'little');ww=lambda pc:int.from_bytes(im[pc-0x8000:pc-0x8000+4],'little')
        z=hh(s['limitPC'])
        if z&3==1:assert z>>13==2 and z>>7&31==s['limitreg']and SX((z>>12&1)<<5|(z>>2&31),6)==s['limit']
        else:
            z=ww(s['limitPC']);assert z&0x707f==0x13 and z>>7&31==s['limitreg']and z>>15&31==0 and SX(z>>20,12)==s['limit']
        z=ww(s['guard']);assert z&127==0x63 and z>>12&7==6 and z>>15&31==s['limitreg']and z>>20&31==s['indexreg']
        a,l=ww(s['high']),ww(s['high']+4);assert a&127==0x17 and a>>7&31==s['baseReg']and l&0x707f==0x13 and l>>7&31==l>>15&31==s['baseReg']
        assert(s['high']+(a&0xfffff000)+SX(l>>20,12))&0xffffffff==s['base']
        z=hh(s['shift']);assert z&3==2 and z>>13==0 and z>>7&31==s['indexreg']and ((z>>12&1)<<5|(z>>2&31))==2
        for pc,rd,rs in((s['addr'],s['indexreg'],s['baseReg']),(s['addbase'],s['loadedreg'],s['baseReg'])):
            z=hh(pc);assert z&0xf003==0x9002 and z>>7&31==rd and z>>2&31==rs
        z=hh(s['load'])
        if z&3==0:assert z>>13==2 and 8+(z>>7&7)==s['indexreg']and 8+(z>>2&7)==s['loadedreg']and (((z>>10&7)<<3)|((z>>6&1)<<2)|((z>>5&1)<<6))==0
        else:
            z=ww(s['load']);assert z&0x707f==0x2003 and z>>7&31==s['loadedreg']and z>>15&31==s['indexreg']and SX(z>>20,12)==0
        assert hh(s['site'])==0x8002|(s['loadedreg']<<7)
        for pc,hexbytes in s['extra'].items():assert im[pc-0x8000:pc-0x8000+len(hexbytes)//2].hex()==hexbytes
        entries=[]
        for i in range(s['limit']+1):
            raw=ww(s['base']+4*i);pre=(s['base']+raw)&0xffffffff;target=pre&~1
            assert 0x8000<=target<0x1ac00 and (target not in occupied or occupied[target]==target)
            entries.append(dict(index=i,baseVA=s['base'],wordVA=s['base']+4*i,raw_u32=raw,signed_display=SX(raw,32),raw_pre_JR_address=pre,target=target,ADD32_target_addend=pre-target))
        x,y=ww(0x1805E),ww(0x18062);assert x&127==0x17 and x>>7&31==14 and y&0x707f==0x4003 and y>>7&31==y>>15&31==14
        source_address=(0x1805E+(x&0xfffff000)+SX(y>>20,12))&0xffffffff;assert source_address==0x2000C926
        return dict(**s,bytes=4*(s['limit']+1),entries=entries,raw_hex=im[s['base']-0x8000:s['base']-0x8000+4*(s['limit']+1)].hex(),sha256=SHA(im[s['base']-0x8000:s['base']-0x8000+4*(s['limit']+1)]),source_LBU_numeric_address=source_address,source_load_PC=0x18062,source_read_width=1,source_LBU_domain=[0,255],guard_domain=[0,s['limit']],whole_object_extent_proved=False)
    tables=[proof(image,s)for s in specs];negative=[]
    for s in specs:
        im=bytearray(image);pc=s['guard'];im[pc-0x8000:pc-0x8000+4]=(w(pc)^0x2000).to_bytes(4,'little')
        try:proof(im,s)
        except AssertionError:negative.append(dict(site=s['site'],mutation='unsigned BLTU to signed BLT',rejected=True))
        else:raise AssertionError('signed mutation accepted')
    roots=sorted({x['target']for s in tables for x in s['entries']});allnodes={};graphs=[]
    # Family contains all known table-case addresses. Only explicit outward control can stop by policy.
    family=(0x1805A,0x180F0)
    for root in roots:
        pending=[root];nodes={};out=[];calls=[];indirect=[]
        while pending:
            pc=pending.pop()
            if pc in nodes:continue
            if pc in known:out.append(dict(target=pc,kind='known_boundary',identity=known[pc]));continue
            assert 0x8000<=pc<0x1ac00 and pc not in occupied and len(nodes)<8192
            n,kind,edges,call=flow(pc);assert kind!='unsupported_or_invalid'and pc+n<=0x1ac00
            assert not any(x in occupied for x in range(pc,pc+n))
            if kind in('indirect_tail','indirect_call'):indirect.append(dict(site=pc,flow=kind,finite_spec=next((s['base']for s in specs if s['site']==pc),None)))
            row=dict(va=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=kind,successors=edges);nodes[pc]=row
            if call:calls.append(dict(site=pc,**call))
            for target in edges:
                if target in known:out.append(dict(sourcePC=pc,target=target,kind='known_code_edge',source_flow=kind,identity=known[target]))
                elif not family[0]<=target<family[1]and kind!='linear':out.append(dict(sourcePC=pc,target=target,kind='external_direct_control',source_flow=kind))
                else:pending.append(target)
        for pc,row in nodes.items():
            if pc in allnodes:assert allnodes[pc]==row
            allnodes[pc]=row
        graphs.append(dict(entry=root,inventory_family=family,family_not_original_function_extent=True,linear_not_hardcut=True,instructions=[nodes[x]for x in sorted(nodes)],outgoing=out,calls=calls,indirect=indirect))
    ranges=[];newoccupancy={}
    for pc,row in sorted(allnodes.items()):
        for x in range(pc,pc+row['bytes']):assert x not in newoccupancy;newoccupancy[x]=pc
        if not ranges or ranges[-1]['end_exclusive']!=pc:ranges.append(dict(originalVA=pc,end_exclusive=pc+row['bytes'],instruction_starts=[pc]))
        else:ranges[-1]['end_exclusive']=pc+row['bytes'];ranges[-1]['instruction_starts'].append(pc)
    for r in ranges:r.update(bytes=r['end_exclusive']-r['originalVA'],raw_hex=b(r['originalVA'],r['end_exclusive']-r['originalVA']).hex(),sha256=SHA(b(r['originalVA'],r['end_exclusive']-r['originalVA'])))
    for s in tables:
        for e in s['entries']:assert e['target']in known or e['target']in allnodes
        bypass=[]
        for pc in sorted(set(known)|set(allnodes)):
            n,kind,edges,call=flow(pc)
            if kind in('direct_jump','conditional_branch'):
                for target in edges if kind=='direct_jump'else edges[:1]:
                    if s['high']<=target<=s['site']:bypass.append(dict(sourcePC=pc,target=target,flow=kind,raw_hex=b(pc,n).hex()))
            if call and 'target'in call and s['high']<=call['target']<=s['site']:bypass.append(dict(sourcePC=pc,target=call['target'],flow='direct_call',raw_hex=b(pc,n).hex()))
        s['known_direct_guard_bypass_hits']=bypass
        s['guard_claim_scope']='Local guarded entry path with original bytes, not arbitrary entry/register corruption; bypass scan limited actual453 plus new84/four followups and these cases.'
    wins={(r['originalVA'],r['end_exclusive'])for r in ranges}
    for s in specs:wins.add((s['limitPC'],s['site']+2))
    wins.add((0x1805E,0x18066))
    for s in tables:
        for e in s['entries']:
            n=4 if h(e['target'])&3==3 else 2;wins.add((e['target'],e['target']+n))
    wins=sorted(wins);cmd=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in wins)+'; q',str(FW)]
    run=subprocess.run(cmd,capture_output=True,check=True);txt=run.stdout.decode();jd=json.JSONDecoder();parts=[];p=0
    while p<len(txt):
        while p<len(txt)and txt[p].isspace():p+=1
        if p==len(txt):break
        row,p=jd.raw_decode(txt,p);parts.append(row)
    assert len(parts)==len(wins);rawcontexts=[];by={}
    for (a,z),rows in zip(wins,parts):
        pc=a
        for row in rows:
            n=4 if h(pc)&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and 'invalid'not in row['disasm']and 'illegal'not in row['disasm'];by[pc]=row['disasm'];pc+=n
        assert pc==z;rawcontexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    for row in allnodes.values():row['disassembly']=by[row['va']]
    for g in graphs:
        for row in g['instructions']:row['disassembly']=by[row['va']]
    for s in tables:
        for e in s['entries']:e['first_instruction_disassembly']=by[e['target']];e['known_identity']=known.get(e['target'])
    callmap={x['site']:x for g in graphs for x in g['calls']};outmap={(x.get('sourcePC'),x['target']):x for g in graphs for x in g['outgoing']}
    refsites=[]
    for pc,row in sorted(allnodes.items()):
        if row['bytes']!=4 or w(pc)&127!=0x17 or pc+4 not in allnodes:continue
        hi,lo=w(pc),w(pc+4);reg=hi>>7&31
        op=lo&127;funct=lo>>12&7;source=lo>>15&31
        if source!=reg:continue
        if op in(3,0x13,0x67):imm=SX(lo>>20,12)
        elif op==0x23:imm=SX((lo>>25)<<5|(lo>>7&31),12)
        else:continue
        target=(pc+(hi&0xfffff000)+imm)&0xffffffff
        role='address_materialization_only'if op==0x13 else'load_numeric_address'if op==3 else'store_numeric_address'if op==0x23 else'control_pointer'
        refsites.append(dict(highPC=pc,lowPC=pc+4,target=target,role=role,low_opcode=op,low_funct3=funct,raw_hex=b(pc,8).hex()))
    def identity(target):
        k=known.get(target)
        prior=[dict(symbol=n,originalVA=v)for n,v in t['prior_undefined_symbol_identity'].items()if v==target]
        if k is None:return dict(target=target,kind='new_external_code_obligation',ABI_proved=False,prior_undefined_identities=prior,keep_prior_address_NOTYPE_identity=True if any(x['symbol'].startswith('__tsl9v4160_address_')for x in prior)else None)
        if k['origin']!='actual453':
            matches=[f for f in rel['proposed_physical_fragments']if f['start']<=target<f['end_exclusive']]
            fk=[dict(path=f['path'],sha256=f['sha256'],owner_entry=f['graph']['entry'],matching_instruction=[r for r in f['graph']['instructions']if r['va']==target],physical_ranges=f['graph']['reachable_ranges'])for f in followups if any(r['va']==target for r in f['graph']['instructions'])]
            return dict(target=target,**k,fragment_base_offsets=[dict(base=f['start'],offset=target-f['start'],sha256=f['sha256'])for f in matches],followup_CFG_boundary_evidence=fk,boundary_raw_hex=b(target,k['bytes']).hex())
        symbols=[s for s in t['baseline_real_symbols']if s['section']==k['section']and s['originalVA']<=target]
        exact=[s for s in symbols if s['originalVA']==target]
        extra={}
        if not exact:
            evidence_path=W/'experiments/tsl9-v4160-startup/evidence/post-table-code-cfg.json'
            receipt=json.loads(Path(t['baseline_receipt']).read_text());assert SHA(evidence_path.read_bytes())==receipt['source_files']['evidence\\post-table-code-cfg.json']
            cfg=json.loads(evidence_path.read_text());proofrows=[dict(owner_root=g['entry'],instruction=row)for g in cfg['graphs']for row in g['instructions']if row['va']==target]
            assert proofrows and all(p['instruction']['raw_hex']==b(target,k['bytes']).hex()for p in proofrows)
            a=t['existing_allocations'][k['section']]
            extra=dict(boundary_CFG_evidence=dict(path=str(evidence_path),sha256=SHA(evidence_path.read_bytes()),matching_rows=proofrows),whole_existing_section=dict(originalVA=a['originalVA'],bytes=a['bytes'],sha256=SHA(b(a['originalVA'],a['bytes']))),required_view=dict(name=f'__tsl9v4160_existing_code_{target:x}',section=k['section'],offset=k['section_offset'],type='NOTYPE',size=0,role='existing_code_section_relative_view_no_storage',allocate_new_bytes=False,ABS_allowed=False))
        return dict(target=target,**k,boundary_raw_hex=b(target,k['bytes']).hex(),exact_public_symbols=exact,base_plus_addend_options=[dict(symbol=s['name'],base=s['originalVA'],addend=target-s['originalVA'])for s in symbols],section_relative_NOTYPE_view_if_no_public=not exact,**extra)
    refs=sorted({x['target']for x in outmap.values()}|{x['target']for x in callmap.values()if'target'in x})
    relation=dict(schema='ID2966-1808E-finite-case-storage-relations-v1',tables=tables,new_physical_ranges=ranges,graphs=graphs,new_call_sites=list(callmap.values()),known_code_edges=list(outmap.values()),target_identities=[identity(x)for x in refs],PCREL_references=refsites,existing_code_views=[dict(s,role='existing_code_section_relative_view_no_storage',allocate_new_storage=False)for s in t['baseline_real_symbols']if s['name'].startswith('__tsl9v4160_existing_code_')],table_encoding='raw_u32=(cleared_target+ADD32_target_addend-baseVA) modulo 2^32; preserve ADD/SUB semantic expression, even if final original word unchanged',fixed_originalVA=True,ABI_or_original_function_extent_proved=False)
    result=dict(schema='ID2966-1808E-finite-dispatch-review-v1',passed=True,source=dict(path=str(FW),sha256=SHA(image)),input_triage=dict(path=str(INPUT/'triage.json'),sha256=SHA((INPUT/'triage.json').read_bytes())),input_relationships=dict(path=str(INPUT/'relationships.json'),sha256=SHA((INPUT/'relationships.json').read_bytes())),followup_inputs=[dict(path=f['path'],sha256=f['sha256'])for f in followups],tables=tables,negative=negative,roots=roots,graphs=graphs,new_instructions=[allnodes[x]for x in sorted(allnodes)],new_physical_ranges=ranges,new_bytes=len(newoccupancy),new_instruction_count=len(allnodes),rawcontexts=rawcontexts,r2=dict(path=str(R2),sha256=SHA(R2.read_bytes()),command=cmd),decoder=dict(path=str(DEC),sha256=SHA(DEC.read_bytes())),inspect_script_sha256=SHA(Path(__file__).read_bytes()),unknown_indirect=[x for g in graphs for x in g['indirect']if x['finite_spec']is None],scope='actual453 plus new84/four followups reused; explicit family outward tails external, no original function extent/ABI proof',target_execution=False,emulation=False,network=False,native_generated=False)
    (OUT/'dispatch-proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    (OUT/'dispatch-relationships.json').write_text(json.dumps(relation,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,tables=len(tables),RO_bytes=sum(x['bytes']for x in tables),roots=len(roots),new_bytes=len(newoccupancy),instructions=len(allnodes),ranges=[(hex(r['originalVA']),hex(r['end_exclusive']),r['bytes'])for r in ranges],unknown_indirect=result['unknown_indirect'])))
if __name__=='__main__':main()
