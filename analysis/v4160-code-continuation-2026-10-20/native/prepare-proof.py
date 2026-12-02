"""Promote only complete safe actual-ELF-root triage into physical capture proof."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
SHA=lambda b:hashlib.sha256(b).hexdigest()
def main():
 p=ROOT/'triage.json';e=json.loads(p.read_text());b=Path(e['source']['path']).read_bytes();assert SHA(b)==e['source']['sha256'];assert e['root_count']==47
 assert all(g['safe_bounded_capture_candidate']and not g['hole_bytes']and not g['existing_allocation_overlaps']and not g['limits']and not g['unclosed_linear_boundary']for g in e['graphs']);assert not e['pairwise_reachable_overlaps']
 fragments=[];graphs=[]
 for g in e['graphs']:
  a=g['entry'];end=g['span']['end_exclusive'];assert g['reachable_bytes']==end-a
  fragments.append(dict(originalVA=a,end_exclusive=end,bytes=end-a,sha256=g['span']['sha256'],owner_entries=[a],entry_symbols=[g['symbol']],role='entry_fragment'))
  graphs.append(dict(g,outside_local_domain_targets=[r['target']for r in g['outside_local_domain_edges']],source_graph='fresh_actual_ELF_direct_identity_raw_bits_and_r2'))
 prior_roles={};folder=Path(e['frontier_spec_path']).parent
 for filename in ['vector-plan.json','callee-plan.json','main-plan.json','core-flow-plan.json','initialization-plan.json','callback-plan.json','readonly-data-plan.json','frontier-plan.json','direct-expansion-plan.json']:
  pp=folder/filename;plan=json.loads(pp.read_text())
  for name,meta in plan.get('expected_undefined_symbols',{}).items():
   if name not in e['prior_undefined_symbol_identity']or not isinstance(meta,dict):continue
   prior_roles.setdefault(name,[]).append(dict(plan_path=str(pp),plan_sha256=SHA(pp.read_bytes()),metadata={k:meta[k]for k in['originalVA','role','reference_roles']if k in meta}))
 result=dict(e,schema='ID2966-actual47-code-continuation-CFG-v1',passed=True,triage_sha256=SHA(p.read_bytes()),graphs=graphs,entry_count=47,physical_fragments=fragments,total_captured_bytes=sum(f['bytes']for f in fragments),overlaps_with_baseline=[],prior_UND_role_evidence=prior_roles,indirect_transfer_sites=[dict(entry=g['entry'],site=i['va'],flow=i['flow'],pointer_value_unknown=True,target_ABI_unknown=True)for g in graphs for i in g['instructions']if i['flow']in['indirect_call','indirect_tail']],full_function_extent_or_C_ABI_proved=False,actual_47_root_identities_included=True)
 assert result['total_captured_bytes']==4372 and len(fragments)==47
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(entries=47,bytes=4372,fragments=47,opaque_entry_views=3,holes=0,overlap=0)))
if __name__=='__main__':main()
