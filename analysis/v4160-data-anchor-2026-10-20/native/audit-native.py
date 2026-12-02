"""Actual host compile/link/ELF countercases. Never run RV32 or produce BIN."""
from pathlib import Path
import ast,collections,copy,hashlib,json,re,runpy,struct,subprocess,sys,uuid
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';ENGINE=HERE.parent/'engine/verify-data-anchor-extension.py'
sha=lambda b:hashlib.sha256(b).hexdigest()
HOST=runpy.run_path(str(PROJECT/'verify.py'));FLOW=runpy.run_path(str(PROJECT/'verify-dependencies.py'));ELF=HOST['ELF'];need=HOST['need'];BIN=HOST['BIN'];direct_target=FLOW['direct_target']

def main():
 plan=json.loads((HERE/'plan.json').read_text());proof=json.loads((HERE/'cfg-proof.json').read_text());raw=Path(proof['source']['path']).read_bytes()
 baseline_path=PROJECT/'build/table-extension-c0d5de329b174882b7261bdce816e4ab/verification.json';need(sha(baseline_path.read_bytes())==plan['baseline_receipt_sha256']=='d4317cde86dbfcb0d5d0822119c7a9d5d9767af9789e0559fe26e89396fb22e8','Pinned preanchor actual baseline');baseline=json.loads(baseline_path.read_text());alloc=dict(baseline['allocations']);new={s['name']:s for s in plan['sections']};alloc.update(new);anchors={v['name']:v for v in plan['existing_data_anchors']};v=next(iter(anchors.values()))
 need(sha(raw)==plan['source_firmware_sha256'] and sha((HERE/'cfg-proof.json').read_bytes())==plan['CFG_review_sha256']==v['proof_sha256'],'Pinned original/proof')
 tree=ast.parse(ENGINE.read_text());mainnode=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');helpers=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name.startswith('anchor_')];inspectnode=next(n for n in mainnode.body if isinstance(n,ast.FunctionDef)and n.name=='inspect_module');ns=dict(struct=struct,need=need,sha=sha,ELF=ELF,direct_target=direct_target,collections=collections,raw=raw);exec(compile(ast.Module(body=helpers+[inspectnode],type_ignores=[]),str(ENGINE),'exec'),ns)
 record=ns['anchor_symbol_record'];check=ns['anchor_check_fields'];validate=ns['anchor_validate_proof'];base=ELF(Path(baseline['modes']['c']['integrated_object']));bw=ELF(baseline_path.parent/'c/ADDRESS-WITNESS-ONLY.elf');need(sha(base.raw)==baseline['modes']['c']['integrated_sha256'] and sha(bw.raw)==baseline['modes']['c']['numeric_witness_sha256'],'Actual reviewed ELF pair')
 positive=validate(proof,v,raw,baseline,base,bw,new)
 addresses={n:bw.symbol[n]['value']for n in baseline['modes']['c']['undefined_symbols']}
 def norm(e,r):return ns['anchor_norm'](e,r,alloc,addresses)
 ns['normalized']=norm
 work=HERE/'build'/uuid.uuid4().hex;work.mkdir(parents=True);commands=[];negatives=[]
 def run(argv,folder,label,okay=True):
  result=subprocess.run([str(x)for x in argv],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90,check=False);log=folder/(label+'.log');log.write_bytes(result.stdout);need((result.returncode==0)==okay,'Actual tool result '+label);commands.append(dict(argv=[str(x)for x in argv],exit=result.returncode,log=str(log),log_sha256=sha(result.stdout)));return result.stdout
 def rejected(tag,thunk,path=None,details=None):
  reason=None
  try:thunk()
  except (AssertionError,KeyError,StopIteration)as error:reason=str(error)or type(error).__name__
  need(reason is not None,'Same inspector must reject '+tag);row=dict(kind=tag,rejected=True,reason=reason,details=details or{})
  if path:row.update(path=str(path),bytes=path.stat().st_size,sha256=sha(path.read_bytes()))
  negatives.append(row);return row
 def proofbad(tag,edit):
  p=copy.deepcopy(proof);edit(p);path=work/(tag+'.json');path.write_text(json.dumps(p,indent=2)+'\n');rejected(tag,lambda:validate(p,v,raw,baseline,base,bw,new),path)
 proofbad('index_domain_includes0',lambda p:p['local_consumer']['index_domain'].insert(0,0))
 proofbad('index_domain_includes8',lambda p:p['local_consumer']['index_domain'].append(8))
 proofbad('missing_guard_CFG',lambda p:p['local_consumer'].__setitem__('CFG',[x for x in p['local_consumer']['CFG']if x['PC']!=0xf9f8]))
 proofbad('known_guard_bypass',lambda p:p['current_known_ingress']['raw_direct_instruction_scan_external_edges'].append(dict(sourcePC=0xd022,target=0xfa04,raw_hex='ef20b01c',flow='direct_call')))
 proofbad('missing_canonical_RELA_ledger',lambda p:p.__setitem__('actual_canonical_references',[]))
 proofbad('missing_numeric_RELA_ledger',lambda p:p.__setitem__('all_actual_numeric_base_references',[]))
 for tag,pc,bits in [('wide_LHU',0xfa04,bytes.fromhex('83570700')),('mask15',0xf9f6,bytes.fromhex('3d8b')),('missing_zero_guard',0xf9f8,bytes.fromhex('0100'))]:
  b=bytearray(raw);b[pc-0x8000:pc-0x8000+len(bits)]=bits;path=work/(tag+'.raw-diagnostic');path.write_bytes(b);rejected(tag,lambda b=b:ns['anchor_consumer_core'](b),path,dict(PC=pc,mutated_hex=bits.hex(),gate='raw consumer operands/domain; not outer digest'))
 def relocfixture(tag,predicate,edit):
  b=bytearray(base.raw);changed=[]
  for table in base.sections:
   if table['type']!=4:continue
   section=base.sections[table['info']]['name']
   for off in range(0,table['size'],12):
    site,info,add=struct.unpack_from('<IIi',table['data'],off);row=dict(section=section,offset=site,type=info&255,target=base.symbols[info>>8]['name'],symbol_index=info>>8,addend=add)
    if predicate(row):edit(b,table['offset']+off,info,add);changed.append(row)
  need(len(changed)==1,'One actual RELA selected');path=work/(tag+'.o');path.write_bytes(b);bad=ELF(path);rejected(tag,lambda:validate(proof,v,raw,baseline,bad,bw,new),path,dict(original_records=changed,outer_object_hash_not_used_as_gate=True))
 relocfixture('missing_HI_RELA',lambda r:r['target']==v['name'],lambda b,off,info,add:struct.pack_into('<I',b,off+4,(info&~255)|0))
 relocfixture('known_control_RELA_bypass',lambda r:r['type']==17 and baseline['allocations'][r['section']]['originalVA']+r['offset']==0xd022,lambda b,off,info,add:struct.pack_into('<i',b,off+8,add+0x18))
 layout=work/'original-address-layout.ld';text='OUTPUT_ARCH(riscv)\nENTRY(__tsl9v4160_image_entry)\nSECTIONS {\n'
 for name,s in sorted(alloc.items(),key=lambda x:x[1]['originalVA']):text+=name+' '+hex(s['originalVA'])+(' (NOLOAD)'if s['kind']=='RAM'else'')+' : { KEEP(*('+name+')) }\nASSERT(SIZEOF('+name+')=='+str(s['bytes'])+', "size")\n'
 layout.write_text(text+'/DISCARD/ : { *(.comment) *(.note.GNU-stack) }\n}\n')
 remaining=set(addresses)-set(anchors);wscript=work/'ADDRESS-WITNESS-ONLY.ld';wscript.write_text('/* Numbers only for still-unprovided old obligations; not providers. */\n'+''.join(n+' = '+hex(addresses[n])+';\n'for n in sorted(remaining)));need(v['name']not in wscript.read_text(),'Never ABS-bind anchor')
 modes={};cc=BIN/'clang.exe';ld=BIN/'ld.lld.exe';flags=['--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror']
 for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
  folder=work/mode;folder.mkdir();obj=folder/'data-anchor.o';run([cc,*flags,'-x',lang,'-std='+std,'-c',HERE/'src/data_anchor_native.c','-o',obj],folder,'compile');unit=ELF(obj);ns['inspect_module'](unit,plan)
  standalone=folder/'RO7-ONLY-NOT-FIRMWARE.elf';run([ld,'--no-relax','-T',HERE/'fragment-only.ld',obj,'-o',standalone],folder,'standalone-dependency-free');one=ELF(standalone);need(one.byname[plan['sections'][0]['name']]['address']==0x1ab59 and not one.relocations,'Actual standalone RO7 has no dependencies')
  priorpath=Path(baseline['modes'][mode]['integrated_object']);prior=ELF(priorpath);need(sha(prior.raw)==baseline['modes'][mode]['integrated_sha256'],'Per-mode old object pin');mergedpath=folder/'anchor-integration-diagnostic.o';run([ld,'-r','--no-relax','-T',HERE/'anchor-fixture-partial.ld',priorpath,obj,'-o',mergedpath],folder,'real-oldRO-anchor-partial');merged=ELF(mergedpath);check(merged,anchors,alloc);ns['anchor_check_inherited_relative'](merged,alloc,norm,534)
  need({s['name']for s in merged.sections if s['flags']&2 and s['size']}==set(alloc),'Exact550 storage sections');need(len(merged.relocations)==6302,'Old6302RELA no new records')
  before=collections.Counter((r['section'],r['offset'],r['type'],norm(prior,r))for r in prior.relocations);after=collections.Counter((r['section'],r['offset'],r['type'],norm(merged,r))for r in merged.relocations);need(before==after,'Every old semantic RELA with exact multiplicity')
  globalschecked=0
  for s in prior.sections:
   if s['flags']&2 and s['size']:
    now=merged.byname[s['name']];need((now['type'],now['flags'],now['size'],now['data'])==(s['type'],s['flags'],s['size'],s['data']),'Old allocated storage exact')
  for name,s in prior.symbol.items():
   if s['bind']!=1 or s['index']in(0,0xfff1):continue
   now=merged.symbol[name];need(now['index']==merged.byname[prior.sections[s['index']]['name']]['index'] and (now['value'],now['size'],now['type'],now['bind'])==(s['value'],s['size'],s['type'],s['bind'])and record(prior,name)['other']==record(merged,name)['other'],'Every old real exported symbol and visibility retained');globalschecked+=1
  need({s['name']for s in merged.symbols if s['name']and s['index']==0}==remaining and len(remaining)==60,'True60 obligations remain')
  strict=folder/'strict-incomplete.elf';log=run([ld,'--no-relax','--error-limit=0','-T',layout,mergedpath,'-o',strict],folder,'strict-still-incomplete',False);need(not strict.exists() and set(re.findall(r'undefined symbol: (\w+)',log.decode()))==remaining,'Strict60 missing dependencies fatal')
  witnesspath=folder/'ADDRESS-WITNESS-ONLY.elf';run([ld,'--no-relax','-T',layout,'-T',wscript,mergedpath,'-o',witnesspath],folder,'numeric-witness-only');linked=ELF(witnesspath);check(linked,anchors,alloc,True);need({s['name']for s in linked.sections if s['flags']&2 and s['size']}==set(alloc),'Witness exact storage only')
  for name,s in alloc.items():
   sec=linked.byname[name];need((sec['address'],sec['size'])==(s['originalVA'],s['bytes']),'Original VA/size');need(s['kind']=='RAM'or sec['data']==raw[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']],'Every allocated byte original')
  need(not any(s['flags']&2 and s['address']<=0x1ab58<s['address']+s['size']for s in linked.sections),'No section covers base byte0')
  symbolcounter=ns['anchor_actual_countercases'](merged,anchors,alloc,folder)+ns['anchor_actual_countercases'](linked,anchors,alloc,folder,True)
  # Mutations are actual valid ELF files inspected by the same deployed module gate.
  u=plan['sections'][0];sym=plan['defined_symbols'][0];at=record(unit,sym['name'])['file_offset']
  b=bytearray(unit.raw);struct.pack_into('<H',b,at+14,0xfff1);path=folder/'COUNTERCASE-ABS-observed-OBJECT.o';path.write_bytes(b);rejected(mode+'-ABS-observed-OBJECT',lambda:ns['inspect_module'](ELF(path),plan),path)
  b=bytearray(unit.raw);b[unit.byname[u['name']]['offset']]^=1;path=folder/'COUNTERCASE-fragment-byte.o';path.write_bytes(b);rejected(mode+'-wrong-fragment-bytes',lambda:ns['inspect_module'](ELF(path),plan),path)
  b=bytearray(unit.raw);shoff=struct.unpack_from('<I',b,32)[0];other=unit.byname['.text'];struct.pack_into('<I',b,shoff+40*other['index']+20,2);path=folder/'COUNTERCASE-extra-storage.o';path.write_bytes(b);rejected(mode+'-extra-storage',lambda:ns['inspect_module'](ELF(path),plan),path)
  badsource=folder/'COUNTERCASE-base-byte0-eight.c';badsource.write_text('extern const unsigned char '+sym['name']+'[8];\nconst unsigned char '+sym['name']+'[8] __attribute__((used,section("'+u['name']+'"),aligned(1)))={0,0x33,0x4c,0x66,0x7f,0x99,0xb2,0xcc};\n');badobj=folder/'COUNTERCASE-base-byte0-eight.o';run([cc,*flags,'-x',lang,'-std='+std,'-c',badsource,'-o',badobj],folder,'compile-actual8B');rejected(mode+'-base-byte0-eight',lambda:ns['inspect_module'](ELF(badobj),plan),badobj)
  for va in (0x1ab58,0x1ab5a):
   badplan=copy.deepcopy(plan);badplan['sections'][0]['originalVA']=va;badplan['defined_symbols'][0]['originalVA']=va;path=folder/('COUNTERCASE-plan-offset-'+hex(va)+'.json');path.write_text(json.dumps(badplan,indent=2)+'\n');rejected(mode+'-wrong-fragment-position-'+hex(va),lambda p=badplan:ns['inspect_module'](unit,p),path)
  for address in (0x1ab58,0x1ab5a):
   b=bytearray(linked.raw);header=struct.unpack_from('<I',b,32)[0]+40*linked.byname[u['name']]['index'];struct.pack_into('<I',b,header+12,address);path=folder/('COUNTERCASE-actual-fragment-address-'+hex(address)+'.elf');path.write_bytes(b);rejected(mode+'-actual-fragment-position-'+hex(address),lambda:check(ELF(path),anchors,alloc,True),path)
  # PT_LOAD padding is reported separately from allocated sections; it is not a BIN.
  phoff=struct.unpack_from('<I',linked.raw,28)[0];phsize,phcount=struct.unpack_from('<HH',linked.raw,42);padding=[]
  for i in range(phcount):
   typ,off,va,pa,filesz,memsz,segmentflags,align=struct.unpack_from('<8I',linked.raw,phoff+i*phsize)
   if typ==1 and va<=0x1ab58<va+filesz:padding.append(dict(segment=i,value=linked.raw[off+0x1ab58-va],classification='ELF LOAD file padding only; no section/provider; not original firmware byte claim'))
  modes[mode]=dict(passed=True,object=str(obj),object_sha256=sha(unit.raw),standalone_dependency_free_RO_only=True,module_allocations=1,module_RO_bytes=7,module_code_bytes=0,module_UND=0,module_RELA=0,partial_object=str(mergedpath),partial_sha256=sha(merged.raw),numeric_witness=str(witnesspath),numeric_witness_sha256=sha(linked.raw),numeric_witness_is_firmware=False,existing_data_anchor=merged.symbol[v['name']],actual_raw_anchor=record(merged,v['name']),linked_anchor=linked.symbol[v['name']],linked_raw_anchor=record(linked,v['name']),actual_anchor_countercases=symbolcounter,old_exported_real_symbols_preserved=globalschecked,old_allocation_count=549,combined_allocation_count=550,old_semantic_RELA_preserved=6302,inherited_relative_expressions_preserved=534,RAM_NOBITS_bytes=35160,RAM_views_preserved=27,existing_code_views_preserved=2,remaining_UND=sorted(remaining),strict_rejected=True,base_byte0_allocated=False,base_byte0_LOAD_padding=padding)
 need(modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['partial_sha256']==modes['cpp']['partial_sha256']and modes['c']['numeric_witness_sha256']==modes['cpp']['numeric_witness_sha256'],'Actual C11/C++17 byte-equal objects/partial/witness')
 sources=[HERE/'src/data_anchor_native.c',HERE/'src/data_anchor_native.h',HERE/'plan.json',HERE/'cfg-proof.json',HERE/'generate-native.py',HERE/'audit-native.py',HERE/'fragment-only.ld',HERE/'anchor-fixture-partial.ld',ENGINE,ENGINE.with_name('ast-audit.json')]
 report=dict(schema='ID2966-data-anchor-native-standalone-audit-v1',passed=True,source_firmware_sha256=sha(raw),baseline_receipt=str(baseline_path),baseline_receipt_sha256=sha(baseline_path.read_bytes()),source_files={str(p.relative_to(HERE.parent)):sha(p.read_bytes())for p in sources},tools={str(p):sha(p.read_bytes())for p in [cc,ld]},actual_preanchor_consumer_gate=positive,proof_and_module_countercases=negatives,modes=modes,commands=commands,original_C_same_object_proved=False,byte0_storage_proved=False,arbitrary_dynamic_callers_excluded=False,target_executed=False,emulation=False,network=False,hardware=False,native_bin=False,target_ready=False,ota_verified=False)
 # Metadata must identify the exact file actually tested, including every nested symbol fixture.
 for row in negatives+[r for m in modes.values()for r in m['actual_anchor_countercases']]:
  if 'path'in row:need(sha(Path(row['path']).read_bytes())==row['sha256'],'Actual negative metadata readback')
 receipt=work/'verification.json';receipt.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(passed=True,RO_bytes=7,new_RELA=0,new_UND=0,combined_allocation_sections=550,actual_negative_cases=len(negatives)+sum(len(m['actual_anchor_countercases'])for m in modes.values()),receipt=str(receipt))))
if __name__=='__main__':main()

