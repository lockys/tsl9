"""One-shot bounded input/contract/report seal; no producer or target execution."""
import hashlib,json,pathlib,re
OWN=pathlib.Path(__file__).resolve().parent
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
MANIFEST='f34d813aca3ef6226fca87542d2b46dffae5534c829179e9da123872c7e3fa45'
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text('utf-8'))
def main():
 out=OWN/'final-audit.json';assert not out.exists(),'Already sealed; refuse rewrite.'
 evidence=read(OWN/'static-evidence.json');contract=read(OWN/'contract.json')
 assert evidence['passed']and contract['passed']
 assert sha(OWN/'static-evidence.json')==contract['static_evidence_sha256']
 assert all(sha(p)==h for p,h in evidence['source_sha256'].items())
 assert sha(PRODUCT/'export-manifest.json')==MANIFEST
 manifest=read(PRODUCT/'export-manifest.json');assert manifest['round']==58 and len(manifest['files'])==325 and manifest['source_model_inputs']==228
 fns=evidence['functions'];assert len(fns)==14 and sum(f['bytes']for f in fns)==978 and sum(f['instructions']for f in fns)==366
 assert all(f['canonical_complete']and f['fresh_raw_canonical_equal']for f in fns)
 rows={r['addr']:r for f in fns for r in f['rows']}
 checks={0x194f2:'lw a5, 76(a5)',0x194fa:'slli a2, a1, 0x2',0x194fe:'mv a1, a0',0x19500:'mv a0, a4',0x19506:'li a0, 0',0x1953e:'li a0, 0',0x194c4:'lbu a4, 382(gp)',0x194c8:'mul a2, a4, a0',0x194e4:'beqz a4, 0x194e0',0x1962a:'beqz a0, 0x1961a',0x187ba:'lw a0, 76(a0)',0x187bc:'slli a0, a0, 0x10',0x187be:'srli a0, a0, 0x10'}
 assert all(rows[pc]['opcode']==op for pc,op in checks.items())
 assert not any('a1' in r['opcode']for r in fns[1]['rows']if r['addr']<0x1952a)
 calls=[e for e in evidence['control_edges']if e['kind']=='direct-jump'and e['rd']==1]
 assert len(calls)==20 and all(e['size']==4 for e in calls)
 tail=evidence['external_tail_edges'];assert len(tail)==1 and(tail[0]['pc'],tail[0]['size'],tail[0]['rd'],tail[0]['target'])==(0x1865a,4,0,0x18eb4)
 shared=evidence['shared_product_definitions'];assert len(shared)==7 and all(x['defined_in_product']and not x['new_original_callee_body_read']for x in shared)
 for fact in(contract['facts']['read_194ee'],contract['facts']['write_19512']):assert fact['normal_return_a0']==0
 assert contract['facts']['write_19512']['shared_18c46_source_contract']['bytes_read_if_loops_finish']==256
 assert not contract['facts']['sample_19544']['poll']['timeout']and contract['facts']['sample_19544']['saved_word_count']==16
 assert len(contract['communication_corrections'])==2
 expected={'audit_static.py','static-evidence.json','contract.json','README.md','final_audit.py'}
 assert {p.name for p in OWN.iterdir()if p.is_file()}==expected
 package=[dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p))for p in sorted(OWN.iterdir())if p.is_file()]
 for link in re.findall(r'\]\(([^)]+)\)',(OWN/'README.md').read_text('utf-8')):assert link=='final-audit.json'or(OWN/link).exists(),link
 result=dict(schema='R59-independent-callback-contract-final-audit',passed=True,phase='sealed-R58-product-readonly-R59-independent-static',product_identity=dict(round=58,files=325,model_inputs=228,manifest_sha256=MANIFEST),input_hash_checks=len(evidence['source_sha256']),source_sha256=evidence['source_sha256'],functions=14,code_bytes=978,instructions=366,raw_fresh_canonical_complete=True,JAL4bytes_rd1=20,JAL4bytes_rd0_external_tail=1,shared_existing_source_definitions=7,ROM_raw_return_discarded_by_callbacks=True,Flash_program_fixed256_source_window_preserved=True,ADC_poll_timeout=False,ADC_16_selected_word_save_restore=True,extra_original_body_or_initialized_identity_version_payload_interpreted=False,canonical_or_product_modified=False,target_compiled=False,target_executed=False,emulated=False,network=False,hardware=False,context_mode_used=False,git_settings_memory_modified=False,ROM_or_hardware_callability_proved=False,final_image=False,native_bin=False,producer_rerun_by_final_audit=False,package_files_excluding_this_receipt=package,non_generated_files_including_this_receipt=6)
 out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 assert read(out)['passed']and all(sha(OWN/x['file'])==x['sha256']for x in package)
 assert sha(PRODUCT/'export-manifest.json')==MANIFEST
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),non_generated_files=6,README_sha256=sha(OWN/'README.md'))))
if __name__=='__main__':main()
