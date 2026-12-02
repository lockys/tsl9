"""R63 bounded static service dispatcher + explicitly admitted relative table.

One fresh r2 invocation follows canonical CFG/table boundary discovery. Loading
the sealed R62 decoder only defines host bitfield helpers; no old producer runs.
No firmware execution/emulation, new callee decoding or other data access.
"""
import collections,hashlib,json,pathlib,runpy,struct,subprocess

OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
DECODER=OWN.parents[1]/'sixty-second-round/independent-dependency-contract/audit_static.py'
PRIOR=OWN.parents[1]/'fifty-fifth-round/independent-service-events-link/static-evidence.json'
MANIFEST=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
SKILL=pathlib.Path('C:/Users/locky/.agents/skills/reverse-engineer-anything/SKILL.md')
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
START=0x15378;MAXIMUM=0x16200;TABLE=0x1a378;TABLE_END=0x1a76c;SWITCH=0x153fc
GUARDS={}

def sha(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open('rb')as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def pin(path,expected=None):
    p=pathlib.Path(path);h=sha(p)
    if expected is not None:assert h==expected,(str(p),h,expected)
    GUARDS[str(p)]=h;return p

def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v

def pair(rows,index):
    q=rows[index];w=int.from_bytes(bytes.fromhex(q['bytes']),'little')
    if q['size']!=4 or w&127!=23:return None
    n=rows[index+1];v=int.from_bytes(bytes.fromhex(n['bytes']),'little');op=v&127
    assert n['size']==4 and n['addr']==q['addr']+4 and(v>>15)&31==(w>>7)&31 and op in(3,19,35)
    form='S'if op==35 else'I';im=sx((v>>25)<<5|(v>>7)&31,12)if op==35 else sx(v>>20,12)
    use='write'if op==35 else'read'if op==3 else'address'
    width={0:1,1:2,2:4,4:1,5:2}[(v>>12)&7]if op in(3,35)else 0
    if op==19:assert(v>>12)&7==0
    return dict(hi_pc=q['addr'],lo_pc=n['addr'],hi_register=(w>>7)&31,lo_form=form,
        use=use,direct_access_bytes=width,computed_original_target=(q['addr']+(w&0xfffff000)+im)&0xffffffff,
        hi_bytes=q['bytes'],lo_bytes=n['bytes'],hi_opcode=q['opcode'],lo_opcode=n['opcode'],
        target_contents_read=False,role_not_inferred_from_address=True)

def graph(rows,edge,targets,limit):
    by={q['addr']:q for q in rows};todo=[START];seen=set();succ={};gaps=[]
    while todo:
        pc=todo.pop()
        if pc in seen:continue
        if pc not in by or not START<=pc<limit:gaps.append(pc);continue
        q=by[pc]
        if pc+q['size']>limit:gaps.append(pc);continue
        seen.add(pc);n=pc+q['size'];e=edge(pc,bytes.fromhex(q['bytes']))
        if pc==SWITCH:
            assert e==dict(kind='indirect',rd=0,rs1=15,immediate=0)
            nxt=list(targets)
        elif e and e['kind']=='conditional':nxt=[e['target'],n]
        elif e and e['kind']=='direct':
            assert e['rd']in(0,1)
            nxt=[n]if e['rd']==1 else[e['target']]if START<=e['target']<limit else[]
        elif e and e['kind']=='indirect':
            if e['rd']==1:nxt=[n]
            else:
                assert(e['rd'],e['rs1'],e['immediate'])==(0,1,0)
                nxt=[]
        else:nxt=[n]
        succ[pc]=nxt;todo.extend(nxt)
    return seen,succ,sorted(set(gaps))

def main():
    pin(__file__);pin(SKILL);pin(SKILL.parent/'references/native-and-artifacts.md');pin(R2)
    pin(BIN,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')
    canonical=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
    pin(DECODER)
    helpers=runpy.run_path(str(DECODER));assert helpers['__name__']=='<run_path>';edge=helpers['edge']
    prior=json.loads(pin(PRIOR,'e43523db8bbba11be9f763be4d017f5e81dd4fe5f0f38d80b9a7269aca969d3f').read_text('utf-8'))
    product=json.loads(pin(MANIFEST,'3b5a452d877348e2283b75823a5cd3233500435b5e7630680dcb4b4e26f6f13a').read_text('utf-8'))
    assert(product['round'],len(product['files']),product['source_model_inputs'])==(62,349,240)
    with BIN.open('rb')as f:f.seek(TABLE-0x8000);table_raw=f.read(TABLE_END-TABLE)
    assert len(table_raw)==1012
    words=struct.unpack('<253i',table_raw);targets=[(TABLE+w)&0xffffffff for w in words]
    # Only visited code is interpreted while discovering the exact extent.
    seen,pre_succ,gaps=graph(canonical,edge,targets,MAXIMUM)
    assert not gaps,('need new code admission before fresh r2',[hex(p)for p in gaps])
    by={q['addr']:q for q in canonical};end=max(p+by[p]['size']for p in seen)
    selected=[q for q in canonical if START<=q['addr']<end]
    assert end==0x1611e and len(seen)==len(selected)==1419
    assert{q['addr']for q in selected}==seen
    pc=START
    for q in selected:assert q['addr']==pc;pc+=q['size']
    assert pc==end
    cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {end-START} @ {hex(START)}',str(BIN)]
    run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
    rows=json.loads(run.stdout)
    with BIN.open('rb')as f:f.seek(START-0x8000);raw=f.read(end-START)
    assert len(rows)==len(selected)
    edges=[];pairs=[];pc=START
    for i,(q,c)in enumerate(zip(rows,selected)):
        assert q['addr']==pc and all(q[k]==c[k]for k in('addr','size','bytes','opcode'))
        b=bytes.fromhex(q['bytes']);assert len(b)==q['size']and b==raw[pc-START:pc-START+len(b)]
        e=edge(pc,b)
        if e:
            if'target'in e:assert e['target']==q.get('jump')
            edges.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],instruction=q['opcode'],**e))
        p=pair(rows,i)
        if p is not None:pairs.append(p)
        pc+=q['size']
    assert pc==end
    reached,succ,gaps=graph(rows,edge,targets,end)
    assert not gaps and reached==seen and succ==pre_succ
    calls=[e for e in edges if e['kind']=='direct'and e['rd']==1]
    tails=[e for e in edges if e['kind']=='direct'and e['rd']==0 and e['target']not in reached]
    local=[e for e in edges if e['kind']=='direct'and e['rd']==0 and e['target']in reached]
    branches=[e for e in edges if e['kind']=='conditional']
    indirect=[e for e in edges if e['kind']=='indirect'and e['rd']==1]
    returns=[e for e in edges if e['kind']=='indirect'and e['rd']==0 and e['rs1']==1]
    switch=[e for e in edges if e['pc']==SWITCH]
    assert len(switch)==1 and switch[0]['rs1']==15 and len(returns)==1 and returns[0]['pc']==0x15544
    assert[(p['hi_pc'],p['lo_pc'],p['computed_original_target'])for p in pairs]==[
        (0x153d2,0x153d6,0x152d2),(0x153ea,0x153ee,TABLE),(0x16110,0x16114,0x99c6)]
    incoming=next(f for f in prior['functions']if f['start']=='0x111d2')
    assert incoming['full_raw_canonical_match']and(incoming['bytes'],incoming['instructions'])==(236,83)
    incoming_calls=[e for e in prior['direct_edges']if e['function']=='0x111d2'and e['target']=='0x15378']
    assert[e['site']for e in incoming_calls]==['0x1123a','0x112b6']
    gp=[dict(pc=q['addr'],instruction=q['opcode'])for q in rows if'gp'in q['opcode']]
    totals=dict(code_bytes=len(raw),instructions=len(rows),direct_calls=len(calls),external_tails=len(tails),
        local_jumps=len(local),conditional_branches=len(branches),indirect_calls=len(indirect),
        computed_switches=len(switch),returns=len(returns),PC_pairs=len(pairs),GP_operations=len(gp),
        table_bytes=len(table_raw),table_ordinals=len(words),table_unique_targets=len(set(targets)))
    assert all(sha(p)==h for p,h in GUARDS.items())
    result=dict(schema='R63-independent-service-static-evidence',passed=True,
        source_sha256=GUARDS,product_identity=dict(round=62,files=349,model_inputs=240,manifest_sha256=GUARDS[str(MANIFEST)]),
        start=START,end_exclusive=end,maximum_code_admission=MAXIMUM,code_sha256=hashlib.sha256(raw).hexdigest(),
        r2_command=cmd,r2_stderr=run.stderr.strip(),fresh_r2_invocations=1,bounds_discovered_before_fresh_r2=True,
        reused_sealed_decoder_definitions_only=True,reran_old_producer=False,totals=totals,
        fresh_raw_canonical_complete=True,rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],
        control_edges=edges,direct_calls=calls,external_tails=tails,local_jumps=local,conditional_branches=branches,
        indirect_calls=indirect,computed_switch=switch[0],returns=returns,adjacent_PC_pairs=pairs,GP_operations=gp,
        relative_table=dict(base=TABLE,end_exclusive=TABLE_END,bytes=len(table_raw),sha256=hashlib.sha256(table_raw).hexdigest(),
            signed_relative_to_table_base=True,ordinals=[dict(ordinal=i,word_bytes=table_raw[i*4:i*4+4].hex(),signed_offset=w,target=targets[i])for i,w in enumerate(words)],
            target_frequencies=[dict(target=t,ordinals=[i for i,x in enumerate(targets)if x==t])for t in sorted(set(targets))],
            all_target_instruction_boundaries=all(t in reached for t in targets),duplicates_preserved=True),
        CFG=dict(nodes=len(rows),instruction_edges_preserving_table_ordinals=sum(len(v)for v in succ.values()),
            instruction_edges_deduplicated=sum(len(set(v))for v in succ.values()),reachable_nodes=len(reached),
            unreachable_addresses=[],all_local_targets_instruction_boundaries=True,fallthrough_beyond_end=False,
            opaque_calls_assumed_return=True,JR_uses_only_admitted_table_targets=True,
            semantic_path_feasibility_or_termination_or_callability_proved=False),
        incoming_retained=dict(source=str(PRIOR),source_sha256=GUARDS[str(PRIOR)],start=0x111d2,end_exclusive=0x112be,
            bytes=236,instructions=83,fresh_redecode=False,records=incoming['records'],calls=incoming_calls),
        admission_history=[dict(maximum=0x15500,required_conditional_target=0x1553a,sites=[0x1539a,0x153e6],not_complete_body_or_oracle=True),
            dict(maximum=0x15600,required_table_target_min_outside=0x15606,required_table_target_max=0x160fa,not_complete_body_or_oracle=True),
            dict(maximum=MAXIMUM,closed_end=end,expansion_needed=False)],
        new_data_read_only_explicit_table=True,other_original_data_or_downstream_body_read=False,
        target_compiled=False,target_executed=False,emulated=False,network=False,hardware=False,
        canonical_or_product_or_parentstage_modified=False)
    out=OWN/'static-evidence.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),totals=totals,
        start=hex(START),end=hex(end),CFG=result['CFG'])))

if __name__=='__main__':main()
