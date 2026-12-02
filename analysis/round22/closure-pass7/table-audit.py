"""Read-only BF34 consumer table and identified native writer argument proof."""
import hashlib,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent;ROOT=HERE.parents[3]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def walk(d):
 if isinstance(d,dict):
  if 'bytes'in d and 'opcode'in d and 'size'in d and ('addr'in d or 'va'in d):yield d
  else:
   for v in d.values():yield from walk(v)
 elif isinstance(d,list):
  for v in d:yield from walk(v)
def build():
 raw=(ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin').read_bytes();canon=read(ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json');by={r['addr']:r for r in canon};owners={}
 for folder in [ROUND,ROUND.parent/'twenty-first-round',ROUND.parent/'twentieth-round']:
  for p in sorted(folder.rglob('*.json')):
   if p.name not in ('evidence.json','native-evidence.json')and not p.name.startswith('evidence-'):continue
   for r in walk(read(p)):
    va=r.get('addr',r.get('va'))
    if isinstance(va,str):va=int(va,0)
    owners.setdefault(va,p.relative_to(ROOT).as_posix())
 anchors={0xceba:'auipc a5, 0x1ffff',0xcebe:'addi a5, a5, 122',0xcecc:'sb a0, 1(a5)',0xced0:'sb a2, 2(a5)',0xced4:'sb a1, 3(a5)',0xa144:'li a0, 3',0xa148:'j 0xceba',0xab32:'li a0, 1',0xab88:'li a0, 3',0xab90:'j 0xceba',0xd3cc:'li a0, 5',0xd3d0:'j 0xceba',0xe072:'li a0, 3',0xe074:'jal ra, 0xceba',0xe570:'li a0, 3',0xe572:'jal ra, 0xceba',0xcf10:'lui a5, 0x1000',0xcf14:'addi a5, a5, 1281',0xcf1a:'lui a5, 0x1000',0xcf1e:'addi a5, a5, 1025',0xcf22:'auipc a4, 0x1ffff',0xcf26:'sw a5, 18(a4)',0xcf32:'lui a5, 0x1000',0xcf36:'addi a5, a5, 513',0xcd64:'auipc a4, 0x1ffff',0xcd68:'lbu a4, 465(a4)',0xcd9c:'slli a4, a4, 0x4',0xcda2:'andi a3, a3, 15',0xcdac:'auipc a5, 0xd',0xcdb0:'addi a5, a5, -156',0xcdb8:'lbu a5, 0(a4)',0xcdbc:'sb a5, 3(a0)',0xcdc0:'j 0x12864'}
 witnesses=[]
 for va,op in anchors.items():
  r=by[va];assert r['opcode']==op and va in owners,(hex(va),'anchor/provider')
  assert raw[va-0x8000:va-0x8000+r['size']].hex()==r['bytes']
  witnesses.append(dict(va=va,opcode=op,bytes=r['bytes'],size=r['size'],provider=owners[va]))
 callers=[r['addr']for r in canon if r.get('jump')==0xceba and r.get('type')in('call','jmp')]
 assert callers==[0xa148,0xab90,0xd3d0,0xe074,0xe572]
 assert 0xceba+0x1ffff000+122==0x2000bf34
 assert 0xcf22+0x1ffff000+18==0x2000bf34
 assert 0xcd64+0x1ffff000+465==0x2000bf35
 va=0xcdac+0xd000-156;assert va==0x19d10;data=raw[va-0x8000:va-0x8000+96];assert len(data)==96
 entries=[dict(value=i,address=va+16*i,bytes=data[16*i:16*i+16].hex())for i in range(6)]
 return dict(schema='R22-BF34-native-writer-consumer-contract-v1',runtime_sha256=hashlib.sha256(raw).hexdigest(),witnesses=witnesses,decoded_direct_CEBA_callers=callers,identified_active_BF35_values=[1,2,3,4,5],initial_bss_value=0,CF26_LE32_literals=[0x01000501,0x01000401,0x01000201],table=dict(va=va,size=96,sha256=hashlib.sha256(data).hexdigest(),rows=entries),consumer_index='unsigned raw BF35 *16 + updated low4 of byte at record+4; BF35 is masked only for framebits, not lookup index',limits=['Known native writer argument domain; arbitrary external RAM changes are not constrained by these proofs.','InitialBSS zero proof is separately retained in independent review.','Table bytes are static checksum/lookup data, not a recovered protocol name or physical effect.','No target execution/emulation/network/hardware.'])
if __name__=='__main__':
 d=build()
 if '--emit'in sys.argv:print(json.dumps(d,separators=(',',':')))
 else:
  assert d==read(HERE/'table-proof.json');print(json.dumps(dict(passed=True,anchors=len(d['witnesses']),table_rows=6,table_bytes=96,known_writer_values=d['identified_active_BF35_values'],network=False,hardware=False)))
