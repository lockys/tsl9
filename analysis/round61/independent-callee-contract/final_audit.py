"""Seal existing R61 static results; never run r2 or firmware producers."""
import collections, hashlib, json, pathlib, sys

OWN=pathlib.Path(__file__).resolve().parent

def sha(p):
    h=hashlib.sha256()
    with pathlib.Path(p).open('rb')as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def main():
    names=['audit_static.py','static-evidence.json','contract.json','README.md','final_audit.py']
    assert set(p.name for p in OWN.iterdir())==set(names)
    e=json.loads((OWN/'static-evidence.json').read_text('utf-8'))
    c=json.loads((OWN/'contract.json').read_text('utf-8'))
    assert e['passed'] and sha(OWN/'static-evidence.json')==c['evidence_sha256']
    live_guards=[]
    for p,h in e['source_sha256'].items():
        assert sha(p)==h,(p,'input drift')
        live_guards.append(dict(path=p,sha256=h,bytes=pathlib.Path(p).stat().st_size))
    oldpath=(OWN/c['root_relationship']['prior_evidence']).resolve()
    oldhash=sha(oldpath);assert oldhash==c['root_relationship']['prior_evidence_sha256']
    old=json.loads(oldpath.read_text('utf-8'))
    roots=set(c['root_relationship']['R60_direct_call_roots'])
    incoming=[q for q in old['direct_calls']if q['target']in roots]
    assert len(incoming)==11 and {q['target']for q in incoming}==roots
    address=c['root_relationship']['R60_address_only_root']
    addrpairs=[p for p in old['adjacent_PC_pairs']if p['computed_original_target']==address]
    assert len(addrpairs)==1 and [addrpairs[0]['hi_pc'],addrpairs[0]['lo_pc']]==c['root_relationship']['address_pair']
    assert not any(q['target']==address for q in old['direct_calls'])
    spans=[(0x8386,0x843a,180,68),(0x10bdc,0x10c16,58,22),
           (0x10cfe,0x10d2e,48,16),(0x10d2e,0x10f74,582,207),
           (0x17dfa,0x17e26,44,13),(0x94e6,0x952c,70,23),
           (0x10af6,0x10b5c,102,40),(0x17d52,0x17dfa,168,53)]
    assert [(f['start'],f['end_exclusive'],f['code_bytes'],f['instructions'])for f in e['functions']]==spans
    assert e['totals']==dict(functions=8,code_bytes=1252,instructions=442,direct_calls=10,
        external_tails=5,indirect_calls=15,conditional_branches=27,local_jumps=4,PC_pairs=28,unpaired_AUIPC=0)
    by={q['addr']:q for f in e['functions']for q in f['rows']}
    key={0x8390:'slli s5, a5, 0x8',0x839e:'srli a5, a5, 0x8',0x83ba:'or s5, s5, a5',
         0x83f0:'sh s5, 0(sp)',0x10c00:'lw a0, 8(s0)',0x10d08:'sb a0, 14(sp)',
         0x10d1c:'sh a4, 12(sp)',0x10d20:'sb zero, 4(a5)',0x10d8c:'addi s4, gp, 92',
         0x10ed6:'sb a5, 35(a4)',0x10f42:'sb a3, 10(a0)',0x17d7a:'addi sp, sp, -16',
         0x17dc2:'addi sp, sp, 16',0x17dea:'sh a5, -1224(a4)',0x952a:'ret'}
    for p,opcode in key.items():assert by[p]['opcode']==opcode,(hex(p),by[p],opcode)
    functions={f['start']:f for f in e['functions']}
    selfcall=next(q for q in functions[0x17d52]['direct_calls']if q['pc']==0x17df6)
    assert(selfcall['size'],selfcall['rd'],selfcall['target'])==(2,1,0x17d52)
    tail=next(q for q in functions[0x17dfa]['external_tail_jumps']if q['pc']==0x17e22)
    assert(tail['size'],tail['rd'],tail['target'])==(4,0,0x17d52)
    selfpairs=[p for p in functions[0x17d52]['adjacent_PC_pairs']if p['computed_original_target']==0x17d52]
    assert[(p['hi_pc'],p['lo_pc'])for p in selfpairs]==[(0x17d6e,0x17d72),(0x17dd2,0x17dd6)]
    pairs=[p for f in e['functions']for p in f['adjacent_PC_pairs']]
    assert collections.Counter(p['lo_form']for p in pairs)==dict(I=19,S=9)
    direct=[q for f in e['functions']for q in f['direct_calls']+f['external_tail_jumps']]
    assert collections.Counter((q['size'],q['rd'])for q in direct)=={(4,1):8,(4,0):4,(2,1):2,(2,0):1}
    for f in e['functions']:
        assert f['fresh_raw_canonical_complete'] and not f['canonical_mismatches']
        assert f['CFG']['reachable_instruction_nodes']==f['instructions'] and not f['CFG']['unreachable_instruction_addresses']
        assert f['CFG']['maximum_reachable_end_exclusive']==f['end_exclusive']
        assert f['CFG']['all_local_branch_jump_targets_are_instruction_boundaries'] and not f['CFG']['fallthrough_beyond_END']
    # Pure scalar counterexample, not firmware execution or an interpreter.
    x=0x00010000
    full32=((x<<8)|(x>>8))&0xffff
    truncated=(((x&0xffff)<<8)|((x&0xffff)>>8))&0xffff
    assert(full32,truncated)==(0x100,0)
    flags=['original_data_or_unadmitted_callee_read','target_compiled','target_executed',
           'emulated','network','hardware','canonical_or_product_modified']
    assert not any(e[k]for k in flags)
    assert e['product_identity']==dict(round=60,files=337,model_inputs=234,
        manifest_sha256='2c5a3a9ff68fbe174e5d7d6186cc76bb6a303db4ddf6ad8d0d9aaaf5655e1d31')
    members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
    receipt=dict(schema='R61-independent-callee-contract-final-audit',passed=True,
        phase='R60 live identity; before parent R61 product/analysis publication',
        product_identity=e['product_identity'],members=members,
        source_guards=live_guards,
        prior_incoming_evidence=dict(path=str(oldpath),sha256=oldhash,bytes=oldpath.stat().st_size,
            direct_refs=[dict(pc=q['pc'],target=q['target'],size=q['size'])for q in incoming],
            address_pair=[addrpairs[0]['hi_pc'],addrpairs[0]['lo_pc']],address_target=address,
            address_only_does_not_prove_invocation=True),
        checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
        verified_totals=e['totals'],CFG=dict(nodes=442,edges=sum(f['CFG']['edges']for f in e['functions']),
            blocks=sum(len(f['CFG']['blocks'])for f in e['functions']),all_nodes_syntactically_reachable=True,
            returning_call_abstraction=True,semantic_path_feasibility_or_termination_proved=False),
        header_scalar_counterexample=dict(input=x,original_low16=full32,early_uint16_cast_result=truncated),
        direct_transfer_size_rd_counts=[dict(bytes=k[0],rd=k[1],count=v)for k,v in sorted(collections.Counter((q['size'],q['rd'])for q in direct).items())],
        final_non_build_file_count=6,reran_static_producer=False,
        preseal_checker_correction=dict(first_check_failed_before_receipt=True,
            original_expectation='shift immediate rendered as 8',actual_producer_text='0x8',
            affected_PC=[0x8390,0x839e],raw_decode_or_static_evidence_changed=False),
        limitations=c['unknown'],safety=dict((k,e[k])for k in flags),
        seal_policy='After this write and immediate readback, do not alter package members')
    output=OWN/'final-audit.json'
    output.write_text(json.dumps(receipt,separators=(',',':'))+'\n',encoding='utf-8')
    parsed=json.loads(output.read_text('utf-8'));assert parsed==receipt
    assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
    assert all(sha(OWN/m['file'])==m['sha256']for m in members)
    print(json.dumps(dict(passed=True,path=str(output),bytes=output.stat().st_size,sha256=sha(output),
        files=6,README_sha256=sha(OWN/'README.md'),evidence_sha256=sha(OWN/'static-evidence.json'))))

if __name__=='__main__':main()
