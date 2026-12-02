"""Inspect source/layout and existing artifacts only. Never emits an image."""
import argparse,collections,hashlib,json,re,runpy,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
RECEIPT_SHA='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
READER_SHA='735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FW_SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def encoded(j):return (json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
def relative(p):return Path(p).resolve().relative_to(W).as_posix()
def sx(x,b):return x-(1<<b) if x&(1<<(b-1)) else x
def jal(word,pc):
    assert word&127==0x6f
    imm=(((word>>31)&1)<<20)|(((word>>21)&1023)<<1)|(((word>>20)&1)<<11)|(((word>>12)&255)<<12)
    return pc+sx(imm,21)
def startup_view(raw,base):
    u=lambda offset:struct.unpack_from('<I',raw,offset)[0]
    reset=jal(u(0),base);start=reset-base;vector=u(0x40)
    assert u(0x38)==base and raw[vector-base:vector-base+4]==bytes.fromhex('73002030')
    def pair(pc):
        hi=u(pc-base);low=u(pc-base+4)
        assert hi&127==0x17 and low&127==0x13 and (low>>12)&7==0 and (hi>>7)&31==(low>>7)&31==(low>>15)&31
        return (pc+sx(hi&0xfffff000,32)+sx(low>>20,12))&0xffffffff
    gp=pair(reset);sp=pair(reset+8);initializer=pair(reset+16)
    assert gp==0x20004000 and sp==0x20010000
    def addi_gp(pc,rd):
        word=u(pc-base)
        assert word&127==0x13 and (word>>12)&7==0 and (word>>7)&31==rd and (word>>15)&31==3
        return (gp+sx(word>>20,12))&0xffffffff
    copy_start=addi_gp(reset+24,11);copy_end=addi_gp(reset+28,12)
    zero_start=addi_gp(reset+52,10);zero_end=pair(reset+56)
    mtvec_base=pair(reset+102);ori=u(reset+110-base)
    assert ori&127==0x13 and (ori>>12)&7==6 and (ori>>7)&31==(ori>>15)&31==5
    mtvec=mtvec_base|(ori>>20)
    assert mtvec_base==base+0x38
    mtvec_csr=u(reset+114-base)
    assert mtvec_csr&127==0x73 and mtvec_csr>>20==0x305 and (mtvec_csr>>12)&7==1
    mepc=pair(vector-20);mepc_csr=u(vector-base-12)
    assert mepc_csr&127==0x73 and mepc_csr>>20==0x341 and (mepc_csr>>12)&7==1
    assert jal(u(vector-base-8),vector-8)==0x40000
    return dict(source_bytes=len(raw),source_sha256=sha(raw),analysis_base=base,end_exclusive=base+len(raw),
                entry_instruction_hex=raw[:4].hex(),entry_JAL_target=reset,header_base_word=u(0x38),
                vector_word_at_0x40=vector,vector_target_is_MRET=True,header0_0x44_hex=raw[:0x44].hex(),
                reset_start=reset,reset_end_exclusive=vector-4,reset_source_sha256=sha(raw[start:vector-base-4]),
                GP=gp,SP=sp,initializer_source=initializer,initializer_copy_destination_start=copy_start,
                initializer_copy_destination_end_exclusive=copy_end,initializer_copy_bytes=copy_end-copy_start,
                startup_zero_start=zero_start,startup_zero_end_exclusive=zero_end,
                MTVEC_base=mtvec_base,MTVEC_written_value=mtvec,MEPC_written_value=mepc,
                clock_call_PC=vector-24,clock_call_target=jal(u(vector-base-24),vector-24),
                ROM_handoff_PC=vector-8,ROM_handoff_target=0x40000,
                physical_installation_or_pairing_proved=False)
def headers(e):
    raw=e['raw'];offset=struct.unpack_from('<I',raw,28)[0];ents,num=struct.unpack_from('<HH',raw,42)
    assert ents==32 and offset+ents*num<=len(raw)
    out=[]
    for index in range(num):
        t,o,v,p,fs,ms,fl,al=struct.unpack_from('<8I',raw,offset+index*ents)
        assert o+fs<=len(raw)
        out.append(dict(index=index,type=t,offset=o,VMA=v,LMA=p,file_bytes=fs,memory_bytes=ms,flags=fl,alignment=al))
    return out
def derive():
    assert sha(RECEIPT.read_bytes())==RECEIPT_SHA and sha(READER.read_bytes())==READER_SHA
    j=load(RECEIPT);assert j['passed'] and len(j['allocations'])==651
    raw=FW.read_bytes();assert len(raw)==76800 and sha(raw)==FW_SHA
    metadata=runpy.run_path(str(READER),run_name='sealed_ELF_parser_only')
    pins={relative(ROOT/n):h for n,h in j['source_files'].items()}
    for n,h in j['source_files'].items():assert sha((ROOT/n).read_bytes())==h
    sources={'ID2966_runtime':dict(path=relative(FW),**startup_view(raw,0x8000))}
    assert sources['ID2966_runtime']['initializer_source']==0x1AB60
    assert sources['ID2966_runtime']['initializer_copy_destination_start']==0x20004000
    assert sources['ID2966_runtime']['initializer_copy_destination_end_exclusive']==0x20004080
    assert sources['ID2966_runtime']['startup_zero_end_exclusive']==0x2000C958
    assert sources['ID2966_runtime']['MTVEC_written_value']==0x803B and sources['ID2966_runtime']['MEPC_written_value']==0x9008
    for label,name,base,digest in [
        ('retained_API_BOOT','TSL9-boot-api-payload.bin',0x1000,'650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'),
        ('retained_other_runtime','TSL9-runtime-api-payload.bin',0x8000,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')]:
        p=W/'apk-analysis/tsl9-server-current'/name;b=p.read_bytes();assert sha(b)==digest
        sources[label]=dict(path=relative(p),**startup_view(b,base))
    reset_snapshot=W/'apk-analysis/tsl9-v4160-residual-image-2026-10-21/data-contracts/raw-contexts.json'
    snap=load(reset_snapshot);context=next(c for c in snap['contexts'] if c['name']=='reset_186aa')
    assert context['start']==0x186AA and context['bytes_requested']==138
    cursor=0x186AA
    for op in context['instructions']:
        assert op['addr']==cursor and bytes.fromhex(op['bytes'])==raw[cursor-0x8000:cursor-0x8000+op['size']]
        cursor+=op['size']
    assert cursor==0x18734
    coverage={}
    for name,a in j['allocations'].items():
        if a['kind']=='RAM':continue
        assert 0x8000<=a['originalVA']<a['originalVA']+a['bytes']<=0x1AC00
        for address in range(a['originalVA'],a['originalVA']+a['bytes']):
            assert address not in coverage;coverage[address]=name
    gaps=[]
    for address in range(0x8000,0x1AC00):
        if address not in coverage:
            if gaps and address==gaps[-1][1]:gaps[-1][1]+=1
            else:gaps.append([address,address+1])
    assert len(coverage)==74726 and len(gaps)==31 and sum(b-a for a,b in gaps)==2074
    modes={};first_gap_rows=None
    for mode in ('c','cpp'):
        row=j['modes'][mode];obj_path=Path(row['integrated_object']);wit_path=obj_path.parent/'ADDRESS-WITNESS-ONLY.elf'
        assert sha(obj_path.read_bytes())==row['integrated_sha256'] and sha(wit_path.read_bytes())==row['numeric_witness_sha256']
        obj=metadata['elf'](obj_path);wit=metadata['elf'](wit_path)
        assert obj['kind']==1 and wit['kind']==2 and len(obj['relas'])==8107 and len(metadata['und'](obj))==23
        assert struct.unpack_from('<I',wit['raw'],24)[0]==0x8000
        ph=headers(wit);loads=[p for p in ph if p['type']==1 and p['file_bytes']]
        assert all(p['VMA']==p['LMA'] for p in loads)
        def loaded_byte(address):
            matches=[p for p in loads if p['LMA']<=address<p['LMA']+p['file_bytes']]
            assert len(matches)<=1
            return None if not matches else wit['raw'][matches[0]['offset']+address-matches[0]['LMA']]
        gap_rows=[];padding=[]
        for start,end in gaps:
            original=raw[start-0x8000:end-0x8000]
            mapped=[(a,loaded_byte(a)) for a in range(start,end) if loaded_byte(a) is not None]
            values=bytes(v for a,v in mapped);padding.extend(values)
            mismatch=[a for a,v in mapped if v!=raw[a-0x8000]]
            gap_rows.append(dict(start=start,end_exclusive=end,bytes=end-start,source_file_offset=start-0x8000,
                                 original_sha256=sha(original),original_zero_bytes=original.count(0),original_FF_bytes=original.count(255),
                                 PT_LOAD_backed_bytes=len(mapped),PT_LOAD_uncovered_bytes=end-start-len(mapped),
                                 PT_LOAD_gap_bytes_sha256=sha(values),PT_LOAD_gap_value_counts=dict(collections.Counter(values)),
                                 original_vs_PT_LOAD_mismatch_bytes=len(mismatch),first_mismatch_VA=mismatch[0] if mismatch else None,
                                 hypothetical_zero_fill_mismatch_bytes=sum(v!=0 for v in original),
                                 hypothetical_FF_fill_mismatch_bytes=sum(v!=255 for v in original),semantic_inertness_proved=False))
        assert len(padding)==1988 and set(padding)=={0}
        assert sum(r['original_vs_PT_LOAD_mismatch_bytes'] for r in gap_rows)==1782
        assert sum(r['PT_LOAD_uncovered_bytes'] for r in gap_rows)==86
        if first_gap_rows is not None:assert gap_rows==first_gap_rows
        first_gap_rows=gap_rows
        partial=[]
        for name,a in j['allocations'].items():
            sec=wit['byname'][name]
            assert sec['address']==a['originalVA'] and sec['size']==a['bytes']
            if a['kind']=='RAM':assert sec['type']==8;continue
            wanted=raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
            assert sec['data']==wanted
            before=obj['byname'][name]['data'];n=sum(x!=y for x,y in zip(before,wanted))
            if n:partial.append(dict(section=name,originalVA=a['originalVA'],bytes=a['bytes'],before_link_mismatch_bytes=n,flags=obj['byname'][name]['flags']))
        assert len(partial)==15 and sum(p['before_link_mismatch_bytes'] for p in partial)==2155
        unknowns=[]
        for name in sorted(metadata['und'](obj)):
            actual=metadata['named'](obj,name);numeric=metadata['named'](wit,name)
            assert actual['section']==0 and numeric['section']==0xfff1
            owners=[n for n,a in j['allocations'].items() if a['originalVA']<=numeric['value']<a['originalVA']+a['bytes']]
            unknowns.append(dict(name=name,partial_type=actual['type'],partial_size=actual['size'],witness_value=numeric['value'],witness_is_ABS=True,
                                 admitted_storage_at_numeric_address=owners,canonical_contract_provided=False))
        assert metadata['named'](wit,'__tsl9v4160_rom_entry')['value']==0x40000 and 0x40000 not in coverage
        strict_log=(obj_path.parent/'strict-final-link.log').read_bytes()
        assert not (obj_path.parent/'strict-incomplete.elf').exists()
        assert set(re.findall(rb'undefined symbol: (\w+)',strict_log))=={n.encode() for n in metadata['und'](obj)}
        modes[mode]=dict(partial_object_sha256=row['integrated_sha256'],numeric_witness_sha256=row['numeric_witness_sha256'],
                         partial_ELF_type=1,numeric_witness_ELF_type=2,witness_entry=0x8000,program_headers=ph,
                         flash_filebacked_PT_LOAD_bytes=sum(p['file_bytes'] for p in loads),
                         flash_filebacked_bounding_start=min(p['LMA'] for p in loads),
                         flash_filebacked_bounding_end=max(p['LMA']+p['file_bytes'] for p in loads),
                         unresolved_numeric_address_storage_counts={
                             'inside_admitted_code':sum(bool(x['admitted_storage_at_numeric_address']) and j['allocations'][x['admitted_storage_at_numeric_address'][0]]['kind']=='code' for x in unknowns),
                             'inside_admitted_RO':sum(bool(x['admitted_storage_at_numeric_address']) and j['allocations'][x['admitted_storage_at_numeric_address'][0]]['kind']=='RO' for x in unknowns),
                             'not_in_admitted_storage':sum(not x['admitted_storage_at_numeric_address'] for x in unknowns)},
                         unknown_contracts=unknowns,partial_sections_different_before_relocation=partial,
                         strict_executable_exists=False,strict_rejected_undefined_count=23)
    assert modes['c']['numeric_witness_sha256']==modes['cpp']['numeric_witness_sha256']
    init=wit['byname']['.rodata.tsl9v4160.initializer'];assert init['address']==0x1AB60 and init['size']==128
    ptrs=[]
    for off in (12,28,36):
        pointer=struct.unpack_from('<I',init['data'],off)[0]
        ptrs.append(dict(initializer_offset=off,GP_destination=0x20004000+off,pointer_value=pointer,
                         target_in_admitted_source=pointer in coverage,target_inside_PT_LOAD=loaded_byte(pointer) is not None,
                         source_target_U16=struct.unpack_from('<H',raw,pointer-0x8000)[0],
                         witness_PT_LOAD_target_U16=int.from_bytes(bytes([loaded_byte(pointer),loaded_byte(pointer+1)]),'little')))
    assert [p['pointer_value'] for p in ptrs]==[0x1AB38,0x1AB42,0x1AB44] and all(not p['target_in_admitted_source'] for p in ptrs)
    return dict(schema='ID2966-native-image-layout-review-v1',passed=True,blocking_findings=[],
                receipt=relative(RECEIPT),receipt_sha256=RECEIPT_SHA,source_files=pins,
                ELF_reader=dict(path=relative(READER),sha256=READER_SHA),
                original_sources=sources,startup_snapshot=dict(path=relative(reset_snapshot),sha256=sha(reset_snapshot.read_bytes())),
                source_sections_bytes=74726,original_runtime_bytes=76800,unrepresented_gap_count=31,unrepresented_gap_bytes=2074,
                gaps=first_gap_rows,modes=modes,
                initializer=dict(flash_source_VMA=0x1AB60,flash_source_LMA=0x1AB60,bytes=128,destination_start=0x20004000,destination_end_exclusive=0x20004080,
                                 source_sha256=sha(init['data']),pointer_fields=ptrs,
                                 RAM_NOBITS_start=0x20004000,RAM_NOBITS_end_exclusive=0x2000C958,RAM_NOBITS_bytes=35160,
                                 startup_zero_start=0x20004080,startup_zero_end_exclusive=0x2000C958,
                                 initialized_RAM_bytes_present_in_RAM_PT_LOAD_file=False),
                vector=dict(source_capture_start=0x8038,source_capture_bytes=328,MTVEC_written_value=0x803B,
                            vector_word_0x40_target=0x18738,target_instruction='MRET',standard_or_vendor_vector_mode_ABI_proved=False),
                image_blockers=[
                    'Strict ordinary executable link fails on23 true contracts; the ET_EXEC witness supplies only ABS numeric obligations.',
                    'Partial-object raw data is not final linked data:15 sections/2155bytes still differ from original before relocation.',
                    '31 source gaps total2074B; zero PT_LOAD padding is not admitted source and1782 mapped bytes differ from original.',
                    'Header gap8004..8038 and original tail1ABE0..1AC00 are absent from file-backed LOAD coverage.',
                    'RAM NOLOAD/initializer copy and source absolute pointers require an explicit flash/RAM/LMA layout contract.',
                    'Actual resident40000, version/function-slot behavior, callback/context and hardware boot/IRQ ABI remain unproved.',
                    'APK/BOOT formatter payload kind, slot/base,length,page/padding/checksum and actual target/version pairing must be independently proved.'
                ],
                formatter_preconditions=['Do not concatenate section payloads: preserve original address offsets and header positions.',
                                         'Do not turn loader padding or RAM NOBITS into admitted flash bytes.',
                                         'Require every intended flash byte or an explicit reviewed treatment of each gap; no automatic NOP/FF/zero filling.',
                                         'Prove original entry/reset/vector/initializer/ROM handoff relationships and intended load aliases.',
                                         'Distinguish decoded flat payload, server transport encoding and OTA framing; validate their separate hashes and lengths.',
                                         'Prove actual BOOT/runtime target compatibility and complete transfer/flash/readback behavior before hardware claims.'],
                export_status=dict(strict_release_executable_available=False,numeric_witness_available=True,
                                   objcopy_invoked=False,BIN_generated=False,ready_for_APK_or_BOOT_formatter=False,
                                   PT_LOAD_projection_is_not_original_flat_runtime=True),
                limits=dict(no_target_execution=True,no_emulation=True,no_network=True,no_hardware=True,
                            native_or_D_modified=False,source_coverage_is_not_function_percentage=True,
                            retained_API_BOOT_is_not_proved_installed_or_paired_with_ID2966=True))
def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
    report=derive();data=encoded(report)
    if a.write:
        assert not (HERE/'final-audit.json').exists()
        with (HERE/'report.json').open('xb') as f:f.write(data)
    else:
        assert (HERE/'report.json').read_bytes()==data
        if (HERE/'final-audit.json').exists():
            seal=load(HERE/'final-audit.json');assert seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(data)
            for r in seal['members']:
                assert Path(r['path']).name==r['path'];b=(HERE/r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
    print(json.dumps(dict(passed=True,mode='write' if a.write else 'check',source_bytes=74726,gap_count=31,gap_bytes=2074,
                         actual_zero_LOAD_padding_bytes=1988,padding_mismatch_bytes=1782,ready_for_APK_or_BOOT_formatter=False,BIN_generated=False),indent=2))
if __name__=='__main__':main()
