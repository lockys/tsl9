"""Offline bounded CFG and caller-purpose evidence; never execute target."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
P=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
BASELINE=W/'experiments/tsl9-v4160-startup/build/extension-2a6656ea0ee84c99b6da78f92beb4e09/verification.json'
ENTRIES=[0x176f8,0x178f8,0x8614,0x8c82,0x9ad2,0x16f00,0x172b6]
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x

def main():
 b=P.read_bytes();assert len(b)==76800 and SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 sys.dont_write_bytecode=True;s=importlib.util.spec_from_file_location('sealed_host_decoder',PARSER);h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.P=P;h.B=b
 graphs=[h.graph(a) for a in ENTRIES];baseline=json.loads(BASELINE.read_text());assert baseline['passed'] and len(baseline['allocations'])==45
 overlaps=[];pairs=[];gp=[];indirect=[]
 for g in graphs:
  e=g['captured_extent'];assert not g['unvisited_bytes_within_extent'] and not g['direct_edges_outside_bound']
  assert not [i for i in g['instructions'] if i['flow'] in ['unsupported_or_invalid','exception_instruction']]
  for n,old in baseline['allocations'].items():
   if max(e['original_va'],old['originalVA'])<min(e['end_exclusive'],old['originalVA']+old['bytes']):overlaps.append(dict(entry=g['entry'],old=n))
  ins=g['instructions']
  for k,i in enumerate(ins):
   pc=i['va'];v=int.from_bytes(bytes.fromhex(i['raw_hex']),'little')
   if i['flow'] in ['indirect_call','indirect_tail']:
    indirect.append(dict(captured_entry=g['entry'],site=pc,flow=i['flow'],context=ins[max(0,k-10):k+1],pointer_value_unknown=True,target_ABI_unknown=True,context_is_not_a_complete_path_sensitive_value_proof=True))
   if i['bytes']==4:
    op=v&127
    if op==0x17:
     lo=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert lo&127 in [3,0x13,0x23] and (lo>>15)&31==(v>>7)&31
     imm=(((lo>>25)<<5)|((lo>>7)&31)) if lo&127==0x23 else lo>>20
     pairs.append(dict(highPC=pc,lowPC=pc+4,target=(pc+SX(v&0xfffff000,32)+SX(imm,12))&0xffffffff,low_format='S' if lo&127==0x23 else 'I'))
    if op in [3,0x13,0x23] and (v>>15)&31==3:
     imm=(((v>>25)<<5)|((v>>7)&31)) if op==0x23 else v>>20
     gp.append(dict(originalPC=pc,displacement=SX(imm,12),numeric_address=0x20004000+SX(imm,12),opcode=i['disassembly']))
 assert not overlaps and sum(g['captured_extent']['bytes'] for g in graphs)==1812
 caller_sites={0x8614:[(0x8ec8,0x8ed0),(0x8f82,0x8f8a),(0x8f98,0x8fa0)],0x8c82:[(0x8ff0,0x8ff8)],0x9ad2:[(0x9b6e,0x9b76),(0x9b08,0x9b12)],0x16f00:[(0x1705e,0x1706a)],0x172b6:[(0x173bc,0x173c4)],0x176f8:[(0x17c22,0x17c2a)],0x178f8:[(0x17c30,0x17c38)]}
 witnesses=[]
 for target,sites in caller_sites.items():
  for high,call in sites:
   hi,lo=struct.unpack_from('<II',b,high-0x8000);assert hi&127==0x17 and lo&127==0x13
   actual=(high+SX(hi&0xfffff000,32)+SX(lo>>20,12))&0xffffffff;assert actual==target and (lo>>7)&31==10
   raw=b[high-0x8000:call-0x8000+4]
   witnesses.append(dict(target=target,materializationPC=high,argument_register='a0',callsite=call,raw_hex=raw.hex(),sha256=SHA(raw),caller_purpose='argument to opaque resident-table operation; function ABI/type unproved' if target!=0x9ad2 and target!=0x178f8 else 'argument to direct helper; downstream callback registration semantics unproved',code_entry_support='caller materializes exact address plus valid complete local instruction CFG; no high-level ABI assertion'))
 result=dict(schema='ID2966-materialized-callback-CFG-v1',passed=True,source=dict(path=str(P),bytes=len(b),sha256=SHA(b)),model_base=0x8000,host_parser_sha256=SHA(PARSER.read_bytes()),r2_sha256=SHA(h.R2.read_bytes()),baseline_receipt=str(BASELINE),baseline_receipt_sha256=SHA(BASELINE.read_bytes()),existing_allocations=baseline['allocations'],overlaps_with_baseline=overlaps,graphs=graphs,total_captured_bytes=1812,PCREL_pairs=pairs,GP_relative_sites=gp,indirect_sites=indirect,caller_address_witnesses=witnesses,source_C_ABI_proved=False,hardware_dispatch_extent_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
 (ROOT/'cfg-review.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,bytes=1812,sections=7,PCREL_pairs=len(pairs),indirect_sites=len(indirect),overlap=False)))

if __name__=='__main__':main()
