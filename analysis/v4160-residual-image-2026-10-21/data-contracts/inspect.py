"""Bounded original data-source ledger; host parsing only, never target execution."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
ROOT = W/'experiments/tsl9-v4160-startup'
FW = W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT = ROOT/'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json'
FW_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
RECEIPT_SHA = '8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
SHA = lambda b: hashlib.sha256(b).hexdigest()
SX = lambda v,n: v-(1<<n) if v&(1<<(n-1)) else v
load = lambda p: json.loads(p.read_bytes())


def functions(path, names, env):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert len(selected) == len(names)
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), 'exec'), env)
    return env


def analyze():
    image = FW.read_bytes()
    assert len(image) == 76800 and SHA(image) == FW_SHA
    assert SHA(RECEIPT.read_bytes()) == RECEIPT_SHA
    receipt = load(RECEIPT)
    assert receipt['passed'] and len(receipt['allocations']) == 638
    alloc = receipt['allocations']
    spec = load(ROOT/'evidence/gatt-ingress-integration.json')
    parser = W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py'
    assert SHA(parser.read_bytes()) == 'db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    reader = functions(parser, {'elf', 'normalized'}, {'Path': Path, 'struct': struct, 'SHA': SHA})
    decoder = W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
    assert SHA(decoder.read_bytes()) == '0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b'
    flow = functions(decoder, {'cj', 'flow'}, {'B': image, 'BASE': 0x8000, 'struct': struct, 'S': SX})['flow']
    b = lambda p,n: image[p-0x8000:p-0x8000+n]
    word = lambda p: int.from_bytes(b(p,4), 'little')
    capture = lambda a,z: dict(start=a, end_exclusive=z, bytes=z-a, file_offset=a-0x8000, sha256=SHA(b(a,z-a)))
    snapshot = load(HERE/'raw-contexts.json')
    assert snapshot['firmware_sha256'] == FW_SHA
    for context in snapshot['contexts']:
        pc = context['start']
        for row in context['instructions']:
            assert row['addr'] == pc and row['bytes'] == b(pc,row['size']).hex()
            assert row['size'] == (4 if word(pc)&3 == 3 else 2)
            pc += row['size']
        assert pc == context['start']+context['bytes_requested']
    dependencies = [
        'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-evidence.json',
        'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/local-read-proof.json',
        'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/bf88-review.json',
        'apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/materialized-review/review.json',
        'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers/review.json',
        'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/resident-review/review.json',
        'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/remaining-image-coverage.json',
    ]
    dependency_pins = {n: SHA((W/n).read_bytes()) for n in dependencies}
    assert dependency_pins[dependencies[1]] == '02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d'
    startup = next(x for x in load(W/dependencies[0])['rows'] if x['FirmwareID'] == 2966)
    assert startup['passed'] and startup['loop_template_checked']
    assert startup['initializer_model_address'] == '0x1ab60' and startup['initializer_bytes'] == 128
    assert startup['initializer_sha256'] == SHA(b(0x1ab60,128))
    critical = (0x186aa,0x186ae,0x186ba,0x186be,0x186c2,0x186c6,
                0x186ce,0x186d2,0x186d6,0x186d8,0x88ca,0x88ce,0x88d0)
    # Pin decoded operations below; raw rows remain the exact byte evidence.
    for pc in critical:
        assert any(i['addr'] == pc for c in snapshot['contexts'] for i in c['instructions'])
    hi,lo = word(0x186ba),word(0x186be)
    assert (0x186ba+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff == 0x1ab60
    assert (0x186aa+(word(0x186aa)&0xfffff000)+SX(word(0x186ae)>>20,12))&0xffffffff == 0x20004000
    assert word(0x186ce)&0x707f == 0x2003 and word(0x186d2)&0x707f == 0x2023
    assert (word(0x186ce)>>15&31,word(0x186ce)>>7&31,SX(word(0x186ce)>>20,12)) == (10,5,0)
    assert (word(0x186d2)>>15&31,word(0x186d2)>>20&31) == (11,5)
    assert b(0x186c2,4).hex()=='93850100' and b(0x186c6,4).hex()=='13860108'
    assert b(0x186d6,2).hex()=='1105' and b(0x186d8,2).hex()=='9105'
    assert flow(0x186ca)[2] == [0x186de,0x186ce] and flow(0x186da)[2] == [0x186ce,0x186de]
    assert (word(0x88d0)&0x707f, word(0x88d0)>>15&31, SX(word(0x88d0)>>20,12)) == (0x5003,14,0)
    h = int.from_bytes(b(0x88ce,2),'little')
    assert h&3 == 0 and h>>13 == 2
    assert 8+(h>>7&7) == 14 and 8+(h>>2&7) == 14
    assert ((h>>10&7)<<3 | (h>>6&1)<<2 | (h>>5&1)<<6) == 36
    initializer_pointers = []
    for offset in (12,28,36):
        value = struct.unpack('<I',b(0x1ab60+offset,4))[0]
        initializer_pointers.append(dict(initializer_offset=offset, initializer_source_VA=0x1ab60+offset, destination_GP_offset=offset, destination_RAM_VA=0x20004000+offset, original_pointer=value))
    assert [x['original_pointer'] for x in initializer_pointers] == [0x1ab38,0x1ab42,0x1ab44]
    ranges = [(0x1a088,0x1a0dc),(0x1a430,0x1a4e4),(0x1a606,0x1a680),(0x1a69c,0x1a6a4),(0x1aae8,0x1ab04),(0x1ab1c,0x1ab34),(0x1ab37,0x1ab50)]
    modes = {}
    refs = None
    for mode in ('c','cpp'):
        meta = receipt['modes'][mode]
        e = reader['elf'](meta['integrated_object'])
        witness_path = RECEIPT.parent/mode/'ADDRESS-WITNESS-ONLY.elf'
        witness = reader['elf'](witness_path)
        assert e['sha256'] == meta['integrated_sha256'] and witness['sha256'] == meta['numeric_witness_sha256']
        assert len(e['relocations']) == 8083
        for name,a in alloc.items():
            if a['kind'] != 'RAM':
                section = witness['byname'][name]
                assert section['addr'] == a['originalVA'] and section['data'] == b(a['originalVA'],a['bytes'])
        norm = lambda r: reader['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        current_refs = []
        reader_incoming = []
        for row in e['relocations']:
            target = norm(row)
            pc = alloc[row['section']]['originalVA']+row['offset']
            if row['type'] in (1,23,26,27,28) and 0x1a078 <= target < 0x1ab60:
                current_refs.append(dict(sourcePC=pc, original_target=target, relocation_type=row['type'], symbol=row['target'], addend=row['addend']))
            if row['type'] in (1,16,17,23,35,44,45) and 0x88ca <= target < 0x88d4:
                reader_incoming.append(dict(sourcePC=pc, target=target, relocation_type=row['type'], symbol=row['target'], addend=row['addend']))
        raw_incoming = []
        for name,a in alloc.items():
            if a['kind'] != 'code': continue
            pc = a['originalVA']; end = pc+a['bytes']
            while pc < end:
                n,kind,edges,call = flow(pc)
                assert pc+n <= end
                targets = ([call['target']] if call and 'target' in call else []) + (edges[:1] if kind in ('direct_jump','conditional_branch') else [])
                for target in targets:
                    if 0x88ca <= target < 0x88d4: raw_incoming.append(dict(sourcePC=pc,target=target,flow=kind))
                pc += n
        assert not any(x['target'] in (0x88ce,0x88d0) for x in reader_incoming+raw_incoming)
        modes[mode] = dict(object_sha256=e['sha256'], witness_sha256=witness['sha256'], allocated_sections=len(alloc), semantic_RELA_count=len(e['relocations']), actual_canonical_UND_count=len([s for s in e['symbols'] if s['name'] and s['index']==0]), known_raw_control_reader_incoming=raw_incoming, known_relocation_reader_incoming=reader_incoming, known_direct_entry_bypassing_GP36_load=[], arbitrary_indirect_entry_and_aliases_proved=False)
        if refs is None: refs=current_refs
        else: assert refs == current_refs
    assert modes['c']['object_sha256'] == modes['cpp']['object_sha256']
    coverage = load(W/dependencies[-1])
    source_map=[]
    for start,end in ranges:
        overlaps=[dict(section=n,originalVA=a['originalVA'],bytes=a['bytes'],kind=a['kind']) for n,a in alloc.items() if a['kind']!='RAM' and a['originalVA']<end and start<a['originalVA']+a['bytes']]
        assert overlaps == []
        source_map.append(dict(**capture(start,end), current_allocated_overlap=overlaps, exact_remaining_image_gap=any(g['start']==start and g['end_exclusive']==end for g in coverage['gaps']), direct_materializations=[x for x in refs if start<=x['original_target']<end]))
    prior_domains = load(W/dependencies[1])
    bf88 = load(W/dependencies[2])
    assert bf88['local_state']['read_PC']==0xee86 and bf88['local_state']['read_width']==2
    assert [(x['address'],x['limit']) for x in bf88['known_setters']]==[(0x1a430,17),(0x1a454,17),(0x1a478,53)]
    literal = load(W/dependencies[4])
    domain_638 = literal['derived_pointer_1a638']
    assert domain_638['base']==0x1a638 and domain_638['sampled_U8_read_PC']==0x12046
    opaque_arguments=[]
    for x in literal['literal_ledger']:
        if not 0x1a606<=x['target']<0x1a680:continue
        assert b(x['HI_PC'],8).hex()==x['raw_hex']
        assert not x['local_read_width_proved'] and not x['callee_read_extent_closed']
        opaque_arguments.append({k:x[k]for k in ['HI_PC','LOW_PC','target','call_PC','observed_a2_register_value','actual_local_literal_dereference_PC','local_read_width_proved','callee_read_extent_closed']})
    assert len(opaque_arguments)==8
    ledger = [
        dict(region_start=0x1a088,region_end=0x1a0dc,status='mixed unclosed local lookup and opaque ROM argument',local_reader_PC=0xcf5a,width=1,base=0x1a078,full_local_offsets_inclusive=[0,4095],required_end_exclusive=0x1b078,missing_image_bytes=1144,secondary_consumer=dict(materialization_PC=0xd2cc,call_PC=0xd2d4,nominal_slot=0x4004c,source_argument=0x1a0d8,numeric_a2=3,local_source_read_proved=False),minimal_new_complete_domain=None,canonical_closed=False),
        dict(region_start=0x1a430,region_end=0x1a4e4,status='mutable-pointer/limit snapshot; lifetime and alias invariant open',reader_PC=0xee86,width=2,guard_PC=0xee54,guard='sampled_u16_counter < sampled_u16_limit',max_unconstrained_reading_counter=65534,conditional_source_spans=[dict(**capture(a,a+2*count),observed_setter_limit=count,conditions=['pointer equals this selected original base','pointer and limit remain coherent until read','no alias/IRQ/resident mutation invalidates selected pair'])for a,count in [(0x1a430,17),(0x1a454,17),(0x1a478,53)]],opaque_alias=dict(site=0xf0c4,slot=0x40048,a0=0x2000bf84,a1=0,a2=12,memory_effect_proved=False),global_extent_proved=False,canonical_closed=False),
        dict(region_start=0x1a606,region_end=0x1a680,status='eight opaque resident pointer arguments; no local source read extent',new_literal_canonicals=[0x1a608,0x1a614,0x1a61c,0x1a628,0x1a62c,0x1a638,0x1a668,0x1a674],source_bound_prior_consumer_arguments=opaque_arguments,derived_pointer=dict(base=0x1a638,RAM_LBU_PC=0x12046,formula='base+6*(2*i+fresh_u8)',first_iteration_max_pointer=0x1ac32,conditional_i0_to3_max_pointer=0x1ac56,subsequent_iteration_condition='opaque callees return and preserve original expected loop context',actual_source_read_width_proved=False,numeric_a2_6_is_not_read_extent=True),minimal_new_complete_domain=None,canonical_closed=False),
        dict(region_start=0x1a69c,region_end=0x1a6a4,status='opaque ROM argument',materialization_PC=0x131aa,call_PC=0x131b4,nominal_slot=0x4004c,source_argument=0x1a69c,numeric_a2=4,local_source_read_proved=False,minimal_new_complete_domain=None,canonical_closed=False),
        dict(region_start=0x1aae8,region_end=0x1ab04,status='unclosed first-sample local lookup',base=0x1aae8,reader_PC=0x17844,width=4,index_read_PC=0x17832,index_domain_inclusive=[0,255],required_bytes=1024,available_image_bytes=280,missing_image_bytes=744,later_mod7_is_not_first_read_guard=True,conditional_prefix_source_span=capture(0x1aae8,0x1ab04),prefix_condition='first sampled U8 index is0..6; not a proved lifetime invariant',canonical_closed=False),
        dict(region_start=0x1ab1c,region_end=0x1ab34,status='opaque ROM argument',materialization_PC=0x199fc,call_PC=0x19a04,nominal_slot=0x4003c,source_argument=0x1ab1c,numeric_a2=21,local_source_read_proved=False,minimal_new_complete_domain=None,canonical_closed=False),
        dict(region_start=0x1ab37,region_end=0x1ab50,status='initializer-derived local LHU plus opaque attribute values and unclosed indexed lookup',initializer_pointers=initializer_pointers,exact_conditional_reader=dict(**capture(0x1ab44,0x1ab46),GP_base=0x20004000,GP_pointer_field=36,pointer_load_PC=0x88ce,data_read_PC=0x88d0,width=2,conditions=['execution follows the represented88CA→88CE→88D0 path','GP has modeled initialized value','GP+36 still equals the initializer pointer1AB44','pointer read is valid; no interfering mutation'],initial_u16_value=struct.unpack('<H',b(0x1ab44,2))[0],whole_original_C_object_proved=False,physical_hardware_proved=False),other_initializer_values=[dict(address=0x1ab38,GP_value_pointer_offset=12,local_byte_reader_proved=False),dict(address=0x1ab42,GP_value_pointer_offset=28,local_byte_reader_proved=False)],registration=dict(site=0x8fcc,nominal_slot=0x40130,a0='GP',a1=4,a2=16,callback_record=0x19dfc,raw_argument_values_not_resident_ABI_or_read_extent=True),indexed_lookup=dict(base=0x1ab48,reader_PC=0xa158,width=2,fresh_index_PC=0xa146,full_offsets_inclusive=[0,511],available_image_bytes=184,missing_image_bytes=328),canonical_closed=False),
    ]
    return dict(schema='ID2966-residual-data-source-domains-v1',passed=True,blocking_findings=[],source_firmware=dict(path=str(FW),sha256=FW_SHA,analysis_base=0x8000,bytes=len(image)),current_receipt=dict(path=str(RECEIPT),sha256=RECEIPT_SHA),source_map=source_map,read_domain_ledger=ledger,current_materializations=refs,current_modes=modes,initializer=dict(source=capture(0x1ab60,0x1abe0),destination_start=0x20004000,destination_end=0x20004080,source_pair_PCs=[0x186ba,0x186be],copy_load_PC=0x186ce,copy_store_PC=0x186d2,copy_width=4,pointer_fields=initializer_pointers,physical_reset_execution_proved=False),minimum_implementation_proposal=dict(kind='conditional source storage only, not canonical closure',new_source_span=capture(0x1ab44,0x1ab46),new_physical_bytes=2,new_expected_canonical_closures=0,keep_all31canonical_UND=True,original_VA_or_true_pointer_relocation_contract_required=True,consumers_require_explicit_live_pointer_and_unknown_alias_contract=True,other_174B_pointer_tables_require_the_stated_coherence_conditions_not_proved_global=True),prior_evidence_hashes=dependency_pins,transitive_reader_hashes={str(parser.relative_to(W)):SHA(parser.read_bytes()),str(decoder.relative_to(W)):SHA(decoder.read_bytes())},raw_snapshot_sha256=SHA((HERE/'raw-contexts.json').read_bytes()),limits=['No original target, emulation, network, hardware or flash operation was performed.','All modeled addresses are source-image coordinates, not physical installed memory evidence.','A raw pointer or an opaque callee numeric length argument does not prove its read extent or original C object.','Known captured direct/relocation incoming references were scanned for88CA..88D4; arbitrary indirect entries, resident effects, aliases and IRQ ordering remain unknown.','Prior proofs are reused only for their source-bound local domains; they are not promoted to a whole-current-image global guard.','No native source, ROOT, D, old seal or canonical provider was changed.'],target_executed=False,emulation=False,network=False,hardware=False,native_provider_generated=False,canonical_contracts_closed=False)


def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
    expected=(json.dumps(analyze(),sort_keys=True,indent=2)+'\n').encode();target=HERE/'read-domain-ledger.json'
    if a.write:
        assert not(HERE/'final-audit.json').exists();target.write_bytes(expected)
    else:
        assert target.read_bytes()==expected,'ledger is not byte-exact'
        if(HERE/'final-audit.json').exists():
            s=load(HERE/'final-audit.json');assert s['passed']and s['sealed']and s['review_sha256']==SHA(target.read_bytes())
            for x in s['members']:
                q=HERE/x['path'];assert q.stat().st_size==x['bytes']and SHA(q.read_bytes())==x['sha256']
    print(json.dumps(dict(passed=True,byte_exact=a.check,ledger_sha256=SHA(target.read_bytes()),new_candidate_bytes=2,canonical_contracts_closed=False)))


if __name__=='__main__':main()
