"""Fresh original-bit/r2 proof for the ten sealed-inventory priority captures."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
INVENTORY=ROOT.parent/'inventory/inventory.json'
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x

def main():
 assert SHA(INVENTORY.read_bytes())=='90d0811af197fb1ecacbd830bd03cee48a09e8ebaa4139536c763e7ac6274583'
 inventory=json.loads(INVENTORY.read_text());p=Path(inventory['source']['path']);b=p.read_bytes();assert SHA(b)==inventory['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 baseline=Path(inventory['baseline']['path']);assert SHA(baseline.read_bytes())==inventory['baseline']['sha256']
 sys.dont_write_bytecode=True;s=importlib.util.spec_from_file_location('sealed_host_decoder',PARSER);h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.P=p;h.B=b
 graphs=[h.graph(a) for a in inventory['priority_entries']];index={g['entry']:g for g in inventory['graphs']};pairs=[];gp=[];indirect=[];spans=[]
 for g in graphs:
  old=index[g['entry']];e=g['captured_extent'];assert old['standalone_span_candidate'] and g['unvisited_bytes_within_extent']==0 and not g['direct_edges_outside_bound']
  assert e['bytes']==old['span']['bytes'] and e['sha256']==old['span']['sha256']
  assert [(i['va'],i['raw_hex'],i['flow'],i['successors'])for i in g['instructions']]==[(i['va'],i['raw_hex'],i['flow'],i['successors'])for i in old['instructions']]
  for a,z in spans:assert max(e['original_va'],a)>=min(e['end_exclusive'],z)
  spans.append((e['original_va'],e['end_exclusive']))
  for sec in inventory['baseline']['allocations'].values():assert max(e['original_va'],sec['originalVA'])>=min(e['end_exclusive'],sec['originalVA']+sec['bytes'])
  for k,i in enumerate(g['instructions']):
   pc=i['va'];v=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');assert i['flow']!='unsupported_or_invalid' and 'invalid' not in i['disassembly']
   if i['flow'] in ['indirect_call','indirect_tail']:indirect.append(dict(captured_entry=g['entry'],site=pc,flow=i['flow'],context=g['instructions'][max(0,k-10):k+1],pointer_value_unknown=True,target_ABI_unknown=True,context_is_not_complete_path_sensitive_value_proof=True))
   if i['bytes']==4:
    op=v&127
    if op==0x17:
     lo=struct.unpack_from('<I',b,pc+4-0x8000)[0];assert lo&127 in [3,0x13,0x23] and (lo>>15)&31==(v>>7)&31
     imm=(((lo>>25)<<5)|((lo>>7)&31)) if lo&127==0x23 else lo>>20
     pairs.append(dict(highPC=pc,lowPC=pc+4,target=(pc+SX(v&0xfffff000,32)+SX(imm,12))&0xffffffff,low_format='S'if lo&127==0x23 else'I'))
    if op in [3,0x13,0x23] and (v>>15)&31==3:
     imm=(((v>>25)<<5)|((v>>7)&31))if op==0x23 else v>>20
     gp.append(dict(originalPC=pc,displacement=SX(imm,12),numeric_address=0x20004000+SX(imm,12),opcode=i['disassembly']))
 assert sum(g['captured_extent']['bytes']for g in graphs)==762 and len(graphs)==10
 result=dict(schema='ID2966-priority-ten-native-CFG-v1',passed=True,source=dict(path=str(p),bytes=len(b),sha256=SHA(b)),model_base=0x8000,sealed_inventory_sha256=SHA(INVENTORY.read_bytes()),host_parser_sha256=SHA(PARSER.read_bytes()),r2_sha256=SHA(h.R2.read_bytes()),baseline_receipt=str(baseline),baseline_receipt_sha256=SHA(baseline.read_bytes()),existing_allocations=inventory['baseline']['allocations'],overlaps_with_baseline=[],graphs=graphs,total_captured_bytes=762,PCREL_pairs=pairs,GP_relative_sites=gp,indirect_sites=indirect,caller_address_witnesses=[],source_C_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
 (ROOT/'cfg-proof.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,bytes=762,sections=10,PCREL_pairs=len(pairs),indirect_sites=len(indirect),holes=0,overlap=False)))

if __name__=='__main__':main()
