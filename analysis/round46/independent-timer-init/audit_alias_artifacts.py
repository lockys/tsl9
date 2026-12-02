"""Inspect genuine parent alias RED/GREEN artifacts; never execute target code."""
import argparse,hashlib,json,pathlib,sys
from elf_timer_init import HERE,sha,parse,body
OLD=HERE.parent.parent/'forty-fifth-round'
CONFIG={'target_peripherals':('tsl9_internal_timer_stop_93cc','tsl9_periph_timer_stop_93cc',34,6,8,46),'target_can_transmit':('tsl9_internal_gate_8214','tsl9_tx_gate_8214',42,17,18,37),'target_rf_queue':('tsl9_internal_scheduler_cancel_908e','tsl9_scheduler_cancel_908e',116,11,11,58)}
def canonical_relocs(e,names):
 groups={}
 for n in names:
  s=e['symbols'][n];groups.setdefault((s['section'],s['value'],s['bytes']),[]).append(s)
 functions=[min(v,key=lambda s:(s['visibility']==2,s['name'])) for v in groups.values()];rows=[]
 def owner(section,value):
  c=[s for s in functions if s['section']==section and s['value']<=value<s['value']+s['bytes']];assert len(c)==1;return c[0]
 for r in e['relocs']:
  source=owner(r['section'],r['offset']);q=r['symbol']
  if not q['section']:dest=('UND',q['name'],r['addend'])
  else:
   v=q['value']+r['addend'];t=owner(q['section'],v);dest=('body',t['name'],v-t['value'])
  rows.append((source['name'],r['offset']-source['value'],r['type'],*dest))
 return sorted(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--receipt',type=pathlib.Path,required=True);p.add_argument('--unit',choices=CONFIG,required=True);p.add_argument('--cpp',action='store_true');p.add_argument('--red',action='store_true');a=p.parse_args();mode='cpp' if a.cpp else 'c';stage='red' if a.red else 'green';alias,name,size,physical,named,reloc_count=CONFIG[a.unit]
 receipt=a.receipt.resolve();j=json.loads(receipt.read_text(encoding='utf-8-sig'));obj=pathlib.Path(j['object']);assert sha(obj)==j['object_sha256'] and obj.stat().st_size==j['object_bytes']
 oldreceipt=OLD/('stage-image-platform-native-'+mode+'.json');prior=json.loads(oldreceipt.read_text(encoding='utf-8-sig'));row=next(x for x in prior['components'] if pathlib.Path(x['object']).name.startswith(a.unit+'-'));oldobj=pathlib.Path(row['object']);assert sha(oldobj)==row['object_sha256']
 guard=[pathlib.Path(__file__).resolve(),HERE/'elf_timer_init.py',receipt,obj,oldreceipt,oldobj];identities=[]
 for raw,d in j['source_sha256'].items():
  leaf=pathlib.Path(raw).name
  if leaf in (a.unit+'.c',a.unit+'.h'):actual=HERE/('alias-'+stage+'-input')/a.unit/'src'/leaf
  elif leaf=='verify-'+a.unit.replace('_','-')+'-native.ps1':actual=HERE/('alias-'+stage+'-input')/a.unit/leaf
  else:actual=pathlib.Path(raw)
  assert sha(actual)==d,(leaf,str(actual));guard.append(actual);identities.append({'reported_path':raw,'actual_frozen_input':str(actual),'sha256':d})
 before={str(p):sha(p) for p in guard};e,old=parse(obj),parse(oldobj);functions=[s for s in old['symbols'].values() if s['section'] and s['type']==2 and s['bytes']];assert len(functions)==named and len({(s['section'],s['value'],s['bytes']) for s in functions})==physical
 names={s['name'] for s in functions};preserved=[]
 for s in functions:
  n=s['name'];assert e['symbols'][n]['bytes']==s['bytes'] and body(e,n)==body(old,n);preserved.append({'symbol':n,'bytes':s['bytes'],'sha256':hashlib.sha256(body(e,n)).hexdigest()})
 assert canonical_relocs(e,names)==canonical_relocs(old,names) and len(e['relocs'])==reloc_count and set(e['undefined'])==set(old['undefined']) and not e['writable'] and not any(r['type']==51 for r in e['relocs'])
 assert not sum(s[5] for s in e['sections'] if s[1]==1 and s[2]&2 and not s[2]&4);proofs=[];missing=[]
 if alias not in e['symbols']:missing.append(alias)
 else:
  q,t=e['symbols'][alias],e['symbols'][name];assert q['bind']==1 and q['visibility']==2 and q['type']==t['type']==2 and q['section']==t['section']!=0 and q['value']==t['value'] and q['bytes']==t['bytes']==size
  proofs.append({'alias':alias,'target':name,'bytes':size,'strong_GLOBAL_HIDDEN':True,'same_section_value_size_body':True,'new_physical_body':False})
 assert (len(missing)==1 and not proofs) if a.red else (not missing and len(proofs)==1)
 current=[s for s in e['symbols'].values() if s['section'] and s['type']==2 and s['bytes']];assert len(current)==named+(0 if a.red else 1) and len({(s['section'],s['value'],s['bytes']) for s in current})==physical
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({'schema':'R46-independent-existing-body-alias-artifacts','pass':not missing,'expected_red':a.red,'mode':mode,'unit':a.unit,'source_tool_sha256':before,'guards_unchanged':True,'parent_artifact_independently_parsed':True,'native_compilation_performed_by_this_checker':False,'frozen_source_identities':identities,'object':str(obj),'object_sha256':sha(obj),'object_bytes':obj.stat().st_size,'old_object':str(oldobj),'old_object_sha256':sha(oldobj),'all_old_named_bodies_preserved':preserved,'old_named_function_count':named,'old_physical_body_count':physical,'all_old_relocations_preserved':True,'relocations':reloc_count,'aliases':proofs,'only_failures':missing,'old_shared_function_semantics_newly_reviewed':False,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'CAN_SPI_operation':False,'native_bin':False,'physical_abi_verified':False},indent=2));sys.exit(1 if missing else 0)
if __name__=='__main__':main()
