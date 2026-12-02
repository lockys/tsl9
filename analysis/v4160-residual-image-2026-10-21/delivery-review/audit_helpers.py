"""Read-only stage/delivery review; never invokes either main or writes D."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
SCOPE='apk-analysis/tsl9-v4160-residual-image-2026-10-21'
PINS={
 'scripts/stage-v4160-residual-callbacks.py':'9956e058c6583b6f1ecb0a554923722dbf3082365d8432ed388fcffd4c7c8b62',
 'scripts/deliver-v4160-residual-callbacks.py':'04f35584a1974a94cd9e3d052182daeffd424340b2391f35a2401b3d5fa89f2e',
}
BASELINE_SHA='99d0005e749b6067446c58cc698b9a7cf0775f9c17dd68f98dcb6facbec44ca1'
STAGE_SHA='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
encode=lambda x:(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()


def stage_contract(w):
    h=runpy.run_path(str(w/'scripts/stage-v4160-residual-callbacks.py'))
    root,part=h['ROOT'],h['PART'];before=read(h['PREVIOUS'])
    assert sha(h['PREVIOUS'])=='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
    for n,digest in before['source_files'].items():assert sha(root/Path(n.replace('\\','/')))==digest
    seal=read(part/'seal.json');assert seal['passed']and seal['writers_stopped']
    for n,digest in seal['files'].items():
        p=(part/n).resolve();assert p.is_relative_to(part.resolve())and sha(p)==digest
    plan=read(part/'plan.json');cfg=read(part/'cfg-proof.json')
    assert cfg['passed']and plan['CFG_review_sha256']==sha(part/'cfg-proof.json')
    assert(plan['code_bytes'],plan['RO_bytes'],len(plan['sections']),len(plan['defined_symbols']),len(plan['relocations']))==(318,0,2,2,24)
    assert all(x['elf_type']==0 and x['size']==0 for x in plan['defined_symbols'])
    for key in ('existing_code_views','existing_data_anchors','new_RAM_views','relative32_expressions'):assert not plan.get(key)
    assert set(plan['expected_undefined_symbols'])=={'__tsl9v4160_call_8b6e','__tsl9v4160_gatt_code_13e0e'}
    spec=copy.deepcopy(read(root/'evidence/gatt-ingress-integration.json'))
    assert plan['source_firmware_sha256']==spec['firmware_sha256']
    assert not({x['name']for x in plan['defined_symbols']}&set(spec['expected_undefined_symbols']))
    for x in plan['sections']:
        for old in before['allocations'].values():assert not(x['originalVA']<old['originalVA']+old['bytes']and old['originalVA']<x['originalVA']+x['bytes'])
    base='residual_callbacks_native'
    module=dict(name='residual-callbacks',source=f'src/{base}.c',header=f'src/{base}.h',plan='evidence/residual-callbacks-plan.json',cfg_evidence='evidence/residual-callbacks-cfg.json',source_sha256=sha(part/f'src/{base}.c'),header_sha256=sha(part/f'src/{base}.h'),plan_sha256=sha(part/'plan.json'),cfg_sha256=sha(part/'cfg-proof.json'))
    spec['name']='residual-callbacks-original-VA-storage-with-ROM-and-callback-contracts-open';spec['modules'].append(module)
    spec['required_providers']=sorted(set(spec['required_providers'])|{x['name']for x in plan['defined_symbols']})
    old=before['modes']['c'];spec['expected_counts']=dict(code_bytes=old['code_bytes']+318,RO_bytes=old['RO_bytes'],allocation_sections=old['allocation_sections']+2,relocations=old['relocations']+24)
    spec['preserved_gatt_ingress_stage_sha256']=sha(h['PREVIOUS']);spec['residual_callback_producer_seal_sha256']=sha(part/'seal.json')
    assert spec==read(root/'evidence/residual-callbacks-integration.json')and spec['expected_relative32_expression_count']==5
    pairs=[(part/f'src/{base}.c',root/f'src/{base}.c'),(part/f'src/{base}.h',root/f'src/{base}.h'),(part/'plan.json',root/'evidence/residual-callbacks-plan.json'),(part/'cfg-proof.json',root/'evidence/residual-callbacks-cfg.json')]
    for source,dest in pairs:assert sha(source)==sha(dest)
    return dict(passed=True,producer_seal_sha256=sha(part/'seal.json'),staged_spec_sha256=sha(root/'evidence/residual-callbacks-integration.json'),four_copied_files_match=True,stage_transformation_exact=True,new_code_bytes=318,new_RO_bytes=0,new_sections=2,new_private_NOTYPE0=2,new_semantic_RELA=24,new_canonical_definitions=0,safe_resume_rule='Only all-existing copied files with identical source hashes may be reused; different content and an already existing new spec are rejected.')


def report(w):
    for n,digest in PINS.items():assert sha(w/n)==digest,n
    staged=stage_contract(w)
    h=runpy.run_path(str(w/'scripts/deliver-v4160-residual-callbacks.py'))
    assert h['W']==w and h['PRIOR'].as_posix()=='analysis/v4160-gatt-ingress-2026-10-21'
    previous_cwd=Path.cwd()
    try:
        os.chdir(w/SCOPE/'delivery-review')
        model,native,current=h['reviews']()
    finally:os.chdir(previous_cwd)
    current_path=h['local'](native['receipt']['path']);assert sha(current_path)==STAGE_SHA
    assert current['schema']=='ID2966-gatt-ingress-adapted-extension-report-v1'
    for mode in('c','cpp'):
        assert current['existing_original_VA_fixed_table_checks'][mode]==dict(passed=True,original_VA_fixed_entries=7,new_symbolic_entries=5,new_symbolic_records=10,arbitrary_relocation_safe=False)
    d,prior=h['D'],h['PRIOR'];baseline=d/prior/'destination-verification.json'
    assert sha(baseline)==BASELINE_SHA and read(baseline)['passed']
    old=read(d/prior/'delivery.json');preimages={h['rel'](n).as_posix():v for n,v in old['guards'].items()};preimages.update({h['rel'](n).as_posix():v for n,v in old['files'].items()});assert len(preimages)==4253
    for n in['delivery.json','preimage-guards.json','destination-verification.json']:preimages[(prior/n).as_posix()]=sha(d/prior/n)
    updated=(h['ROOT']/'README.md').as_posix();assert updated in preimages and len(preimages)==4256
    oldreadme=preimages[updated];protected={n:v for n,v in preimages.items()if n!=updated};h['verify_destination'](protected)
    if sha(d/updated)!=oldreadme:
        assert sha(d/h['REPORT']/'backups/startup-README.before.md')==oldreadme
        assert sha(d/updated)==sha(w/h['ROOT']/'README.md')
    assert not d.is_symlink()and not getattr(d,'is_junction',lambda:False)()
    pairs=[(p,d/p.relative_to(w))for p in sorted((w/h['ROOT']).rglob('*'))if p.is_file()and'build'not in p.relative_to(w/h['ROOT']).parts]
    pairs += [(w/h['MODEL']/h['rel'](n),d/h['MODEL']/h['rel'](n))for n in model['model_source_sha256']]
    pairs += [(p,d/h['REPORT']/p.relative_to(w/h['SCOPE']))for p in sorted((w/h['SCOPE']).rglob('*'))if p.is_file()]
    pairs += [(w/n,d/h['REPORT']/'delivery-tools'/Path(n).name)for n in PINS]
    assert len({str(q).casefold()for _,q in pairs})==len(pairs)
    reserved={h['REPORT']/n for n in['preimage-guards.json','delivery.json','destination-verification.json','backups/startup-README.before.md']}
    assert not any(q.relative_to(d)in reserved for _,q in pairs)
    for source,dest in pairs:
        assert dest.resolve().is_relative_to(d.resolve())
        if dest.exists()and dest.relative_to(d).as_posix()!=updated:assert sha(dest)==sha(source)
    model_folder=w/SCOPE/'reset-model-review';native_folder=w/SCOPE/'integration-review'
    prep=read(HERE/'preparation.json')
    return dict(schema='ID2966-residual-callback-stage-delivery-independent-review-v1',passed=True,blocking_findings=[],reviewed_delivery_helper_hashes=PINS,stage_contract=staged,model_review_sha256=sha(model_folder/'review.json'),model_seal_sha256=sha(model_folder/'final-audit.json'),native_review_sha256=sha(native_folder/'review.json'),native_seal_sha256=sha(native_folder/'final-audit.json'),native_receipt=dict(path=str(current_path),sha256=sha(current_path)),baseline_destination_receipt=dict(path=str(baseline),sha256=BASELINE_SHA),readonly_preflight=dict(non_W_cwd_reviews_passed=True,preimages=len(preimages),retained_non_README_guards=len(protected),README_preimage_sha256=oldreadme,all_retained_hashes_match=True,reserved_metadata_collisions=False,casefold_collisions=False),resolved_coordination=[dict(issue='First text preview omitted explicit adapted-schema/adapter-source and three current certificates.',resolution='Final helper explicitly requires all gates,640 sections and current artifact bindings. The first preparation hash was sampled after that fix, so it does not identify the earlier text preview.'),dict(issue='Stage patch output was truncated after the four source copies, leaving spec absent.',resolution='Parent retained that interrupted attempt and updated stage to permit identical-file reuse only; current staged spec is independently reconstructed and compared exactly. Review did not rerun stage main or claim an original-target failure.'),dict(issue='Receipt schema needed alignment.',resolution='Final native sealed review supplies a path/sha256 dictionary accepted by the actual helper reviews() from a non-W-root child cwd.')],preparation_sha256=sha(HERE/'preparation.json'),manual_control_review=['Stage fixed baseline source pins, sealed producer inputs, two private NOTYPE0 labels, exact318B/24RELA and only two real old provider dependencies are preserved; no canonical definition or overlapping old storage is admitted.','Stage writes only four new exact source files and emits the new spec patch. Resume never overwrites differing content and refuses an existing new spec.','Latest D GATT receipt is exact hash-bound; all4256 preimages are checked before copy. Only the protected ROOT README may differ, after a real hash-verified backup.','Source-only ROOT inputs exclude build directories; six model sources and the bounded new analysis scope are copied. Both helper source files are retained under new delivery-tools.','Independent model/native seals, six source hashes/two actual host EXEs, adapted full native receipt, current source pins, three640-section certificates and object/witness are bound before mutation.','Fresh D adapted full verification must pass70764code/3708RO/640alloc/8107RELA/strict31UND and match reviewed W object/witness hashes and original-VA fixed-table checks.','Fresh C11/C++17 host verification must report5groups459392checks, exact six source hashes, actual executable/compiler hashes and synthetic-only flags.','Final destination-verification is created only after fresh native and host receipts plus repeated all-guard/copied-file/backup checks. Earlier delivery.json records copy/preflight state only.','Neither helper runs RV32 code, an emulator, network, BLE/Flash or a physical target; compiler/linker validation and synthetic x64 host tests remain separate evidence.'],scope=dict(stage_main_executed=False,delivery_main_executed=False,D_modified=False,compiler_run=False,host_tests_run=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False),limits='This is helper/source/readonly-preflight evidence, not an actual D delivery receipt, target reset/GATT/OTA proof, arbitrary relocation claim or canonical closure.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=W);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();expected=encode(report(a.workspace.resolve(strict=True)));target=HERE/'review.json'
    if a.write:
        assert not(HERE/'final-audit.json').exists();target.write_bytes(expected)
    else:
        assert target.read_bytes()==expected,'review is not byte-exact'
        if(HERE/'final-audit.json').exists():
            s=read(HERE/'final-audit.json');assert s['passed']and s['sealed']and s['review_sha256']==sha(target)
            for x in s['members']:
                q=HERE/x['path'];assert q.stat().st_size==x['bytes']and sha(q)==x['sha256']
    print(json.dumps(dict(passed=True,byte_exact=a.check,review_sha256=sha(target),D_modified=False,stage_main_executed=False,delivery_main_executed=False)))


if __name__=='__main__':main()
