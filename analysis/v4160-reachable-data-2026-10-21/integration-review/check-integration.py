"""Independent byte/SYMTAB/RELA/PHDR audit. No compiler, linker or target execution."""
import argparse, collections, hashlib, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];ROOT=W/'experiments/tsl9-v4160-startup'
OLD=ROOT/'build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
MASK={17:0xfffff000,16:0xfe000f80,23:0xfffff000,24:0xfff00000,25:0xfe000f80,45:0x1ffc,44:0x1c7c}
def need(v,m):
 if not v:raise AssertionError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def enc(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v

def elf(raw):
 need(raw[:7]==b'\x7fELF\x01\x01\x01' and struct.unpack_from('<H',raw,18)[0]==243,'Actual RV32LE ELF')
 sh=struct.unpack_from('<I',raw,32)[0];ent,num,namesidx=struct.unpack_from('<HHH',raw,46)
 need(ent==40 and sh+ent*num<=len(raw),'Complete section headers')
 heads=[struct.unpack_from('<10I',raw,sh+i*40) for i in range(num)]
 names=raw[heads[namesidx][4]:heads[namesidx][4]+heads[namesidx][5]]
 def text(bb,n):return bb[n:bb.index(0,n)].decode()
 secs=[]
 for idx,r in enumerate(heads):
  n,t,f,v,o,z,l,info,a,e=r;need(t==8 or o+z<=len(raw),'Actual section bounds')
  secs.append(dict(index=idx,name=text(names,n),type=t,flags=f,address=v,offset=o,size=z,link=l,info=info,alignment=a,entsize=e,data=b'' if t==8 else raw[o:o+z],header_offset=sh+idx*40))
 tables=[s for s in secs if s['type']==2];need(len(tables)==1,'One SYMTAB')
 st=tables[0];strings=secs[st['link']]['data'];symbols=[]
 for off in range(0,st['size'],16):
  n,v,z,info,other,idx=struct.unpack_from('<IIIBBH',st['data'],off)
  symbols.append(dict(name=text(strings,n),value=v,size=z,info=info,bind=info>>4,type=info&15,other=other,index=idx,file_offset=st['offset']+off))
 relas=[]
 for s in secs:
  if s['type']!=4:continue
  need(s['link']==st['index'] and s['entsize']==12,'Actual RELA metadata')
  for off in range(0,s['size'],12):
   at,info,add=struct.unpack_from('<IIi',s['data'],off);need(info>>8<len(symbols),'RELA actual symbol')
   relas.append(dict(section=secs[s['info']]['name'],offset=at,type=info&255,symbol_index=info>>8,addend=add,file_offset=s['offset']+off))
 ph=[];po=struct.unpack_from('<I',raw,28)[0];pe,pn=struct.unpack_from('<HH',raw,42)
 for k in range(pn):
  need(pe==32,'ELF32 PHDR');t,o,v,p,fs,ms,f,a=struct.unpack_from('<8I',raw,po+k*pe)
  need(o+fs<=len(raw),'PHDR file bounds');ph.append(dict(type=t,offset=o,VMA=v,LMA=p,file_bytes=fs,memory_bytes=ms,flags=f,alignment=a))
 return dict(raw=raw,sections=secs,byname={s['name']:s for s in secs},symbols=symbols,relas=relas,program_headers=ph)
def named(e,n):
 rows=[s for s in e['symbols'] if s['name']==n];need(len(rows)==1,'Unique actual name '+n);return rows[0]
def und(e):return {s['name'] for s in e['symbols'] if s['name'] and s['index']==0}
def defs(e):return [s for s in e['symbols'] if s['name'] and s['index']!=0 and s['bind'] in (1,2)]
def roles(e,skip=frozenset()):
 out=collections.Counter()
 for s in e['symbols']:
  if s['name'] in skip:continue
  sec=e['sections'][s['index']]['name'] if 0<s['index']<0xff00 else str(s['index'])
  out[(s['name'],sec,s['value'],s['size'],s['info'],s['other'])]+=1
 return out
def address(e,s,alloc,unresolved):
 if s['index']==0:
  need(not s['name'] or s['name'] in unresolved,'Known actual UND address');return unresolved.get(s['name'],0)
 if s['index']==0xfff1:return s['value']
 sc=e['sections'][s['index']]['name'];need(sc in alloc,'Real allocated relocation provider')
 return alloc[sc]['originalVA']+s['value']
def sem(e,alloc,unresolved):
 return collections.Counter((r['section'],r['offset'],r['type'],(address(e,e['symbols'][r['symbol_index']],alloc,unresolved)+r['addend'])&0xffffffff) for r in e['relas'])
def direct(pc,n,w):
 if n==4 and w&127==0x6f:
  d=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);return 17,pc+sx(d,21)
 if n==4 and w&127==0x63:
  d=((w>>31)<<12)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)|(((w>>7)&1)<<11);return 16,pc+sx(d,13)
 if n==2 and w&3==1:
  f=w>>13
  if f in (1,5):
   d=((w>>12)&1)<<11|((w>>11)&1)<<4|((w>>9)&3)<<8|((w>>8)&1)<<10|((w>>7)&1)<<6|((w>>6)&1)<<7|((w>>3)&7)<<1|((w>>2)&1)<<5;return 45,pc+sx(d,12)
  if f in (6,7):
   d=((w>>12)&1)<<8|((w>>10)&3)<<3|((w>>5)&3)<<6|((w>>3)&3)<<1|((w>>2)&1)<<5;return 44,pc+sx(d,9)
 return None
def new_source(plan,raw,oldalloc):
 sections={s['name']:s for s in plan['sections']};ins={r['va']:r for r in plan['instructions']};owners={};templates={};expected=collections.Counter();pairs=[]
 need(len(sections)==5 and len(ins)==518,'Reviewed source partition')
 need(sum(s['bytes'] for s in sections.values() if s['kind']=='code')==1572 and sum(s['bytes'] for s in sections.values() if s['kind']=='RO')==2,'1572code+2RO')
 occupied=set()
 for n,s in sections.items():
  v=s['originalVA'];z=s['bytes'];bb=raw[v-0x8000:v-0x8000+z]
  need(len(bb)==z and sha(bb)==s['sha256'],'Exact new original region')
  need(not any(v<a['originalVA']+a['bytes'] and a['originalVA']<v+z for a in oldalloc.values()),'No old storage duplicated')
  need(not occupied.intersection(range(v,v+z)),'No new overlap');occupied.update(range(v,v+z));templates[n]=bytearray(bb)
  if s['kind']=='code':
   p=v
   while p<v+z:
    r=ins[p];width=4 if raw[p-0x8000]&3==3 else 2
    need(r['bytes']==width and r['raw_hex']==raw[p-0x8000:p-0x8000+width].hex(),'Raw instruction partition');owners[p]=s;p+=width
   need(p==v+z,'No partial instruction')
 need(set(owners)==set(ins),'No extra instruction record')
 for pc,r in ins.items():
  s=owners[pc];n=r['bytes'];w=int.from_bytes(bytes.fromhex(r['raw_hex']),'little');d=direct(pc,n,w)
  if d:expected[(s['name'],pc-s['originalVA'],d[0],d[1]&0xffffffff)]+=1
  if n==4 and w&127==23:
   low=ins[pc+4];q=int.from_bytes(bytes.fromhex(low['raw_hex']),'little');op=q&127
   need(low['bytes']==4 and op in (3,19,35) and ((q>>15)&31)==((w>>7)&31) and (op!=19 or (q>>12)&7==0),'Normal address HI/ownLOW')
   im=(((q>>25)<<5)|((q>>7)&31)) if op==35 else q>>20;target=(pc+sx(w&0xfffff000,32)+sx(im,12))&0xffffffff
   lo=owners[pc+4];expected[(s['name'],pc-s['originalVA'],23,target)]+=1;expected[(lo['name'],pc+4-lo['originalVA'],25 if op==35 else 24,pc)]+=1
   pairs.append(dict(HI_PC=pc,LOW_PC=pc+4,LOW_type=25 if op==35 else 24,target=target))
 actual=collections.Counter((r['section'],r['offset'],r['type_number'],(r['target_originalVA']+r['addend'])&0xffffffff) for r in plan['relocations'])
 need(actual==expected and sum(expected.values())==160 and len(pairs)==36,'Exact160 raw control/PCREL Counter')
 for r in plan['relocations']:
  s=sections[r['section']];at=r['offset'];n=ins[s['originalVA']+at]['bytes'];bb=templates[s['name']];v=int.from_bytes(bb[at:at+n],'little')
  bb[at:at+n]=(v&~MASK[r['type_number']]).to_bytes(n,'little')
 for n,bb in templates.items():need(sha(bb)==sections[n]['pre_relocation_sha256'],'Exact immediate-only source template')
 return expected,pairs
def source_boundaries(plan,raw,oldalloc):
 starts={i['va'] for i in plan['instructions']};oldstarts=set()
 for a in oldalloc.values():
  if a['kind']!='code':continue
  pc=a['originalVA'];end=pc+a['bytes']
  while pc<end:
   oldstarts.add(pc);pc+=4 if raw[pc-0x8000]&3==3 else 2
  need(pc==end,'Old code boundary partition')
 directsites=[]
 for r in plan['instructions']:
  d=direct(r['va'],r['bytes'],int.from_bytes(bytes.fromhex(r['raw_hex']),'little'))
  if d:
   need(d[1] in starts|oldstarts,'Every actual direct target is a captured instruction start')
   directsites.append(dict(PC=r['va'],type=d[0],target=d[1],old=d[1] in oldstarts))
 def rawat(p,n):return raw[p-0x8000:p-0x8000+n]
 # Decode the original guard/base relationship rather than treating plan.passed as evidence.
 w=int.from_bytes(rawat(0x11544,4),'little');need((w&127,(w>>7)&31,(w>>12)&7,(w>>15)&31,w>>20)==(3,15,4,10,2),'Fresh LBU index from input+2')
 h=int.from_bytes(rawat(0x11548,2),'little');need(h&0xe003==0x4001 and (h>>7)&31==14 and (((h>>12)&1)*32+((h>>2)&31))==16,'Guard upper bound16')
 w=int.from_bytes(rawat(0x1154a,4),'little');need(((w>>12)&7,(w>>15)&31,(w>>20)&31)==(6,14,15) and direct(0x1154a,4,w)==(16,0x119c6),'Unsigned branch rejects index>16')
 hi=int.from_bytes(rawat(0x1154e,4),'little');lo=int.from_bytes(rawat(0x11552,4),'little')
 need((0x1154e+sx(hi&0xfffff000,32)+sx(lo>>20,12))&0xffffffff==0x1a548,'Actual table base1A548')
 for p,h in ((0x11556,'8a07'),(0x11558,'ba97'),(0x1155a,'9c43'),(0x1156a,'ba97'),(0x1156e,'8287')):
  need(rawat(p,2).hex()==h,'Index scale/load/base-add/JR original operands')
 return dict(old_instruction_boundaries=len(oldstarts),new_instruction_boundaries=len(starts),direct_sites=directsites,
  finite_guard=dict(index_load_PC=0x11544,read_width=1,index_source='input a0+2',unsigned_guard_PC=0x1154a,reject_target=0x119c6,indices=list(range(17)),base_materialization_PC=0x1154e,base=0x1a548,JR_PC=0x1156e,normal_entry_condition=True,arbitrary_dynamic_interior_ingress_excluded=False))
def gate_new(e,plan,allowed,linked=False):
 dd=defs(e);need(len(dd)==len(allowed) and {s['name'] for s in dd}==allowed and all(s['bind']==1 for s in dd),'Exact global definitions; no extra alias/ABS/weak')
 for x in plan['sections']:
  s=e['byname'][x['name']];need((s['type'],s['flags'],s['size'],s['alignment'])==(1,x['flags'],x['bytes'],x['alignment']),'New storage exact role')
  need(sha(s['data'])==(x['sha256'] if linked else x['pre_relocation_sha256']),'Exact actual new bytes/template')
  if linked:need(s['address']==x['originalVA'],'New placement original VA')
 for x in plan['defined_symbols']:
  s=named(e,x['name']);sc=e['byname'][x['section']];base=next(v['originalVA'] for v in plan['sections'] if v['name']==x['section'])
  need((s['index'],s['bind'],s['type'],s['size'],s['value'],s['other'])==(sc['index'],1,x['elf_type'],x['size'],x['originalVA'] if linked else x['originalVA']-base,0),'Actual exact new symbol metadata')
def inherited(e,old,oldalloc):
 for n in oldalloc:
  need(all(e['byname'][n][k]==old['byname'][n][k] for k in ('type','flags','size','alignment','data')),'Every old section preserved')
 need(not (roles(old)-roles(e)),'Every old raw symbol occurrence preserved')
def fixed(e,plan,alloc,raw,linked=False):
 tt=plan['existing_original_VA_fixed_tables'];need(len(tt)==1,'Exactly fixed17 table')
 t=tt[0];n=t['section'];s=e['byname'][n];a=alloc[n];v=t['originalVA'];o=t['section_offset'];starts={r['va'] for r in plan['instructions']}
 need((v,o,t['bytes'],len(t['entries']),s['size'])==(0x1a548,1,68,17,191),'Exact existing191 partition')
 need(a['originalVA']+o==v and sha(s['data'])==a['sha256'],'Old191 bytes intact')
 need(not [r for r in e['relas'] if r['section']==n and o<=r['offset']<o+68],'No table ADD/SUB fiction')
 targets=[]
 for idx,row in enumerate(t['entries']):
  word=struct.unpack_from('<I',s['data'],o+4*idx)[0];target=(v+word)&0xffffffff
  need(row['index']==idx and row['original_u32']==word and row['target']==target and target in starts,'Original fixed word target boundary')
  owners=[(name,item) for name,item in alloc.items() if item['kind']=='code' and item['originalVA']<=target<item['originalVA']+item['bytes']]
  need(len(owners)==1,'One true target allocation');name,item=owners[0];at=target-item['originalVA'];width=4 if raw[target-0x8000]&3==3 else 2
  if linked:need(e['byname'][name]['address']==item['originalVA'] and e['byname'][name]['data'][at:at+width]==raw[target-0x8000:target-0x8000+width],'Actual fixed-VA target bytes')
  targets.append(target)
 return dict(base=v,bytes=68,entries=17,unique_targets=sorted(set(targets)),table_RELA=0,symbolic_relocatable=False)

def image(e,alloc,raw):
 source=set();ranges=[]
 for n,a in alloc.items():
  if a['kind']=='RAM':continue
  s=e['byname'][n];v=a['originalVA'];z=a['bytes'];need(s['address']==v and s['size']==z and s['data']==raw[v-0x8000:v-0x8000+z],'Every final section byte/source/VA')
  need(not source.intersection(range(v,v+z)),'Physical source bytes allocated once');source.update(range(v,v+z));ranges.append([v,v+z])
 loaded={};ph=[]
 for p in e['program_headers']:
  if p['type']!=1:continue
  ph.append(p)
  for d in range(p['file_bytes']):
   v=p['VMA']+d
   if 0x8000<=v<0x1ac00:
    val=e['raw'][p['offset']+d];need(v not in loaded or loaded[v]==val,'Consistent overlapping LOAD');loaded[v]=val
 gaps=[];p=0x8000
 while p<0x1ac00:
  if p in source:p+=1;continue
  start=p
  while p<0x1ac00 and p not in source:p+=1
  old=raw[start-0x8000:p-0x8000];covered=[v for v in range(start,p) if v in loaded];lb=bytes(loaded[v] for v in covered)
  gaps.append(dict(originalVA=start,end_exclusive=p,bytes=p-start,source_sha256=sha(old),source_zero_bytes=old.count(0),source_FF_bytes=old.count(255),LOAD_file_covered_bytes=len(covered),LOAD_padding_sha256=sha(lb),LOAD_padding_zero_bytes=lb.count(0),LOAD_padding_source_mismatch_bytes=sum(loaded[v]!=raw[v-0x8000] for v in covered),uncovered_bytes=p-start-len(covered)))
 return dict(original_bytes=len(raw),admitted_source_bytes=len(source),admitted_nonRAM_sections=len(ranges),source_unrepresented_bytes=sum(g['bytes'] for g in gaps),source_unrepresented_intervals=gaps,
  file_backed_LOAD_padding_bytes=sum(g['LOAD_file_covered_bytes'] for g in gaps),LOAD_padding_source_mismatch_bytes=sum(g['LOAD_padding_source_mismatch_bytes'] for g in gaps),LOAD_uncovered_source_bytes=sum(g['uncovered_bytes'] for g in gaps),actual_LOAD_headers=ph,flat_image_generated=False)

def derive(receiptpath):
 report=load(receiptpath);old=load(OLD);planpath=ROOT/'evidence/reachable-code-plan.json';plan=load(planpath);raw=FW.read_bytes()
 need(report['passed'] and report['schema']=='ID2966-reachable-code-native-extension-v1','Actual new receipt')
 need(sha(OLD.read_bytes())=='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45' and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Pinned old/source')
 for n,h in report['source_files'].items():need(sha((ROOT/n).read_bytes())==h,'Every deployed source pin')
 producer=HERE.parent/'native';producerseal=producer/'final-audit.json';ps=load(producerseal);need(ps['passed'],'Completed producer seal')
 for m in ps['members']:
  p=(producer/m['path']).resolve();need(p.is_relative_to(producer.resolve()),'Producer member containment');bb=p.read_bytes();need(len(bb)==m['bytes'] and sha(bb)==m['sha256'],'Every actual producer member')
 need(planpath.read_bytes()==(producer/'plan.json').read_bytes(),'Staged plan equals sealed producer')
 for field in ('source','header'):need((ROOT/plan[field]).read_bytes()==(producer/plan[field]).read_bytes(),'Staged C/H equal sealed producer')
 for proof in plan['proofs']:
  sealpath=HERE.parent/proof['scope']/proof['seal'];need(sha(sealpath.read_bytes())==proof['sha256'],'Independent source proof seal')
  seal=load(sealpath);need(seal['passed'],'Passed source proof')
  for m in seal['members']:
   bb=(sealpath.parent/m['path']).read_bytes();need(len(bb)==m['bytes'] and sha(bb)==m['sha256'],'Every sealed source member')
 expected,pairs=new_source(plan,raw,old['allocations']);boundaries=source_boundaries(plan,raw,old['allocations']);alloc=report['allocations'];need(len(alloc)==656,'Actual656 allocation union')
 for n,a in old['allocations'].items():need(alloc[n]==a,'Old allocation metadata unchanged')
 planned={x['name'] for x in plan['defined_symbols']};need(len(planned)==5,'Four private NOTYPE/one OBJECT')
 modes={};gapreports=[];oldgapreports=[];allnegative=[]
 for mode,m in report['modes'].items():
  beforepath=Path(old['modes'][mode]['integrated_object']);before=elf(beforepath.read_bytes());bw=elf((beforepath.parent/'ADDRESS-WITNESS-ONLY.elf').read_bytes())
  op=Path(m['integrated_object']);folder=op.parent;unitpath=folder/'reachable-code.o';unit=elf(unitpath.read_bytes());merged=elf(op.read_bytes());wp=folder/'ADDRESS-WITNESS-ONLY.elf';witness=elf(wp.read_bytes())
  need(sha(before['raw'])==old['modes'][mode]['integrated_sha256'] and sha(merged['raw'])==m['integrated_sha256'] and sha(witness['raw'])==m['numeric_witness_sha256'],'Actual receipt/artifacts hash')
  unresolved={n:named(bw,n)['value'] for n in und(before)};need(len(unresolved)==23 and und(merged)==und(before),'All23 canonical remain actual UND')
  oldnames={s['name'] for s in defs(before)};allowed=oldnames|planned;need(not(oldnames&planned),'No old definition replaced')
  gate_new(unit,plan,planned);need(und(unit)==set(plan['expected_undefined_symbols']),'Exact unit external references')
  addresses=dict(unresolved)
  for n,x in plan['expected_undefined_symbols'].items():
   oldsymbol=named(before,n);need(oldsymbol['index']!=0,'Every new external is an actual inherited provider')
   actual=address(before,oldsymbol,alloc,unresolved);need(actual==x['originalVA'],'Actual old provider originalVA');addresses[n]=actual
  need(sem(unit,alloc,addresses)==expected,'Actual160 compiled semantic RELA')
  oldsem=sem(before,alloc,addresses);need(len(before['relas'])==8107 and len(merged['relas'])==8267,'Actual8107+160 RELA')
  def audit_candidate(candidate):
   gate_new(candidate,plan,allowed);inherited(candidate,before,old['allocations']);need(sem(candidate,alloc,addresses)==oldsem+expected,'Exact complete semantic Counter');fixed(candidate,plan,alloc,raw)
  audit_candidate(merged)
  # Full unit-normalized SYMTAB occurrence check, not a provider-name subset.
  oldroles=roles(before);newroles=roles(merged);extras=collections.Counter();priornames={s['name'] for s in before['symbols'] if s['name'] and s['bind'] in (1,2)}
  for role,n in roles(unit,priornames).items():
   if role==('', '0',0,0,0,0):continue
   name,sc,v,z,info,other=role
   if sc=='.riscv.attributes':need((v,z,info,other)==(0,0,0,0),'Known attributes section normalization');sc=str(0xfff1)
   extras[(name,sc,v,z,info,other)]+=n
  for s in plan['sections']:
   key=('',s['name'],0,0,3,0);need(extras[key] in (0,1),'One new SECTION metadata row');extras[key]=1
  need(not(oldroles-newroles) and newroles-oldroles==extras,'Exact every old/new symbol occurrence metadata')
  wnames={s['name'] for s in defs(witness)};need(wnames=={s['name'] for s in before['symbols'] if s['name'] and s['bind'] in (1,2)}|planned,'Only original numeric obligations/new definitions in witness')
  gate_new(witness,plan,wnames,True)
  for n in unresolved:
   s=named(witness,n);need(s['index']==0xfff1 and s['value']==unresolved[n],'Canonical numeric witness remains ABS obligation, not real provider')
  for n in old['allocations']:need(witness['byname'][n]['data']==bw['byname'][n]['data'],'Every original linked byte preserved')
  table=fixed(witness,plan,alloc,raw,True);gaps=image(witness,alloc,raw);gapreports.append(gaps);oldgapreports.append(image(bw,old['allocations'],raw))
  need(not (folder/'strict-incomplete.elf').exists() and m['strict_rejected'],'No strict executable')
  strictlog=(folder/'strict-final-link.log').read_text(encoding='utf-8',errors='replace')
  import re
  need(set(re.findall(r'undefined symbol: (\w+)',strictlog))==und(before),'Strict failure names actual23')
  negatives=[]
  need(len(m['actual_countercases'])==14,'Fourteen actual parent ELF fixtures')
  for c in m['actual_countercases']:
   cp=Path(c['path']);bb=cp.read_bytes();need(sha(bb)==c['sha256'],'Actual fixture hash')
   try:audit_candidate(elf(bb))
   except AssertionError as ex:reason=str(ex)
   else:raise AssertionError('Independent inspector accepted '+c['case'])
   negatives.append(dict(case=c['case'],path=cp.relative_to(W).as_posix(),sha256=sha(bb),independently_rejected=True,reason=reason))
  # Extra actual byte-mutants cover inherited metadata and fixed placement.
  memory=[]
  for tag in ('old_global_visibility','old_local_occurrence','old_semantic_addend','canonical_alias','fixed_table_originalVA'):
   data=bytearray(merged['raw'] if tag!='fixed_table_originalVA' else witness['raw'])
   if tag=='old_global_visibility':
    sym=named(merged,'tsl9v4160_reset');data[sym['file_offset']+13]=2
   elif tag=='old_local_occurrence':
    sym=next(s for s in before['symbols'] if s['name'].startswith('.L') and s['bind']==0 and 0<s['index']<0xff00)
    target=named(merged,sym['name']);struct.pack_into('<I',data,target['file_offset'],0)
   elif tag=='old_semantic_addend':
    r=next(r for r in merged['relas'] if r['section'] in old['allocations']);struct.pack_into('<i',data,r['file_offset']+8,r['addend']+2)
   elif tag=='canonical_alias':
    canonical=named(merged,'__tsl9v4160_address_901a');private=named(merged,plan['defined_symbols'][0]['name'])
    name_index=struct.unpack_from('<I',data,canonical['file_offset'])[0];struct.pack_into('<I',data,private['file_offset'],name_index)
   else:
    sec=witness['byname'][plan['existing_original_VA_fixed_tables'][0]['section']];struct.pack_into('<I',data,sec['header_offset']+12,sec['address']+4)
   try:
    candidate=elf(bytes(data))
    if tag=='fixed_table_originalVA':image(candidate,alloc,raw)
    else:audit_candidate(candidate)
   except AssertionError as ex:reason=str(ex)
   else:raise AssertionError('Independent in-memory byte-mutant accepted '+tag)
   memory.append(dict(case=tag,actual_byte_mutant_sha256=sha(data),changed_byte_offsets=[i for i,(a,b) in enumerate(zip(data,witness['raw'] if tag=='fixed_table_originalVA' else merged['raw'])) if a!=b],rejected=True,reason=reason,file_written=False))
  allnegative.extend(negatives);modes[mode]=dict(object=meta(op),unit=meta(unitpath),witness=meta(wp),allocations=len(alloc),RELA=len(merged['relas']),old_symbol_occurrences=sum(oldroles.values()),new_symbol_occurrences=sum(newroles.values()),old_semantic_occurrences=sum(oldsem.values()),new_semantic_occurrences=sum(expected.values()),canonical_UND=sorted(und(merged)),fixed_originalVA_table=table,parent_actual_ELF_countercases=negatives,additional_actual_in_memory_mutants=memory)
 need(gapreports[0]==gapreports[1],'C/CPP actual source/LOAD coverage identical')
 need(oldgapreports[0]==oldgapreports[1],'C/CPP previous source/LOAD coverage identical')
 need(modes['c']['object']['sha256']==modes['cpp']['object']['sha256'] and modes['c']['witness']['sha256']==modes['cpp']['witness']['sha256'],'C/C++ actual artifacts identical')
 return dict(schema='ID2966-reachable-code-independent-integration-review-v1',passed=True,blocking_findings=[],native_receipt=meta(receiptpath),native_receipt_sha256=sha(receiptpath.read_bytes()),
  verifier=meta(ROOT/'verify-reachable-code-extension.py'),plan=meta(planpath),source=meta(FW),old_receipt=meta(OLD),producer_seal=meta(producerseal),
  resolved_preparation_findings=['Standalone/merged exact global-definition gate now rejects unplanned GLOBAL/ABS/weak; actual two fixtures independently rejected.','AUIPC normal OP-IMM low now requires ADDI funct3.'],
  new_source=dict(code_bytes=1572,RO_bytes=2,instructions=518,relocations=160,normal_HI_ownLOW_pairs=pairs,negative_control_addends=[r for r in plan['relocations'] if r['addend']==-346],boundaries_and_guard=boundaries,conditional_execution_or_data_only=True,canonical_identity_closure=False),
  actual_modes=modes,image_coverage=gapreports[0],previous_image_coverage=oldgapreports[0],
  actual_coverage_change=dict(new_source_bytes=gapreports[0]['admitted_source_bytes']-oldgapreports[0]['admitted_source_bytes'],LOAD_padding_source_mismatches_removed=oldgapreports[0]['LOAD_padding_source_mismatch_bytes']-gapreports[0]['LOAD_padding_source_mismatch_bytes']),
  limitations=['Fixed17 raw table is original-VA only, not 17 symbolic ADD/SUB expressions.','All23 canonical contracts remain UND in actual partial; witness ABS values are numeric obligations.','Private code NOTYPE labels and2B observed data do not prove original C ABI, immutable RAM pointers, resident/IRQ/hardware compatibility or complete image.','No BIN/objcopy/target execution/emulation/network/hardware; coverage is represented-source accounting, not functionality or OTA-ready.'])

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--receipt',type=Path);ap.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.receipt is None:a.receipt=W/load(HERE/'review.json')['native_receipt']['path']
 result=derive(a.receipt.resolve());data=enc(result);out=HERE/'review.json'
 if a.check:
  need(out.read_bytes()==data,'Byte-exact regenerated review');seal=load(HERE/'seal.json');need(seal['passed'],'Passed final seal')
  for m in seal['members']:
   b=(HERE/m['path']).read_bytes();need(len(b)==m['bytes'] and sha(b)==m['sha256'],'Every sealed own member')
 else:
  need(not (HERE/'seal.json').exists(),'Never overwrite sealed review');out.write_bytes(data)
 print(json.dumps(dict(passed=True,readonly=a.check,receipt_sha256=result['native_receipt_sha256'],admitted=result['image_coverage']['admitted_source_bytes'],unrepresented=result['image_coverage']['source_unrepresented_bytes'],LOADpadding_mismatches=result['image_coverage']['LOAD_padding_source_mismatch_bytes'])))
if __name__=='__main__':main()
