"""Finite local provider-carrier audit; no target, network, build or disk scan."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import struct

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
ARCHIVE=W/'exports/TSL-firmware-options-22-BINs-2026-10-20'
HARDWARE=W/'apk-analysis/tsl9-function-hardware/hardware'
ROOT=W/'experiments/tsl9-v4160-startup'
CURRENT=ROOT/'build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
CURRENT_SHA='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(p.read_bytes())
sx=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
encode=lambda r:(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()


def jal(word,rd):
    assert word&127==0x6f and word>>7&31==rd
    return sx(((word>>31&1)<<20)|((word>>12&255)<<12)|((word>>20&1)<<11)|((word>>21&1023)<<1),21)


def inspect_image(raw,row):
    word=lambda off:struct.unpack_from('<I',raw,off)[0]
    entry=jal(word(0),0)
    assert 0<=entry and entry+146<=len(raw)
    assert raw[entry+138:entry+146]==bytes.fromhex('7300203073002030')
    vector=word(0x40);stub_file_offset=entry+142
    base=vector-stub_file_offset
    assert base==word(0x38) and base in(0x1000,0x8000)
    def pair(offset,rd):
        h,l=word(entry+offset),word(entry+offset+4)
        assert(h&127,h>>7&31,l&0x707f,l>>7&31,l>>15&31)==(0x17,rd,0x13,rd,rd)
        return(base+entry+offset+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff
    gp,sp,initializer,mtvec=pair(0,3),pair(8,2),pair(16,10),pair(102,5)
    assert gp==0x20004000 and sp==0x20010000 and mtvec==base+0x38
    assert base<=initializer<base+len(raw)
    jump_pc=base+entry+134;target=(jump_pc+jal(word(entry+134),0))&0xffffffff
    assert target==0x40000
    assert(row['sha256'],row['bytes'],row['entry_file_offset'],int(row['base_from_vector_stub'],16),int(row['header_word38'],16))==(digest(raw),len(raw),entry,base,base)
    assert row['passed']and row['loop_template_checked']and row['reset_sha256']==digest(raw[entry:entry+138])
    markers=[dict(file_offset=m.start(),analysis_VA=base+m.start(),text=m.group().decode('ascii'))for m in re.finditer(rb'CH32V20x_BLE_LIB_V[0-9.]+',raw)]
    return dict(kind='BOOT'if base==0x1000 else'Runtime',bytes=len(raw),analysis_base=base,analysis_end_exclusive=base+len(raw),coverage_is_physical_memory_proof=False,base_evidence=dict(first_JAL_x0_file_offset=0,first_JAL_x0_raw=raw[:4].hex(),startup_file_offset=entry,header_word38=word(0x38),vector_word40=vector,vector_target_stub_file_offset=stub_file_offset,vector_minus_stub=base,stub_raw=raw[entry+138:entry+146].hex(),gp_pair_originalVA=base+entry,gp=gp,sp_pair_originalVA=base+entry+8,sp=sp,mtvec_base=mtvec,initializer_originalVA=initializer),startup=dict(originalVA=base+entry,bytes=138,sha256=digest(raw[entry:entry+138]),terminal_jump_PC=jump_pc,terminal_jump_file_offset=entry+134,terminal_jump_raw=raw[entry+134:entry+138].hex(),terminal_jump_target=target,target_is_external_to_this_carrier=not base<=target<base+len(raw)),identified_segment_at40000=False,identified_function_table_provider_at40034=False,embedded_library_name_markers=markers,markers_prove_resident_implementation_version=False)


def analyze():
    catalog_path=ARCHIVE/'catalog.json';catalog=load(catalog_path)
    startup_path=W/'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-evidence.json';startup=load(startup_path)
    known={x['FirmwareID']:x for x in startup['rows']}
    actual=sorted((ARCHIVE/'BINs').iterdir());assert all(p.is_file()for p in actual)
    assert len(actual)==catalog['decoded_BIN_count']==len(catalog['images'])==22
    expected_files=[];images=[]
    for image in sorted(catalog['images'],key=lambda x:x['FirmwareID']):
        selected=[x for name,x in image['files'].items()if name.endswith('-decoded.bin')];assert len(selected)==1
        info=selected[0];p=(ARCHIVE/info['path']).resolve();assert p.parent==(ARCHIVE/'BINs').resolve()
        raw=p.read_bytes();assert len(raw)==info['bytes']and digest(raw)==info['sha256']
        expected_files.append(p)
        images.append(dict(FirmwareID=image['FirmwareID'],server_label=image['server_version_label'],label_is_mapping_or_hardware_proof=False,path=str(p.relative_to(W)),sha256=sha(p),**inspect_image(raw,known[image['FirmwareID']])))
    assert set(expected_files)==set(p.resolve()for p in actual)
    boots=[x for x in images if x['kind']=='BOOT'];apps=[x for x in images if x['kind']=='Runtime']
    assert len(boots)==4 and len(apps)==18 and all(x['bytes']==12288 for x in boots)
    assert sum(x['bytes']for x in images)==catalog['total_decoded_bytes']==1433600
    assert {x['analysis_end_exclusive']for x in apps}=={0x1ac00,0x1b000}
    header_path=HARDWARE/'wchble_rom.h';manifest_path=HARDWARE/'official-source-manifest.json';manifest=load(manifest_path)
    # Keep original bytes/hash; only ASCII version/address identifiers are used.
    header=header_path.read_bytes().decode('latin-1');lines=[x.rstrip('\r')for x in header.split('\n')]
    source=next(x for x in manifest if x.get('filename')=='wchble_rom.h')
    assert sha(header_path)==source['sha256']=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e'
    selected_lines={str(i+1):text for i,text in enumerate(lines)if i+1 in set(range(1,18))|{154,2713,2714,2715,2716,2717,2719,2720,2721,2723,2724,2725,2726}}
    assert '#define LIB_FLASH_BASE_ADDRESSS   0x00040000'in header and '#define FUNCITON_BASE_ADDRESSS    (LIB_FLASH_BASE_ADDRESSS+0x34)'in header
    assert lines[2713]=='#define LIB_FLASH_BASE_ADDRESSS   0x00040000'
    assert lines[2720]=='#define FUNCITON_BASE_ADDRESSS    (LIB_FLASH_BASE_ADDRESSS+0x34)'
    candidates=[]
    # Deliberately exact, nonrecursive directories, not a whole-machine search.
    inventory=[]
    for folder in(ARCHIVE/'BINs',HARDWARE):
        entries=[]
        for p in sorted(folder.iterdir()):
            if not p.is_file():continue
            entries.append(dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p)))
            if folder==HARDWARE and p.suffix.lower()in('.a','.lib','.hex','.elf','.o','.bin','.so','.dll'):
                candidates.append(str(p.relative_to(W)))
        inventory.append(dict(directory=str(folder.relative_to(W)),recursive=False,files=entries))
    assert candidates==[]
    assert sha(CURRENT)==CURRENT_SHA
    current=load(CURRENT);spec_path=ROOT/'evidence/residual-callbacks-integration.json';spec=load(spec_path)
    assert current['passed']and spec['expected_undefined_symbols']['__tsl9v4160_rom_entry']==0x40000
    assert len(current['allocations'])==640 and sum(v==0x40000 for v in spec['expected_undefined_symbols'].values())==1
    parser=W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py'
    assert sha(parser)=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    env={'Path':Path,'struct':struct,'SHA':digest};tree=ast.parse(parser.read_text(encoding='utf-8'));exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(parser),'exec'),env)
    modes={}
    for mode in('c','cpp'):
        meta=current['modes'][mode];e=env['elf'](meta['integrated_object']);assert e['sha256']==meta['integrated_sha256']
        actual_undefined=[s for s in e['symbols']if s['name']and s['index']==0]
        assert len(e['relocations'])==8107 and len(actual_undefined)==31
        symbol=e['symbol']['__tsl9v4160_rom_entry'];assert(symbol['index'],symbol['type'],symbol['size'],symbol['value'])==(0,0,0,0)
        refs=[dict(sourcePC=current['allocations'][r['section']]['originalVA']+r['offset'],relocation=r)for r in e['relocations']if r['target']=='__tsl9v4160_rom_entry']
        assert len(refs)==1 and refs[0]['sourcePC']==0x18730
        assert not any(a['originalVA']<=0x40000<a['originalVA']+a['bytes']for a in current['allocations'].values())
        modes[mode]=dict(object_sha256=e['sha256'],allocated_sections=640,semantic_RELA_count=8107,actual_named_UND_count=31,canonical_symbol=symbol,direct_references=refs,allocated_provider_at40000=False,strict_link_rejected=meta['strict_rejected'])
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
    return dict(schema='ID2966-bounded-platform-provider-carriers-v1',passed=True,blocking_findings=[],provider_dependency_closed=False,source_scope=dict(archive=str(ARCHIVE.relative_to(W)),catalog_sha256=sha(catalog_path),startup_evidence_sha256=sha(startup_path),current_receipt=dict(path=str(CURRENT),sha256=CURRENT_SHA),current_spec_sha256=sha(spec_path),inventory_is_whole_machine_absence_proof=False,PE_APK_resource_scan_repeated=False),images=images,counts=dict(decoded_images=len(images),BOOT=len(boots),Runtime=len(apps),total_source_bytes=sum(x['bytes']for x in images),all_reset_jumps_to40000=True,known_carriers_covering40000=0,known_carriers_covering40034=0,BOOT_window=[0x1000,0x4000],runtime_windows=[[0x8000,0x1ac00],[0x8000,0x1b000]]),current_native=modes,candidate_header=dict(path=str(header_path.relative_to(W)),sha256=sha(header_path),source_manifest_sha256=sha(manifest_path),source_url=source['source_url'],repository_commit=source['repository_commit'],version='V1.40',date='2024/01/02',documented_default_library_base=0x40000,documented_mesh_library_base=0x4e000,documented_function_table_base=0x40034,documented_UUID_base=0x40008,documented_RAM_base=0x20000000,documented_RAM_max_size=0x4000,source_lines=selected_lines,candidate_only=True,resident_bytes_or_ABI_identity_proved=False,header_comment_CODE_range=[0x40000,0x70000],LIB_FLASH_MAX_SIZE_constant=0x40000,range_comment_and_max_constant_are_not_an_actual_segment_manifest=True),bounded_inventory=inventory,actual_library_artifact_candidates_in_hardware_directory=candidates,dependency_classes=dict(source_missing='No identified loadable provider/function-table segment at40000/40034 in the22 mapped images; no .a/.hex/.lib/ELF/object provider in the explicitly inventoried hardware directory.',ABI_unknown='HeaderV1.40 and embedded application V1.3 labels are not proof of the actual resident version, slot contents or original call/callback/IRQ ABI.',hardware_unknown='Analysis load bases, the symbolic rom_entry name and candidate header do not prove immutable mask ROM, installed Flash, chip SKU, board, physical memory map or resident acceptance.'),real_closure_path=[dict(step=1,requirement='Obtain a legitimately available same-target resident artifact or explicitly authorized device readback with immutable provenance and real mapped segments. A real official compatible library may be an alternative only after compatibility is proved.',satisfied_by_current_inputs=False),dict(step=2,requirement='Verify actual bytes at entry40000, UUID40008, table40034 and every used slot; resolve table targets to real executable providers/true imports and validate startup, GP/SP, lowRAM, callback/IRQ and version requirements.',satisfied_by_current_inputs=False),dict(step=3,requirement='Integrate actual providers/segments without overlap or numeric ABS/stubs, preserve canonical/semantic relocation checks and prove the linker/address plan. Runtime-only output may intentionally depend on a resident, but that dependency must be explicit and validated.',satisfied_by_current_inputs=False),dict(step=4,requirement='Physical installed compatibility and recovery/OTA acceptance need their separate authorized hardware evidence; host models and source-byte coverage do not establish it.',satisfied_by_current_inputs=False)],limits=['Bases are independently cross-checked from original firstJAL, two MRET stubs, vector40 minus actual stub offset, header38 and GP/SP/MTVEC pairs; file length is used only after this mapping evidence.','The22 files are flat decoded update carriers. No extra segment with a40000 load address is identified; arbitrary hidden/encoded undocumented contents are not claimed exhaustively searched.','Embedded BLE library labels are application bytes and do not prove that resident implementation is present or version matched.','The bounded no-library inventory applies only to the two explicit immediate directories. No entire-volume/.cache/repository search, new resource scan, package download or network call occurred.','No cross-version firmware is repurposed as a platform implementation. No fake provider, target execution/emulation, hardware access, ROOT/D/oldseal modification or BIN generation occurred.'],target_executed=False,emulation=False,network=False,hardware=False,ROOT_modified=False,D_modified=False,fake_provider_generated=False,native_BIN=False,OTA_ready=False)


def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();expected=encode(analyze());target=HERE/'provider-carriers.json'
    if a.write:
        assert not(HERE/'final-audit.json').exists();target.write_bytes(expected)
    else:
        assert target.read_bytes()==expected,'report is not byte-exact'
        if(HERE/'final-audit.json').exists():
            s=load(HERE/'final-audit.json');assert s['passed']and s['sealed']and s['review_sha256']==sha(target)
            for x in s['members']:
                q=HERE/x['path'];assert q.stat().st_size==x['bytes']and sha(q)==x['sha256']
    print(json.dumps(dict(passed=True,byte_exact=a.check,report_sha256=sha(target),images=22,BOOT=4,known_provider_at40000=False,dependency_closed=False)))


if __name__=='__main__':main()
