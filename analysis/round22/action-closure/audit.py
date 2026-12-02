"""Read-only finite configured-action/reset dependency inventory and grouped decode."""
import argparse,hashlib,importlib.util,json,pathlib,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROUND=HERE.parent;ROOT=HERE.parents[3]
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('r22_consumer_analysis',ROUND/'consumer-deps/audit.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
GROUP_SIZE=8
RESET=[0xbb92,0xfc22,0xf900,0xf9b4,0xf6ec,0xb450,0xb060,0x17048,0xa5d0,0xd148,0x17edc,0xbc00,0xcaf6,0xf686,0xf64a,0xf53c,0xf5a0,0xf640,0xf604,0xf56e,0xf5d2,0xcaec,0xcae2,0xf532,0xf526]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def n(x):return int(x,0)if isinstance(x,str)else x

def providers():
 out=[];files=[ROUND.parent/'twenty-first-round/call-frontier.json',ROUND/'consumer-deps/evidence.json',ROUND/'config-report/evidence.json',ROUND/'events/native-evidence.json']
 for p in files:
  d=read(p)
  for s in d.get('intervals',d.get('scopes',d.get('regions',[]))):
   a=s.get('start',s.get('start_va',s.get('lo')));b=s.get('end_exclusive',s.get('end_va_exclusive',s.get('hi_exclusive')))
   if a is None or b is None:continue
   out.append(dict(lo=n(a),hi=n(b),coverage=s.get('coverage',s.get('coverage_kind',s.get('kind','unspecified'))),file=p.relative_to(ROOT).as_posix(),name=s['name']))
 return out,files

def discover():
 supplied,files=providers();ledger=ROUND/'events/action-leaf-ledger.json';files.append(ledger)
 frozen={p.relative_to(ROOT).as_posix():sha(p)for p in files}
 canon=read(base.CANON);by={r['addr']:r for r in canon};entries={r['jump']for r in canon if r.get('type')=='call'and'jump'in r}
 seeds=set(RESET)
 for e in read(ledger)['entries']:
  seeds.update(n(x['target_va'])for x in e['calls'])
 def provider(t):return next((s for s in supplied if s['lo']<=t<s['hi']),None)
 pending=sorted(t for t in seeds if provider(t)is None);done={};imported=[];unknown=[];edges=[];candidates=[]
 while pending:
  start=pending.pop(0)
  if start in done:continue
  assert len(done)<300,'Finite300node safety bound reached; explicit continuation needed'
  assert start not in base.SENSITIVE,'Sensitive entry must be redacted'
  if start not in by:
   unknown.append(dict(entry=start,reason='not a canonical entry; requires independently aligned decode'));continue
  seen,direct,indirect=base.walk_cfg(start,by,entries);lo=min(seen);hi=max(a+by[a]['size']for a in seen)
  assert sum(by[a]['size']for a in seen)<0x2000 and not base.SENSITIVE.intersection(seen),('Oversize or credential-bearing CFG requires explicit handling',hex(start),hex(lo),hex(hi))
  ranges=[]
  for va in seen:
   if ranges and ranges[-1]['hi_exclusive']==va:ranges[-1]['hi_exclusive']=va+by[va]['size']
   else:ranges.append(dict(lo=va,hi_exclusive=va+by[va]['size']))
  rows=[by[a]for a in seen];cb=base.pc_callbacks(rows)
  done[start]=dict(name='action_helper_'+hex(start),entry=start,lo=lo,hi_exclusive=hi,coverage='dense_direct_CFG_interval'if len(ranges)==1 else'noncontiguous_direct_CFG_blocks',ranges=ranges,reachable_instruction_vas=seen,indirect_transfers=indirect)
  unknown.extend(dict(owner=start,**x)for x in indirect)
  for e in direct:
   t=e['target'];p=provider(t);kind='supplied_interval_not_semantic_closure'if p else'new_CFG_node'if 0x8000<=t<0x199fa else'outside_BIN_code'
   edges.append(dict(owner=start,**e,status=kind,provider=p))
   if p:imported.append(dict(site=e['site'],target=t,**p))
   elif 0x8000<=t<0x199fa and t not in done and t not in pending:pending.append(t)
  for c in cb:
   p=provider(c['target']);candidates.append(dict(owner=start,**c,provider=p))
   if p is None and c['target']not in done and c['target']not in pending:pending.append(c['target'])
 assert frozen=={p.relative_to(ROOT).as_posix():sha(p)for p in files}
 funcs=sorted(done.values(),key=lambda x:x['entry'])
 return dict(schema='R22-configured-action-reset-CFG-index-v1',runtime_sha256=sha(base.BIN),canonical_sha256=sha(base.CANON),source_files=frozen,seeds=sorted(seeds),providers=supplied,functions=funcs,group_size=GROUP_SIZE,group_count=(len(funcs)+GROUP_SIZE-1)//GROUP_SIZE,direct_edges=edges,code_pointer_candidates=candidates,unresolved_sites=unknown,limits=['Supplied interval presence is not proof of semantic closure.','Callback-looking materializations are conservative candidates, not a runtime invocation claim.','Direct CFG is a decomposition without recovered symbols.','No target execution, emulation, network or hardware.'])

def capture_group(d,index):
 before=base.inputs();raw=base.BIN.read_bytes();by={r['addr']:r for r in read(base.CANON)};scopes=[]
 selected=d['functions'][index*GROUP_SIZE:(index+1)*GROUP_SIZE];assert selected
 for s in selected:
  records=[];commands=[];selected_bytes=b''
  for block in s['ranges']:
   lo=block['lo'];hi=block['hi_exclusive'];cmd=[str(base.R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo};q',str(base.BIN)]
   run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',timeout=40);assert run.returncode==0
   rows=json.loads(run.stdout);cursor=lo;commands.append(cmd);selected_bytes+=raw[lo-0x8000:hi-0x8000]
   for r in rows:
    va=r['addr'];size=r['size'];assert va==cursor;cursor+=size;c=by[va]
    assert raw[va-0x8000:cursor-0x8000].hex()==r['bytes']
    assert (size,r['bytes'],r.get('opcode'))==(c['size'],c['bytes'],c.get('opcode'))
    assert va not in base.SENSITIVE
    records.append({k:r[k]for k in ('addr','size','bytes','opcode','type','jump','fail')if k in r})
   assert cursor==hi
  assert [r['addr']for r in records]==s['reachable_instruction_vas']
  scopes.append(dict(**s,records=records,commands=commands,selected_bytes_sha256=hashlib.sha256(selected_bytes).hexdigest()))
 assert before==base.inputs()
 return dict(schema='R22-action-dependency-fresh-group-v1',group=index,inputs_before=before,inputs_after=before,scopes=scopes)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--index',action='store_true');ap.add_argument('--group',type=int);ap.add_argument('--verify',action='store_true');ap.add_argument('--assembly',action='store_true');args=ap.parse_args()
 if args.index:print(json.dumps(discover(),separators=(',',':')));return
 d=read(HERE/'coverage-index.json')
 if args.group is not None:print(json.dumps(capture_group(d,args.group),separators=(',',':')));return
 if args.assembly:
  print('; R22 configured-action/reset dependency intervals; original target never executed.')
  for i in range(d['group_count']):
   for s in read(HERE/f'evidence-{i:02d}.json')['scopes']:
    print(f"\n; {s['entry']:08x} [{s['lo']:08x},{s['hi_exclusive']:08x}) {s['coverage']}")
    for r in s['records']:print(f"{r['addr']:08x}  {r['bytes']:<8}  {r['opcode']}")
  return
 assert discover()==d;rows=0
 for i in range(d['group_count']):
  fresh=capture_group(d,i);assert fresh==read(HERE/f'evidence-{i:02d}.json');rows+=sum(len(s['records'])for s in fresh['scopes'])
 print(json.dumps(dict(passed=True,functions=len(d['functions']),groups=d['group_count'],rows=rows,unresolved_sites=d['unresolved_sites'],original_executed=False,emulated=False,network=False,hardware=False)))

if __name__=='__main__':main()
