"""Read-only ROM/copy-boundary proof over fresh source-bound pass2 instructions."""
import hashlib,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build():
 idx=read(HERE/'coverage-index.json');rows={};files={}
 raw=(ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin').read_bytes()
 for i in range(idx['group_count']):
  p=HERE/f'evidence-{i:02d}.json';files[p.name]=sha(p)
  for s in read(p)['scopes']:
   for r in s['records']:
    assert raw[r['addr']-0x8000:r['addr']-0x8000+r['size']].hex()==r['bytes'];rows[r['addr']]=r
 def anchor(va,op):assert rows[va]['opcode']==op,(hex(va),'opcode anchor')
 anchors={0x165e4:'lui a4, 0x40',0x165ee:'lw t1, 556(a4)',0x165fa:'jr t1',0x16600:'lw t1, 92(a4)',0x16608:'jr t1',0x1695e:'lui a5, 0x40',0x16962:'lw a5, 76(a5)',0x1696c:'jalr a5',0x16a7a:'lui a5, 0x40',0x16a7e:'lw a5, 76(a5)',0x16a84:'jalr a5',0x1830c:'lui a5, 0x40',0x18310:'lw a5, 76(a5)',0x1831c:'jalr a5',0x9d76:'lui a5, 0x40',0x9d7a:'lw a5, 76(a5)',0x9d88:'jalr a5'}
 for va,op in anchors.items():anchor(va,op)
 memsetrows=[r for va,r in sorted(rows.items())if 0x16a38<=va<=0x16a6c]
 assert any(r['opcode']=='lw a5, 72(a5)'for r in memsetrows)and any(r['opcode']=='lui a5, 0x40'for r in memsetrows)
 assert any(r['opcode']=='li a2, 12'for r in memsetrows)and any(r['opcode']=='li a1, 0'for r in memsetrows)
 calls8518=[e for e in idx['direct_edges']if e['target']==0x8518];assert len(calls8518)==1 and calls8518[0]['site']==0x16942
 witness=[r for va,r in sorted(rows.items())if 0x16920<=va<=0x16942]
 assert any(r['opcode']=='li a2, 11'for r in witness)and any(r['opcode']=='li a1, 0'for r in witness)
 assert rows[0x16942]['jump']==0x8518
 resolutions=[dict(site=0x165fa,slot=0x4022c,load=0x165ee,kind='ROM_timer_path'),dict(site=0x16608,slot=0x4005c,load=0x16600,kind='ROM_cancel_path'),dict(site=0x1696c,slot=0x4004c,load=0x16962,kind='ROM_copy'),dict(site=0x16a6c,slot=0x40048,kind='ROM_zero12'),dict(site=0x16a84,slot=0x4004c,load=0x16a7e,kind='ROM_copy'),dict(site=0x1831c,slot=0x4004c,load=0x18310,kind='ROM_copy8_to_live_config'),dict(site=0x9d88,slot=0x4004c,load=0x9d7a,kind='ROM_copy8_to_stack')]
 unknown={x['site']for x in idx['unresolved_sites']};assert unknown=={x['site']for x in resolutions}
 return dict(schema='R22-second-pass-indirect-proofs-v1',evidence_file_identities=files,opcode_anchors=len(anchors),resolutions=resolutions,parameter_bound_8518=dict(actual_callsite=0x16942,length=11,fill=0,source_witness_vas=[r['addr']for r in witness],callee_proof='R21 consumers/evidence-transport.json R15_0x8518: target8562, stores10..0; canonical8518 alignment exception explicitly verified'),limits=['ROM implementation and physical effect remain external.','Actual source-bound call arguments select the8518 path; no general memset ABI claim.','No target execution/emulation/network/hardware.'])

if __name__=='__main__':
 d=build()
 if '--emit'in sys.argv:print(json.dumps(d,separators=(',',':')))
 else:
  assert d==read(HERE/'resolutions.json');print(json.dumps(dict(passed=True,ROM_sites=len(d['resolutions']),bound_8518_callers=1,anchors=d['opcode_anchors'],original_executed=False,network=False,hardware=False)))
