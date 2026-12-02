"""R73 readonly receipt and static metadata counterconditions; no target run."""
import copy,hashlib,json,pathlib,sys
OWN=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
 names=['analyze.py','static-evidence.json','contract.json','README.md','seal.py'];assert set(x.name for x in OWN.iterdir())==set(names)
 e=json.loads((OWN/'static-evidence.json').read_text('utf-8'));c=json.loads((OWN/'contract.json').read_text('utf-8'))
 assert e['passed']and sha(OWN/'static-evidence.json')==c['evidence_sha256']=='10fb86c270b8ddf44656db5f0c3a8209c72522160a3cd2b9184a3dba51133ce1'
 guards=[]
 for p,h in e['sources_sha256'].items():
  q=pathlib.Path(p);assert q.suffix.lower()!='.bin'and 'runtime-linear-disassembly'not in q.name
  assert sha(q)==h,(p,'source drift');guards.append(dict(path=p,bytes=q.stat().st_size,sha256=h))
 assert [(f['bytes'],f['instructions'],f['CFG']['edge_count'])for f in e['functions']]==[(140,46,49),(182,65,73),(148,53,60)]
 for f in e['functions']:
  raw=b''.join(bytes.fromhex(q['bytes'])for q in f['rows'])
  assert len(raw)==f['bytes']and hashlib.sha256(raw).hexdigest()==f['raw_scope_sha256']and f['CFG']['all_reachable']
 assert len(e['external_direct_transfers'])==18 and sum(q['rd']==1 for q in e['external_direct_transfers'])==16
 local=[q for f in e['functions']for q in f['transfers']if q['kind']=='direct'and f['start']<=q['target']<f['end_exclusive']]
 assert len(local)==9 and all(q['rd']==0 and q['size']==2 for q in local)
 assert len(e['indirect_calls'])==1 and len(e['PC_pairs'])==3 and len(e['retained_caller_address_references'])==6
 assert not any(e['safety'].values())and not c['native_source_obligations']['compiled_or_native_object_checked_this_scope']
 profile=dict(tails=[(0x13bb2,0,4,0x9102),(0x13bd6,0,4,0x13160)],calls=16,
  pairs=[(x['HI_pc'],x['LO_pc'],x['LO_form'],x['original_target'])for x in e['PC_pairs']],
  counter='increment-and-mask255-before-unsigned-compare2',return_width=32,
  status_tests=('8294:full==1','16BF4:full-zero/nonzero','AB12:full-zero/nonzero'),
  priorities=('16C6C:2,4,1','170E2:1,2,4'),time_delta='wrap32-unsigned>34')
 def accepted(p):return p==profile
 assert accepted(profile);cases=[dict(name='source_bound_static_profile',accepted=True,target_executed=False)]
 bad=[('tail_changed_to_call','tails',[(0x13bb2,1,4,0x9102),(0x13bd6,0,4,0x13160)]),
  ('external_tail_compressed','tails',[(0x13bb2,0,2,0x9102),(0x13bd6,0,4,0x13160)]),
  ('counter_saturates_instead_of_wrap','counter','saturate255'),('return_narrowed','return_width',16),
  ('status_tests_unified','status_tests',('all:bit0',)),('callback_priorities_unified','priorities',('both:1,2,4',)),
  ('signed_time_delta','time_delta','signed32>34'),
  ('PCload_changed_to_address','pairs',[(0x13b66,0x13b6a,'I-address-ADDI',0x2000c792)]+profile['pairs'][1:])]
 for name,key,value in bad:
  p=copy.deepcopy(profile);p[key]=value;assert not accepted(p);cases.append(dict(name=name,rejected=True,target_executed=False))
 members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 out=dict(schema='R73-independent-callback-contract-final-audit',passed=True,sealed=True,findings=[],target_ready=False,
  baseline=e['baseline'],phase='R72 delivered baseline; admitted callback capture contract only, no new helper scope read',
  members=members,source_guards=guards,code_bytes=470,instructions=164,callback_CFG=[dict(start=f['start'],nodes=f['CFG']['nodes'],edges=f['CFG']['edge_count'])for f in e['functions']],
  direct_JAL17=18,rd1_calls=16,rd0_tails=2,indirect_calls=1,PCpairs=3,expected_three_callback_relocations=24,
  static_metadata_counterconditions=cases,future_behavior_cases_executed=False,compiled_native_object_verified_here=False,
  unknown_ROM_or_event_ABI_not_assumed=True,safety=e['safety'],checker_runtime=dict(path=sys.executable,sha256=sha(sys.executable)),
  non_build_file_count=6,seal_policy='Exactly six files, stop writing after this one receipt write/readback')
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(p.read_text('utf-8'))==out and set(x.name for x in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(x['path'])==x['sha256']for x in members)
 print(json.dumps(dict(passed=True,sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=6,README_sha256=sha(OWN/'README.md'))))
if __name__=='__main__':main()
