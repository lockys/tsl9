"""Seal existing R63 static results; no r2, old producer or target execution."""
import collections,hashlib,json,pathlib,sys

OWN=pathlib.Path(__file__).resolve().parent

def sha(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open('rb')as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def main():
    names=['audit_static.py','static-evidence.json','contract.json','README.md','final_audit.py']
    assert set(p.name for p in OWN.iterdir())==set(names)
    e=json.loads((OWN/'static-evidence.json').read_text('utf-8'))
    c=json.loads((OWN/'contract.json').read_text('utf-8'))
    assert e['passed']and sha(OWN/'static-evidence.json')==c['evidence_sha256']
    guards=[]
    for p,h in e['source_sha256'].items():
        assert sha(p)==h,(p,'input changed before seal')
        guards.append(dict(path=p,sha256=h,bytes=pathlib.Path(p).stat().st_size))
        if p.endswith('sixty-second-round\\independent-dependency-contract\\audit_static.py'):
            assert h=='8632af12dadfd09ac6ece424c3b120e94b3addd040bcff3bbbf4cf14f23841c6'
    expected=dict(code_bytes=3494,instructions=1419,direct_calls=37,external_tails=170,local_jumps=2,
        conditional_branches=14,indirect_calls=0,computed_switches=1,returns=1,PC_pairs=3,
        GP_operations=4,table_bytes=1012,table_ordinals=253,table_unique_targets=171)
    assert e['totals']==expected
    assert(e['start'],e['end_exclusive'],e['maximum_code_admission'])==(0x15378,0x1611e,0x16200)
    assert e['fresh_r2_invocations']==1 and e['bounds_discovered_before_fresh_r2']
    assert e['reused_sealed_decoder_definitions_only']and not e['reran_old_producer']
    by={q['addr']:q for q in e['rows']};emap={q['pc']:q for q in e['control_edges']}
    assert len(by)==1419 and min(by)==0x15378 and max(by)+by[max(by)]['size']==0x1611e
    key={0x15378:'addi sp, sp, -16',0x1537c:'addi s1, gp, 84',0x15380:'lw a5, 0(s1)',
        0x15386:'lbu a5, 4(a5)',0x1538c:'andi a5, a5, 8',0x15394:'andi a5, a5, 255',
        0x153ac:'sb zero, 357(gp)',0x153bc:'addi s2, a0, -1',0x153c6:'mv s0, a0',
        0x153de:'andi s2, s2, 255',0x153f6:'lw a5, 0(s2)',0x153fa:'add a5, a5, a4',
        0x153fc:'jr a5',0x15544:'ret',0x15ddc:'lbu a0, 356(gp)',0x15dea:'andi a0, a0, 255',
        0x15df0:'sltu a0, a5, a0',0x15df4:'addi a0, a0, 13'}
    for pc,op in key.items():assert by[pc]['opcode']==op,(hex(pc),by[pc]['opcode'],op)
    assert[(p['hi_pc'],p['lo_pc'],p['computed_original_target'])for p in e['adjacent_PC_pairs']]==[
        (0x153d2,0x153d6,0x152d2),(0x153ea,0x153ee,0x1a378),(0x16110,0x16114,0x99c6)]
    assert all(p['lo_form']=='I'and p['use']=='address'for p in e['adjacent_PC_pairs'])
    correction=c['producer_metadata_correction']
    assert correction['original_value']is False and correction['correct_value']is True
    assert e['adjacent_PC_pairs'][1]['target_contents_read']is False
    assert correction['152d2_and_99c6_contents_read']is False and not correction['rerun_producer']
    t=e['relative_table'];ordinals=t['ordinals']
    assert(t['base'],t['end_exclusive'],t['bytes'])==(0x1a378,0x1a76c,1012)
    assert [q['ordinal']for q in ordinals]==list(range(253))
    raw=b''.join(bytes.fromhex(q['word_bytes'])for q in ordinals)
    assert len(raw)==1012 and hashlib.sha256(raw).hexdigest()==t['sha256']
    targets=[]
    for q in ordinals:
        off=int.from_bytes(bytes.fromhex(q['word_bytes']),'little',signed=True)
        assert q['signed_offset']==off and q['target']==(0x1a378+off)&0xffffffff
        assert q['target']in by;targets.append(q['target'])
    assert len(set(targets))==171 and(min(targets),max(targets))==(0x153fe,0x160fa)
    assert t['duplicates_preserved']and t['all_target_instruction_boundaries']
    assert e['computed_switch']['pc']==0x153fc and e['computed_switch']['rs1']==15
    assert e['returns'][0]['pc']==0x15544
    direct=e['direct_calls']+e['external_tails']
    assert collections.Counter((q['size'],q['rd'])for q in direct)=={(4,1):37,(4,0):170}
    assert not any(0x40000<=q['target']<0x50000 for q in direct)
    assert[(q['pc'],q['instruction'])for q in e['GP_operations']]==[
        (0x1537c,'addi s1, gp, 84'),(0x1539e,'lbu a5, 357(gp)'),
        (0x153ac,'sb zero, 357(gp)'),(0x15ddc,'lbu a0, 356(gp)')]
    # Abstract SP offsets only, assuming opaque calls preserve caller SP.
    # This neither executes instructions nor proves physical stack capacity.
    succ={}
    for pc,q in by.items():
        n=pc+q['size'];edge=emap.get(pc)
        if pc==0x153fc:s=list(targets)
        elif edge and edge['kind']=='conditional':s=[edge['target'],n]
        elif edge and edge['kind']=='direct':
            s=[n]if edge['rd']==1 else[edge['target']]if edge['target']in by else[]
        elif edge and edge['kind']=='indirect':
            assert(edge['rd'],edge['rs1'])==(0,1);s=[]
        else:s=[n]
        assert all(x in by for x in s);succ[pc]=s
    deltas={};todo=[(0x15378,0)];exits=[]
    while todo:
        pc,d=todo.pop()
        if pc in deltas:assert deltas[pc]==d;continue
        deltas[pc]=d;q=by[pc]
        change=int(q['opcode'].rsplit(',',1)[1],0)if q['opcode'].startswith('addi sp, sp,')else 0
        after=d+change
        assert after in(-16,0)
        if not succ[pc]:assert after==0;exits.append(pc)
        todo.extend((p,after)for p in succ[pc])
    assert len(deltas)==1419 and len(exits)==171
    assert sum(len(s)for s in succ.values())==1514 and sum(len(set(s))for s in succ.values())==1432
    r=e['incoming_retained'];assert(r['start'],r['end_exclusive'],r['bytes'],r['instructions'])==(0x111d2,0x112be,236,83)
    assert not r['fresh_redecode']and[e['site']for e in r['calls']]==['0x1123a','0x112b6']
    oldby={q['addr']:q for q in r['records']}
    for pc,op in {0x111fa:'mv s1, a0',0x1122c:'lbu a4, 10(s2)',0x11236:'lbu a0, 1(a5)',
        0x112ac:'lbu a0, 0(a5)',0x112b2:'li a0, 255'}.items():assert oldby[pc]['opcode']==op
    assert e['product_identity']==dict(round=62,files=349,model_inputs=240,
        manifest_sha256='3b5a452d877348e2283b75823a5cd3233500435b5e7630680dcb4b4e26f6f13a')
    flags=['other_original_data_or_downstream_body_read','target_compiled','target_executed','emulated',
        'network','hardware','canonical_or_product_or_parentstage_modified']
    assert not any(e[k]for k in flags)
    assert e['new_data_read_only_explicit_table']and e['fresh_raw_canonical_complete']
    members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
    result=dict(schema='R63-independent-service-contract-final-audit',passed=True,
        phase='R62 live identity; before parent R63 product/analysis publication',product_identity=e['product_identity'],
        members=members,source_guards=guards,checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
        verified_totals=expected,CFG=e['CFG'],table_sha256=t['sha256'],
        table_duplicate_target_count=sum(v>1 for v in collections.Counter(targets).values()),
        table_duplicate_extra_ordinals=253-171,producer_metadata_correction=correction,
        abstract_stack=dict(frame_bytes=16,all_nodes_checked=1419,exit_sites=171,
            all_exit_offsets_zero=True,opaque_callees_assumed_preserve_SP=True,
            physical_stack_capacity_or_ABI_proved=False),
        incoming_retained=dict(source=r['source'],source_sha256=r['source_sha256'],instructions=83,
            fresh_redecoded=False,register_observations_not_formal_ABI=True),
        unknowns=c['unknown'],safety=dict((k,e[k])for k in flags),
        final_non_build_file_count=6,reran_static_or_old_producer=False,
        seal_policy='After this write and immediate readback, no further package mutations')
    output=OWN/'final-audit.json';output.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    assert json.loads(output.read_text('utf-8'))==result
    assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
    assert all(sha(OWN/m['file'])==m['sha256']for m in members)
    print(json.dumps(dict(passed=True,path=str(output),bytes=output.stat().st_size,sha256=sha(output),files=6,
        README_sha256=sha(OWN/'README.md'),evidence_sha256=sha(OWN/'static-evidence.json'))))

if __name__=='__main__':main()
