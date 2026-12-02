"""R51 independent origin metadata audit; never read original RAM/data/table payload."""
import hashlib,json,pathlib,re,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
READELF=pathlib.Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-readelf.exe')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def num(v):return int(v,0) if isinstance(v,str) else int(v)
def main():
 seed=ROUND/'origin-provenance.json';static=HERE/'static-evidence.json';stage=ROUND.parent/'fiftieth-round/stage-image-platform-native-c.json';j=read(seed);st=read(static);layout=st['layout'];prior=read(stage);obj=pathlib.Path(prior['object'])
 guard=[seed,static,stage,obj,READELF,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard};assert st['pass'] and sha(obj)==prior['object_sha256']
 r=subprocess.run([str(READELF),'--symbols','--wide',str(obj)],capture_output=True,text=True,encoding='utf-8',timeout=20,check=True)
 actual=set()
 for line in r.stdout.splitlines():
  a=line.split()
  if len(a)>=8 and a[6]=='UND' and a[7].startswith('__tsl9_'):actual.add(a[7])
 missing={'__tsl9_bss_end','__tsl9_bss_start','__tsl9_data_end','__tsl9_data_load','__tsl9_data_start','__tsl9_rom_entry'}
 assert len(actual)==43 and set(j['missing'])==missing and set(j['symbols'])|missing==actual and len(j['symbols'])==37
 paths=sorted({path for origins in j['symbols'].values() for files in origins.values() for path in files});sources=[];refs={n:[] for n in j['symbols']};oracle_records=0
 for ident,raw in enumerate(paths):
  p=pathlib.Path(raw);m=re.search(r'/analysis/round(\d+)/native-specs\.json$',str(p).replace('\\','/'));assert m and 35<=int(m.group(1))<=50
  d=read(p);guard.append(p);before[str(p)]=sha(p);functions=d if isinstance(d,list) else d['functions'];sources.append({'id':ident,'path':str(p),'sha256':sha(p),'round':int(m.group(1))})
  for fn in functions:
   for pair in fn.get('pairs',[]):
    symbol=pair.get('symbol')
    if symbol not in refs:continue
    target=num(pair['original_target']);add=num(pair.get('addend',0));base=(target-add)&0xffffffff;site=num(fn['start'])+num(pair['offset'])
    refs[symbol].append({'oracle_id':ident,'function':fn['name'],'site':hex(site),'original_target':hex(target),'addend':add,'computed_symbol_base':hex(base),'lo_type':pair['lo_type']});oracle_records+=1
 rows=[];origin={}
 for symbol,records in refs.items():
  assert records,symbol;bases={num(x['computed_symbol_base']) for x in records};expected={int(x) for x in j['symbols'][symbol]};assert bases==expected and len(bases)==1,symbol;base=bases.pop();origin[symbol]=base
  if layout['bss_start']<=base<layout['bss_end']:kind='observed-BSS-point; extent not assumed'
  else:assert 0x8000<=base<0x1ac00;kind='artifact-file-backed-address-only; contents opaque'
  rows.append({'symbol':symbol,'origin':hex(base),'classification':kind,'original_object_allocated':False,'contents_read_or_hashed_separately':False,'references':records})
 reset={'__tsl9_data_load':layout['data_load'],'__tsl9_data_start':layout['data_start'],'__tsl9_data_end':layout['data_end'],'__tsl9_bss_start':layout['bss_start'],'__tsl9_bss_end':layout['bss_end'],'__tsl9_rom_entry':layout['rom_entry']}
 for symbol,base in reset.items():
  origin[symbol]=base;rows.append({'symbol':symbol,'origin':hex(base),'classification':'reset-origin or half-open boundary; no object allocation','original_object_allocated':False,'contents_read_or_hashed_separately':False,'references':[{'source':'static-evidence.json bounded40-instruction reset','field':symbol.removeprefix('__tsl9_')}]})
 assert set(origin)==actual and origin['__tsl9_bridge_slots_c790']==origin['__tsl9_config_records']==0x2000c790
 ram=[n for n in refs if layout['bss_start']<=origin[n]<layout['bss_end']];flash=[n for n in refs if 0x8000<=origin[n]<0x1ac00];assert len(ram)==34 and len(flash)==3
 groups={}
 for n,v in origin.items():groups.setdefault(v,[]).append(n)
 duplicates=[{'address':hex(v),'symbols':sorted(ns)} for v,ns in sorted(groups.items()) if len(ns)>1]
 corrected=sorted(actual-{'__tsl9_bridge_slots_c790'});assert len(corrected)==42
 assert all(sha(p)==before[str(p)] for p in guard)
 print(json.dumps({'schema':'R51-independent-exhaustive-layout-origin-metadata','pass':True,'initial_native_data_undefined_names':sorted(actual),'initial_name_count':43,'prior_native_receipt':str(stage),'prior_native_object':str(obj),'readelf_symbols_stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'oracle_sources':sources,'prior_metadata_references_checked':oracle_records,'origins':sorted(rows,key=lambda x:x['symbol']),'all43_names_resolved':True,'RAM_point_origin_names':ram,'RAM_point_origins_inside_observed_BSS':True,'RAM_extents_or_physical_mapping_proven':False,'flash_address_only_names':flash,'numeric_duplicate_groups':duplicates,'bridge_correction':{'removed_name':'__tsl9_bridge_slots_c790','reuse_existing_name':'__tsl9_config_records','numeric_origin':'0x2000c790','old_config_site':'0x14a5e','old_bridge_site':'0x82e8','same_numeric_origin_proven':True,'complete_structural_identity_or_allocation_proven':False},'corrected_layout_data_names':corrected,'corrected_name_count':42,'source_tool_sha256':before,'guards_unchanged':True,'original_code_ranges_newly_read':[],'initialized_data_or_table_payload_read':False,'protected_constant_content_read_or_standalone_digest':False,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False},separators=(',',':')))
if __name__=='__main__':main()

