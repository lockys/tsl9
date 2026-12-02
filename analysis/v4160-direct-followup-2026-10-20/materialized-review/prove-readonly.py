"""Finite operand/domain + CFG dominance certificate; no CPU instruction execution."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BUILD=W/'experiments/tsl9-v4160-startup/build/table-extension-7698075fa486487aae0a3d0803f3e3e5'
DEC=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
def main():
    image=FW.read_bytes();assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    receipt=json.loads((BUILD/'verification.json').read_text());assert SHA((BUILD/'verification.json').read_bytes())=='55ce65555d340f7d82b766c4ee2bc962f909fe7f26416b36d788faef5169d546'
    raw=lambda pc,n:image[pc-0x8000:pc-0x8000+n]
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(DEC.read_text())
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(DEC),'exec'),ns);flow=ns['flow']
    expected={
      0xC97E:'bd8b',0xC980:'2302f400',0xC984:'17f7ff1f',0xC988:'0347775a',0xC98C:'630bc704',0xC990:'6361e602',0xC994:'0946',0xC996:'6306c704',0xC9B2:'1946',0xC9B4:'6305c700',0xC9B8:'2146',0xC9BA:'e310c7fe',0xC9BE:'17d70000',0xC9C2:'1307a74f',0xC9C6:'ba97',0xC9C8:'83c70700',0xC9E2:'17d70000',0xC9E6:'1307674e',0xC9EA:'ba97',0xC9EC:'83c70700',
      0xCC20:'3d8b',0xCC22:'c19b',0xCC24:'d98f',0xCC26:'2302f400',0xCC2A:'97d70000',0xCC2E:'9387e727',0xCC32:'3e97',0xCC34:'83470700',
      0xF8BE:'03470600',0xF8C2:'83475400',0xF8C6:'93565700',0xF8CA:'17b70000',0xF8CE:'13076728',0xF8D2:'3697',0xF8D4:'03470700'}
    def operands(im):
        for pc,hx in expected.items():assert im[pc-0x8000:pc-0x8000+len(hx)//2].hex()==hx
        # Decode critical masks/shifts/load widths, besides all exact no-clobber rows.
        for pc,reg in((0xC97E,15),(0xCC20,14)):
            x=int.from_bytes(im[pc-0x8000:pc-0x8000+2],'little')
            assert x&3==1 and x>>13==4 and x>>10&3==2 and 8+(x>>7&7)==reg and SX((x>>12&1)<<5|(x>>2&31),6)==15
        x=int.from_bytes(im[0xF8BE-0x8000:0xF8BE-0x8000+4],'little');assert x&127==3 and x>>12&7==4 and x>>7&31==14 and x>>15&31==12
        x=int.from_bytes(im[0xF8C6-0x8000:0xF8C6-0x8000+4],'little');assert x&0xfe00707f==0x5013 and x>>7&31==13 and x>>15&31==14 and x>>20&31==5
        for pc in(0xC9C8,0xC9EC,0xCC34,0xF8D4):assert int.from_bytes(im[pc-0x8000:pc-0x8000+4],'little')&0x707f==0x4003
    operands(image)
    allcode={}
    for section,a in receipt['allocations'].items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,kind,edges,call=flow(pc);assert pc+n<=end
            allcode[pc]=dict(PC=pc,bytes=n,flow=kind,successors=edges,call=call,section=section,raw_hex=raw(pc,n).hex());pc+=n
        assert pc==end
    def cfg(entry,end):
        pending=[entry];nodes={}
        while pending:
            pc=pending.pop()
            if pc in nodes or not entry<=pc<end:continue
            assert pc in allcode
            r=allcode[pc];nodes[pc]=r
            pending.extend(r['successors'])
        succ={p:[q for q in r['successors']if q in nodes]for p,r in nodes.items()};pred={p:set()for p in nodes}
        for p,qq in succ.items():
            for q in qq:pred[q].add(p)
        dom={p:({entry}if p==entry else set(nodes))for p in nodes};changed=True
        while changed:
            changed=False
            for p in nodes:
                if p==entry:continue
                d={p}|set.intersection(*(dom[q]for q in pred[p]))
                if d!=dom[p]:dom[p]=d;changed=True
        return nodes,succ,pred,dom
    specs=[dict(base=0x19EA8,bytes=16,root=0xC94E,end=0xCC54,normalizer=0xCC20,read=0xCC34,index_source='current a5+1 followed byAND15 intoa4; mask bounds arbitrary u32 regardless earlier RAM writers',domain=list(range(16))),dict(base=0x19EB8,bytes=16,root=0xC94E,end=0xCC54,normalizer=0xC97E,read=0xC9C8,index_source='a5 masked by15 atC97E; selected branch preserves it until addressadd',domain=list(range(16))),dict(base=0x19EC8,bytes=16,root=0xC94E,end=0xCC54,normalizer=0xC97E,read=0xC9EC,index_source='same masked a5 atC97E, different selected branch; no readback of RAM index',domain=list(range(16))),dict(base=0x1AB50,bytes=8,root=0xF860,end=0xF97C,normalizer=0xF8BE,read=0xF8D4,index_source='fresh LBU a4,0(a2) then SRLI a3,a4,5; earlier separate LBU guard not reused',domain=list(range(8)))]
    cache={};proofs=[]
    for s in specs:
        if s['root']not in cache:cache[s['root']]=cfg(s['root'],s['end'])
        nodes,succ,pred,dom=cache[s['root']]
        assert s['normalizer']in dom[s['read']]
        # Ancestors reaching read without crossing the normalizer, intersect descendants of normalizer.
        ancestors=set();pending=[s['read']]
        while pending:
            p=pending.pop()
            if p in ancestors:continue
            ancestors.add(p)
            if p!=s['normalizer']:pending.extend(pred[p])
        assert all(p in expected for p in ancestors),[hex(p)for p in ancestors if p not in expected]
        assert not any(nodes[p]['call']for p in ancestors)
        # Check every known actual392 direct entry into the local CFG. Calls to its regular root are fine.
        ingress=[]
        for pc,r in allcode.items():
            targets=[]
            if r['flow']in('direct_jump','conditional_branch'):targets.extend(r['successors']if r['flow']=='direct_jump'else r['successors'][:1])
            if r['call']and 'target'in r['call']:targets.append(r['call']['target'])
            for target in targets:
                if target not in nodes or s['root']<=pc<s['end']:continue
                pending=[target];seen=set();bad=False
                while pending:
                    p=pending.pop()
                    if p in seen or p==s['normalizer']:continue
                    seen.add(p)
                    if p==s['read']:bad=True;break
                    pending.extend(succ[p])
                assert not bad,(hex(pc),hex(target),'known ingress bypasses normalization')
                ingress.append(dict(sourcePC=pc,target=target,raw_hex=r['raw_hex'],read_reachable_without_normalizer=False))
        data=raw(s['base'],s['bytes']);assert len(data)==s['bytes']
        overlap=[dict(section=name,**a)for name,a in receipt['allocations'].items()if s['base']<a['originalVA']+a['bytes']and a['originalVA']<s['base']+s['bytes']];assert not overlap
        proofs.append(dict(**s,originalVA=s['base'],end_exclusive=s['base']+s['bytes'],raw_hex=data.hex(),sha256=SHA(data),read_width=1,critical_instruction_paths=[nodes[p]for p in sorted(ancestors)],normalizer_dominates_read=True,known_actual392_external_direct_ingress=ingress,overlap_current_allocations=overlap,storage_contract='original address NOTYPE size0 view plus independent observed-byte OBJECT; no guessed original object extent/type',full_original_object_extent_proved=False,arbitrary_indirect_entry_or_alias_absence_proved=False))
    # Finite arithmetic, no instruction stepping: AND15 bounds all u32, SRLI5 of LBU bounds0..7.
    assert {x&15 for x in range(256)}==set(range(16))and {x>>5 for x in range(256)}==set(range(8))
    def bounded_index(value,kind):
        assert type(value)is int and 0<=value<=(0xffffffff if kind=='mask'else 255)
        return value&15 if kind=='mask'else value>>5
    negatives=[]
    for x in(-1,256):
        try:bounded_index(x,'u8')
        except AssertionError:negatives.append(dict(case='outside fresh LBU domain',value=x,rejected=True))
        else:raise AssertionError('u8 out of range accepted')
    for pc in(0xC97E,0xCC20,0xF8C6,0xF8BE):
        im=bytearray(image);im[pc-0x8000]^=4
        try:operands(im)
        except AssertionError:negatives.append(dict(case='raw mask/source/shift mutation',PC=pc,rejected=True))
        else:raise AssertionError('raw mutation accepted')
    wins=[(0xC976,0xC99A),(0xC9B2,0xC9F0),(0xCC1C,0xCC3E),(0xF8AE,0xF8E2)]
    cmd=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in wins)+'; q',str(FW)]
    run=subprocess.run(cmd,capture_output=True,check=True);text=run.stdout.decode();jd=json.JSONDecoder();p=0;parts=[]
    while p<len(text):
        while p<len(text)and text[p].isspace():p+=1
        if p==len(text):break
        rows,p=jd.raw_decode(text,p);parts.append(rows)
    assert len(parts)==len(wins);contexts=[]
    for (a,z),rows in zip(wins,parts):
        pc=a
        for row in rows:
            n=4 if int.from_bytes(raw(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==raw(pc,n).hex()and 'invalid'not in row['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    result=dict(schema='ID2966-four-readonly-carriers56B-static-domain-v1',passed=True,source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(BUILD/'verification.json'),sha256=SHA((BUILD/'verification.json').read_bytes())),proofs=proofs,readonly_bytes=sum(s['bytes']for s in proofs),raw_operand_checks=[dict(PC=p,raw_hex=v)for p,v in expected.items()],negative=negatives,raw_r2_contexts=contexts,r2=dict(path=str(R2),sha256=SHA(R2.read_bytes()),command=cmd),decoder=dict(path=str(DEC),sha256=SHA(DEC.read_bytes())),script_sha256=SHA(Path(__file__).read_bytes()),known_entry_scan_scope='actual392 allocated code instruction boundaries, not arbitrary indirect entries or whole raw image',normal_call_return_edges_are_not_ABI_proof=True,target_execution=False,emulation=False,network=False,native_generated=False)
    (OUT/'readonly-proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,carriers=len(proofs),bytes=result['readonly_bytes'],normalizer_dominates_each_read=True)))
if __name__=='__main__':main()
