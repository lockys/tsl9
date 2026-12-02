"""One-shot hash/metadata/contract seal. No producer, compiler or target run."""
import collections,hashlib,json,pathlib,re
OWN=pathlib.Path(__file__).resolve().parent
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
MANIFEST='764c53a16d465a9b7ca746f5482be7df393d1649374ff4c106b57e0525af0f68'
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text('utf-8'))
def main():
 out=OWN/'final-audit.json';assert not out.exists(),'Already sealed; refuse rewrite.'
 e=read(OWN/'static-evidence.json');c=read(OWN/'contract.json')
 assert e['passed']and c['passed']and sha(OWN/'static-evidence.json')==c['static_evidence_sha256']
 assert all(sha(p)==h for p,h in e['source_sha256'].items())
 assert sha(PRODUCT/'export-manifest.json')==MANIFEST
 product=read(PRODUCT/'export-manifest.json');assert product['round']==59 and len(product['files'])==331 and product['source_model_inputs']==231
 assert(e['start'],e['end_exclusive'],e['code_bytes'],e['instructions'])==(0x11844,0x12388,2884,915)
 assert e['fresh_raw_canonical_complete']and e['CFG']['reachable_instruction_nodes']==915 and not e['CFG']['unreachable_instruction_addresses']
 assert(e['CFG']['nodes'],e['CFG']['edges'],len(e['CFG']['blocks']))==(915,1086,282)
 assert len(e['direct_calls'])==15 and all(x['size']==4 and x['rd']==1 for x in e['direct_calls'])
 assert len(e['indirect_calls'])==32 and all(len(bytes.fromhex(x['call_bytes']))==2 and x['no_intervening_target_register_definition']for x in e['indirect_calls'])
 pairs=e['adjacent_PC_pairs'];assert len(pairs)==46 and len({x['computed_original_target']for x in pairs})==32
 assert collections.Counter(x['lo_form']for x in pairs)=={'I':36,'S':10}
 assert collections.Counter(x['use']for x in pairs)=={'address':24,'read':12,'write':10}
 rows={r['addr']:r['opcode']for r in e['rows']}
 checks={0x11846:'slli a5, a1, 0x10',0x11862:'srai a5, a5, 0x10',0x11864:'mv s1, a1',0x11866:'bgez a5, 0x12114',0x12114:'andi a5, a1, 2',0x1214a:'andi a5, a1, 4',0x12160:'andi a5, a1, 8',0x12194:'andi a5, a1, 16',0x121e4:'andi a4, a1, 1',0x121e8:'li a5, 0',0x122aa:'lui a5, 0x8',0x122ac:'xor a5, a5, s1',0x122c6:'mv a0, a5',0x122c8:'addi sp, sp, 48',0x122ca:'ret'}
 assert all(rows[p]==v for p,v in checks.items())
 assert c['event_selection']['priority']==[0x8000,2,4,8,16,1]and not c['event_selection']['final_uint16_truncation']
 assert e['common_return']['pc']==0x122ca and not e['frame']['final_uint16_truncation']
 expected={'audit_static.py','static-evidence.json','contract.json','README.md','final_audit.py'}
 assert {p.name for p in OWN.iterdir()if p.is_file()}==expected
 files=[dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p))for p in sorted(OWN.iterdir())if p.is_file()]
 for link in re.findall(r'\]\(([^)]+)\)',(OWN/'README.md').read_text('utf-8')):assert link=='final-audit.json'or(OWN/link).exists(),link
 result=dict(schema='R60-independent-event-handler-contract-final',passed=True,phase='sealed-R59-product-readonly-R60-independent-static',product_identity=dict(round=59,files=331,model_inputs=231,manifest_sha256=MANIFEST),input_hash_checks=len(e['source_sha256']),source_sha256=e['source_sha256'],start=e['start'],end_exclusive=e['end_exclusive'],code_bytes=2884,instructions=915,raw_fresh_canonical_complete=True,CFG_nodes=915,CFG_edges=1086,basic_blocks=282,syntactic_reachable_nodes=915,opaque_calls_assumed_return_for_graph_only=True,direct_JAL4byte_rd1=15,indirect_CJALR2byte=32,fresh_target_register_loads_in_same_block=32,adjacent_PC_pairs=46,PC_pair_I=36,PC_pair_S=10,unique_PC_targets=32,frame_bytes=48,common_RET=0x122ca,event_priority=[0x8000,2,4,8,16,1],return_mask_full32=True,final_uint16_truncation=False,unadmitted_payload_or_callee_body_interpreted=False,canonical_or_product_modified=False,parent_stage_modified=False,target_compiled=False,target_executed=False,emulated=False,network=False,hardware=False,context_mode_used=False,git_settings_memory_modified=False,ROM_ABI_or_callability_proved=False,semantic_path_feasibility_proved=False,final_image=False,native_bin=False,producer_rerun_by_final_audit=False,package_files_excluding_this_receipt=files,non_generated_files_including_this_receipt=6)
 out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 assert read(out)['passed']and all(sha(OWN/x['file'])==x['sha256']for x in files)
 assert sha(PRODUCT/'export-manifest.json')==MANIFEST
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),non_generated_files=6,README_sha256=sha(OWN/'README.md'))))
if __name__=='__main__':main()
