"""Read-only source proof for the finite action closure's indirect transfers."""
import hashlib,importlib.util,json,pathlib,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent;ROOT=HERE.parents[3]
sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('base',ROUND/'consumer-deps/audit.py');b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b)
SPANS=[('six_case_body',0x17e26,0x17ebc),('shared_setter_body',0xf332,0xf384),('setter1',0xf53c,0xf564),('setter2',0xf56e,0xf596),('setter3',0xf5a0,0xf5c8),('setter4',0xf5d2,0xf5fa),('scheduler_request',0x8e64,0x8e82),('reset3',0xb060,0xb072),('copy_admission',0x17fb4,0x17fe6),('copy_second_branch',0x180cc,0x180d6)]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def capture():
 before=b.inputs();raw=b.BIN.read_bytes();canon=read(b.CANON);by={r['addr']:r for r in canon};scopes=[]
 assert before['runtime']['sha256']=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
 for name,lo,hi in SPANS:
  cmd=[str(b.R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo};q',str(b.BIN)]
  run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',timeout=40);assert run.returncode==0
  rs=json.loads(run.stdout);cursor=lo;records=[]
  for r in rs:
   va=r['addr'];size=r['size'];assert va==cursor;cursor+=size;old=by[va]
   assert raw[va-0x8000:cursor-0x8000].hex()==r['bytes'],('source witness boundary/byte mismatch',name,hex(va),size,hex(hi))
   assert (size,r['bytes'],r['opcode'])==(old['size'],old['bytes'],old['opcode'])
   records.append({k:r[k]for k in ('addr','size','bytes','opcode','type','jump','fail')if k in r})
  assert cursor==hi
  scopes.append(dict(name=name,lo=lo,hi_exclusive=hi,coverage='full_function'if name in('six_case_body','shared_setter_body')else'source_witness_interval',records=records,command=cmd,span_sha256=hashlib.sha256(raw[lo-0x8000:hi-0x8000]).hexdigest()))
 rows={r['addr']:r for s in scopes for r in s['records']}
 expected={0x8e70:'lw t1, 88(a4)',0x8e80:'jr t1',0xb064:'lw t1, 72(a5)',0xb070:'jr t1',0x17fc6:'lw a4, 76(a5)',0x17fe4:'jalr a4',0x180d4:'jalr a4',0xf34c:'jalr a5',0x17e32:'li a2, 5',0x17e3e:'bltu a2, a4, 0x17e6a',0x17e5a:'jr a4'}
 for va,op in expected.items():assert rows[va]['opcode']==op,(hex(va),'anchor mismatch')
 tableva=0x17e42+0x3000-1722;assert tableva==0x1a788;data=raw[tableva-0x8000:tableva-0x8000+24];entries=[]
 for i in range(6):
  off=int.from_bytes(data[4*i:4*i+4],'little',signed=True);target=(tableva+off)&0xffffffff;assert 0x17e26<=target<0x17ebc and target in rows
  entries.append(dict(index=i,signed_offset=off,target=target))
 callers=[dict(site=r['addr'],opcode=r['opcode'])for r in canon if r.get('jump')==0xf332 and r.get('type')in('call','jmp')]
 assert [c['site']for c in callers]==[0xf560,0xf592,0xf5c4,0xf5f6]
 mappings=[]
 for lo,site,disp,target in [(0xf53c,0xf540,-444,0xf384),(0xf56e,0xf572,-494,0xf384),(0xf5a0,0xf5a4,-376,0xf42c),(0xf5d2,0xf5d6,-426,0xf42c)]:
  assert rows[site]['opcode']=='auipc a5, 0x0'and rows[site+4]['opcode']==f'addi a5, a5, {disp}'and site+disp==target
  mappings.append(dict(wrapper=lo,materialization=site,register='a5',target=target,shared_callsite=0xf34c))
 resolutions=[dict(sites=[0x8e80],kind='ROM_slot',slot=0x40058,load=0x8e70),dict(sites=[0xb070],kind='ROM_slot',slot=0x40048,load=0xb064),dict(sites=[0x17fe4,0x180d4],kind='ROM_slot',slot=0x4004c,load=0x17fc6),dict(sites=[0xf34c],kind='source_bound_passed_callback',targets=[0xf384,0xf42c],scope='four decoded direct entry edges intoF332; hypothetical external/indirect entry not disproved'),dict(sites=[0x17e5a],kind='relative_table',table=tableva,targets=[e['target']for e in entries])]
 assert before==b.inputs()
 return dict(schema='R22-indirect-transfer-source-proofs-v1',inputs_before=before,inputs_after=before,scopes=scopes,table=dict(va=tableva,size=24,raw=data.hex(),sha256=hashlib.sha256(data).hexdigest(),entries=entries),F332_decoded_direct_callers=callers,passed_callback_sources=mappings,resolutions=resolutions,limits=['Static data/control-flow proof for source-bound paths; runtime callback execution not observed.','ROM words and hardware behavior are external to supplied BIN.','No claim of arbitrary external entry or complete dynamicalias exclusion.'])

if __name__=='__main__':
 d=capture()
 if '--emit'in sys.argv:print(json.dumps(d,separators=(',',':')))
 else:
  assert d==read(HERE/'evidence-supplemental.json')
  print(json.dumps(dict(passed=True,spans=len(d['scopes']),rows=sum(len(s['records'])for s in d['scopes']),table_entries=6,resolved_unique_sites=6,original_executed=False,emulated=False,network=False,hardware=False)))
