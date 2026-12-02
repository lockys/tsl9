"""R64 retained-only initialization/provider inventory, no raw firmware reads.
Reads old metadata and current product C/H/verifiers, not their input binaries.
"""
import collections,hashlib,json,pathlib,re
OWN=pathlib.Path(__file__).resolve().parent;BASE=OWN.parents[1]
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
MODEL=PRODUCT/'experiments/tsl9-contract-model'
GUARDS={}

def sha(path):
 h=hashlib.sha256()
 with pathlib.Path(path).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def pin(path,expected=None):
 p=pathlib.Path(path);v=sha(p)
 if expected is not None:assert v==expected,(str(p),v)
 GUARDS[str(p)]=v;return p

def metadata(path,h):return json.loads(pin(BASE/path,h).read_text('utf-8'))

def region(l,a,n):
 if n==0:return'address-only'
 end=a+n
 if end>0xffffffff:return'wrap'
 if l['data_start']<=a and end<=l['data_end']:return'copy'
 if l['bss_start']<=a and end<=l['bss_end']:return'zero'
 if a<l['bss_end']and end>l['data_start']:return'cross'
 return'outside'

def mapped(l,a,n,pointer=False):
 r=region(l,a,n)
 return dict(address=a,bytes=n,operation=r,
  source_address=l['data_load']+(a-l['data_start'])if r=='copy'else None,
  source_bytes=n if r=='copy'else 0,
  pointer_provider_required=bool(pointer),provider_ready=False,
  conditional_on_exact_original_layout_and_completed_reset=True)

def main():
 pin(__file__)
 reset=metadata('fifty-first-round/independent-boot-memory/static-evidence.json','dc765ce67aea5227bc856366f4a36e57df7022505600972ed758c999c056d885')
 witness=metadata('fifty-seventh-round/independent-memory-witness/witness.json','e3b61c015566d2763a32d979d2f692011f5c48480b7b8a309473de376a67d682')
 hal=metadata('fifty-eighth-round/independent-writer/hal-contract.json','c3ee1339b750460d27b0867e2f1655865ee14f929af51b65a63c09607732147c')
 event=metadata('sixtieth-round/independent-event-contract/static-evidence.json','25b5bdf507055d5eb65900ff03cd9c20cc64f22a40e966679f7f09f43bec0327')
 m=pin(PRODUCT/'export-manifest.json','fcde35f804b3a316c60d85ab603d00b494c04c8f2d8d87d51f2446ab87e24e68')
 manifest=json.loads(m.read_text('utf-8'));assert(manifest['round'],len(manifest['files']),manifest['source_model_inputs'])==(63,355,243)
 members={x['file']:x for x in manifest['files']}
 files=['src/runtime_memory_layout.c','src/runtime_memory_layout.h','src/target_reset.c','src/target_reset.h',
  'src/startup_clock.c','src/startup_clock.h','verify-runtime-memory-layout.ps1','verify-image-platform-native.ps1']
 sources={};texts={}
 for name in files:
  p=pin(MODEL/name);h=GUARDS[str(p)]
  assert members['experiments/tsl9-contract-model/'+name]['sha256']==h
  text=p.read_text('utf-8');texts[name]=text
  sources[name]=dict(path=str(p),sha256=h,bytes=p.stat().st_size,
   lines=len(text.splitlines()))
 layouts=reset['observed_layouts']
 for l in layouts.values():
  assert l['gp']==l['data_start']==0x20004000 and l['sp']==0x20010000 and l['rom_entry']==0x40000
  assert l['data_end']==l['bss_start']and l['data_bytes']==l['data_end']-l['data_start']
  assert l['bss_bytes']==l['bss_end']-l['bss_start']and not(l['data_bytes']%4 or l['bss_bytes']%4)
 reset_source=texts['src/target_reset.c'];old_clock=texts['src/startup_clock.c']
 assert 'li gp,0x20004000' in reset_source and'li sp,0x20010000'in reset_source
 assert 'j __tsl9_rom_entry'in reset_source and'call sc_native_init'in reset_source
 assert'addi sp,sp,-48'in old_clock and'call tsl9_sc_native_core'in old_clock
 platform=texts['verify-image-platform-native.ps1']
 line=next(x for x in platform.splitlines()if x.startswith('if($nativeWritable.Count'))
 names=re.findall(r"'([^']+)'",line.split('throw')[0]);assert len(names)==len(set(names))==222
 origins={x['symbol']:x['original_base']for x in witness['numeric_identities']}
 assert len(origins)==36
 assert any(p['original_target']==0x2000418c for p in hal['pc_relative_pairs'])
 assert any(p['original_target']==0x1a7a0 for p in hal['pc_relative_pairs'])
 origins['__tsl9_ble_heap_2000418c']=0x2000418c
 origins['__tsl9_ble_lib_version_1a7a0']=0x1a7a0
 for name in names:
  if name.startswith('__tsl9_ble_event_ro_'):
   a=int(name.rsplit('_',1)[1],16)
   assert any(p['computed_original_target']==a for p in event['adjacent_PC_pairs'])
   origins[name]=a
 assert len(origins)==55
 links={x['symbol']:x for x in witness['linker_contracts']}
 entries=[]
 for name in names:
  if name in origins:
   a=origins[name];r=region(layouts['runtime'],a,1)
   cat='numeric_original_BSS_point'if r=='zero'else'opaque_original_RO_point'
   assert r in('zero','outside')
   entries.append(dict(symbol=name,category=cat,original_address=a,
    runtime_point_operation=r,BOOT_point_operation=region(layouts['boot'],a,1),
    bytes=0,extent_proved=False,reset_covers_allocation=False,provider_or_payload_ready=False,
    required='layout/extent/provider evidence; zero is not callable pointer'if r=='zero'else'explicit opaque RO/provider obligation; content not read'))
  elif name in links:
   entries.append(dict(symbol=name,category='linker_contract',original_values=links[name]['original_values'],
    automatically_bound=False,required='final layout plus payload provenance'if name!='__tsl9_rom_entry'else'physical ROM identity/handoff provider'))
  elif'_reference_'in name:entries.append(dict(symbol=name,category='opaque_address_contract',copy_or_zero_satisfies=False))
  else:
   assert name.startswith('tsl9_runtime_unported_')
   entries.append(dict(symbol=name,category='unreconstructed_code',copy_or_zero_satisfies=False,body_read=False))
 counts=dict(collections.Counter(x['category']for x in entries))
 assert counts==dict(numeric_original_BSS_point=34,opaque_original_RO_point=21,linker_contract=6,opaque_address_contract=6,unreconstructed_code=155)
 critical=[]
 for offset,use in[(84,'pointer-load'),(88,'pointer-load'),(92,'pointer-load'),(112,'scalar-read'),(384,'pointer-load')]:
  a=0x20004000+offset
  critical.append(dict(kind='GP cell',gp_offset=offset,address=a,bytes=4,use=use,
   reset_map={k:mapped(l,a,4,use=='pointer-load')for k,l in layouts.items()},
   provider_ready=False,contents_read=False))
 for a in(0x20000000,0x20000004,0x20000008):
  critical.append(dict(kind='low-RAM provider cell',address=a,bytes=4,use='pointer-load',
   reset_map={k:mapped(l,a,4,True)for k,l in layouts.items()},provider_ready=False,contents_read=False))
 cases=[]
 for a,n,pointer,label in[(0x20004054,4,True,'GP84 copied pointer slot'),
  (0x20004058,4,True,'GP88 copied pointer slot'),(0x2000405c,4,True,'GP92 copied pointer slot'),
  (0x20004068,4,False,'BOOT zero versus Runtime copy'),(0x20004070,4,False,'GP112 BOOT zero versus Runtime copy'),
  (0x20004084,4,False,'Runtime last copy word'),(0x20004088,4,False,'Runtime first zero word'),
  (0x20004180,4,True,'GP384 zero is not provider'),(0x20000008,4,True,'RAM8 outside reset'),
  (0x2000c94c,4,False,'Runtime last zero word'),(0x2000c950,1,False,'Runtime one-past BSS'),
  (0x20004086,4,False,'cross copy-zero'),(0xffffffff,1,False,'conservative uint32 endpoint wrap'),
  (0x2000c91c,0,False,'address-only extent remains unknown')]:
  cases.append(dict(label=label,expected={k:mapped(l,a,n,pointer)for k,l in layouts.items()}))
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R64-retained-initialization-provider-inventory',passed=True,
  source_sha256=GUARDS,product_identity=dict(round=63,files=355,model_inputs=243,manifest_sha256=GUARDS[str(m)]),
  observed_layouts=layouts,retained_reset_contract=reset['BOOT_control_contract'],
  reset_original_word_iterations={k:dict(copy=l['data_bytes']//4,zero=l['bss_bytes']//4)for k,l in layouts.items()},
  current_sources=sources,current_UND_contract_origin='Current product verifier allowlist; no fresh ELF/producer was run',
  current_UND_counts=counts,current_UND_entries=entries,critical_provider_cells=critical,
  source_backed_checker_cases=cases,existing_C_API=dict(copy_zero_window_flags=True,
   pointer_provider_requires_explicit_pointer_use=True,unmarked_read_does_not_prove_scalar=True,
   maps_copy_source_address=False,binds_linker_or_reads_payload=False),
  proposed_checker=dict(action='metadata-only initialization-source map plus explicit provider obligation registry',
   inputs=['validated layout','witness address/bytes/use','optional carrier extent','source-backed provider role'],
   outputs=['copy source address/bytes','zero/outside/cross/wrap/address-only','provider required or role unknown'],
   forbidden_promotions=['coverage to allocation','copy to known pointer value','zero to provider_ready','original bounds to physical compatibility'],
   no_payload_read_or_dummy_binding=True),
  key_gaps=['copied136B Runtime initial values are opaque; pointer cells GP84/88/92 have no proven values/providers',
   'RAM0/4/8 outside original reset destinations; HAL copies RAM8 toGP384 but RAM8 provider remains external',
   'all34 BSS symbol point identities still need extent/layout and later pointer population',
   'ROM40000 handoff provider and all21 RO obligations remain external/opaque'],
  original_data_or_new_code_read=False,compiled=False,target_executed=False,emulated=False,
  network=False,hardware=False,product_or_parentstage_or_oldseal_modified=False)
 path=OWN/'memory-evidence.json';path.write_text(json.dumps(out,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(path),bytes=path.stat().st_size,sha256=sha(path),UND=counts,checker_cases=len(cases))))

if __name__=='__main__':main()
