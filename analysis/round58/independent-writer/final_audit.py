"""One-shot final input/member/artifact guard; never compiles or runs target."""
import hashlib,json,pathlib,re
OWN=pathlib.Path(__file__).resolve().parent
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
MANIFEST='f62bb982ff840bfeb212910ce1dcf40ddc482df941ec219a67844cc0c0b55c45'
VERIFY='215454e909270bfc91ca5dcda2a258f96c52741fc9d4469ed6175033905c371b'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text('utf-8'))
def main():
 final=OWN/'final-audit.json';assert not final.exists(),'Sealed package; no overwrite.'
 docs={n:read(OWN/n)for n in('writer-evidence.json','prefix-evidence.json','hal-contract.json','native-audit.json')}
 assert all(d['passed']for d in docs.values())
 guards={}
 for d in docs.values():guards.update(d['source_sha256'])
 assert all(sha(p)==h for p,h in guards.items())
 assert sha(PRODUCT/'export-manifest.json')==MANIFEST and sha(PRODUCT/'verification-local.json')==VERIFY
 m=read(PRODUCT/'export-manifest.json');assert m['round']==57 and len(m['files'])==319 and m['source_model_inputs']==225
 members=[]
 for v in m['files']:
  p=PRODUCT/v['file'];assert p.resolve().is_relative_to(PRODUCT.resolve())
  assert p.stat().st_size==v['bytes']and sha(p)==v['sha256'],str(p)
  members.append(v)
 source=docs['writer-evidence.json'];assert source['legacy_scope']['stores']==831 and source['former_unresolved_classification']=={'stack-relative':426,'symbol-relative':109,'unresolved-base':116}
 assert not source['critical_writer_candidates']and source['conditional_reset_zero_window']['critical_cells_covered']==['GP384']
 prefix=docs['prefix-evidence.json'];assert prefix['RAM8_to_GP384_word_transfer']and prefix['load_to_store_a5_unchanged']and not prefix['callable_pointer_or_provider_value_proved']
 contract=docs['hal-contract.json'];assert contract['hal']['code_bytes']==308 and contract['helper']['code_bytes']==30 and len(contract['pc_relative_pairs'])==6
 native=docs['native-audit.json'];assert len(native['runs'])==2
 for r in native['runs']:
  assert r['bytes']==2256 and r['sha256']=='f53fac06b21cf6282eeda7b3390282f6e75eca49467ce7f7088bc01b6f58dc9f'
  assert r['relocations']==14 and r['failure_self_loops_preserved']==3 and r['shared1950c_body_not_duplicated']
 package=[];excluded=[]
 for p in sorted(OWN.rglob('*')):
  if not p.is_file()or p==final:continue
  rel=p.relative_to(OWN)
  if 'build'in rel.parts or p.suffix=='.bin':
   excluded.append(dict(file=str(rel),bytes=p.stat().st_size,sha256=sha(p)));continue
  package.append(dict(file=str(rel),bytes=p.stat().st_size,sha256=sha(p)))
 assert len(package)==15,len(package)
 for link in re.findall(r'\]\(([^)]+)\)',(OWN/'README.md').read_text('utf-8')):
  assert link=='final-audit.json'or(OWN/link).exists(),link
 result=dict(schema='R58-independent-critical-provider-writer-final',passed=True,phase='R57-live-R58-independent-sealed-before-product-copy',current_product=dict(round=57,files=319,model_inputs=225,manifest_sha256=MANIFEST,verification_sha256=VERIFY),product_member_checks=members,input_and_artifact_hash_checks=len(guards),source_sha256=guards,legacy_651_classification=source['former_unresolved_classification'],old_26_source_fixed_writer_candidates=0,new_original_writer_PC=0x19740,new_original_writer_contract='R32[RAM8] -> W32[GP+384], entryGP required; pointer value/callability unknown',RAM0_RAM4_writers_unresolved=True,original_code_semantically_inspected_ranges=[[0x19736,0x1986a],[0x18e5a,0x18e78]],original_full_image_opaque_copy_and_hash=True,additional_initialized_or_identity_payload_decoded=False,native_units=[{k:r[k]for k in('language','bytes','sha256','relocations','undefined')}for r in native['runs']],independent_native_ELF_checks_passed=True,target_executed=False,emulated=False,network=False,hardware=False,destination_modified=False,destination_build_touched=False,native_producer_rerun_by_final_audit=False,physical_ROM_or_provider_callability_proved=False,final_image=False,native_bin=False,package_files_excluding_this_receipt=package,excluded_generated_or_opaque_input_files=excluded,non_generated_files_including_this_receipt=16)
 final.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 assert read(final)['passed']and all(sha(OWN/v['file'])==v['sha256']for v in package)
 assert sha(PRODUCT/'export-manifest.json')==MANIFEST
 print(json.dumps(dict(passed=True,path=str(final),bytes=final.stat().st_size,sha256=sha(final),non_generated_files=16,README_sha256=sha(OWN/'README.md'))))
if __name__=='__main__':main()
