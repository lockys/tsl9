"""Read-only source proof of the record override helper's three ROM copy calls."""
import hashlib,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def build():
 p=HERE/'evidence-00.json';d=read(p);raw=(ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin').read_bytes()
 rows={r['addr']:r for s in d['scopes'] for r in s['records']}
 anchors={0x1780c:'lui s5, 0x40',0x17810:'lw a5, 76(s5)',0x17818:'li a2, 7',0x1781a:'mv a1, a4',0x1781c:'addi a0, sp, 8',0x17826:'jalr a5',0x178f8:'lw a5, 76(s5)',0x17900:'li a2, 7',0x17904:'jalr a5',0x17940:'lw a5, 76(s5)',0x17948:'li a2, 7',0x1794c:'jalr a5'}
 for va,op in anchors.items():
  r=rows[va];assert r['opcode']==op;assert raw[va-0x8000:va-0x8000+r['size']].hex()==r['bytes']
 sites=[dict(site=site,load=load,slot=0x4004c,base_site=0x1780c,size=7,source='live gp100 record0',destination='stack+8')for site,load in [(0x17826,0x17810),(0x17904,0x178f8),(0x1794c,0x17940)]]
 assert {x['site']for x in read(HERE/'coverage-index.json')['unresolved_sites']}=={x['site']for x in sites}
 return dict(schema='R22-record-copy-ROM-proof-v1',source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),opcode_anchors=len(anchors),resolutions=sites,limits=['ROM4004C implementation and actual callback/hardware execution are outside supplied BIN.','Three source-bound copy requests share the live ROM function word; no read/write runtime claim.'])
if __name__=='__main__':
 d=build()
 if '--emit'in sys.argv:print(json.dumps(d,separators=(',',':')))
 else:
  assert d==read(HERE/'resolutions.json');print(json.dumps(dict(passed=True,resolved_sites=3,anchors=d['opcode_anchors'],network=False,hardware=False)))
