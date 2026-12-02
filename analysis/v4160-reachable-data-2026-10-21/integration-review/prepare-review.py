"""Read-only preparation audit. Does not run verifier main or target programs."""
import ast, hashlib, json, runpy, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];ROOT=W/'experiments/tsl9-v4160-startup'
VERIFIER=ROOT/'verify-reachable-code-extension.py'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
RECEIPT=ROOT/'build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def meta(p):
 b=p.read_bytes();return dict(path=p.relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def derive():
 text=VERIFIER.read_text(encoding='utf-8');tree=ast.parse(text)
 masks=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MASKS' for t in n.targets)))
 assert masks=={17:0xfffff000,16:0xfe000f80,23:0xfffff000,24:0xfff00000,25:0xfe000f80,45:0x1ffc,44:0x1c7c}
 receipt=json.loads(RECEIPT.read_bytes());assert receipt['passed'] and len(receipt['allocations'])==651
 assert sha(RECEIPT.read_bytes())=='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45'
 md=runpy.run_path(str(READER),run_name='sealed_ELF_reader_only');provider={}
 for mode,m in receipt['modes'].items():
  p=Path(m['integrated_object']);assert sha(p.read_bytes())==m['integrated_sha256']
  e=md['elf'](p);assert len(e['relas'])==8107 and len(md['und'](e))==23
  s=md['named'](e,'__tsl9v4160_gatt_code_11252');sec=e['sections'][s['section']]
  assert sec['name']=='.text.tsl9v4160.gatt_ingress_110f8' and s['value']==346 and s['type']==0 and s['size']==0 and s['bind']==1 and s['other']==0
  va=receipt['allocations'][sec['name']]['originalVA'];assert va==0x110f8 and va+s['value']-346==0x110f8
  provider[mode]=dict(object=meta(p),section=sec['name'],section_originalVA=va,section_bytes=sec['size'],name=s['name'],symbol_type=s['type'],symbol_size=s['size'],symbol_section_value=s['value'],addend=-346,target_originalVA=va+s['value']-346,same_section_offset=0)
 # This snapshot is deliberately not an integration PASS or final seal.
 return dict(schema='ID2966-reachable-code-preparation-review-v1',preparation_passed=True,actual_new_integration_audited=False,
  inspected_verifier=meta(VERIFIER),baseline_receipt=meta(RECEIPT),mask_values=masks,negative_addend_actual_old_provider=provider,
  code_review=dict(source_templates='Masks clear only immediate encodings; code source bytes outside immediates remain exact.',
   normal_relocation_targets='Raw direct/PCREL Counter uses target_originalVA+addend modulo32; actual semantic Counter resolves section VA+symbol.value+addend.',
   inherited_storage='Before/merged type flags size alignment raw bytes checked for every651 section; final witness compared to original source and prior witness.',
   inherited_metadata='Full raw SYMTAB occurrence Counter includes names/section/value/size/info/other; missing old roles rejected. Exact allowed-definition gate now qualifies unit metadata before union.',
   inherited_RELA='Semantic Counter before+new equality retains all8107 occurrences, including identical same-site items.',
   fixed_table='17 raw entries/68B inside existing191B carrier; no new table RELA; originalVA placement+actual final target bytes required. No general symbolic relocation claim.',
   opaque_contracts='Old23 UND are unioned into expected_UND; old symbol occurrence loss and canonical definitions are rejected by preservation checks.'),
  findings_reported_to_parent=[dict(id='unit-extra-provider-admission',status='fixed in inspected source; actual integration countercases pending',
   original_issue='The first draft checked only planned symbols and derived extras from the unqualified unit, admitting extra aliases/ABS providers.',
   fixed_contract='Exact actual GLOBAL/WEAK named definitions now equal allowed plan/old names, including SHN_ABS, with bind1 required. BASE.defined alone was insufficient.',
   actual_new_countercase_pending=True),dict(id='normal-AUIPC-low-funct3',status='fixed in inspected source; independent draft source Counter PASS',
   fixed_contract='Normal OP-IMM low now requires funct3==ADDI; all actual36 source pairs independently rederived.')],
  pending=['Actual sealed producer plan/C/H/CFG and standalone unit.', 'Fresh ROOT integrated receipt and C/CPP actual ELF/witness.',
   'Actual countercase for extra provider, canonical alias, same-site RELA change, old metadata occurrence, negative addend, fixed-table byte/target/placement.',
   'Independent source-bound 1572code+2RO audit and final seal.'],target_execution=False,network=False,ROOT_modified=False,D_modified=False)
if __name__=='__main__':
 result=derive();p=HERE/'preparation.json'
 assert not (HERE/'seal.json').exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(preparation_passed=True,actual_integration_pending=True,verifier_sha256=result['inspected_verifier']['sha256'])))
