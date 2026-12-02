"""Independent actual residual-callback integration review, offline host checks only."""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
PROJECT = W / 'experiments/tsl9-v4160-startup'
SCOPE = HERE.parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(path):
    return json.loads(Path(path).read_bytes())


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def run():
    prep = load(HERE / 'preparation.json')
    admission = load(HERE / 'actual-input.json')
    for name, digest in prep['transitive_independent_helpers'].items():
        need(sha((W / name).read_bytes()) == digest, 'Pinned-independent-transitive-helper')
    oldfolder = W / 'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/integration-review'
    oldseal = load(oldfolder / 'final-audit.json')
    oldreview = load(oldfolder / 'review.json')
    need(sha((oldfolder/'review.json').read_bytes()) == prep['baseline_review_sha256']
         == oldseal['review_sha256'] and oldseal['passed'] and oldseal['sealed'],
         'Sealed-current638-independent-baseline')
    for member in oldseal['members']:
        raw = (oldfolder/member['path']).read_bytes()
        need(len(raw) == member['bytes'] and sha(raw) == member['sha256'],
             'Every-old-independent-sealed-member')
    libfolder = W / 'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review'
    lib = module('residual_independent_audit_library', libfolder/'audit_current.py')
    helper = lib.helper
    checks = module('residual_independent_control_checks', HERE/'contract_checks.py')
    inherited_gatt = module('residual_inherited_fixed_table_check', oldfolder/'review.py')
    a = lib.Audit(W)
    basepath = W / prep['baseline_receipt']
    need(sha(a.read(basepath)) == prep['baseline_receipt_sha256'], 'Actual638-receipt-pin')
    baseline = a.json(basepath)
    path = W / admission['receipt']['path']
    need(sha(a.read(path)) == admission['receipt']['sha256'], 'Actual-new-ROOT-receipt-pin')
    receipt = a.json(path)
    need(receipt['schema']=='ID2966-gatt-ingress-adapted-extension-report-v1'
         and receipt['extension_name']=='residual-callbacks-original-VA-storage-with-ROM-and-callback-contracts-open'
         and receipt['verification_adapter']==baseline['verification_adapter'],
         'Same-explicit-adapter-and-partition-contract-not-unmodified-frozen-CLI')
    need(sha(a.read(receipt['underlying_report']))==receipt['underlying_report_sha256'],
         'Actual-underlying-report-byte-hash')
    native = SCOPE / 'native-triage'
    nativepath = native / 'build/4ed70f3208d743ae8f92d4b7985d4400/verification.json'
    need(sha(a.read(nativepath)) == '1a34b351b9c9650f76d44386b40628ac04103d5b66471fcd073bd1cfa7de64ca',
         'Actual-final-native-receipt')
    nr = a.json(nativepath)
    for n, digest in nr['source_files'].items():
        need(sha(a.read(native/n)) == digest, 'Every-native-source-and-evidence-pin')
    plan, cfg = a.json(native/'plan.json'), a.json(native/'cfg-proof.json')
    need(all(plan[key] is False for key in ('source_C_ABI_proved','full_original_function_extent_proved',
             'network','target_executed','emulation','hardware','target_ready','ota_verified','native_BIN'))
         and plan['canonical_provider_count']==0, 'Conditional-storage-only-no-ABI-or-readiness-claim')
    need(sha(a.read(native/'plan.json')) == '49577f26842ed68b7d6f6773ec81c17f9455a004c0a2016603cd53f1ef24d8ae'
         and sha(a.read(native/'cfg-proof.json')) == plan['CFG_review_sha256']
         == '78e074e89283bfde77096611819603a2389e3374be02c1d4c76e2173bea5e882',
         'Final-producer-plan-CFG-pins')
    for pin in cfg['evidence_pins']:
        need(sha(a.read(pin['path'])) == pin['sha256'], 'Every-CFG-evidence-file-pin')
    need(sha(a.read(SCOPE/'registration-contract/contract.json'))
         == prep['registration_contract_sha256'], 'Independent-registration-evidence-pin')
    regseal = a.json(SCOPE/'registration-contract/seal.json')
    need(sha(a.read(SCOPE/'registration-contract/seal.json')) == prep['registration_seal_sha256'],
         'Independent-registration-seal-pin')
    for name, member in regseal['members'].items():
        raw = a.read(SCOPE/'registration-contract'/name)
        need(len(raw) == member['bytes'] and sha(raw) == member['sha256'], 'Every-registration-sealed-member')
    spec = a.json(PROJECT/admission['spec'])
    oldspec = a.json(PROJECT/'evidence/gatt-ingress-integration.json')
    need(spec['modules'][:-1] == oldspec['modules'], 'Only-new-module-added-to-baseline-spec')
    last = spec['modules'][-1]
    for digest_field, field in [('source_sha256','source'),('header_sha256','header'),
                                ('plan_sha256','plan'),('cfg_sha256','cfg_evidence')]:
        need(sha(a.read(PROJECT/last[field])) == last[digest_field], 'Actual-ROOT-source-pins')
    need(a.read(PROJECT/last['plan']) == a.read(native/'plan.json')
         and a.read(PROJECT/last['cfg_evidence']) == a.read(native/'cfg-proof.json'),
         'ROOT-plan-CFG-byte-identical-to-reviewed-producer')
    for name, digest in baseline['source_files'].items():
        need(sha(a.read(PROJECT/name)) == digest, 'Every-old-source-and-engine-file-preserved')
    for name, digest in receipt['source_files'].items():
        need(sha(a.read(PROJECT/name)) == digest, 'Every-current-source-file-pin')
    alloc, oldalloc = receipt['allocations'], baseline['allocations']
    newalloc = {x['name']: dict(x, flags=6) for x in plan['sections']}
    definitions = {x['name']: x for x in plan['defined_symbols']}
    need(len(oldalloc) == 638 and len(alloc) == 640 and all(alloc[n] == x for n,x in oldalloc.items())
         and set(alloc)-set(oldalloc) == set(newalloc), 'Exact-old638-mapping-plus-new-two')
    need(all(receipt['new_providers'][n] == x for n,x in baseline['new_providers'].items())
         and set(receipt['new_providers'])-set(baseline['new_providers']) == set(definitions),
         'Exact-all-old-provider-metadata-plus-two-private-NOTYPEs')
    need(receipt['existing_code_views'] == baseline['existing_code_views']
         and receipt['existing_data_anchors'] == baseline['existing_data_anchors'],
         'Old-codeviews-and-typed-data-anchor-unchanged')
    expression_spec = a.json(PROJECT/'evidence/callback-bodies-integration.json')
    a.spec = dict(spec, modules=expression_spec['modules']+spec['modules'])
    a.plan, a.expressions, contracts = plan, [], []
    for item in a.spec['modules']:
        p = a.json(PROJECT/item['plan'])
        a.expressions += p.get('relative32_expressions', [])
        contracts += p.get('fixed_layout_fallthrough_contracts', [])
    need(len(a.expressions) == 539 and len(contracts) == 6, 'Inherited-relative-and-adjacency-contracts-unchanged')
    addresses = dict(spec['expected_undefined_symbols'])
    for key in ('new_providers','existing_code_views','existing_data_anchors'):
        addresses.update({n: x['originalVA'] for n,x in receipt[key].items()})
    delta = Counter((x['section'],x['offset'],x['type_number'],x['target_originalVA']+x['addend'])
                    for x in plan['relocations'])
    need(sum(delta.values()) == 24, 'Only-24-new-direct-RELA-records')
    analysis = lib.previous.guard.domains.analyze(W)
    for entry in analysis['inputs']:
        need(entry['path'] not in a.inputs or a.inputs[entry['path']] == entry, 'Transitive-input-consistency')
        a.inputs[entry['path']] = entry
    gattplan = a.json(PROJECT/'evidence/gatt-ingress-plan.json')
    gattproof = a.json(W/'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/protocol-review/contract.json')
    views = {n: dict(v) for n,v in receipt['existing_code_views'].items()}
    for v in views.values():
        if 'section_sha256' in v:
            v.setdefault('existing_section_sha256', v['section_sha256'])
    modes, certificates, standalone = {}, {}, {}
    for mode in ('c','cpp'):
        before = a.elf(baseline['modes'][mode]['integrated_object'])
        need(sha(before.raw) == oldreview['modes'][mode]['object_sha256'], 'Actual-reviewed638-object')
        nm = nr['modes'][mode]
        nativeobj = a.elf(nm['object'])
        checks.module_gate(a, helper, nativeobj, plan)
        need(sha(nativeobj.raw) == nm['object_sha256'], 'Actual-native-object-hash')
        negative = []
        for fixture in nm['negative_fixture_records']:
            bad = a.elf(fixture['path'])
            need(sha(bad.raw) == fixture['sha256'], 'Actual-native-negative-file-hash')
            try:
                checks.module_gate(a, helper, bad, plan)
            except ValueError as error:
                reason = str(error)
            else:
                raise ValueError('Independent-gate-accepted-native-negative:'+fixture['case'])
            negative.append(dict(case=fixture['case'],sha256=fixture['sha256'],independent_rejection=reason))
        need(len(negative) == 12, 'Twelve-actual-negative-ELFs-per-language')
        standalone[mode] = dict(object_sha256=sha(nativeobj.raw),actual_negative_cases=negative)
        meta = receipt['modes'][mode]
        elf = a.elf(meta['integrated_object'])
        witness = a.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
        need(sha(elf.raw) == meta['integrated_sha256'] and sha(witness.raw) == meta['numeric_witness_sha256'],
             'Actual-current640-object-witness-hashes')
        preservation = a.preserve_prior(before, elf)
        need(preservation['allocated_global_symbols_preserved'] == 829
             and preservation['allocated_local_symbol_views_preserved'] == 4477,
             'All-old829-globals-and4477-full-locals-preserved')
        for name in oldalloc:
            need(elf.bysection[name]['align'] == before.bysection[name]['align'], 'Every-old-alignment-preserved')
        need(checks.locals_of(elf,helper.SHN_ABS) == checks.locals_of(before,helper.SHN_ABS)
             + checks.locals_of(nativeobj,helper.SHN_ABS)
             + Counter((n,'',0,0,3,0,0) for n in newalloc), 'Full-local-multiset-exact-old-plus-new-and-section-records')
        globals_now = {s['name'] for s in elf.symbols if s['name'] and s['binding'] and s['index'] not in (0,helper.SHN_ABS)}
        globals_old = {s['name'] for s in before.symbols if s['name'] and s['binding'] and s['index'] not in (0,helper.SHN_ABS)}
        need(globals_now == globals_old|set(definitions), 'No-extra-global-provider-or-alias')
        a.allocations(elf,alloc)
        a.allocations(witness,alloc,True)
        a.providers(elf,receipt['new_providers'],alloc)
        a.providers(witness,receipt['new_providers'],alloc,True)
        for name in definitions:
            for obj in (elf,witness):
                s=obj.symbol(name)
                need((s['type'],s['size'],s['binding'],s['other']) == (0,0,1,0),
                     'Actual-new-private-provider-full-raw-metadata')
        a.relative(elf,alloc,addresses)
        a.anchor(elf)
        a.anchor(witness,True)
        a.code_views(elf,views,alloc,before)
        a.code_views(witness,views,alloc,before,True)
        a.ram(elf,meta['RAM_views'],alloc)
        a.fixed_layout(elf,witness,alloc,contracts)
        need(elf.und() == before.und() and len(elf.und()) == 31 and meta['RAM_views'] == baseline['modes'][mode]['RAM_views'],
             'All-31-real-UND-and-existing-RAMviews-preserved')
        for name in elf.und():
            s = elf.symbol(name)
            need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other']) == (0,0,0,0,1,0),
                 'Every-UND-default-NOTYPE0-full-identity')
        old_counter, now_counter = a.canonical(before,alloc,addresses), a.canonical(elf,alloc,addresses)
        need(sum(old_counter.values()) == 8083 and now_counter == old_counter+delta,
             'Exact-all8083-old-semantic-relocations-plus24-no-extra-cancelling-pairs')
        snapshot = a.control_snapshot(elf,alloc,addresses,before)
        runtime = checks.runtime(a,helper,elf,witness,alloc,addresses,snapshot,plan,cfg,oldalloc)
        fixed = inherited_gatt.fixed_tables(a,elf,witness,alloc,gattplan,gattproof,snapshot)
        localcert, anchor = a.ingress(elf,witness,alloc,addresses,snapshot,analysis)
        gattcert = gatt_guard(a,helper,elf,witness,alloc,snapshot,plan,cfg,gattproof,runtime,fixed)
        protected={x['PC'] for x in analysis['critical_fields']}|set(range(0xf9ec,0xfa24))|set(range(0x10630,0x1069e))
        fixedtargets=[x['target'] for table in gattplan['existing_original_VA_fixed_tables'] for x in table['entries']]
        need(len(fixedtargets)==7 and not any(x in protected for x in fixedtargets),
             'Current-seven-fixed-table-targets-do-not-bypass-inherited-read-guards')
        for certificate in (localcert,anchor,gattcert):
            certificate.update(allocation_sections=len(alloc),integrated_object_sha256=sha(elf.raw),
                               numeric_witness_sha256=sha(witness.raw),known_original_VA_fixed_targets_checked=7,
                               arbitrary_indirect_entry_excluded=False)
        certificates[mode] = dict(current_anchor_ingress=anchor,local_read_domains=localcert,
                                  conditional_gatt_ingress=gattcert)
        log = a.read(path.parent/mode/'strict-final-link.log')
        need(not(path.parent/mode/'strict-incomplete.elf').exists()
             and {x.decode() for x in re.findall(rb'undefined symbol: (\w+)',log)} == elf.und(),
             'Strict-31-UND-failure-with-no-output-ELF')
        indirect = Counter(x['kind'] for x in snapshot['indirect_transfers'])
        modes[mode] = dict(object_sha256=sha(elf.raw),numeric_witness_sha256=sha(witness.raw),
                           preservation=preservation,semantic_RELA=sum(now_counter.values()),
                           allocated_globals=len(globals_now),allocated_full_locals=sum(checks.locals_of(elf,helper.SHN_ABS).values()),
                           instruction_starts=len(snapshot['rows']),indirect_counts=dict(indirect),
                           fixed_original_VA_table=fixed,runtime=runtime,strict_no_ELF=True)
    need(modes['c'] == modes['cpp'] and certificates['c'] == certificates['cpp'],
         'C11-and-CPP17-full-artifact-metadata-and-certificates-equal')
    m = modes['c']
    counts = dict(allocation_sections=640,semantic_relocations=m['semantic_RELA'],
                  old_semantic_relocations=8083,new_semantic_relocations=24,
                  code_bytes=sum(x['bytes'] for x in alloc.values() if x['kind']=='code'),
                  RO_bytes=sum(x['bytes'] for x in alloc.values() if x['kind']=='RO'),
                  allocated_global_symbols=m['allocated_globals'],allocated_full_local_symbols=m['allocated_full_locals'],
                  known_local_computed_dispatch_sites=oldreview['counts']['known_local_computed_dispatch_sites'],
                  indirect_call_sites=m['indirect_counts']['indirect-call'],
                  indirect_tail_sites=m['indirect_counts']['non-return-indirect-jump'],
                  return_sites=m['indirect_counts']['return-via-ra'],undefined_symbols=31,
                  relative32_expressions=len(a.expressions),original_VA_fixed_entries=7,
                  new_code_bytes=318,new_instructions=109,new_private_NOTYPE_symbols=2,
                  new_RO_bytes=0,new_RAM_views=0,native_actual_negative_cases=24,canonical_contracts_closed=0)
    return dict(schema='ID2966-independent-residual-callbacks-integration-v1',passed=True,
                blocking_findings=[],receipt=dict(path=str(path),sha256=sha(a.read(path))),
                baseline_receipt=dict(path=str(basepath),sha256=prep['baseline_receipt_sha256']),
                counts=counts,modes=modes,**certificates['c'],standalone_native_review=standalone,
                inherited_verification_adapter=receipt['verification_adapter'],
                reviewed_document_hashes={n:sha(a.read(W/n)) for n in admission['documents']},
                reviewed_delivery_helper_hashes={n:sha(a.read(W/n)) for n in admission['delivery_helpers']},
                independent_helper_pins=prep['transitive_independent_helpers'],
                inputs=sorted(a.inputs.values(),key=lambda x:x['path']),
                limits=['Original canonical registration/ROM/callback ABI remains open; new private code identities do not close it.',
                        'Current-known ingress cannot exclude arbitrary callbacks, raw unrecognized pointers, aliases, IRQ ordering or resident mutation.',
                        'Existing raw seven-word table requires original VA placement; no arbitrary-relocation claim.',
                        'Numeric ELF witnesses and host checks do not prove target execution, hardware acceptance or OTA readiness.'],
                target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)


def gatt_guard(a,helper,elf,witness,alloc,snapshot,plan,cfg,proof,runtime,fixed):
    """Recheck actual current raw parser guards and all known entry categories."""
    rows = snapshot['rows']
    parser = next(x for x in proof['source_map'] if x['originalVA']==0x888c)
    protected = {x['PC'] for x in parser['instructions']}
    for view in proof['source_map']:
        for row in view['instructions']:
            need(rows[row['PC']].hex()==row['raw_hex'], 'Actual-current-GATT-protocol-source-map-preserved')
    newrows = {x['va'] for x in cfg['instructions']}
    direct = [x for x in snapshot['direct_edges'] if x['sourcePC'] in newrows and x['target'] in protected]
    need(not direct, 'New-raw-direct-edges-do-not-bypass-parser-guards')
    linear=[]
    for pc in newrows:
        raw=rows[pc];v=int.from_bytes(raw,'little')
        d,j=helper.direct(pc,len(raw),v),helper.indirect(pc,len(raw),v)
        call=d and ((d[0]==17 and (v>>7)&31!=0) or (d[0]==45 and v&0xe003==0x2001))
        if pc+len(raw) in protected and ((d is None and j is None) or (d and d[0] in (16,44)) or call or (j and j['kind']=='indirect-call')):
            linear.append(dict(sourcePC=pc,target=pc+len(raw)))
    need(not linear,'New-fallthrough-or-return-continuation-does-not-enter-parser-guards')
    need(not runtime['current_known_external_linear_entries'], 'No-new-linear-conditional-entry')
    need(not runtime['current_known_symbolic_relative_entries'], 'No-new-symbolic-relative-entry-into-callback-fragments')
    gp=[]
    for p in cfg['GP_relative_accesses']:
        raw=rows[p['originalPC']];v=int.from_bytes(raw,'little')
        need(len(raw)==4 and (v>>15)&31==3 and v&127 in (3,19,35),'New-GP-access-raw-base')
        off=helper.signed(((v>>25)<<5)|((v>>7)&31),12) if v&127==35 else helper.signed(v>>20,12)
        need(off==p['offset'] and raw.hex()==p['raw_hex'] and 0x20004000+off==p['numeric_address'],
             'New-GP-access-original-offset')
        gp.append(dict(PC=p['originalPC'],offset=off,numeric_address=p['numeric_address']))
    need(len(gp)==11,'All-eleven-new-raw-GP-accesses')
    return dict(passed=True,known_guard_bypass=[],source_proof_sha256=sha(a.read(SCOPE/'native-triage/cfg-proof.json')),
                original_protocol_proof_sha256=sha(a.read(W/'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/protocol-review/contract.json')),
                actual_parser_source_map_bytes=sum(x['bytes'] for x in proof['source_map']),
                new_direct_parser_entries=direct,new_sequential_parser_entries=linear,
                new_code_control_checks=runtime,existing_fixed_table_checks=fixed,
                new_GP_relative_sites=gp,derived_handle_stores=dict(conditional_numeric_addresses=[0x20004096,0x2000409a],
                inferred_only_under_ordinary_register_context=True,all_aliases_or_callee_side_effects_excluded=False),
                original_canonical_UND_retained=True,original_ROM_entry_or_ABI_proved=False,
                pointer_lifetime_or_mutation_invariant_proved=False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    need(args.write != args.check,'Choose-mode')
    if args.write:
        need(not(HERE/'final-audit.json').exists(),'No-writes-to-sealed-review')
    report=run()
    raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    if args.write:
        (HERE/'review.json').write_bytes(raw)
    else:
        need((HERE/'review.json').read_bytes()==raw,'Readonly-byte-exact-review')
        if (HERE/'final-audit.json').exists():
            seal=load(HERE/'final-audit.json')
            need(seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(raw),'Final-review-seal-binding')
            for member in seal['members']:
                path=(HERE/member['path']).resolve()
                need(path.is_relative_to(HERE),'Seal-member-inside-own-scope')
                data=path.read_bytes()
                need(len(data)==member['bytes'] and sha(data)==member['sha256'],'Readonly-byte-exact-sealed-member')
    print(json.dumps(dict(passed=True,readonly_byte_exact=args.check,review_sha256=sha(raw),counts=report['counts'])))


if __name__=='__main__':
    main()
