#!/usr/bin/env python3
"""Bounded offline byte-pattern survey. No target code is executed."""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = {
 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 'src/native/receive/state_leaf_reads.c':'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 'src/native/receive/state_events.c':'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf',
 'src/native/receive/record_field_transitions.c':'857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a',
 'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c':'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
 'src/compact-layout.json':'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
 'src/source-manifest.json':'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 'src/source-build-manifest.json':'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
}

def need(ok, message):
 if not ok: raise ValueError(message)

def signed(x, bits): return x - (1 << bits) if x & (1 << (bits-1)) else x

def leaf(data):
 need(len(data)==10, 'leaf length')
 a,b=int.from_bytes(data[:4],'little'),int.from_bytes(data[4:8],'little')
 need((a & 0xfff)==0x517, 'leaf AUIPC a0')
 need((b & 0xfffff)==0x55503, 'leaf LHU a0, (a0)')
 need(data[8:]==bytes.fromhex('8280'), 'leaf ret')
 address=(0xd468 + signed(a & 0xfffff000,32) + signed(b >> 20,12)) & 0xffffffff
 need(address==0x2000bf60, 'leaf address')
 need(address%2==0, 'leaf alignment')
 return address

def survey(data):
 calls=[]; pairs=[]; literal=[]
 for off in range(0,len(data)-3,2):
  pc=0x8000+off; w=int.from_bytes(data[off:off+4],'little')
  if w==0x2000bf60: literal.append(hex(pc))
  if w&0x7f==0x6f:
   imm=((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
   if (pc+signed(imm,21))&0xffffffff==0xd468:
    calls.append({'pc':hex(pc),'bytes':data[off:off+4].hex(),'rd':(w>>7)&31})
  if off+8>len(data) or w&0x7f not in (0x17,0x37): continue
  rd=(w>>7)&31
  if rd==0: continue
  q=int.from_bytes(data[off+4:off+8],'little'); op=q&0x7f; funct=(q>>12)&7
  if (q>>15)&31!=rd or op not in (3,0x23): continue
  sizes={0:1,1:2,2:4,4:1,5:2} if op==3 else {0:1,1:2,2:4}
  if funct not in sizes: continue
  imm=signed(q>>20,12) if op==3 else signed(((q>>25)<<5)|((q>>7)&31),12)
  base=(pc if w&0x7f==0x17 else 0)+signed(w&0xfffff000,32)
  addr=(base+imm)&0xffffffff; size=sizes[funct]
  if addr<0x2000bf62 and addr+size>0x2000bf60:
   pairs.append({'pc':hex(pc),'bytes':data[off:off+8].hex(),'kind':'load' if op==3 else 'store','address':hex(addr),'size':size})
 return calls,pairs,literal

def main():
 snapshots={}
 for p,h in FILES.items():
  data=(ROOT/p).read_bytes(); need(hashlib.sha256(data).hexdigest()==h,'snapshot SHA256: '+p); snapshots[p]=data
 data=snapshots[next(iter(FILES))]; need(len(data)==76800,'BIN length')
 ref=data[0xd468-0x8000:0xd472-0x8000]; leaf(ref)
 startup=data[0x186aa-0x8000:0x186f8-0x8000]
 expected=bytes.fromhex('97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe138501089745ff1f938565276377b500232005001105e36db5fe')
 need(startup==expected,'startup bytes')
 gp=(0x186aa+signed(int.from_bytes(startup[:4],'little')&0xfffff000,32)+signed(int.from_bytes(startup[4:8],'little')>>20,12))&0xffffffff
 end=(0x186e2+signed(int.from_bytes(startup[0x38:0x3c],'little')&0xfffff000,32)+signed(int.from_bytes(startup[0x3c:0x40],'little')>>20,12))&0xffffffff
 need((gp,end)==(0x20004000,0x2000c958) and gp+128<=0x2000bf60<0x2000bf62<=end,'startup range')
 bad=bytearray(startup); bad[0x44]^=1
 try: need(bad==expected,'startup bytes')
 except ValueError as e: need(str(e)=='startup bytes','wrong startup mutation guard')
 else: raise ValueError('startup mutation accepted')
 for byte,mask,guard in [(0,1,'leaf AUIPC a0'),(4,1,'leaf LHU a0, (a0)'),(7,1,'leaf address'),(8,1,'leaf ret')]:
  bad=bytearray(ref); bad[byte]^=mask
  try: leaf(bad)
  except ValueError as e: need(str(e)==guard,'wrong mutation guard: '+str(e))
  else: raise ValueError('mutation accepted: '+guard)
 calls,pairs,literal=survey(data)
 need(any(x['pc']=='0x13a82' and x['rd']==1 and x['bytes']=='ef907f9e' for x in calls),'direct caller')
 need(any(x['pc']=='0xd468' and x['kind']=='load' for x in pairs),'direct memory pair')
 aliases=json.loads(snapshots['src/compact-layout.json'])['candidate_aliases']
 need(aliases.get('tsl9_events_external_d468')=='tsl9_state_leaf_entry_d468','candidate alias')
 print(json.dumps({'reference_bytes':ref.hex(),'address':'0x2000bf60','startup_zero_interval':[hex(gp+128),hex(end)],'direct_jal_candidates':calls,'adjacent_auipc_lui_memory_candidates':pairs,'aligned_2byte_step_literal_candidates':literal,'mutation_guards':'passed','passed':False,'reason':'physical object, initialization and complete control/data flow not established'},indent=2))
 return 1

if __name__=='__main__':
 try: sys.exit(main())
 except (ValueError,OSError,KeyError) as e:
  print(json.dumps({'passed':False,'error':str(e)})); sys.exit(1)
