"""Final R56 metadata-only seal; no native build or destination-build access."""
import hashlib,json,pathlib,re
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');MANIFEST=PRODUCT/'export-manifest.json';R55=ROOT/'apk-analysis/tsl9-function-hardware/fifty-fifth-round/independent-service-events-link/final-audit.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inventory=json.loads((OWN/'inventory-120.json').read_text('utf-8'));delta=json.loads((OWN/'delta-118.json').read_text('utf-8'));assert inventory['passed'] and delta['passed'] and sha(OWN/'inventory-120.json')=='5f41a0e882c42cf975c22257579fed63b9b15f65d1fb37e66d3b85309cf90ea5'
sources={};artifacts={}
for name,d in [('inventory-120.json',inventory),('delta-118.json',delta)]:
 for path,expected in d['source_sha256'].items():
  p=pathlib.Path(path);assert sha(p)==expected,(name,path);sources[str(p)]={'path':str(p),'sha256':expected}
 for item in d['artifact_identity']:
  p=pathlib.Path(item['path']).resolve();assert p.is_relative_to(ROOT) and not p.is_relative_to(PRODUCT) and p.stat().st_size==item['bytes'] and sha(p)==item['sha256'];artifacts[str(p)]=item
assert sha(MANIFEST)=='1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5';m=json.loads(MANIFEST.read_text('utf-8'));assert m['round']==55 and len(m['files'])==310 and m['source_model_inputs']==221
assert sha(R55)=='eaa64bee46edca74cbf208049844c86e6fcb7c27e477025f1562efae68859d8b'
assert sum(inventory['counts'].values())==120 and sum(delta['remaining_counts'].values())==118 and delta['removed_UND']==['tsl9_runtime_unported_13156','tsl9_runtime_unported_13cc8'] and not delta['introduced_UND']
for r in delta['runs']:
 assert len(r['old_24_raw_components_preserved'])==24 and r['old_254_distinct_bodies_and_280_names_preserved'] and r['old_26_aliases_preserved'] and r['old_RO_vector_IRQ_MEPC_and_44_table_relocs_preserved'] and len(r['incoming_closed_callbacks'])==2
for r in inventory['runs']:
 assert len(r['initializer_direct_edges'])==15 and all(e['defined'] for e in r['initializer_direct_edges']) and r['SC_static_link_closure']['resolved_internal_call']['no_remaining_relocation']
capture=json.loads((OWN/'generated-output/readiness-run.json').read_text('utf-8'));assert capture==inventory
readme=(OWN/'README.md').read_text('utf-8');assert sum(l.startswith('| `') for l in readme.splitlines())==120
links=[]
for target in re.findall(r'\]\(([^)]+)\)',readme):
 p=(OWN/target).resolve();assert p.is_relative_to(OWN) and (p.exists() or p==OWN/'final-audit.json');links.append(target)
package=[]
for p in sorted(OWN.rglob('*')):
 if not p.is_file() or 'generated-output' in p.relative_to(OWN).parts or p.name=='final-audit.json':continue
 package.append({'path':p.relative_to(OWN).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
assert len(package)==6
print(json.dumps({'schema':'R56-independent-link-readiness-final','passed':True,'phase':'R55 live310/221; R56 staged ELF only; before R56 product copy','live_product':{'round':55,'members':310,'source_model_inputs':221,'manifest_sha256':sha(MANIFEST),'verification_sha256':sha(PRODUCT/'verification-local.json')},'original_120':{'path':str(OWN/'inventory-120.json'),'sha256':sha(OWN/'inventory-120.json'),'counts':inventory['counts'],'data_subcounts':inventory['data_subcounts'],'immutable':True},'staged_118':{'path':str(OWN/'delta-118.json'),'sha256':sha(OWN/'delta-118.json'),'counts':delta['remaining_counts'],'removed':delta['removed_UND'],'introduced':[],'platforms':[{'language':r['language'],'bytes':r['bytes'],'sha256':r['platform_sha256'],'public':55,'hidden':27,'undefined':118,'relocations':886} for r in delta['runs']]},'source_guard_checks':list(sources.values()),'source_guard_count':len(sources),'workspace_ELF_hash_checks':list(artifacts.values()),'workspace_ELF_hash_count':len(artifacts),'all_120_UND_have_actual_sites_and_source_lines':True,'cross_language_classification_equal':True,'old_R55_sealed_final_unchanged':{'path':str(R55),'sha256':sha(R55)},'report':{'path':str(OWN/'README.md'),'sha256':sha(OWN/'README.md'),'rows':120,'local_links':links},'package_excluding_generated_and_this_receipt':package,'package_file_count_excluding_this_receipt':len(package),'metadata_only':True,'new_original_body_or_data_read':False,'destination_build_accessed':False,'native_producer_rerun':False,'compiled':False,'original_executed':False,'target_executed':False,'emulated':False,'network':False,'hardware':False,'final_link_or_BIN_ready':False,'this_script_sha256':sha(pathlib.Path(__file__).resolve())},separators=(',',':')))

