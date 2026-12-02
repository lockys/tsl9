"""Recompute actual numeric slots, record-field stores and bounded local carrier catalog."""
from pathlib import Path
import hashlib,json,re,struct,zipfile
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];A=W/'apk-analysis';SHA=lambda b:hashlib.sha256(b).hexdigest();sx=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x

def main():
 actual=json.loads((HERE/'actual-references.json').read_text());raw=Path(actual['source']['path']).read_bytes();assert SHA(raw)==actual['source']['sha256'];nodes={i['PC']:i for c in actual['bounded_raw_r2_contexts']for i in c['instructions']}
 def ins(pc):
  n=nodes[pc];assert raw[pc-0x8000:pc-0x8000+n['bytes']].hex()==n['raw_hex'];return int(n['raw_hex'],16)if False else int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
 def lui(pc,rd):
  w=ins(pc);assert w&127==0x37 and w>>7&31==rd;return w&0xfffff000
 def load(pc,rs,rd):
  w=ins(pc)
  if nodes[pc]['bytes']==4:assert w&0x707f==0x2003 and w>>15&31==rs and w>>7&31==rd;return sx(w>>20,12)
  assert w&3==0 and w>>13==2 and 8+(w>>7&7)==rs and 8+(w>>2&7)==rd;return(w>>10&7)<<3|(w>>6&1)<<2|(w>>5&1)<<6
 def store_sp(pc,rs,off):
  w=ins(pc)
  if nodes[pc]['bytes']==4:assert w&0x707f==0x2023 and w>>15&31==2 and w>>20&31==rs;imm=sx((w>>25<<5)|(w>>7&31),12)
  else:assert w&3==2 and w>>13==6 and w>>2&31==rs;imm=(w>>9&15)<<2|(w>>7&3)<<6
  assert imm==off
 def cjalr(pc,rs):w=ins(pc);assert nodes[pc]['bytes']==2 and w&0xf07f==0x9002 and w>>7&31==rs
 refs={x['address']:x for x in actual['actual_references']};rules=[(0x901a,0x907e,8,0x9096,0x90a2),(0xb0d0,0xb100,9,0xb124,0xb130),(0x11442,0x1250a,8,0x1262e,0x1263a),(0x119c8,0x1250a,8,0x1253c,0x1254e),(0x17476,0x175ec,8,0x17608,0x17614),(0x1995c,0x19b1a,9,0x19b1e,0x19b2e)];bindings=[]
 for va,basepc,rs,loadpc,sink in rules:
  assert refs[va]['register']==10;lui(basepc,rs);assert lui(basepc,rs)+load(loadpc,rs,15)==0x40080;cjalr(sink,15);bindings.append(dict(address=va,kind='argument_register_value',source_HI_PC=refs[va]['highPC'],argument_register=10,base_LUI_PC=basepc,slot_load_PC=loadpc,nominal_numeric_slot=0x40080,indirect_call_PC=sink,slot_value_unknown=True,callee_preservation_or_original_ABI_unproved=True,source_only_not_value_to_resident_callback_call_proof=True))
 # Record stores are proven as raw offsets; callback field names below are candidate-only.
 for va,pc,reg,sp,base,slot,loadpc,sink in [(0x174ee,0x1764c,15,16,0,0x401c4,0x17654,0x1765a),(0x1979a,0x19a7e,14,72,16,0x400a4,0x19ae6,0x19aec),(0x197be,0x19a88,14,76,16,0x400a4,0x19ae6,0x19aec),(0x197f0,0x19a9e,15,60,16,0x400a4,0x19ae6,0x19aec)]:
  assert refs[va]['register']==reg;store_sp(pc,reg,sp);cjalr(sink,15)
  if slot==0x400a4:assert lui(0x19ae2,15)+load(loadpc,15,15)==slot
  else:assert lui(0x175ec,8)+load(loadpc,8,15)==slot
  bindings.append(dict(address=va,kind='stack_record_field',source_HI_PC=refs[va]['highPC'],store_PC=pc,stack_offset=sp,record_base_stack_offset=base,record_field_offset=sp-base,slot_load_PC=loadpc,nominal_numeric_slot=slot,indirect_call_PC=sink,slot_value_unknown=True,original_record_type_and_callback_use_unproved=True,intervening_live_record_effects='18F56 direct helper and MAC copy precede BLE call; only source field stores are asserted here'if base else'opaque prior calls; retained-base ABI unproved'))
 data=[(0x19de0,0x887a,0x8876,15,0x8872,15,0x401a4,0x8884,12),(0x19dec,0x8db4,0x8db0,18,0x8dac,15,0x40174,0x8dc2,12),(0x19dec,0x8ee8,0x8ee4,8,0x8eb0,15,0x40174,0x8ef6,12),(0x19dfc,0x8fbc,0x8fb8,8,0x8eb0,15,0x40130,0x8fcc,13),(0x1a0d8,0xd2cc,0xd2c4,15,0xd2c0,15,0x4004c,0xd2d4,11),(0x1a69c,0x131aa,0x131a6,9,0x13180,15,0x4004c,0x131b4,11),(0x1ab1c,0x199fc,0x199f4,8,0x199f0,15,0x4003c,0x19a04,11)]
 for va,hi,lp,rs,bpc,rd,slot,sink,arg in data:
  row=next(x for x in actual['actual_references']if x['highPC']==hi);assert row['address']==va and row['register']==arg;assert load(lp,rs,rd)==slot-0x40000;cjalr(sink,rd)
  # Some LUI definitions precede the narrow window; record that explicit limit.
  if bpc in nodes:assert lui(bpc,rs)==0x40000
  bindings.append(dict(address=va,kind='opaque_pointer_or_record_argument',source_HI_PC=hi,argument_register=arg,slot_load_PC=lp,nominal_numeric_slot=slot,indirect_call_PC=sink,local_base_LUI_verified=bpc in nodes,base_definition_outside_narrow_window=bpc if bpc not in nodes else None,read_width_extent_or_call_semantics_unproved=True))
 header=A/'tsl9-function-hardware/hardware/wchble_rom.h';hbytes=header.read_bytes();h=hbytes.decode('latin1').replace(chr(13)+chr(10),chr(10));assert '* Version           : V1.40'in h and '#define FUNCITON_BASE_ADDRESSS    (LIB_FLASH_BASE_ADDRESSS+0x34)'in h;macros={}
 flattened=h.replace('\\\n','')
 for line in flattened.splitlines():
  m=re.match(r'\s*#define\s+(\w+)\s+.*BLE_LIB_JT\((\d+)\)',line)
  if m:macros[0x40034+4*int(m[2])]=dict(name=m[1],JT_index=int(m[2]),macro=line.strip())
 for b in bindings:b['candidate_header_interface']=macros.get(b['nominal_numeric_slot']);assert b['candidate_header_interface']
 tablepath=A/'tsl9-function-hardware/eleventh-round/rom/public-data-evidence.json';pd=json.loads(tablepath.read_text());tab=next(x for x in pd['regions']if x['rom_address']==0x40000);table=bytes.fromhex(tab['raw_hex']);assert len(table)==576 and SHA(table)==tab['sha256'];candidate_slots=[dict(numeric_slot=slot,candidate_pointer_word=struct.unpack_from('<I',table,slot-0x40000)[0],candidate_interface=macros[slot],actual_target_slot_word_available=False)for slot in sorted({b['nominal_numeric_slot']for b in bindings})]
 snapshots=[];memory={}
 for directory in [A/'tsl9-function-hardware/tenth-round/rom',A/'tsl9-function-hardware/eleventh-round/rom']:
  for path in sorted(directory.glob('*.json')):
   d=json.loads(path.read_text())
   for region in d.get('regions',[]):
    if not all(k in region for k in ('rom_address','raw_hex','sha256')):continue
    b=bytes.fromhex(region['raw_hex']);assert len(b)==region['bytes']and SHA(b)==region['sha256'];va=region['rom_address'];snapshots.append(dict(file=str(path),file_sha256=SHA(path.read_bytes()),label=region.get('label'),candidate_VA=va,bytes=len(b),sha256=SHA(b),source_identity=d.get('source',{})))
    for i,value in enumerate(b):assert va+i not in memory or memory[va+i]==value;memory[va+i]=value
 candidate_slots=[dict(x,candidate_point_in_saved_byte_snapshot=x['candidate_pointer_word']in memory,complete_candidate_function_body_proved=False)for x in candidate_slots]
 carrier=[]
 for path,base in [(Path(actual['source']['path']),0x8000),(A/'tsl9-server-current/TSL9-boot-api-payload.bin',0x1000),(A/'tsl9-server-current/TSL9-runtime-api-payload.bin',0x8000),(A/'tsl6-public-archive/TSL6-boot-payload.bin',None)]:
  if not path.exists():continue
  b=path.read_bytes();needle=b'CH32V20x_BLE_LIB_';offsets=[m.start()for m in re.finditer(re.escape(needle),b)];versions=[dict(offset=o,ASCII=b[o:b.find(b'\0',o)].decode('ascii','replace'))for o in offsets];carrier.append(dict(path=str(path),bytes=len(b),sha256=SHA(b),prior_model_base=base,prior_model_end_exclusive=base+len(b)if base is not None else None,contains_0x40000_in_that_model=False if base is not None else None,version_markers=versions,physical_model_or_resident_identity_proved=False))
 # Original archive names are inspected, not executed and not treated as a mapped ROM image.
 originals=[(A/'TSL-electronic-module-1.2.7.apk',48067278,'10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee'),(A/'embedded/release_2_wx64f19032ca1ea79e.wxapkg',946284,'6476a038c1861a431c5039b1644774cb60c338ce64ec64802955f069e19c37e3'),(A/'vendor-updater/ffkjFirmwareUpdate-v3.0.exe',360448,'b20ecb9524db1414b9ad2834c3b1df44a9dcfda6150b69662718a7215b3662f4')];archive=[]
 for path,size,digest in originals:
  b=path.read_bytes();assert len(b)==size and SHA(b)==digest;row=dict(path=str(path),bytes=size,sha256=digest,role='original container or updater; no original resident memory mapping')
  if path.suffix=='.apk':
   with zipfile.ZipFile(path)as z:rows=[dict(name=i.filename,bytes=i.file_size,compressed_bytes=i.compress_size)for i in z.infolist()if not i.is_dir()];row['member_count']=len(rows);row['resident_named_members']=[x for x in rows if re.search(r'wchble|resident|\.hex$|firmware.*\.bin$',x['name'],re.I)]
  archive.append(row)
 report=dict(schema='ID2966-resident-interface16-bounded-review-v1',passed=True,actual_reference_evidence=dict(path=str(HERE/'actual-references.json'),sha256=SHA((HERE/'actual-references.json').read_bytes())),original_runtime_SHA256=actual['source']['sha256'],actual_all_RELA_scanned=6672,actual_parameter_or_record_addresses=16,actual_HI_own_LOW_pairs=17,actual_bindings=bindings,candidate_header=dict(path=str(header),sha256=SHA(hbytes),version='V1.40',function_base=0x40034,default_ROM_base=0x40000,RV32_pointer_record_layout_only=True,original_TSL9_ABI_proved=False),candidate_pointer_table=dict(path=str(tablepath),file_sha256=SHA(tablepath.read_bytes()),candidate_snapshot_VA=0x40000,bytes=576,sha256=SHA(table),original_source_sha256=pd['source']['raw_sha256'],revision=pd['source']['revision'],slots=candidate_slots),candidate_saved_regions=snapshots,candidate_unique_saved_bytes=len(memory),raw_source_payload_carriers=carrier,original_container_catalog=archive,host_model=dict(path=str(W/'experiments/tsl9-contract-model/src/rom_candidate.c'),sha256=SHA((W/'experiments/tsl9-contract-model/src/rom_candidate.c').read_bytes()),profile='explicit opt-in WCH64be955 V1.30 synthetic host adapter',target_or_resident_carrier=False),missing=['Original installed resident0x40000 entry/table/body bytes and hash','Exact original resident version/slot interpretation and register/callback/record contracts','Actual lowRAM initialized code/data/table contents, lifecycle and callee-preservation behavior','Physical MCU/resident/BOOT/platform identity and integration evidence'],original_resident_carrier_found=False,actual_ROM_slot_values_proved=False,ABI_replaced_with_candidate=False,functions_retyped_or_providers_created=False,target_execution=False,emulation=False,network=False,hardware=False,native_bin=False)
 (HERE/'resident-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(passed=True,actual_bindings=len(bindings),candidate_slots=len(candidate_slots),candidate_saved_regions=len(snapshots),candidate_saved_bytes=len(memory),original_resident=False,ABI_proved=False)))
if __name__=='__main__':main()
