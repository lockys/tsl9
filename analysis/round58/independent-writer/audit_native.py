"""Independent ELF proof over worker-owned compile-only C/C++ HAL units."""
import ast,collections,hashlib,json,pathlib,struct
OWN=pathlib.Path(__file__).resolve().parent
FH=OWN.parents[1];ROUND=OWN.parent
GUARDS={}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h,expected)
 GUARDS[str(p)]=h;return p
def read(p):return json.loads(pin(p).read_text('utf-8'))
def main():
 pin(__file__)
 helper=pin(FH/'fifty-seventh-round/independent-memory-witness/audit_witness.py','43b6caf708d33780552b650b331fa55cb063488a90826cfd74a44f498ad214e4')
 # Load only the pinned ELF parser function definitions, never its producer/main.
 tree=ast.parse(helper.read_text('utf-8'));defs=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cstr','elf','body')]
 ns=dict(pathlib=pathlib,struct=struct,sha=sha,pin=pin)
 exec(compile(ast.Module(body=defs,type_ignores=[]),str(helper),'exec'),ns)
 elf=ns['elf'];body=ns['body'];runs=[]
 original={}
 for n in('hal-init-code-candidate.json','hal-irq-helper-code-candidate.json'):
  d=read(ROUND/n);original[d['start']]=bytes.fromhex(''.join(r['bytes']for r in d['rows']))
 expected_und={'__tsl9_ble_lib_version_1a7a0','__tsl9_ble_heap_2000418c','tsl9_runtime_unported_18caa','tsl9_runtime_unported_194ee','tsl9_runtime_unported_19512','tsl9_runtime_unported_19544','tsl9_internal_rtc_select_1950c'}
 pair_specs=[(26,'__tsl9_ble_lib_version_1a7a0'),(88,'__tsl9_ble_heap_2000418c'),(148,'tsl9_runtime_unported_194ee'),(158,'tsl9_runtime_unported_19512'),(176,'tsl9_runtime_unported_19544'),(194,'tsl9_internal_rtc_select_1950c')]
 for language in('c','cpp'):
  r=read(OWN/f'native-{language}.json');assert r['passed']and r['symbolic_jumps']==2 and r['pc_relative_pairs']==6
  for p,h in r['source_sha256'].items():pin(p,h)
  pin(r['compiler'],r['compiler_sha256']);pin(r['linker'],r['linker_sha256'])
  for x in r['components']:pin(x['object'],x['object_sha256'])
  o=elf(pathlib.Path(r['object']),r['object_sha256']);symbols=o['symbols'];rel=o['relocations']
  und={s['name']for s in symbols if not s['section']};exports={s['name']for s in symbols if s['bind']==1 and s['section']}
  assert und==expected_und and exports=={'tsl9_runtime_unported_19736'}
  assert len(rel)==14 and collections.Counter(x['type']for x in rel)=={17:2,23:6,24:6}
  assert not[s for s in o['sections']if s['size']and s['flags']&3==3]
  fn=next(s for s in symbols if s['name']=='tsl9_runtime_unported_19736');helperfn=next(s for s in symbols if s['name']=='tsl9_hal_ahb_gate_18e5a')
  assert(fn['type'],fn['size'],helperfn['type'],helperfn['size'],helperfn['bind'])==(2,308,2,30,0)
  actual=bytearray(body(o,fn['name']));expected=bytearray(original[0x19736]);calls=[];pairs=[]
  for off,name,defined in[(210,'tsl9_runtime_unported_18caa',False),(278,'tsl9_hal_ahb_gate_18e5a',True)]:
   rr=[x for x in rel if x['section']==fn['section']and x['offset']==fn['value']+off];assert len(rr)==1
   x=rr[0];assert x['type']==17 and x['symbol']==name and x['addend']==0
   target=next(s for s in symbols if s['name']==name);assert bool(target['section'])==defined
   assert int.from_bytes(actual[off:off+4],'little')&0xfff==0xef
   for data in(actual,expected):data[off:off+4]=(int.from_bytes(data[off:off+4],'little')&0xfff).to_bytes(4,'little')
   calls.append(dict(offset=off,symbol=name,rd=1,relocation_type=17,defined=defined))
  for off,name in pair_specs:
   hi=[x for x in rel if x['section']==fn['section']and x['offset']==fn['value']+off]
   lo=[x for x in rel if x['section']==fn['section']and x['offset']==fn['value']+off+4]
   assert len(hi)==len(lo)==1 and hi[0]['type']==23 and hi[0]['symbol']==name and hi[0]['addend']==0
   assert lo[0]['type']==24 and lo[0]['symbol_section']==fn['section']and lo[0]['symbol_value']+lo[0]['addend']==fn['value']+off
   for data in(actual,expected):
    data[off:off+4]=(int.from_bytes(data[off:off+4],'little')&0xfff).to_bytes(4,'little')
    data[off+4:off+8]=(int.from_bytes(data[off+4:off+8],'little')&0xfffff).to_bytes(4,'little')
   pairs.append(dict(offset=off,lo_offset=off+4,symbol=name,HI23=True,LO24_own_anchor=True))
  assert actual==expected and body(o,helperfn['name'])==original[0x18e5a]
  # These sites have no relocation masks: enforce original error loops/cache/
  # stack/result-loop/final-MMIO bytes through full normalized body equality.
  for pc in(0x1975c,0x19834,0x19844):assert body(o,fn['name'])[pc-0x19736:pc-0x19736+2]==b'\x01\xa0'
  assert not[s for s in symbols if s['name']=='tsl9_internal_rtc_select_1950c'and s['section']]
  runs.append(dict(language=language,receipt=str(OWN/f'native-{language}.json'),object=r['object'],bytes=r['object_bytes'],sha256=r['object_sha256'],compiler=r['compiler'],compiler_sha256=r['compiler_sha256'],flags=r['flags'],linker=r['linker'],linker_sha256=r['linker_sha256'],linker_flags=r['linker_flags'],public=sorted(exports),undefined=sorted(und),relocations=14,relocation_types=dict(collections.Counter(x['type']for x in rel)),normalized_HAL_308bytes_match=True,helper_30bytes_exact_match=True,calls=calls,pairs=pairs,failure_self_loops_preserved=3,shared1950c_body_not_duplicated=True,no_allocated_writable_sections=True))
 red=[]
 for language in('c','cpp'):
  p=ROUND/f'native-red-{language}.json';r=read(p);assert not r['passed']
  red.append(dict(receipt=str(p),sha256=sha(p),parent_report_passed=False,body_reports=r['hal_init_bodies'],independently_reran_RED=False,known_early_generic_count_bug_not_used=True))
 assert all(sha(p)==h for p,h in GUARDS.items())
 result=dict(schema='R58-independent-HAL-native-ELF-audit',passed=True,runs=runs,parent_RED_metadata=red,source_sha256=GUARDS,compiler_and_relocatable_link_only=True,original_full_image_opaque_copy_and_hash=True,original_code_semantically_inspected_ranges=[[0x19736,0x1986a],[0x18e5a,0x18e78]],identity_or_initialized_data_contents_inspected=False,target_executed=False,emulated=False,network=False,hardware=False,final_image=False,native_bin=False)
 p=OWN/'native-audit.json';p.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(p),bytes=p.stat().st_size,sha256=sha(p),C_and_CPP_units=[(x['bytes'],x['sha256'])for x in runs],public=1,UND=7,reloc=14)))

if __name__=='__main__':main()
