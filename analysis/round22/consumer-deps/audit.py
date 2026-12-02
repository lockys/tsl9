"""R22 read-only consumer dependency capture; static CFG, never target execution."""
import argparse,hashlib,json,pathlib,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
SEEDS=[0xb4ee,0xb504,0xb532,0xb546,0xc684,0xd3e4,0xeb32,0xebf0,0xec60,0xee26,0xeed0,0xef12,0xfd20,0x17f72]
CALLBACK_SEEDS=[0xed9a,0xecea,0xf9d4,0xfa14]
ASSIGNED={0xe0aa:'events',0x1651a:'events',0x15378:'events',0x1775e:'events',0x135d4:'config-report',0x13e6a:'config-report',0x171c2:'config-report',0x1730e:'config-report',0xdf44:'config-report'}
SENSITIVE={0x13efc,0x13f00}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def inputs():return {k:{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for k,p in [('runtime',BIN),('canonical',CANON),('r2',R2),('python',pathlib.Path(sys.executable))]}
def n(x):return int(x,0)if isinstance(x,str)else x
def imported():
 d=read(HERE.parent.parent/'twenty-first-round/call-frontier.json')
 return [s for s in d['intervals'] if s['coverage']in('full_function','full_body_envelope','complete_instruction_interval')]
def walk_cfg(start,by,entries):
 todo=[start];seen=set();direct=[];indirect=[]
 while todo:
  va=todo.pop()
  if va in seen:continue
  assert va in by and 0x8000<=va<0x199fa and len(seen)<2500,('CFG limit',hex(start),hex(va))
  r=by[va];seen.add(va);typ=r.get('type');op=r.get('opcode','');nxt=va+r['size']
  assert typ!='ill',('illegal instruction in selected CFG',hex(va))
  if typ=='call':
   if 'jump'in r:direct.append(dict(site=va,target=r['jump'],type=typ));todo.append(nxt)
   else:indirect.append(dict(site=va,opcode=op));todo.append(nxt)
  elif typ=='ret'or op in ('ret','mret'):pass
  elif typ=='cjmp':todo.extend([r['jump'],r.get('fail',nxt)])
  elif typ=='jmp':
   dst=r.get('jump')
   if dst is None:indirect.append(dict(site=va,opcode=op))
   elif dst in entries and dst!=start:direct.append(dict(site=va,target=dst,type=typ))
   else:todo.append(dst)
  elif op.startswith('jalr '):indirect.append(dict(site=va,opcode=op));todo.append(nxt)
  elif op.startswith('jr '):indirect.append(dict(site=va,opcode=op))
  else:todo.append(nxt)
 return sorted(seen),sorted(direct,key=lambda x:x['site']),indirect

def pc_callbacks(rows):
 out=[]
 for a,b in zip(rows,rows[1:]):
  if a['addr']+a['size']!=b['addr']:continue
  op=a['opcode'].split(', ');other=b['opcode'].split(', ')
  if len(op)==2 and op[0].startswith('auipc ')and len(other)==3:
   reg=op[0][6:]
   if other[:2]==['addi '+reg,reg]:
    hi=int(op[1],0);hi=hi-(1<<20)if hi&(1<<19)else hi
    v=(a['addr']+(hi<<12)+int(other[2],0))&0xffffffff
    if 0x8000<=v<0x199fa:out.append(dict(materialization=a['addr'],register=reg,target=v,classification='code_pointer_candidate_requires_use_site'))
 return out

def capture():
 before=inputs();assert before['runtime']['sha256']=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
 assert before['canonical']['sha256']=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
 original=BIN.read_bytes();canon=read(CANON);by={r['addr']:r for r in canon};entries={r['jump']for r in canon if r.get('type')=='call'and'jump'in r};known=imported()
 pending=list(SEEDS)+CALLBACK_SEEDS;done={};edges=[];callbacks=[];frontier=[]
 while pending:
  start=pending.pop(0)
  if start in done:continue
  assert len(done)<90,'bounded90-node budget reached: needs a separate explicit continuation'
  seen,direct,indirect=walk_cfg(start,by,entries);lo=min(seen);hi=max(a+by[a]['size']for a in seen)
  assert hi-lo<0x2000 and not SENSITIVE.intersection(a for a in seen),'Sensitive or oversized scope needs explicit redaction/continuation'
  cmd=[str(R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo};q',str(BIN)]
  run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',timeout=40);assert run.returncode==0
  rs=json.loads(run.stdout);cursor=lo;records=[]
  for r in rs:
   va=r['addr'];size=r['size'];c=by[va];assert va==cursor;cursor+=size
   assert original[va-0x8000:cursor-0x8000].hex()==r['bytes']
   assert (c['size'],c['bytes'],c.get('opcode'))==(size,r['bytes'],r.get('opcode'))
   records.append({k:r[k]for k in ('addr','size','bytes','opcode','type','jump','fail')if k in r})
  assert cursor==hi
  assert not SENSITIVE.intersection(r['addr']for r in records)
  coverage='full_direct_CFG_dense_interval'if len(seen)==len(records)else'reachable_CFG_with_enclosing_interval_not_whole_symbol_claim'
  scope=dict(name='helper_'+hex(start),entry=start,lo=lo,hi_exclusive=hi,coverage=coverage,boundary_method='Walk direct CFG from declared entry; calls fall through; jump to a separately called entry is recorded as tail dependency, not followed. No recovered symbol claim.',reachable_instruction_vas=seen,records=records,span_sha256=hashlib.sha256(original[lo-0x8000:hi-0x8000]).hexdigest(),command=cmd,indirect_transfers=indirect)
  done[start]=scope;cb=pc_callbacks(records);callbacks.extend(dict(owner=start,**x)for x in cb)
  for e in direct:
   t=e['target'];existing=next((s for s in known if s['start']<=t<s['end_exclusive']),None)
   status='assigned_not_yet_reconciled'if t in ASSIGNED else'prior_full_interval'if existing else'captured_or_pending_direct_CFG'if 0x8000<=t<0x199fa else'outside_supplied_code'
   edges.append(dict(owner=start,**e,status=status,provider=ASSIGNED.get(t,existing['source']if existing else'')))
   if status=='captured_or_pending_direct_CFG'and t not in done and t not in pending:pending.append(t)
  # Materialized code addresses are candidates. Record and add only if they are
  # also established direct-call entries; callback use-sites require review.
  for x in cb:
   t=x['target']
   if t in entries and t not in done and t not in pending and t not in ASSIGNED and not any(s['start']<=t<s['end_exclusive']for s in known):pending.append(t)
  frontier.extend(dict(owner=start,**x)for x in indirect)
 after=inputs();assert before==after
 resolutions=[]
 for x in frontier:
  if x['owner']==0x829e and x['site']==0x82c0:
   indexed={r['addr']:r['opcode']for r in done[0x829e]['records']}
   assert indexed[0x829e]=='lui a5, 0x40'and indexed[0x82a2]=='lw t1, 76(a5)'and indexed[0x82c0]=='jr t1'
   resolutions.append(dict(site=0x82c0,kind='ROM_pointer_slot_outside_BIN',slot=0x4004c,load_site=0x82a2,base_site=0x829e,argument_contract='copy12; cachebase2000C1B4+12*a1; fulla0nonzero selects cache->callerbuffer, zero selects callerbuffer->cache; no localindexguard'))
 unresolved=[x for x in frontier if x['site']not in {v['site']for v in resolutions}]
 return dict(schema='R22-consumer-direct-CFG-v1',inputs_before=before,inputs_after=after,seeds=SEEDS,callback_seeds=CALLBACK_SEEDS,scopes=sorted(done.values(),key=lambda x:x['entry']),direct_edges=edges,code_pointer_candidates=callbacks,indirect_resolutions=resolutions,unresolved_indirect_sites=unresolved,limits=['Function interval presence is not semantic feature completion.','Direct CFG decomposition treats jumps to independently called entries as dependencies; no recovered symbols asserted.','Code-pointer materialization alone does not prove invocation.','Prior helper intervals and assigned workers require semantic reconciliation.','No target execution/emulation/network/hardware.'])

def asm(d):
 lines=['; R22 consumer dependencies; static decoding only.']
 for s in d['scopes']:
  lines.append(f"\n; entry {s['entry']:08x} [{s['lo']:08x},{s['hi_exclusive']:08x}) {s['coverage']}")
  for r in s['records']:lines.append(f"{r['addr']:08x}  {r['bytes']:<8}  {r['opcode']}")
 return '\n'.join(lines)+'\n'

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--emit',action='store_true');ap.add_argument('--assembly',action='store_true');ap.add_argument('--verify',action='store_true');a=ap.parse_args()
 if a.assembly:print(asm(read(HERE/'evidence.json')),end='');return
 d=capture()
 if a.emit:print(json.dumps(d,separators=(',',':')));return
 assert d==read(HERE/'evidence.json')
 assert asm(d)==(HERE/'DISASSEMBLY.asm.txt').read_text(encoding='utf-8-sig')
 print(json.dumps(dict(passed=True,scopes=len(d['scopes']),rows=sum(len(s['records'])for s in d['scopes']),unresolved_indirect_sites=d['unresolved_indirect_sites'],code_pointer_candidates=len(d['code_pointer_candidates']),original_executed=False,emulated=False,network=False,hardware=False)))

if __name__=='__main__':main()
