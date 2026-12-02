"""Read-only R62 result checks and one final seal; never reruns r2/target."""
import collections,hashlib,json,pathlib,sys

OWN=pathlib.Path(__file__).resolve().parent
HEADER=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/target_can_transmit.h')

def sha(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open('rb')as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def main():
    names=['audit_static.py','static-evidence.json','contract.json','README.md','final_audit.py']
    assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
    failed=OWN/'final-audit.json'
    failed_hash=sha(failed)
    assert failed_hash=='866915175b1eed1dc4af86fd1ce55e853dc7a05b2dfa2629843cc84a4e0da6e7'
    failed_text=failed.read_text('utf-8')
    e=json.loads((OWN/'static-evidence.json').read_text('utf-8'))
    c=json.loads((OWN/'contract.json').read_text('utf-8'))
    assert e['passed']and sha(OWN/'static-evidence.json')==c['evidence_sha256']
    guards=[]
    for p,h in e['source_sha256'].items():
        assert sha(p)==h,(p,'input changed before seal')
        guards.append(dict(path=p,bytes=pathlib.Path(p).stat().st_size,sha256=h))
    headerhash=sha(HEADER);lines=HEADER.read_text('utf-8').splitlines()
    declaration='void tsl9_can_transmit(void) __asm__("tsl9_runtime_unported_12864");'
    assert lines[8]==declaration
    guards.append(dict(path=str(HEADER),bytes=HEADER.stat().st_size,sha256=headerhash,
        role='existing public carrier declaration only; no downstream body or ABI revalidation',line=9))
    expected=dict(functions=2,code_bytes=172,instructions=53,direct_calls=2,
        external_tail_jumps=1,indirect_calls=0,conditional_branches=1,local_jumps=0,PC_pairs=2,GP_operations=0)
    assert e['totals']==expected and e['fresh_r2_invocations']==1 and e['bounds_discovered_before_fresh_r2']
    assert [(f['start'],f['maximum_end'],f['end_exclusive'],f['instructions'],f['code_bytes'])for f in e['functions']]==[
        (0x17a22,0x17d52,0x17a84,29,98),(0x95ec,0x9770,0x9636,24,74)]
    assert [(int(f['start'],16),int(f['end_exclusive'],16),f['bytes'],f['instructions'])for f in c['functions']]==[
        (0x17a22,0x17a84,98,29),(0x95ec,0x9636,74,24)]
    by={q['addr']:q for f in e['functions']for q in f['rows']}
    key={0x17a22:'addi sp, sp, -32',0x17a28:'sh a5, 4(sp)',0x17a2e:'sb a5, 6(sp)',
        0x17a3a:'lw a5, 8(a5)',0x17a3c:'lbu a3, 7(sp)',0x17a40:'addi a0, sp, 4',
        0x17a46:'sb a4, 7(sp)',0x17a52:'lbu a3, 8(sp)',0x17a56:'sb a4, 8(sp)',
        0x17a62:'lbu a3, 9(sp)',0x17a66:'sb a4, 9(sp)',0x17a6a:'lbu a4, 10(sp)',
        0x17a70:'sw ra, 28(sp)',0x17a72:'sb zero, 15(sp)',0x17a76:'sb a5, 10(sp)',
        0x17a80:'addi sp, sp, 32',0x17a82:'ret',0x95fc:'beqz a0, 0x9630',
        0x9616:'lw ra, 12(sp)',0x961c:'sh zero, 4(a0)',0x962c:'addi sp, sp, 16',
        0x9634:'ret'}
    for pc,op in key.items():assert by[pc]['opcode']==op,(hex(pc),by[pc]['opcode'],op)
    transfers=[q for f in e['functions']for q in f['direct_calls']+f['external_tail_jumps']]
    actual=sorted((q['pc'],q['size'],q['rd'],q['target'])for q in transfers)
    assert actual==sorted((int(q['pc'],16),q['bytes'],q['rd'],int(q['target'],16))for q in c['direct_transfers'])
    assert actual==[(0x95f2,2,1,0x93ee),(0x962e,2,0,0x9388),(0x17a7a,4,1,0x12864)]
    pairs=[p for f in e['functions']for p in f['adjacent_PC_pairs']]
    assert [(p['hi_pc'],p['lo_pc'],p['lo_form'],p['computed_original_target'])for p in pairs]==[
        (0x17a32,0x17a36,'I',0x2000c91c),(0x95f4,0x95f8,'S',0x2000becc)]
    assert collections.Counter(p['lo_form']for p in pairs)==dict(I=1,S=1)
    for f in e['functions']:
        assert f['fresh_raw_canonical_complete']and f['all_contiguous_instructions_reachable']
        assert not f['admission_expansion_needed']
        assert f['CFG']['nodes']==f['instructions']==f['CFG']['reachable_nodes']
        assert f['CFG']['maximum_reachable_end']==f['end_exclusive']
        assert f['CFG']['all_local_targets_instruction_boundaries']and not f['CFG']['fallthrough_beyond_end']
    prior=e['prior_root_bindings']
    assert(prior['direct_reference']['pc'],prior['direct_reference']['target'])==(0x17d92,0x17a22)
    assert(prior['address_reference']['hi_pc'],prior['address_reference']['lo_pc'],
        prior['address_reference']['computed_original_target'])==(0x10ea2,0x10ea6,0x95ec)
    assert e['product_identity']==dict(round=61,files=343,model_inputs=237,
        manifest_sha256='6c2b06cbd1e515a15926b8d35a593b5f214748eb1eb0757f87646fe014191880')
    flags=['original_data_or_downstream_body_read','target_compiled','target_executed','emulated',
        'network','hardware','canonical_or_product_or_parentstage_modified']
    assert not any(e[k]for k in flags)
    members=[dict(file=n,bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
    result=dict(schema='R62-independent-dependency-contract-final-audit',passed=True,
        phase='R61 live identity; before parent R62 product or analysis publication',
        product_identity=e['product_identity'],members=members,source_guards=guards,
        checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
        verified_totals=expected,CFG=dict(nodes=53,edges=sum(f['CFG']['edges']for f in e['functions']),
            all_nodes_syntactically_reachable=True,returning_call_abstraction=True,
            semantic_path_feasibility_or_termination_proved=False),
        direct_transfers=[dict(pc=q['pc'],size=q['size'],rd=q['rd'],target=q['target'])for q in transfers],
        prior_root_bindings=prior,unknowns=c['unknown'],safety=dict((k,e[k])for k in flags),
        preseal_checker_correction=dict(first_attempt_not_sealed=True,
            error='Post-write member guard used WindowsPath subscript instead of path join; TypeError',
            fix='OWN / member file name',firmware_or_static_producer_changed=False,
            failed_receipt_sha256=failed_hash,failed_receipt_bytes=5110,
            exact_failed_receipt_text=failed_text),
        final_non_build_file_count=6,reran_static_producer=False,
        seal_policy='After this write and immediate readback, no further package mutations')
    output=OWN/'final-audit.json';output.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    assert json.loads(output.read_text('utf-8'))==result
    assert set(p.name for p in OWN.iterdir())==set(names+['final-audit.json'])
    assert all(sha(OWN/m['file'])==m['sha256']for m in members)
    assert sha(HEADER)==headerhash
    print(json.dumps(dict(passed=True,path=str(output),bytes=output.stat().st_size,sha256=sha(output),files=6,
        README_sha256=sha(OWN/'README.md'),evidence_sha256=sha(OWN/'static-evidence.json'))))

if __name__=='__main__':main()
