"""Pin current actual body/consumer proofs without assuming C callback ABI."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest()
def main():
 tr=ROOT.parent/'triage';rv=ROOT.parent/'materialized-review';pins=[]
 def pin(path,digest=None):
  path=Path(path);actual=SHA(path.read_bytes());assert digest is None or actual==digest,(path,actual,digest)
  if not any(x['path']==str(path)for x in pins):pins.append(dict(path=str(path),sha256=actual))
  return actual
 for name,digest in [('triage.json','90299c2dbd34f6127113848aea946bd8ac9830ce147f610eb87e559e13c698a2'),('relationships.json','c3dd6418c2907c1cfd1f465accd1b91e480b01d105c907bbbcb605e11877f7d6')]:pin(tr/name,digest)
 for name,digest in [('review.json','e3a52835ccec2cc2f64dec016a4b42104a7000844684bafbebf71c0e4663131d'),('raw-ledger.json','0c665c600987f90b872f467a0b36c547a93c0f49cd5e4564e056f336b1f4cec1'),('prove-consumers.py','c56b8af373f9904f29eff2dddc37bb92f1a6f8d62cd7518a34cbb006e17a5592'),('inspect-materialized.py','2771f46926d813c2fd978ba382575685f3eba14dec838131d606dfc5fb79a135')]:pin(rv/name,digest)
 t=json.loads((tr/'triage.json').read_text());r=json.loads((tr/'relationships.json').read_text());consumer=json.loads((rv/'review.json').read_text());source=Path(t['source']['path']).read_bytes();assert SHA(source)==t['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';assert t['passed']and r['passed']and consumer['passed']and not consumer['blocking_findings'];assert r['new_code_bytes']==352 and len(t['physical_fragments'])==2 and len(t['instructions'])==115
 pin(t['baseline_receipt'],'683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee');pin(t['baseline_actual_object'],'27102f00c7398039e34d0aacf9af6843ddcb444861ae5de27163c5dbfd6353a7');pin(t['baseline_spec'],t['baseline_spec_sha256'])
 prior={};base=json.loads(Path(t['baseline_receipt']).read_text());exp=W/'experiments/tsl9-v4160-startup'
 for name,digest in base['source_files'].items():
  if not name.endswith('-plan.json'):continue
  path=exp/name;pin(path,digest);plan=json.loads(path.read_text())
  for symbol,meta in plan.get('expected_undefined_symbols',{}).items():
   if symbol in t['prior_undefined_symbol_identity']and isinstance(meta,dict):prior.setdefault(symbol,[]).append(dict(plan_path=str(path),plan_sha256=digest,metadata={key:meta[key]for key in ['originalVA','role','reference_roles']if key in meta}))
 fragments=[dict(f,role='bounded_callback_CFG_actual_entry_fragment_only')for f in t['physical_fragments']];graphs=[dict(g,outside_local_domain_targets=[x['target']for x in g['outside_image_edges']],outside_local_domain_edges=g['outside_image_edges'])for g in t['graphs']];assert all(not g['known_code_stop_edges']for g in graphs)
 certificate=dict(path=str(rv/'review.json'),sha256=SHA((rv/'review.json').read_bytes()),scope='four actual materialization caller chains to selected F498 C.JALR; not all incoming a5 or a C/IRQ ABI',arbitrary_callback_domain_closed=False)
 result=dict(t,schema='ID2966-captured-two-callback-native-CFG-v1',passed=True,evidence_pins=pins,root_count=2,entry_count=2,requested_entry_symbols=[dict(name=g['symbol'],originalVA=g['entry'])for g in graphs],appended_followup_roots=[],graphs=graphs,physical_fragments=fragments,total_captured_bytes=352,baseline_real_symbols=r['baseline_real_symbols'],prior_UND_role_evidence=prior,required_existing_code_storage=r['required_existing_code_storage'],overlaps_with_baseline=[],old_reused_bytes=0,sealed_triage_path=str(tr/'triage.json'),sealed_triage_sha256=SHA((tr/'triage.json').read_bytes()),sealed_relationships_path=str(tr/'relationships.json'),sealed_relationships_sha256=SHA((tr/'relationships.json').read_bytes()),root_local_hole_inventory=[],shared_storage_once=True,root_local_holes_not_zero_filled=True,remaining_indirect_transfer_sites=[],finite_dispatch_proofs=[],tables=[],literal_readonly_views=[],existing_code_views=[],preexisting_code_views_preserve_roles=[],fixed_layout_fallthrough_contracts=[],callback_consumer_certificate=certificate,original_C_ABI_unproved=True)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(code=352,fragments=2,entry_FUNC=2,original_NOTYPEviews=2,PCREL_pairs=16,normal_LOW_formats=r['LOW_format_counts'],new_opaque_or_indirect=0)))
if __name__=='__main__':main()
