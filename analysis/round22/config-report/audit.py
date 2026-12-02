"""R22 offline configuration/B0/RF callback evidence, with credential redaction.

Only bounded read-only r2 pDj is invoked. --emit writes JSON to stdout;
--verify compares saved artifacts. This program never writes files or runs BIN.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R14=ROOT/'apk-analysis/tsl9-function-hardware/fourteenth-round/general-deep/fresh-r2.json'
R21=ROOT/'apk-analysis/tsl9-function-hardware/twenty-first-round/state-audit/evidence.json'
R2=Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
EXPECTED='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
REDACT={0x13efc,0x13f00}

def sha(b):return hashlib.sha256(b).hexdigest()
def readjson(p):return json.loads(p.read_text(encoding='utf-8'))

MANUAL=[
 ('general-ble-dispatch',0x13e6a,0x14a54),
 ('registration-init',0x14a54,0x14a92),
 ('identity-compare',0x92d0,0x9312),
 ('led-config-change',0x9ae0,0x9b14),
 ('gpio-fixed-write',0x9ace,0x9ae0),
 ('configuration-observer-reset',0xf8f2,0xf900),
 ('delayed-shared-reset-request',0xe096,0xe0aa),
 ('delayed-shared-reset',0xdf44,0xe030),
 ('report-all',0x13be8,0x13c22),
 ('registration-auth',0x13c22,0x13cac),
 ('report-select-copy',0x13cac,0x13cc8),
 ('delayed-report-callback',0x13d4a,0x13d7a),
 ('one-byte-reply',0x13d7a,0x13d92),
 ('one-byte-error',0x13d92,0x13d9c),
 ('activation-report',0x13d9c,0x13e20),
 ('factory-reset-request',0x13e20,0x13e6a),
 ('factory-reset-storage',0x13124,0x13156),
 ('action-table-save',0x12c5e,0x12c90),
 ('action-table-default',0x12c90,0x12d06),
 ('mapping-save',0x12d06,0x12d38),
 ('mapping-default',0x12d38,0x12d68),
 ('record-kind0-save',0x12d68,0x12d9a),
 ('record-kind0-default',0x12d9a,0x12e72),
 ('record-kind1-save',0x12e72,0x12ea4),
 ('record-kind1-default',0x12ea4,0x12ef6),
 ('filter-save',0x12ef6,0x12f28),
 ('filter-default',0x12f28,0x12f58),
 ('config-save',0x12f58,0x12f8a),
 ('config-default',0x12f8a,0x12fdc),
 ('config-and-table-load',0x12fdc,0x13124),
 ('post-save-feedback',0x95ec,0x9636),
 ('error-feedback',0x94e6,0x952c),
 ('reply-copy',0x13960,0x139ba),
 ('registration-mode',0x139ba,0x139e6),
 ('action-table-report',0x13474,0x134e4),
 ('record-table-report',0x13554,0x135d4),
 ('rf-operation-complete',0x171c2,0x17216),
 ('rf-retry-complete',0x17216,0x1724a),
 ('rf-event-task',0x1724a,0x172c2),
 ('rf-event-callback',0x172c2,0x1730e),
 ('rf-submit',0x1730e,0x173bc),
 ('rf-init',0x173bc,0x1743a),
 ('rf-completion',0x1743a,0x17474),
 ('rf-readiness-request',0x17474,0x174cc),
 ('rf-record-task',0x174cc,0x17650),
 ('record-apply',0xc612,0xc634),
 ('record-packet-mutation',0xc544,0xc612),
 ('record-readiness',0x17966,0x17998),
 ('record-task-init',0x179ca,0x17a22),
 ('ble-disconnect-all',0x8e12,0x8e64),
]

def build():
 paths=(BIN,CANON,R14,R21,R2)
 ids={str(p):sha(p.read_bytes()) for p in paths}
 data=BIN.read_bytes();assert sha(data)==EXPECTED and len(data)==76800
 rows=readjson(CANON);byva={r['addr']:r for r in rows}
 prior={int(s['lo'],16):s for s in readjson(R14)['ranges'] if s['name'] not in ('a0-caller','b0-caller')}
 selected={lo:(name,lo,hi) for name,lo,hi in MANUAL}
 todo=[0x135d4]
 while todo:
  entry=todo.pop()
  if entry in selected or entry not in prior:continue
  s=prior[entry];lo=int(s['lo'],16);hi=int(s['hi_exclusive'],16)
  selected[lo]=('b0-'+s['name'],lo,hi)
  for r in rows:
   if lo<=r['addr']<hi and r.get('type') in ('call','jmp') and r.get('jump') in prior and not lo<=r['jump']<hi:
    todo.append(r['jump'])
 scopes=[];redacted=[]
 for name,lo,hi in sorted(selected.values(),key=lambda t:t[1]):
  expected=[r for r in rows if lo<=r['addr']<hi]
  assert expected and expected[0]['addr']==lo and expected[-1]['addr']+expected[-1]['size']==hi,(name,'boundary')
  assert sum(r['size'] for r in expected)==hi-lo,(name,'contiguous')
  argv=['-N','-q','-n','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo};q',str(BIN)]
  p=subprocess.run([str(R2),*argv],capture_output=True,text=True,timeout=30)
  assert p.returncode==0,(name,p.stderr[:150])
  got=json.loads(p.stdout);assert len(got)==len(expected),(name,'rows')
  starts={r['addr'] for r in expected}
  records=[]
  for a,b in zip(got,expected):
   assert all(a[k]==b[k] for k in ('addr','size','bytes','opcode')),(name,'fresh decode')
   original=data[a['addr']-0x8000:a['addr']-0x8000+a['size']]
   assert original==bytes.fromhex(a['bytes'])
   if a.get('type')=='cjmp':assert a.get('jump') in starts,(name,'conditional target',hex(a['addr']))
   if a['addr'] in REDACT:
    row={'addr':a['addr'],'size':a['size'],'type':a['type'],'redacted':True,
      'original_instruction_sha256':sha(original),
      'reason':'Fallback authentication credential construction; raw bytes, opcode and derived constant withheld.'}
    redacted.append(row)
   else:
    row={k:a[k] for k in ('addr','size','bytes','opcode','type')}
    if 'jump' in a:row['jump']=a['jump']
   records.append(row)
  scopes.append({'name':name,'lo':lo,'hi_exclusive':hi,'kind':'full_function',
     'span_sha256':sha(data[lo-0x8000:hi-0x8000]),'argv':argv,'records':records,
     'scope_note':('Whole mixed-command body decoded; A3/AB/B9 path-specific dependencies are distinguished in bindings, not every sibling command declared a DND descendant.' if lo==0x13e6a else 'Full entry-to-return/tail body; conditional branch destinations retained.')})
 assert {r['addr'] for r in redacted}==REDACT
 intervals=[(s['lo'],s['hi_exclusive']) for s in scopes]
 older=readjson(R21)
 oldintervals=[(s['lo'],s['hi_exclusive']) for s in older['scopes'] if s['kind']=='full_function']
 edges=[]
 for s in scopes:
  for r in s['records']:
   if r.get('type') in ('call','jmp') and 'jump' in r and not s['lo']<=r['jump']<s['hi_exclusive']:
    dst=r['jump'];own=any(lo<=dst<hi for lo,hi in intervals);old=any(lo<=dst<hi for lo,hi in oldintervals)
    edges.append({'site':r['addr'],'from':s['lo'],'to':dst,'captured_here':own,
      'R21_state_full_body':old,'is_mixed_dispatcher_site':s['lo']==0x13e6a})
 tables=[]
 for name,va,size in [('startup-cfg-and-table-pointer-words',0x1a834,24),('rf-record-pattern-words',0x1a76c,28)]:
  raw=data[va-0x8000:va-0x8000+size]
  tables.append({'name':name,'va':va,'length':size,'raw_hex':raw.hex(),'sha256':sha(raw),
    'u32_words':[int.from_bytes(raw[i:i+4],'little') for i in range(0,size,4)]})
 census=[{k:r[k] for k in ('addr','size','bytes','opcode','type','jump') if k in r}
    for r in rows if r.get('jump')==0x1730e and r.get('type') in ('call','jmp')]
 assert [r['addr'] for r in census]==[0x17498,0x17514]
 regs={'gp':0x20004000,'zero':0};rf_writes=[]
 for r in rows:
  op=r.get('opcode','');p=op.replace(',','').split()
  if not p:continue
  mn=p[0]
  if mn in ('sb','sh','sw') and len(p)==3:
   m=re.fullmatch(r'(-?(?:0x[0-9a-f]+|\d+))\((\w+)\)',p[2])
   if m and m.group(2) in regs:
    addr=(regs[m.group(2)]+int(m.group(1),0))&0xffffffff
    if addr in (0x2000c7a0,0x2000c7a4,0x2000c7a5):
     rf_writes.append({'site':r['addr'],'address':addr,'width':{'sb':1,'sh':2,'sw':4}[mn],
       'bytes':r['bytes'],'opcode':op,'known_constant':regs.get(p[1])})
  if mn in ('lui','auipc') and len(p)==3:regs[p[1]]=((r['addr'] if mn=='auipc' else 0)+(int(p[2],0)<<12))&0xffffffff
  elif mn=='li' and len(p)==3:regs[p[1]]=int(p[2],0)&0xffffffff
  elif mn=='addi' and len(p)==4:
   if p[2] in regs:regs[p[1]]=(regs[p[2]]+int(p[3],0))&0xffffffff
   else:regs.pop(p[1],None)
  elif mn=='mv' and len(p)==3:
   if p[2] in regs:regs[p[1]]=regs[p[2]]
   else:regs.pop(p[1],None)
  elif mn not in ('sb','sh','sw') and len(p)>1:regs.pop(p[1],None)
  if r.get('type') in ('call','jmp','cjmp','ucall','ujmp','ret','cret','trap'):regs={'gp':0x20004000,'zero':0}
 freshstarts={r['addr'] for s in scopes for r in s['records']}
 assert all(r['site'] in freshstarts for r in rf_writes),'RF writer outside captured bodies'
 assert ids=={str(p):sha(p.read_bytes()) for p in paths}
 total=sum(len(s['records']) for s in scopes)
 return {'schema':'tsl9-r22-config-report-v1','inputs':ids,'base':0x8000,'target_sha256':EXPECTED,
   'method':'Fresh local r2 bounded pDj; exact byte/VA/size/opcode compare with original and canonical; credential instructions verified in memory then redacted.',
   'scopes':scopes,'scope_count':len(scopes),'record_count':total,'display_record_count':total-len(redacted),
   'redacted_rows':redacted,'tables':tables,'direct_edges':edges,
   'rf_state_writer_locator':{'records':rf_writes,
      'method':'Whole canonical local constant locator for C7A0/C7A4/C7A5; control-flow resets; all matched stores belong to freshly captured bodies.',
      'limits':'Not exhaustive alias analysis. Does not enumerate generic memcpy/memset, hardware/ROM or arbitrary-pointer writes; RF init has a separate 268-byte zero request covering these cells.'},
   'rf_submit_direct_census':{'searched_rows':len(rows),'condition':'decoded type call/jmp and jump==0x1730e','records':census,
      'limits':'Exact decoded direct target references only; arbitrary indirect aliases not exhausted.'},
   'original_executed':False,'emulated':False,'network':False,'hardware':False,
   'limitations':['Static full-function coverage is not runtime reachability or physical-success proof.',
      'Full mixed dispatcher includes sibling commands; completeness is assessed per concrete A3/AB/B9 path.',
      'ROM implementations, volatile MMIO and arbitrary unknown aliases remain external facts.',
      'Two fallback-credential instructions are verified but withheld from new artifacts.']}

def index_for(out):
 return {'schema':'tsl9-r22-coverage-index-v1','functions':[{'name':s['name'],'start':s['lo'],
    'end_exclusive':s['hi_exclusive'],'coverage':'full_function','evidence_file':'evidence.json',
    'rows':len(s['records']),'redacted_rows':sum(bool(r.get('redacted')) for r in s['records']),
    'span_sha256':s['span_sha256']} for s in out['scopes']]}

def asm_for(out):
 text='R22 offline configuration/B0/RF static disassembly; credential constants redacted.\nSource SHA256 '+EXPECTED+'\n\n'
 for s in out['scopes']:
  text+=f"full_function {s['name']} [0x{s['lo']:x},0x{s['hi_exclusive']:x})\n"
  for r in s['records']:
   if r.get('redacted'):
    text+=f"0x{r['addr']:08x}  <redacted {r['size']} bytes; instruction SHA256 {r['original_instruction_sha256']}>\n"
   else:text+=f"0x{r['addr']:08x}  {r['bytes']:<8}  {r['opcode']}\n"
  text+='\n'
 return text

def main():
 out=build()
 if '--emit' in sys.argv:
  print(json.dumps(out,separators=(',',':')));return
 assert out==readjson(HERE/'evidence.json'),'saved evidence mismatch'
 assert index_for(out)==readjson(HERE/'coverage-index.json'),'coverage index mismatch'
 assert asm_for(out).rstrip()==(HERE/'DISASSEMBLY.asm.txt').read_text(encoding='utf-8').rstrip(),'ASM mismatch'
 bindings=readjson(HERE/'bindings.json')
 assert bindings['evidence_sha256']==sha((HERE/'evidence.json').read_bytes()),'binding source hash'
 byva={r['addr']:r for s in out['scopes'] for r in s['records']}
 for req in bindings['requirements']:
  assert all(va in byva for va in req.get('evidence',[])),(req['id'],'unbound evidence VA')
  for b in req.get('callbacks',[]):assert b['materialization']+b['addend']==b['target']
 assert byva[0x140a2]['opcode']=='li a5, 76'
 assert byva[0x14838]['opcode']=='li a5, 256' and byva[0x14932]['opcode']=='li a5, 258'
 assert byva[0x14840]['opcode']=='lbu a4, 255(s0)' and byva[0x1493a]['opcode']=='lbu a4, 257(s0)'
 assert byva[0x17372]['opcode']=='sw a5, 1074(a4)' and byva[0x17206]['opcode']=='sw zero, 1438(a5)'
 getters=[s for s in out['scopes'] if s['name'].startswith('b0-') and s['lo']!=0x135d4]
 assert len(getters)==32
 assert not any('gp, 84' in r.get('opcode','') or '84(gp)' in r.get('opcode','') for s in getters for r in s['records'])
 packing=readjson(HERE/'b0-packing.json');prior_path=ROOT/packing['source_prior_contract']
 assert packing['prior_contract_sha256']==sha(prior_path.read_bytes())
 assert packing['packing']==readjson(prior_path)['b0']
 assert packing['fresh_full_ranges']==[{'start':s['lo'],'end_exclusive':s['hi_exclusive'],'span_sha256':s['span_sha256']}
   for s in out['scopes'] if s['name'].startswith('b0-')]
 pointer=readjson(HERE/'rf-pointer-locator.json');raw=BIN.read_bytes();canonical=readjson(CANON)
 word=(0x1730e).to_bytes(4,'little');matches=[];pos=0
 while True:
  pos=raw.find(word,pos)
  if pos<0:break
  matches.append(pos+0x8000);pos+=1
 assert matches==pointer['raw_le32_search']['matches']
 pairs=[]
 for a,b in zip(canonical,canonical[1:]):
  p=a.get('opcode','').replace(',','').split();q=b.get('opcode','').replace(',','').split()
  if len(p)==3 and p[0]=='auipc' and len(q)==4 and q[0]=='addi' and q[1]==q[2]==p[1]:
   if (a['addr']+(int(p[2],0)<<12)+int(q[3],0))&0xffffffff==0x1730e:pairs.append(a['addr'])
 assert pairs==pointer['adjacent_pc_materialization_search']['matches']
 # Confirm new artifacts do not publish either masked instruction or the
 # derived credential. The original constant is never printed or persisted.
 original={r['addr']:r for r in canonical}
 hi=int(original[0x13efc]['opcode'].split()[-1],0)<<12
 low=int(original[0x13f00]['opcode'].split()[-1],0)
 value=(hi+low)&0xffffffff
 forms=[value.to_bytes(4,'little').hex(),f'{value:x}',str(value)]
 try:forms.append(value.to_bytes(4,'little').decode('ascii'))
 except UnicodeDecodeError:pass
 for file in HERE.iterdir():
  if file.suffix in ('.py','.json','.md','.txt'):
   content=file.read_text(encoding='utf-8')
   assert all(form not in content for form in forms),'credential redaction failure'
 for row in out['redacted_rows']:
  assert 'bytes' not in row and 'opcode' not in row
 print(json.dumps({'status':'PASS','functions':out['scope_count'],'decoded_rows':out['record_count'],
    'display_rows':out['display_record_count'],'redacted_rows':len(out['redacted_rows']),
    'tables':len(out['tables']),'rf_direct_callers':len(out['rf_submit_direct_census']['records']),
    'bindings_and_b0_packing_match':True,'bounded_pointer_locator_match':True,'credential_redaction':True,
    'original_executed':False,'network':False,'hardware':False}))

if __name__=='__main__':main()
