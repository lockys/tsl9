"""R61 bounded static decoder/CFG audit; no firmware execution or emulation.

Only explicitly admitted code spans are read semantically. Calls are opaque
returning boundaries, and graph reachability is syntactic, not path feasibility.
"""
import collections, hashlib, json, pathlib, subprocess

OWN = pathlib.Path(__file__).resolve().parent
ROOT = OWN.parents[3]
BIN = ROOT / 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN = ROOT / 'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
PRODUCT = pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
SKILL = pathlib.Path('C:/Users/locky/.agents/skills/reverse-engineer-anything/SKILL.md')
R2 = pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SPANS = [(0x8386,0x843a),(0x10bdc,0x10c16),(0x10cfe,0x10d2e),
         (0x10d2e,0x10f74),(0x17dfa,0x17e26),(0x94e6,0x952c),
         (0x10af6,0x10b5c),(0x17d52,0x17dfa)]
GUARDS = {}

def sha(path):
    h = hashlib.sha256()
    with pathlib.Path(path).open('rb') as f:
        for part in iter(lambda:f.read(1048576),b''): h.update(part)
    return h.hexdigest()

def pin(path, expected=None):
    p = pathlib.Path(path); actual = sha(p)
    if expected is not None: assert actual == expected, (str(p),actual,expected)
    GUARDS[str(p)] = actual
    return p

def sx(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value

def decode_edge(pc, raw):
    h = int.from_bytes(raw[:2],'little')
    if h & 3 == 3:
        w = int.from_bytes(raw,'little'); op = w & 127
        if op == 111:
            d = sx(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21)
            return dict(kind='direct',rd=(w>>7)&31,target=(pc+d)&0xffffffff)
        if op == 99:
            d = sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13)
            return dict(kind='conditional',target=(pc+d)&0xffffffff,funct3=(w>>12)&7,rs1=(w>>15)&31,rs2=(w>>20)&31)
        if op == 103:
            return dict(kind='indirect',rd=(w>>7)&31,rs1=(w>>15)&31,immediate=sx(w>>20,12))
    else:
        q = h & 3; f = h >> 13
        if q == 1 and f in (1,5):
            d = sx(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)
            return dict(kind='direct',rd=1 if f==1 else 0,target=(pc+d)&0xffffffff)
        if q == 1 and f in (6,7):
            d = sx(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9)
            return dict(kind='conditional',target=(pc+d)&0xffffffff,rs1=8+((h>>7)&7),zero_equal=f==6)
        if q == 2 and f == 4 and (h>>2)&31 == 0:
            return dict(kind='indirect',rd=1 if (h>>12)&1 else 0,rs1=(h>>7)&31,immediate=0)
    return None

def pc_pair(rows, index):
    hi = rows[index]
    if hi['size'] != 4: return None
    w = int.from_bytes(bytes.fromhex(hi['bytes']),'little')
    if w & 127 != 23: return None
    if index+1 == len(rows): return dict(hi_pc=hi['addr'],unpaired=True)
    lo = rows[index+1]; v = int.from_bytes(bytes.fromhex(lo['bytes']),'little')
    if lo['size'] != 4 or (v>>15)&31 != (w>>7)&31 or v&127 not in (3,19,35):
        return dict(hi_pc=hi['addr'],unpaired=True,next_pc=lo['addr'])
    op=v&127; form='S' if op==35 else 'I'; f=(v>>12)&7
    if op==35:
        imm=sx((v>>25)<<5|(v>>7)&31,12);use='write';width={0:1,1:2,2:4}[f]
    else:
        imm=sx(v>>20,12);use='read' if op==3 else 'address'
        width={0:1,1:2,2:4,4:1,5:2}[f] if op==3 else 0
        if op==19: assert f==0
    target=(hi['addr']+(w&0xfffff000)+imm)&0xffffffff
    return dict(hi_pc=hi['addr'],lo_pc=lo['addr'],hi_register=(w>>7)&31,
        lo_form=form,use=use,access_bytes=width,computed_original_target=target,
        hi_opcode=hi['opcode'],lo_opcode=lo['opcode'],hi_bytes=hi['bytes'],lo_bytes=lo['bytes'],
        target_is_selected_function_entry=target in {s for s,e in SPANS},
        contents_or_allocation_or_ABI_proved=False)

def inspect_span(start,end,rows,canonical,raw):
    selected=[q for q in canonical if start<=q['addr']<end]
    pc=start; mismatches=[]; edges=[]; pairs=[]
    for i,q in enumerate(rows):
        assert q['addr']==pc
        b=bytes.fromhex(q['bytes']);assert len(b)==q['size'] and b==raw[pc-start:pc-start+len(b)]
        assert pc+len(b)<=end
        c=selected[i] if i<len(selected) else None
        if c is None or any(q[k]!=c[k] for k in ('addr','size','bytes','opcode')):
            mismatches.append(dict(fresh={k:q[k]for k in('addr','size','bytes','opcode')},canonical=c))
        e=decode_edge(pc,b)
        if e:
            if 'target' in e: assert e['target']==q.get('jump'),(q,e)
            edges.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],instruction=q['opcode'],**e))
        p=pc_pair(rows,i)
        if p is not None:pairs.append(p)
        pc+=q['size']
    assert pc==end
    if len(rows)!=len(selected):mismatches.append(dict(fresh_count=len(rows),canonical_count=len(selected)))
    by={q['addr']:q for q in rows}; emap={e['pc']:e for e in edges};succ={p:[]for p in by}
    calls=[];tails=[];jumps=[];branches=[];indirect=[];returns=[];leaders={start}
    for q in rows:
        pc=q['addr'];nxt=pc+q['size'];e=emap.get(pc)
        if e and e['kind']=='conditional':
            assert e['target']in by and nxt in by
            succ[pc]=[e['target'],nxt];branches.append(e);leaders.update(succ[pc])
        elif e and e['kind']=='direct':
            assert e['rd']in(0,1)
            if e['rd']==1:
                assert nxt in by;succ[pc]=[nxt];calls.append(e);leaders.add(nxt)
            elif e['target']in by:
                succ[pc]=[e['target']];jumps.append(e);leaders.add(e['target'])
            else:tails.append(e)
            if nxt in by:leaders.add(nxt)
        elif e and e['kind']=='indirect':
            if e['rd']==1:
                assert nxt in by;succ[pc]=[nxt];indirect.append(e);leaders.add(nxt)
            else:
                assert(e['rd'],e['rs1'],e['immediate'])==(0,1,0);returns.append(e)
            if nxt in by:leaders.add(nxt)
        else:
            assert nxt in by,(hex(pc),q)
            succ[pc]=[nxt]
    reachable=set();todo=[start]
    while todo:
        p=todo.pop()
        if p in reachable:continue
        reachable.add(p);todo.extend(succ[p])
    blocks=[];ordered=sorted(leaders)
    for i,p in enumerate(ordered):
        finish=ordered[i+1]if i+1<len(ordered)else end
        chunk=[q for q in rows if p<=q['addr']<finish]
        if chunk:blocks.append(dict(start=p,end_exclusive=finish,instructions=len(chunk),last_pc=chunk[-1]['addr'],successors=succ[chunk[-1]['addr']]))
    localpairs=[p for p in pairs if not p.get('unpaired')]
    return dict(start=start,end_exclusive=end,code_bytes=len(raw),instructions=len(rows),
        code_sha256=hashlib.sha256(raw).hexdigest(),fresh_raw_canonical_complete=not mismatches,
        canonical_mismatches=mismatches,rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],
        control_edges=edges,direct_calls=calls,external_tail_jumps=tails,local_jumps=jumps,
        conditional_branches=branches,indirect_calls=indirect,returns=returns,adjacent_PC_pairs=pairs,
        PC_pair_counts=dict(total=len(localpairs),unpaired=sum(bool(p.get('unpaired'))for p in pairs),
            forms=dict(collections.Counter(p['lo_form']for p in localpairs)),uses=dict(collections.Counter(p['use']for p in localpairs))),
        stack_pointer_operations=[dict(pc=q['addr'],instruction=q['opcode'])for q in rows if q['opcode'].startswith(('addi sp,','mv sp,'))],
        CFG=dict(nodes=len(rows),edges=sum(len(v)for v in succ.values()),blocks=blocks,
            reachable_instruction_nodes=len(reachable),unreachable_instruction_addresses=sorted(set(by)-reachable),
            maximum_reachable_end_exclusive=max(p+by[p]['size']for p in reachable),
            all_local_branch_jump_targets_are_instruction_boundaries=True,fallthrough_beyond_END=False,
            calls_assumed_return_for_graph_only=True,path_feasibility_or_callability_or_termination_proved=False))

def main():
    pin(__file__);pin(SKILL);pin(SKILL.parent/'references/native-and-artifacts.md');pin(R2)
    pin(BIN,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')
    canonical=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
    manifest=pin(PRODUCT/'export-manifest.json','2c5a3a9ff68fbe174e5d7d6186cc76bb6a303db4ddf6ad8d0d9aaaf5655e1d31')
    product=json.loads(manifest.read_text('utf-8'))
    assert product['round']==60 and len(product['files'])==337 and product['source_model_inputs']==234
    commands=';'.join(f'pDj {e-s} @ {hex(s)}'for s,e in SPANS)
    cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',commands,str(BIN)]
    run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
    decoder=json.JSONDecoder();remaining=run.stdout;decoded=[]
    while remaining.strip():
        remaining=remaining.lstrip();value,used=decoder.raw_decode(remaining);decoded.append(value);remaining=remaining[used:]
    assert len(decoded)==len(SPANS)
    results=[]
    with BIN.open('rb')as f:
        for (s,e),rows in zip(SPANS,decoded):
            f.seek(s-0x8000);raw=f.read(e-s)
            results.append(inspect_span(s,e,rows,canonical,raw))
    totals=dict(functions=len(results),code_bytes=sum(r['code_bytes']for r in results),
        instructions=sum(r['instructions']for r in results),direct_calls=sum(len(r['direct_calls'])for r in results),
        external_tails=sum(len(r['external_tail_jumps'])for r in results),indirect_calls=sum(len(r['indirect_calls'])for r in results),
        conditional_branches=sum(len(r['conditional_branches'])for r in results),local_jumps=sum(len(r['local_jumps'])for r in results),
        PC_pairs=sum(r['PC_pair_counts']['total']for r in results),unpaired_AUIPC=sum(r['PC_pair_counts']['unpaired']for r in results))
    assert totals['code_bytes']==1252 and totals['instructions']==442
    assert all(r['fresh_raw_canonical_complete']for r in results)
    assert all(r['CFG']['maximum_reachable_end_exclusive']==r['end_exclusive']for r in results)
    # Metadata-only evidence of the original maximum-window conflict. It is
    # outside the narrowed 8386 function and no fresh raw read is made there.
    c8516=next(q for q in canonical if q['addr']==0x8516)
    assert c8516['size']==4 and c8516['opcode']=='illegal'
    assert all(sha(p)==h for p,h in GUARDS.items())
    out=dict(schema='R61-independent-admitted-callee-CFG-static-evidence',passed=True,
        product_identity=dict(round=60,files=337,model_inputs=234,manifest_sha256=GUARDS[str(manifest)]),
        source_sha256=GUARDS,r2_command=cmd,r2_stderr=run.stderr.strip(),totals=totals,functions=results,
        admission_corrections=[dict(old_max_end=0x17e24,new_end=0x17e26,instruction_start=0x17e22,size=4,reason='whole JAL x0'),
          dict(old_max_end=0x952a,new_end=0x952c,instruction_start=0x952a,size=2,reason='include RET'),
          dict(initial_max_span=[0x8386,0x8518],selected_span=[0x8386,0x843a],canonical_record={k:c8516[k]for k in('addr','size','bytes','opcode')},
            conflict_outside_selected_function=True,fresh_raw_read_of_conflicting_neighbor=False)],
        original_data_or_unadmitted_callee_read=False,target_compiled=False,target_executed=False,
        emulated=False,network=False,hardware=False,canonical_or_product_modified=False)
    output=OWN/'static-evidence.json';output.write_text(json.dumps(out,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,path=str(output),bytes=output.stat().st_size,sha256=sha(output),totals=totals,
        ranges=[dict(start=hex(r['start']),end=hex(r['end_exclusive']),bytes=r['code_bytes'],instructions=r['instructions'],unreachable=len(r['CFG']['unreachable_instruction_addresses']))for r in results])))

if __name__=='__main__':main()
