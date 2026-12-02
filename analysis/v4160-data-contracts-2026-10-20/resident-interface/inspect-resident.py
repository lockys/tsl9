"""Offline actual-reference and bounded disassembly evidence; no RV32 execution."""
from pathlib import Path
import hashlib,json,runpy,struct,subprocess,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';SHA=lambda b:hashlib.sha256(b).hexdigest();R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');BASE=PROJECT/'build/data-anchor-extension-de76ad7bf40a4255b34fffe96032ec85/verification.json';BIN=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';OLD=W/'apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/review.json'
def main():
 assert SHA(BASE.read_bytes())=='acb8df0bcef0e3d104c9c2b79735811d664fa6a8c44d0e7742b23127f77c8865';base=json.loads(BASE.read_text());assert base['passed']and len(base['allocations'])==598;raw=BIN.read_bytes();assert len(raw)==76800 and SHA(raw)==base['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667';assert SHA(OLD.read_bytes())=='a6c98ef2ccaec1f72102dd9dbefcc7118c718ae119def04c15c0f17ff9697373';old=json.loads(OLD.read_text());roots={x['canonical_symbol']:x['address']for x in old['ledger']if x['classification']=='unknown_parameter_or_stored_field'};assert len(roots)==16;host=runpy.run_path(str(PROJECT/'verify.py'));e=host['ELF'](Path(base['modes']['c']['integrated_object']));w=host['ELF'](BASE.parent/'c/ADDRESS-WITNESS-ONLY.elf');assert SHA(e.raw)==base['modes']['c']['integrated_sha256']and SHA(w.raw)==base['modes']['c']['numeric_witness_sha256'];assert len(e.relocations)==6672 and len(base['modes']['c']['undefined_symbols'])==25;addresses={n:w.symbol[n]['value']for n in base['modes']['c']['undefined_symbols']}
 def norm(r):
  s=e.symbols[r['symbol_index']]
  if s['index']==0:return(addresses[s['name']]if s['name']else 0)+r['addend']
  if s['index']==0xfff1:return s['value']+r['addend']
  return base['allocations'][e.sections[s['index']]['name']]['originalVA']+s['value']+r['addend']
 refs=[]
 for r in e.relocations:
  if r['target']not in roots:continue
  pc=base['allocations'][r['section']]['originalVA']+r['offset'];assert r['type']==23 and r['addend']==0 and norm(r)==roots[r['target']];hi,lo=struct.unpack_from('<II',raw,pc-0x8000);sx=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x;assert hi&127==0x17 and lo&127==0x13 and hi>>7&31==lo>>15&31==lo>>7&31 and(pc+sx(hi&0xfffff000,32)+sx(lo>>20,12))&0xffffffff==roots[r['target']]
  low=[q for q in e.relocations if q['section']==r['section']and q['offset']==r['offset']+4];assert len(low)==1 and low[0]['type']==24 and norm(low[0])==pc;refs.append(dict(symbol=r['target'],address=roots[r['target']],highPC=pc,lowPC=pc+4,register=hi>>7&31,raw_pair_hex=raw[pc-0x8000:pc+8-0x8000].hex(),actual_HI=r,actual_own_LOW=low[0]))
 assert len(refs)==17
 # Only bounded original contexts. r2 has no process/debug/emulation switches.
 windows=[(0x907a,30),(0xb100,32),(0x12520,34),(0x12610,34),(0x175f0,50),(0x19a20,100),(0x19b00,40),(0x8858,28),(0x8d98,30),(0x8ed0,25),(0x8fa0,28),(0xd2b0,25),(0x13190,28),(0x199dc,26),(0x186aa,55),(0x12506,9),(0x175e8,8),(0x18f56,40)]
 argv=[str(R2),'-n','-q','-a','riscv','-b','32','-m','0x8000']
 for va,count in windows:argv+=['-c','pdj '+str(count)+' @ '+str(va)]
 result=subprocess.run(argv+['-c','q',str(BIN)],capture_output=True,text=True,encoding='utf-8',timeout=90);assert result.returncode==0;lines=[json.loads(line)for line in result.stdout.splitlines()if line.strip()];assert len(lines)==len(windows);contexts=[]
 for (va,count),rows in zip(windows,lines):
  data=[dict(PC=x['addr'],bytes=x['size'],raw_hex=x['bytes'],opcode=x['opcode'])for x in rows]
  for x in data:assert raw[x['PC']-0x8000:x['PC']-0x8000+x['bytes']].hex()==x['raw_hex']
  contexts.append(dict(start=va,requested_instructions=count,instructions=data))
 overlap={n:[dict(section=sec,originalVA=s['originalVA'],bytes=s['bytes'],kind=s['kind'])for sec,s in base['allocations'].items()if s['originalVA']<=va<s['originalVA']+s['bytes']]for n,va in roots.items()};assert not any(overlap.values());rom_direct=[dict(sourcePC=base['allocations'][r['section']]['originalVA']+r['offset'],relocation=r,original_target=norm(r))for r in e.relocations if r['type']in (16,17,44,45)and norm(r)==0x40000];assert len(rom_direct)==1
 report=dict(schema='ID2966-resident16-actual-reference-context-v1',passed=True,source=dict(path=str(BIN),sha256=SHA(raw),bytes=len(raw),model_base=0x8000),baseline_receipt=dict(path=str(BASE),sha256=SHA(BASE.read_bytes())),actual_object=dict(path=base['modes']['c']['integrated_object'],sha256=SHA(e.raw),allocated_sections=len(base['allocations']),RELA=len(e.relocations),UND=len(base['modes']['c']['undefined_symbols'])),prior_classification=dict(path=str(OLD),sha256=SHA(OLD.read_bytes())),unknown_parameter_addresses=roots,actual_references=refs,actual_total_RELA_scanned=len(e.relocations),actual_containing_storage=overlap,root40000_direct_edges=rom_direct,bounded_raw_r2_contexts=contexts,r2=dict(path=str(R2),sha256=SHA(R2.read_bytes())),target_execution=False,emulation=False,network=False,hardware=False,provider_generated=False)
 (HERE/'actual-references.json').write_text(json.dumps(report,indent=2)+'\n');(HERE/'contexts.txt').write_text('\n\n'.join('window '+hex(c['start'])+'\n'+'\n'.join(hex(x['PC'])+' '+x['opcode']for x in c['instructions'])for c in contexts)+'\n');print(json.dumps(dict(passed=True,unknowns=16,HI_own_LOW_pairs=len(refs),all_actual_RELA=6672,existing_storage=0,root40000_direct=len(rom_direct),contexts=len(contexts))))
if __name__=='__main__':main()
