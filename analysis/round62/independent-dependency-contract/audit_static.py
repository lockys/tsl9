"""R62 independent bounded code-only discovery, followed by one fresh r2 batch.

This decodes static immediates/CFG, not register values, firmware behavior or
referenced data. Calls are opaque returning boundaries in the local CFG.
"""
import collections, hashlib, json, pathlib, subprocess

OWN=pathlib.Path(__file__).resolve().parent
ROOT=OWN.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
PRIOR=OWN.parents[1]/'sixty-first-round/independent-callee-contract/static-evidence.json'
MANIFEST=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
SKILL=pathlib.Path('C:/Users/locky/.agents/skills/reverse-engineer-anything/SKILL.md')
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
MAXIMA=[(0x17a22,0x17d52),(0x95ec,0x9770)]
GUARDS={}

def sha(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open('rb')as f:
        for part in iter(lambda:f.read(1048576),b''):h.update(part)
    return h.hexdigest()

def pin(path,expected=None):
    p=pathlib.Path(path);h=sha(p)
    if expected is not None:assert h==expected,(str(p),h,expected)
    GUARDS[str(p)]=h;return p

def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v

def edge(pc,b):
    h=int.from_bytes(b[:2],'little')
    if h&3==3:
        w=int.from_bytes(b,'little');op=w&127
        if op==111:
            im=sx(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21)
            return dict(kind='direct',rd=(w>>7)&31,target=(pc+im)&0xffffffff)
        if op==99:
            im=sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13)
            return dict(kind='conditional',target=(pc+im)&0xffffffff,funct3=(w>>12)&7,rs1=(w>>15)&31,rs2=(w>>20)&31)
        if op==103:return dict(kind='indirect',rd=(w>>7)&31,rs1=(w>>15)&31,immediate=sx(w>>20,12))
    else:
        q=h&3;f=h>>13
        if q==1 and f in(1,5):
            im=sx(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)
            return dict(kind='direct',rd=1 if f==1 else 0,target=(pc+im)&0xffffffff)
        if q==1 and f in(6,7):
            im=sx(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9)
            return dict(kind='conditional',target=(pc+im)&0xffffffff,rs1=8+((h>>7)&7),zero_equal=f==6)
        if q==2 and f==4 and(h>>2)&31==0:
            return dict(kind='indirect',rd=1 if(h>>12)&1 else 0,rs1=(h>>7)&31,immediate=0)
    return None

def successors(q,start,limit):
    pc=q['addr'];nxt=pc+q['size'];e=edge(pc,bytes.fromhex(q['bytes']))
    if e and e['kind']=='conditional':
        assert start<=e['target']<limit,(hex(pc),'conditional target outside admitted maximum')
        return [e['target'],nxt]
    if e and e['kind']=='direct':
        assert e['rd']in(0,1)
        if e['rd']==1:return [nxt]
        return [e['target']]if start<=e['target']<limit else []
    if e and e['kind']=='indirect':
        if e['rd']==1:return [nxt]
        assert(e['rd'],e['rs1'],e['immediate'])==(0,1,0)
        return []
    return [nxt]

def discover(by,start,limit):
    todo=[start];seen={};succ={}
    while todo:
        pc=todo.pop()
        if pc in seen:continue
        assert start<=pc<limit and pc in by,(hex(pc),'admission gap; stop before fresh decoding')
        q=by[pc];assert pc+q['size']<=limit,(hex(pc),'instruction crosses code admission')
        seen[pc]=q;succ[pc]=successors(q,start,limit);todo.extend(succ[pc])
    end=max(pc+q['size']for pc,q in seen.items())
    ordered=sorted(seen);pc=start
    for a in ordered:assert a==pc;pc+=seen[a]['size']
    assert pc==end
    return dict(start=start,maximum_end=limit,end_exclusive=end,code_bytes=end-start,
        reachable_instructions=len(seen),all_contiguous_instructions_reachable=True,
        admission_expansion_needed=False,visited_PC=ordered),[seen[p]for p in ordered]

def pair(rows,i):
    hi=rows[i];b=bytes.fromhex(hi['bytes']);w=int.from_bytes(b,'little')
    if len(b)!=4 or w&127!=23:return None
    assert i+1<len(rows)
    lo=rows[i+1];v=int.from_bytes(bytes.fromhex(lo['bytes']),'little');op=v&127
    assert lo['size']==4 and(lo['addr']==hi['addr']+4)and(v>>15)&31==(w>>7)&31
    assert op in(3,19,35)
    f=(v>>12)&7
    if op==35:form='S';im=sx((v>>25)<<5|(v>>7)&31,12);use='write';width={0:1,1:2,2:4}[f]
    else:
        form='I';im=sx(v>>20,12);use='read'if op==3 else'address'
        width={0:1,1:2,2:4,4:1,5:2}[f]if op==3 else 0
        if op==19:assert f==0
    return dict(hi_pc=hi['addr'],lo_pc=lo['addr'],hi_register=(w>>7)&31,lo_form=form,use=use,
        direct_access_bytes=width,computed_original_target=(hi['addr']+(w&0xfffff000)+im)&0xffffffff,
        hi_bytes=hi['bytes'],lo_bytes=lo['bytes'],hi_opcode=hi['opcode'],lo_opcode=lo['opcode'],
        target_contents_read=False,allocation_or_ownership_or_abi_proved=False)

def inspect(d,rows,expected,raw):
    start=d['start'];end=d['end_exclusive'];pc=start;edges=[];pairs=[]
    assert len(rows)==len(expected)==d['reachable_instructions']
    for i,(q,c)in enumerate(zip(rows,expected)):
        assert q['addr']==pc and all(q[k]==c[k]for k in('addr','size','bytes','opcode'))
        b=bytes.fromhex(q['bytes']);assert len(b)==q['size']and b==raw[pc-start:pc-start+len(b)]
        e=edge(pc,b)
        if e:
            if'target'in e:assert e['target']==q.get('jump')
            edges.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],instruction=q['opcode'],**e))
        p=pair(rows,i)
        if p is not None:pairs.append(p)
        pc+=q['size']
    assert pc==end
    by={q['addr']:q for q in rows};succ={q['addr']:successors(q,start,end)for q in rows};todo=[start];seen=set()
    while todo:
        p=todo.pop()
        if p in seen:continue
        assert p in by;seen.add(p);todo.extend(succ[p])
    assert seen==set(by)
    calls=[e for e in edges if e['kind']=='direct'and e['rd']==1]
    tails=[e for e in edges if e['kind']=='direct'and e['rd']==0 and e['target']not in by]
    branches=[e for e in edges if e['kind']=='conditional']
    jumps=[e for e in edges if e['kind']=='direct'and e['rd']==0 and e['target']in by]
    indirect=[e for e in edges if e['kind']=='indirect'and e['rd']==1]
    returns=[e for e in edges if e['kind']=='indirect'and e['rd']==0]
    return dict(**d,code_sha256=hashlib.sha256(raw).hexdigest(),fresh_raw_canonical_complete=True,
        instructions=len(rows),rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],
        direct_calls=calls,external_tail_jumps=tails,conditional_branches=branches,local_jumps=jumps,
        indirect_calls=indirect,returns=returns,control_edges=edges,adjacent_PC_pairs=pairs,
        GP_operations=[dict(pc=q['addr'],instruction=q['opcode'])for q in rows if'gp'in q['opcode']],
        stack_operations=[dict(pc=q['addr'],instruction=q['opcode'])for q in rows if q['opcode'].startswith(('addi sp,','mv sp,'))],
        CFG=dict(nodes=len(rows),edges=sum(len(v)for v in succ.values()),
            reachable_nodes=len(seen),maximum_reachable_end=end,
            all_local_targets_instruction_boundaries=True,fallthrough_beyond_end=False,
            opaque_calls_assumed_return=True,path_feasibility_or_termination_or_callability_proved=False))

def main():
    pin(__file__);pin(SKILL);pin(SKILL.parent/'references/native-and-artifacts.md');pin(R2)
    pin(BIN,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')
    canonical=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
    prior=json.loads(pin(PRIOR,'3c55be6deedbf2c80732a25e8388406e7483b53e3e135f31b7be53126232b8a4').read_text('utf-8'))
    product=json.loads(pin(MANIFEST,'6c2b06cbd1e515a15926b8d35a593b5f214748eb1eb0757f87646fe014191880').read_text('utf-8'))
    assert(product['round'],len(product['files']),product['source_model_inputs'])==(61,343,237)
    by={q['addr']:q for q in canonical}
    discovered=[discover(by,s,e)for s,e in MAXIMA]
    assert[(d['start'],d['end_exclusive'],d['reachable_instructions'])for d,r in discovered]==[(0x17a22,0x17a84,29),(0x95ec,0x9636,24)]
    commands=';'.join(f"pDj {d['code_bytes']} @ {hex(d['start'])}"for d,r in discovered)
    cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',commands,str(BIN)]
    run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
    decoder=json.JSONDecoder();remaining=run.stdout;fresh=[]
    while remaining.strip():
        remaining=remaining.lstrip();v,n=decoder.raw_decode(remaining);fresh.append(v);remaining=remaining[n:]
    assert len(fresh)==2
    results=[]
    with BIN.open('rb')as f:
        for(d,expected),rows in zip(discovered,fresh):
            f.seek(d['start']-0x8000);raw=f.read(d['code_bytes']);results.append(inspect(d,rows,expected,raw))
    pf={f['start']:f for f in prior['functions']}
    incoming=next(q for q in pf[0x17d52]['direct_calls']if q['target']==0x17a22)
    reference=next(p for p in pf[0x10d2e]['adjacent_PC_pairs']if p['computed_original_target']==0x95ec)
    assert incoming['pc']==0x17d92 and(reference['hi_pc'],reference['lo_pc'])==(0x10ea2,0x10ea6)
    totals=dict(functions=len(results),code_bytes=sum(f['code_bytes']for f in results),
        instructions=sum(f['instructions']for f in results),direct_calls=sum(len(f['direct_calls'])for f in results),
        external_tail_jumps=sum(len(f['external_tail_jumps'])for f in results),
        indirect_calls=sum(len(f['indirect_calls'])for f in results),conditional_branches=sum(len(f['conditional_branches'])for f in results),
        local_jumps=sum(len(f['local_jumps'])for f in results),PC_pairs=sum(len(f['adjacent_PC_pairs'])for f in results),
        GP_operations=sum(len(f['GP_operations'])for f in results))
    assert all(sha(p)==h for p,h in GUARDS.items())
    result=dict(schema='R62-independent-bounded-dependency-static-evidence',passed=True,
        source_sha256=GUARDS,product_identity=dict(round=61,files=343,model_inputs=237,manifest_sha256=GUARDS[str(MANIFEST)]),
        r2_command=cmd,r2_stderr=run.stderr.strip(),fresh_r2_invocations=1,
        bounds_discovered_before_fresh_r2=True,totals=totals,functions=results,
        prior_root_bindings=dict(direct_reference=incoming,address_reference=reference,address_reference_does_not_prove_invocation=True),
        original_data_or_downstream_body_read=False,target_compiled=False,target_executed=False,
        emulated=False,network=False,hardware=False,canonical_or_product_or_parentstage_modified=False)
    out=OWN/'static-evidence.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),totals=totals,
        functions=[dict(start=hex(f['start']),end=hex(f['end_exclusive']),bytes=f['code_bytes'],instructions=f['instructions'])for f in results])))

if __name__=='__main__':main()
