"""One-shot, read-only-input seal for the R57 memory witnesses."""
import collections, hashlib, json, pathlib, re

OWN=pathlib.Path(__file__).resolve().parent
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
EXPECTED_MANIFEST='4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08'
EXPECTED_VERIFICATION='39c5c7e7cb53422adfbe60ba9fe2b6cd91f4474d6dc00875a815cb1a2adcb41b'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def main():
    final=OWN/'final-audit.json'
    assert not final.exists(),'This package already has its one-shot seal; do not rewrite it.'
    gp=read(OWN/'gp-rows.json');w=read(OWN/'witness.json')
    assert gp['passed'] and w['passed']
    guards={**gp['source_sha256'],**w['source_sha256']}
    assert all(sha(pathlib.Path(p))==h for p,h in guards.items())
    assert sha(PRODUCT/'export-manifest.json')==EXPECTED_MANIFEST
    assert sha(PRODUCT/'verification-local.json')==EXPECTED_VERIFICATION
    manifest=read(PRODUCT/'export-manifest.json')
    assert manifest['round']==56 and len(manifest['files'])==315 and manifest['source_model_inputs']==224
    members=[]
    for v in manifest['files']:
        p=PRODUCT/v['file'];assert p.resolve().is_relative_to(PRODUCT.resolve())
        assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],str(p)
        members.append(dict(file=v['file'],bytes=v['bytes'],sha256=v['sha256']))
    rows=gp['gp_rows'];assert len(rows)==130
    assert collections.Counter(r['use'] for r in rows)==dict(address=56,read=41,write=33)
    assert all(isinstance(r['original_pc'],int) and r['line']>0 and r['gp_relative'] for r in rows)
    assert all(r['bytes']==0 if r['use']=='address' else r['bytes'] in (1,2,4) for r in rows)
    assert len(w['numeric_identities'])==36 and len(w['linker_contracts'])==6
    pairs=[p for e in w['numeric_identities'] for p in e['pairs']]
    assert len(pairs)==152 and all(p['own_anchor_verified'] and p['source_line']>0 for p in pairs)
    assert collections.Counter(p['lo_type'] for p in pairs)=={24:109,25:43}
    assert collections.Counter(p['use'] for p in pairs)==dict(address=72,read=37,write=43)
    assert len(w['derived_gp_fixed_windows'])==21
    special=next(r for r in w['derived_gp_fixed_windows'] if r['gp_offset']==384)
    assert special['address']==0x20004180 and special['bytes']==4 and special['use']=='pointer-load' and special['original_pc']==0x84d0 and special['pointer_provider_required']
    low=w['low_RAM_observed_pointer_cells']
    assert {(r['address'],r['original_pc']) for r in low}=={(0x20000000,0x8198),(0x20000004,0x18496)}
    assert all(r['pointer_provider_required'] and r['bytes']==4 for r in low)
    synthetic=w['synthetic_negative_control'];assert synthetic['address']==0x20000008 and synthetic['original_pc'] is None and not synthetic['observed_native_access'] and not synthetic['provider_or_reservation_decided']
    c=w['C91C_raw_ROM_operand'];assert c['bytes']==0 and c['raw_a2']==52 and not c['raw_units_known'] and not c['actual_write_span_proved']
    assert all(e['dynamic_extent_unknown'] and not e['allocation_proved'] for e in w['numeric_identities'])
    assert len(w['numeric_point_coincidences'])==1 and w['numeric_point_coincidences'][0]['address']==0x2000c1b4
    files=[]
    expected={'README.md','audit_witness.py','final_audit.py','gp-rows.json','witness.json'}
    actual={p.name for p in OWN.iterdir() if p.is_file()};assert actual==expected,actual
    for p in sorted(OWN.iterdir()):
        if p.is_file():files.append(dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p)))
    for target in re.findall(r'\]\(([^)]+)\)',(OWN/'README.md').read_text('utf-8')):
        assert target=='final-audit.json' or (OWN/target).exists(),target
    result=dict(schema='R57-independent-memory-witness-final-audit',passed=True,phase='R56-live-R57-independent-sealed-before-product-copy',current_product=dict(round=56,files=315,model_inputs=224,manifest_sha256=EXPECTED_MANIFEST,verification_sha256=EXPECTED_VERIFICATION),product_members=members,input_hash_checks=len(guards),source_sha256=guards,gp_rows=130,direct_GP_accesses=74,address_only_GP_rows=56,numeric_identities=36,linker_contracts=6,numeric_HI_LO_pairs=152,derived_GP_windows=21,GP384_pointer_provider_required=True,RAM0_4_pointer_provider_required=True,RAM8_observed_native_access=False,C91C_bytes52_only_conditional=True,new_original_body_or_data_read=False,original_executed=False,target_executed=False,emulated=False,network=False,hardware=False,native_compiled=False,native_producer_rerun=False,destination_build_touched=False,allocation_or_physical_memory_proved=False,final_image=False,native_bin=False,package_files_excluding_this_receipt=files,non_generated_files_including_this_receipt=6)
    final.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    assert read(final)['passed'] and all(sha(OWN/f['file'])==f['sha256'] for f in files)
    assert sha(PRODUCT/'export-manifest.json')==EXPECTED_MANIFEST
    print(json.dumps(dict(passed=True,path=str(final),bytes=final.stat().st_size,sha256=sha(final),non_generated_files=6,gp_rows_sha256=sha(OWN/'gp-rows.json'),witness_sha256=sha(OWN/'witness.json'))))

if __name__=='__main__':main()
