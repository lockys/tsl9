"""Promote only complete safe actual-ELF-root triage into physical capture proof."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
SHA=lambda b:hashlib.sha256(b).hexdigest()
def main():
 p=W/'apk-analysis/tsl9-v4160-next-direct-triage-2026-10-20/triage.json';assert SHA(p.read_bytes())=='da4051ad10e82bba6ae756bb9088fb7580274e59a6708406aba3cf25d636948f';relations=W/'apk-analysis/tsl9-v4160-next-direct-triage-2026-10-20/relationships.json';assert SHA(relations.read_bytes())=='2a81b96f31dd77ea133a84164b182c0a1ee58605a35d2ce6740e3f4326f6234a';e=json.loads(p.read_text());b=Path(e['source']['path']).read_bytes();assert SHA(b)==e['source']['sha256'];assert e['root_count']==36
 assert all(g['safe_bounded_capture_candidate']and not g['hole_bytes']and not g['existing_allocation_overlaps']and not g['limits']and not g['unclosed_linear_boundary']for g in e['graphs']);assert not e['pairwise_reachable_overlaps']
 followpath=ROOT/'closure-followup-triage.json';follow=json.loads(followpath.read_text());fg=follow['graph'];extent=fg['captured_extent']
 assert follow['source']['sha256']==SHA(b)and fg['entry']==0x191c6 and extent['bytes']==90 and not fg['unvisited_bytes_within_extent']and not fg['direct_edges_outside_bound']and not follow['old183_and_current36_overlap']
 assert len(follow['incoming_raw_JAL_sites'])==6 and all(r['code_boundary_proved']for r in follow['incoming_raw_JAL_sites'])
 appended=dict(symbol='__tsl9v4160_address_191c6',entry=0x191c6,span=dict(start=0x191c6,end_exclusive=extent['end_exclusive'],bytes=90,sha256=extent['sha256']),reachable_bytes=90,hole_bytes=0,instructions=fg['instructions'],calls=fg['calls'],outside_local_domain_edges=[],safe_bounded_capture_candidate=True,existing_allocation_overlaps=[],limits=[],unclosed_linear_boundary=[],source_graph='fresh_raw_r2_followup_original_address_identity',incoming_current36_raw_JAL_sites=follow['incoming_raw_JAL_sites'],full_original_function_extent_proved=False)
 e['graphs'].append(appended)
 fragments=[];graphs=[]
 for g in e['graphs']:
  a=g['entry'];end=g['span']['end_exclusive'];assert g['reachable_bytes']==end-a
  fragments.append(dict(originalVA=a,end_exclusive=end,bytes=end-a,sha256=g['span']['sha256'],owner_entries=[a],entry_symbols=[g['symbol']],role='entry_fragment'))
  graphs.append(dict(g,outside_local_domain_targets=[r['target']for r in g['outside_local_domain_edges']],source_graph='fresh_actual_ELF_direct_identity_raw_bits_and_r2'))
 prior_roles={};folder=Path(e['frontier_spec_path']).parent
 for filename in ['vector-plan.json','callee-plan.json','main-plan.json','core-flow-plan.json','initialization-plan.json','callback-plan.json','readonly-data-plan.json','frontier-plan.json','direct-expansion-plan.json','code-continuation-plan.json']:
  pp=folder/filename;plan=json.loads(pp.read_text())
  for name,meta in plan.get('expected_undefined_symbols',{}).items():
   if name not in e['prior_undefined_symbol_identity']or not isinstance(meta,dict):continue
   prior_roles.setdefault(name,[]).append(dict(plan_path=str(pp),plan_sha256=SHA(pp.read_bytes()),metadata={k:meta[k]for k in['originalVA','role','reference_roles']if k in meta}))
 graphs.sort(key=lambda g:g['entry']);fragments.sort(key=lambda f:f['originalVA'])
 result=dict(e,schema='ID2966-actual36-plus191C6-direct-closure-CFG-v1',passed=True,sealed_triage_path=str(p),triage_sha256=SHA(p.read_bytes()),sealed_relationships_sha256=SHA(relations.read_bytes()),graphs=graphs,root_count=37,requested_base_direct_roots=36,appended_followup_roots=[dict(identity='__tsl9v4160_address_191c6',originalVA=0x191c6,proof_path=str(followpath),proof_sha256=SHA(followpath.read_bytes()),raw_JAL_incoming_sites=follow['incoming_raw_JAL_sites'])],entry_count=37,physical_fragments=fragments,total_captured_bytes=sum(f['bytes']for f in fragments),overlaps_with_baseline=[],prior_UND_role_evidence=prior_roles,indirect_transfer_sites=[dict(entry=g['entry'],site=i['va'],flow=i['flow'],pointer_value_unknown=True,target_ABI_unknown=True)for g in graphs for i in g['instructions']if i['flow']in['indirect_call','indirect_tail']],full_function_extent_or_C_ABI_proved=False,actual_36_root_identities_included=True)
 assert result['total_captured_bytes']==2360 and len(fragments)==37
 for ix,f in enumerate(fragments):
  for other in fragments[ix+1:]:assert max(f['originalVA'],other['originalVA'])>=min(f['end_exclusive'],other['end_exclusive'])
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(entries=37,bytes=2360,fragments=37,opaque_entry_views=1,holes=0,overlap=0)))
if __name__=='__main__':main()
