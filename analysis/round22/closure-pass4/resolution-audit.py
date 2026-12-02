"""Read-only closure of final reset/RX ROM word references and task callback."""
import hashlib,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def build():
 paths=[HERE/'evidence-00.json',HERE.parent/'closure-pass3/evidence-00.json'];rows={};ids={}
 raw=(ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin').read_bytes()
 for p in paths:
  ids[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
  for s in read(p)['scopes']:
   for r in s['records']:
    assert raw[r['addr']-0x8000:r['addr']-0x8000+r['size']].hex()==r['bytes'];rows[r['addr']]=r['opcode']
 anchors={0x176cc:'lui a5, 0x40',0x176d0:'lw a5, 72(a5)',0x176dc:'jalr a5',0x16d10:'lui a5, 0x40',0x16d14:'lw a5, 88(a5)',0x16d1e:'jalr a5',0x16db0:'lui s1, 0x40',0x16db4:'lw a5, 72(s1)',0x16dc4:'jalr a5',0x16dc6:'lw a5, 128(s1)',0x16dca:'auipc a0, 0x0',0x16dce:'addi a0, a0, -350',0x16dd6:'jalr a5',0x16f10:'lw a5, 80(s1)',0x16f18:'jalr a5'}
 for va,op in anchors.items():assert rows[va]==op,(hex(va),'anchor')
 assert 0x16dca-350==0x16c6c
 sites=[dict(site=0x176dc,slot=0x40048,load=0x176d0,kind='zero7_into_record_stack'),dict(site=0x16d1e,slot=0x40058,load=0x16d14,kind='timer_request'),dict(site=0x16dc4,slot=0x40048,load=0x16db4,kind='zero3_gp360'),dict(site=0x16dd6,slot=0x40080,load=0x16dc6,kind='register_source_bound_callback',callback=0x16c6c,materialization=0x16dca),dict(site=0x16f18,slot=0x40050,load=0x16f10,kind='post_task_event')]
 expected={x['site']for name in('closure-pass3','closure-pass4')for x in read(HERE.parent/name/'coverage-index.json')['unresolved_sites']}
 assert expected=={x['site']for x in sites}
 return dict(schema='R22-final-callback-transport-ROM-proof-v1',source_files=ids,opcode_anchors=len(anchors),resolutions=sites,limits=['ROM function words are outside supplied BIN; callback invocation and hardware effects unobserved.','Known callback registration has an in-BIN target with fresh complete directCFG, not an unresolvedlocaladdress.','No originalexecution/emulation/network/hardware.'])

if __name__=='__main__':
 d=build()
 if '--emit'in sys.argv:print(json.dumps(d,separators=(',',':')))
 else:
  assert d==read(HERE/'resolutions.json');print(json.dumps(dict(passed=True,resolved_sites=5,anchors=d['opcode_anchors'],original_executed=False,network=False,hardware=False)))
