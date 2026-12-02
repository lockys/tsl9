"""Read-only R22 integration audit. No original code execution or emulation."""
import argparse,hashlib,importlib.util,json,pathlib,re,sys
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[2]
DEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9')
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('prior_instruction_decoder',HERE.parent/'twenty-first-round/verify.py');prior=importlib.util.module_from_spec(sp);sp.loader.exec_module(prior)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def integer(v):return int(v,0)if isinstance(v,str)else v
def rows(d):
 if isinstance(d,dict):
  if 'size'in d and ('addr'in d or 'va'in d)and(('bytes'in d and 'opcode'in d)or d.get('redacted')):yield d
  else:
   for v in d.values():yield from rows(v)
 elif isinstance(d,list):
  for v in d:yield from rows(v)
def evidence_files():
 return [p for p in sorted(HERE.rglob('*.json'))if p.name in('evidence.json','native-evidence.json')or p.name.startswith('evidence-')]
def build_graph():
 old=read(HERE.parent/'twenty-first-round/call-frontier.json')
 oldfull=[s for s in old['intervals']if s['coverage']in('full_function','full_body_envelope','complete_instruction_interval')]
 supplied={};counts=[]
 for p in evidence_files():
  rs=list(rows(read(p)['scopes']));counts.append(dict(file=p.relative_to(HERE).as_posix(),instruction_rows=len(rs),sha256=sha(p)))
  for r in rs:supplied.setdefault(integer(r.get('addr',r.get('va'))),[]).append(p.relative_to(HERE).as_posix())
 def providers(t):
  return supplied.get(t,[])+[s['source']if 'source'in s else s['name']for s in oldfull if s['start']<=t<s['end_exclusive']]
 edges={};nodes=[];pointers=[];indirect={}
 for folder in ['action-closure']+['closure-pass'+str(i)for i in range(2,11)]:
  d=read(HERE/folder/'coverage-index.json')
  for f in d['functions']:nodes.append(dict(pool=folder,entry=f['entry'],ranges=f['ranges'],coverage=f['coverage']))
  for e in d['direct_edges']:
   key=(e['site'],e['target']);x=edges.setdefault(key,dict(site=e['site'],target=e['target'],owners=[],providers=providers(e['target'])))
   x['owners'].append(dict(pool=folder,entry=e['owner']))
  for c in d['code_pointer_candidates']:pointers.append(dict(pool=folder,**c))
  for x in d['unresolved_sites']:indirect.setdefault(x['site'],[]).append(dict(pool=folder,**x))
 c=read(HERE/'consumer-deps/evidence.json')
 for e in c['direct_edges']:
  key=(e['site'],e['target']);x=edges.setdefault(key,dict(site=e['site'],target=e['target'],owners=[],providers=providers(e['target'])))
  x['owners'].append(dict(pool='consumer-deps',entry=e['owner']))
 resolutions={}
 for f in ['consumer-deps/evidence.json','action-closure/evidence-supplemental.json','closure-pass2/resolutions.json','closure-pass4/resolutions.json','closure-pass6/resolutions.json']:
  d=read(HERE/f)
  for r in d.get('resolutions',d.get('indirect_resolutions',[])):
   for site in r.get('sites',[r.get('site')]):
    if site is not None:resolutions.setdefault(site,[]).append(dict(file=f,proof=r))
 missingdirect=[x for x in edges.values()if 0x8000<=x['target']<0x199fa and not x['providers']and x['target']!=0x8518]
 missingindirect=[dict(site=s,owners=owners)for s,owners in indirect.items()if s not in resolutions]
 legacy=[dict(**x,providers=providers(x['target']))for x in old['uncovered_targets']if not providers(x['target'])]
 return dict(schema='R22-source-bound-feature-dependency-union-v1',runtime_sha256=sha(BIN),canonical_sha256=sha(CANON),prior_full_intervals=len(oldfull),new_evidence_files=counts,new_CFG_nodes=nodes,new_direct_edges=list(edges.values()),code_pointer_candidates=pointers,indirect_sites=[dict(site=s,owners=owners,resolutions=resolutions.get(s,[]))for s,owners in sorted(indirect.items())],unbound_new_direct_targets=missingdirect,unbound_new_indirect_sites=missingindirect,legacy_frontier_without_full_body=legacy,limits=['Raw interval/row coverage does not by itself prove feature completeness; use goal-audit and independent semantic review.','DirectCFG nodes are a static decomposition, not recovered original symbols.','Legacy mixedRX selector siblings require explicit scope exclusion; parameter11 memset uses its separate source-bound path.','ExternalROM/hardware/dynamicaliases and runtime execution are outside this static union.'])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--emit-graph',action='store_true');ap.add_argument('--manifest',action='store_true');args=ap.parse_args()
 graph=build_graph()
 if args.emit_graph:print(json.dumps(graph,separators=(',',':')));return 0
 errors=[];checks=0
 def check(ok,name):
  nonlocal checks
  checks+=1
  if not ok:errors.append(name)
 check(sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','fixed runtime')
 check(sha(CANON)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8','fixed canonical')
 frozen=read(HERE/'source-freeze.json')
 for x in frozen['prior_round']:check(sha(ROOT/x['file'])==x['sha256'],'frozen prior '+x['file'])
 for x in frozen['model_inputs']:
  check(sha(ROOT/x['file'])==x['sha256'],'source model '+x['file'])
  check(sha(DEST/x['file'])==x['sha256'],'destination model '+x['file'])
 check(len(frozen['model_inputs'])==87,'87 unchanged model inputs')
 raw=BIN.read_bytes();canon={r['addr']:r for r in read(CANON)};seen={};occurrences=0;branches=0;redacted=set()
 for p in evidence_files():
  for r in rows(read(p)['scopes']):
   va=integer(r.get('addr',r.get('va')));n=r['size'];occurrences+=1
   if r.get('redacted'):
    check(va in(0x13efc,0x13f00)and n==4,'permitted redacted row')
    check('bytes'not in r and 'opcode'not in r,'credential redaction retained')
    check(hashlib.sha256(raw[va-0x8000:va-0x8000+n]).hexdigest()==r['original_instruction_sha256'],'redacted instruction in-memory source proof')
    redacted.add(va);continue
   b=r['bytes'];op=r['opcode'];check(va not in(0x13efc,0x13f00),'no credential instruction exported')
   check(raw[va-0x8000:va-0x8000+n].hex()==b,'original instruction '+hex(va))
   c=canon.get(va,{})
   if va==0x8518:check((n,b,op)==(2,'3d43','li t1, 15'),'explicit aligned8518 exception')
   else:check((n,b,op)==(c.get('size'),c.get('bytes'),c.get('opcode')),'canonical '+hex(va))
   identity=(n,b,op);check(va not in seen or seen[va]==identity,'overlapping instruction '+hex(va));seen[va]=identity
   target=prior.direct_target(va,b)
   if target is not None:branches+=1;check(r.get('jump')==target,'independent immediate branch '+hex(va))
 check(redacted=={0x13efc,0x13f00},'exact credential redaction locations')
 check(graph==read(HERE/'callgraph.json'),'exact union reproduction')
 check(not graph['unbound_new_direct_targets'],'new directCFG body frontier closed')
 check(not graph['unbound_new_indirect_sites'],'new indirect sites source-bound')
 # Reproduce every root-authored readable ASM from its saved instruction rows.
 for folder in ['action-closure']+['closure-pass'+str(i)for i in range(2,11)]:
  d=read(HERE/folder/'coverage-index.json');ls=['; R22 configured-action/reset dependency intervals; original target never executed.']
  for i in range(d['group_count']):
   for s in read(HERE/folder/f'evidence-{i:02d}.json')['scopes']:
    ls.append(f"\n; {s['entry']:08x} [{s['lo']:08x},{s['hi_exclusive']:08x}) {s['coverage']}")
    ls.extend(f"{r['addr']:08x}  {r['bytes']:<8}  {r['opcode']}"for r in s['records'])
  check('\n'.join(ls)+'\n'==(HERE/folder/'DISASSEMBLY.asm.txt').read_text(encoding='utf-8-sig'),'readable ASM '+folder)
 receipts=read(HERE/'verification-children.json')
 check(receipts['passed']and receipts['job_count']==21 and all(x['passed']for x in receipts['jobs']),'21 readonly child checks')
 for p in HERE.rglob('*.json'):read(p)
 if args.manifest:
  manifest=read(HERE/'delivery-audit.json');actual={p.relative_to(HERE).as_posix()for p in HERE.rglob('*')if p.is_file()and p.name!='delivery-audit.json'and '__pycache__'not in p.parts}
  check(actual=={x['file']for x in manifest['files']},'complete package inventory')
  for x in manifest['files']:check(sha(HERE/x['file'])==x['sha256'],'package hash '+x['file'])
 print(json.dumps(dict(schema='R22-root-static-integration-v1',passed=not errors,checks=checks,errors=errors,row_occurrences=occurrences,unique_instruction_vas=len(seen),independent_immediate_branches=branches,credential_redacted_vas=sorted(redacted),new_CFG_nodes=len(graph['new_CFG_nodes']),new_direct_edges=len(graph['new_direct_edges']),source_bound_indirect_sites=len(graph['indirect_sites']),unbound_new_direct_targets=graph['unbound_new_direct_targets'],unbound_new_indirect_sites=graph['unbound_new_indirect_sites'],legacy_frontier_requires_scope_audit=len(graph['legacy_frontier_without_full_body']),frozen_prior_files=len(frozen['prior_round']),unchanged_model_inputs=87,original_executed=False,emulated=False,network=False,hardware=False,model_changed=False,behavior_tests_rerun=False),separators=(',',':')))
 return 0 if not errors else 1
if __name__=='__main__':
 try:sys.exit(main())
 except Exception as e:print(json.dumps(dict(passed=False,error=type(e).__name__+': '+str(e))));sys.exit(2)
