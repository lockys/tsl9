"""Read-only independent R21 integration auditor; no firmware execution."""
import argparse,hashlib,json,pathlib,re,subprocess,sys

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9')
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
errors=[];checks=0
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(ok,label):
 global checks
 checks+=1
 if not ok:errors.append(label)
def integer(v):return int(v,0) if isinstance(v,str) else v
def walk(d):
 if isinstance(d,dict):
  if 'bytes' in d and 'opcode' in d and 'size' in d and ('addr' in d or 'va' in d):yield d
  else:
   for x in d.values():yield from walk(x)
 elif isinstance(d,list):
  for x in d:yield from walk(x)
def sext(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def direct_target(va,data):
 x=int.from_bytes(bytes.fromhex(data),'little')
 if len(data)==8:
  op=x&127
  if op==0x6f:
   v=((x>>31)&1)<<20|((x>>21)&1023)<<1|((x>>20)&1)<<11|((x>>12)&255)<<12
   return (va+sext(v,21))&0xffffffff
  if op==0x63:
   v=((x>>31)&1)<<12|((x>>25)&63)<<5|((x>>8)&15)<<1|((x>>7)&1)<<11
   return (va+sext(v,13))&0xffffffff
 elif len(data)==4 and x&3==1:
  f=(x>>13)&7
  if f in (1,5):
   v=((x>>12)&1)<<11|((x>>11)&1)<<4|((x>>9)&3)<<8|((x>>8)&1)<<10|((x>>7)&1)<<6|((x>>6)&1)<<7|((x>>3)&7)<<1|((x>>2)&1)<<5
   return (va+sext(v,12))&0xffffffff
  if f in (6,7):
   v=((x>>12)&1)<<8|((x>>10)&3)<<3|((x>>5)&3)<<6|((x>>3)&3)<<1|((x>>2)&1)<<5
   return (va+sext(v,9))&0xffffffff
 return None

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--children',action='store_true');parser.add_argument('--manifest',action='store_true');args=parser.parse_args()
 before=(sha(BIN),sha(CANON));check(before==('32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'),'fixed original identities')
 freeze=read(HERE/'source-freeze.json')
 for item in freeze['prior_round']:check(sha(ROOT/item['file'])==item['sha256'],'frozen R20 '+item['file'])
 for item in freeze['model_inputs']:
  check(sha(ROOT/item['file'])==item['sha256'],'staging model '+item['file'])
  check(sha(DEST/item['file'])==item['sha256'],'destination model '+item['file'])
 check(len(freeze['model_inputs'])==87,'87 unchanged model sources')
 raw=BIN.read_bytes();canonical={r['addr']:r for r in read(CANON)}
 files=[];unique={};occurrences=0;branches=0;by_owner={};canonical_exceptions=[]
 for p in sorted(HERE.rglob('*.json')):
  data=read(p)
  if p.name in ('evidence.json','native-evidence.json') or p.name.startswith('evidence-'):
   rows=list(walk(data));label=p.relative_to(HERE).as_posix();files.append(dict(file=label,rows=len(rows),sha256=sha(p)));by_owner[p.parent.name]=by_owner.get(p.parent.name,0)+len(rows)
   for r in rows:
    va=integer(r.get('addr',r.get('va')));n=r['size'];op=r['opcode'];b=r['bytes'];occurrences+=1
    check(0x8000<=va<0x1ac00 and n in (2,4),'instruction range '+label+' '+hex(va))
    check(raw[va-0x8000:va-0x8000+n].hex()==b,'original bytes '+hex(va))
    c=canonical.get(va,{})
    if va==0x8518:
     # Canonical linear decode started at illegal halfword8516 and swallowed
     # the aligned entry8518. Accept only this exact independently decoded C.LI.
     prev=canonical.get(0x8516,{})
     check((n,b,op)==(2,'3d43','li t1, 15') and (prev.get('size'),prev.get('bytes'),prev.get('opcode'))==(4,'00003d43','illegal'),'documented aligned8518 exception')
     word=int.from_bytes(bytes.fromhex(b),'little')
     check((word&3,(word>>13)&7,(word>>7)&31,sext(((word>>2)&31)|((word>>12)&1)<<5,6))==(1,2,6,15),'independent compressedLI8518')
     old=read(HERE.parent/'fifteenth-round/spi-can/fresh-extra.json')
     check(any(integer(z.get('addr',z.get('va')))==va and (z['size'],z['bytes'],z['opcode'])==(n,b,op) for z in walk(old)),'R15 independent aligned entry8518')
     canonical_exceptions.append(dict(va=va,bytes=b,canonical_start=0x8516,reason='linear illegal halfword before legitimate aligned entry',independent_instruction='RV32C C.LI rd6 imm15'))
    else:check((c.get('size'),c.get('bytes'),c.get('opcode'))==(n,b,op),'canonical instruction '+hex(va))
    target=direct_target(va,b)
    if target is not None:
     branches+=1;check(integer(r.get('jump',-1))==target,'independently decoded immediate '+hex(va))
    normalized=(n,b,op)
    check(va not in unique or unique[va]==normalized,'overlap consistency '+hex(va));unique[va]=normalized
 check(len(unique)>76,'new worker evidence present')
 scheduler=read(HERE/'scheduler/evidence.json');s={r['addr']:r['opcode'] for scope in scheduler['scopes'] for r in scope['records']}
 for va,op in {0x902e:'sw zero, 4(a5)',0x9032:'sw zero, 8(a5)',0x9036:'jalr a3',0x903e:'xor a0, a0, s1',0x9042:'srli a0, a0, 0x10',0x9086:'sb a0, 174(gp)',0x9262:'jal ra, 0x17176'}.items():check(s.get(va)==op,'scheduler anchor '+hex(va))
 graph_counts={}
 if (HERE/'call-frontier.json').exists():
  run=subprocess.run([sys.executable,'-B',str(HERE/'dependency-ledger.py')],capture_output=True,text=True,encoding='utf-8',timeout=30)
  check(run.returncode==0,'read-only call frontier generation')
  if run.returncode==0:
   graph=read(HERE/'call-frontier.json');check(json.loads(run.stdout)==graph,'exact call frontier/table/interval reproduction')
   graph_counts={k:len(graph[k]) for k in ('intervals','direct_edges','indirect_transfers','tables','uncovered_targets')}
 children=[]
 if args.children:
  jobs=[('scheduler/capture.py',['--verify']),('producers/audit.py',['--verify']),('consumers/audit.py',['--verify']),('state-audit/audit.py',['--verify'])]
  for name,flags in jobs:
   identities={p.relative_to(HERE).as_posix():sha(p) for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
   run=subprocess.run([sys.executable,'-B',str(HERE/name)]+flags,capture_output=True,text=True,encoding='utf-8',timeout=120)
   check(run.returncode==0,'child '+name)
   for rel,h in identities.items():check(sha(HERE/rel)==h,'readonly child '+name+' '+rel)
   try:
    d=json.loads(run.stdout);good=d.get('passed',d.get('pass',d.get('ok',str(d.get('status','')).lower()=='pass')))
    check(good is True,'child success '+name)
   except ValueError:d={'stdout_tail':run.stdout[-1000:],'stderr_tail':run.stderr[-1000:]};check(False,'child json '+name)
   children.append(dict(file=name,exit_code=run.returncode,stdout_sha256=hashlib.sha256(run.stdout.encode('utf-8')).hexdigest(),summary=d))
 if args.manifest:
  d=read(HERE/'delivery-audit.json')
  actual={p.relative_to(HERE).as_posix() for p in HERE.rglob('*') if p.is_file() and p.name!='delivery-audit.json' and '__pycache__' not in p.parts}
  check(actual=={x['file'] for x in d['files']},'R21 package inventory')
  for x in d['files']:check(sha(HERE/x['file'])==x['sha256'],'R21 package file '+x['file'])
  for p in HERE.rglob('*.md'):
   for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',p.read_text(encoding='utf-8-sig')):
    if re.match(r'^(https?:|mailto:|#)',link):continue
    q=pathlib.Path(link.strip('<>').split('#',1)[0]);q=q if q.is_absolute() else p.parent/q
    check(q.exists(),'local documentation link '+str(p.relative_to(HERE))+' '+link)
 check(before==(sha(BIN),sha(CANON)),'original identities preserved')
 report=dict(kind='R21 independent static instruction/source audit',passed=not errors,checks=checks,errors=errors,evidence_files=files,row_occurrences=occurrences,unique_instruction_vas=len(unique),immediate_branches_independently_decoded=branches,canonical_exceptions=canonical_exceptions,rows_by_owner=by_owner,call_frontier_counts=graph_counts,prior_round_files=len(freeze['prior_round']),unchanged_model_inputs=87,children=children,original_executed=False,emulated=False,network=False,hardware=False,complete_disassembly_claim=False)
 print(json.dumps(report,ensure_ascii=False));return 0 if not errors else 1
if __name__=='__main__':
 try:sys.exit(main())
 except Exception as e:print(json.dumps(dict(passed=False,error=type(e).__name__+': '+str(e))));sys.exit(2)
