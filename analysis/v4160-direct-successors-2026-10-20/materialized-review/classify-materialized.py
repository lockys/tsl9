"""Bounded source operand checks and human-reviewed consumer classifications."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest()
def main():
    image=FW.read_bytes();rawpath=OUT/'raw-ledger.json';raw=json.loads(rawpath.read_text());assert SHA(image)==raw['firmware']['sha256']
    # Exact operands of the source-value normalization and all four local indexed reads.
    expected={0x10900:'83479400',0x10904:'17a70000',0x10908:'130707be',0x1090C:'2285',0x1090E:'c107',0x10910:'93f7f70f',0x10914:'a304f400',0x10918:'9183',0x1091A:'ba97',0x1091C:'83c70700',0x10A38:'83474400',0x10A3C:'3d47',0x10A3E:'8507',0x10A40:'b3e7e702',0x10A44:'13070003',0x10A48:'a302e400',0x10A4C:'17b7ff1f',0x10A50:'03478757',0x10A54:'2302f400',0x10A58:'05c7',0x10A5A:'17a70000',0x10A5E:'1307e7ab',0x10A62:'ba97',0x10A64:'83c70700',0x10A80:'03576400',0x10A84:'05e3',0x10A86:'17a70000',0x10A8A:'130727aa',0x10A8E:'ba97',0x10A90:'83c70700',0x10AA4:'17a70000',0x10AA8:'130747a9',0x10AAC:'ba97',0x10AAE:'83c70700'}
    def check_operands(im):
        for pc,hx in expected.items():assert im[pc-0x8000:pc-0x8000+len(hx)//2].hex()==hx
    check_operands(image)
    def checked_index(source,kind):
        assert type(source)is int and 0<=source<=255
        return ((source+16)&255)>>4 if kind=='nibble'else(source+1)%15
    domains={k:sorted({checked_index(x,k)for x in range(256)})for k in('nibble','remainder')}
    assert domains['nibble']==list(range(16))and domains['remainder']==list(range(15))
    decoderpath=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
    sx=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':sx};tree=ast.parse(decoderpath.read_text())
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(decoderpath),'exec'),ns)
    receipt=json.loads(Path(raw['baseline_receipt']['path']).read_text());inbound=[]
    for section,a in receipt['allocations'].items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,kind,edges,call=ns['flow'](pc)
            if kind in('direct_jump','conditional_branch'):
                for target in edges if kind=='direct_jump'else edges[:1]:
                    for low,high in((0x10900,0x10920),(0x10A38,0x10AC6)):
                        if low<target<high:inbound.append(dict(sourcePC=pc,target=target,source_within_same_reviewed_region=low<=pc<high,raw_hex=image[pc-0x8000:pc-0x8000+n].hex()))
            pc+=n
        assert pc==end
    for row in inbound:
        if not row['source_within_same_reviewed_region']:
            assert row['target']==0x10ABE
            assert image[0x10ABE-0x8000:0x10AC6-0x8000].hex()=='b240224441018280'
            row['outside_source_reason']='conditional exit to epilogue10ABE: restoreRA/S0/SP and RET; cannot reach a literal read'
    negatives=[]
    for source in(-1,256,2**32-1):
        try:checked_index(source,'nibble')
        except AssertionError:negatives.append(dict(case='outside proved LBU source domain',value=source,rejected=True))
        else:raise AssertionError('out of u8 accepted')
    for pc,description in((0x10918,'shift4 mutated'),(0x10A3C,'remainder denominator15 mutated'),(0x10A40,'REM opcode mutated')):
        im=bytearray(image);im[pc-0x8000]^=4
        try:check_operands(im)
        except AssertionError:negatives.append(dict(case=description,PC=pc,rejected=True))
        else:raise AssertionError('operand mutation accepted')
    carriers=[]
    for address,size,hi,read,kind in((0x1A4E4,16,0x10904,0x1091C,'nibble'),(0x1A518,15,0x10A5A,0x10A64,'remainder'),(0x1A528,15,0x10A86,0x10A90,'remainder'),(0x1A538,15,0x10AA4,0x10AAE,'remainder')):
        data=image[address-0x8000:address-0x8000+size];assert len(data)==size
        overlap=[dict(section=name,**a)for name,a in receipt['allocations'].items()if address<a['originalVA']+a['bytes']and a['originalVA']<address+size];assert not overlap
        carriers.append(dict(originalVA=address,end_exclusive=address+size,bytes=size,raw_hex=data.hex(),sha256=SHA(data),materialization_PC=hi,read_PC=read,read_width=1,index_domain=domains[kind],formula='((LBU_u8+16)&255)>>4'if kind=='nibble'else'(LBU_u8+1) signed REM 15, dividend1..256 so result0..14',storage_kind='read-only observed-byte carrier',symbol_view='keep original address symbol NOTYPE size0; optional separate OBJECT carrier with only observed extent',whole_original_object_type_or_extent=False,local_path_assumption='normal captured CFG entry; no arbitrary mid-block entry/code corruption; no external call from normalization through read',overlap_current_allocations=overlap))
    summaries={}
    def put(addresses,category,text):
        for a in addresses:summaries[a]=dict(category=category,observation=text)
    put([0x901A,0xB0D0,0x11442,0x119C8,0x17476,0x1995C], 'argument_to_unknown_indirect_callee','AUIPC/ADDI forms a0, followed by unknown indirect call. No local dereference of this address, no code-entry or object extent proof.')
    put([0x9F74,0xA2EA,0xA4CC,0xB5F6,0xFD3E,0x10630,0x106E0,0x107C0,0x1333C,0x176A0], 'key_or_callback_candidate_to_9124_90B0','Address passed as a0 to captured 9124 and/or90B0. 90B0 compares a0 to RAM slot+4; visible call arguments are not by themselves target execution or callback ABI proof.')
    put([0x1056E,0x1059C,0x105C4,0x105D0,0x105EC], 'code_pointer_use_via_captured_trampoline','At one reference a0 is passed to1083C;1083E copies a0->a5,10840 copies a1->a0,10846 C.JALR a5. Thus that path uses the address for indirect control, but target body, whole input domain and ABI remain unknown. Other references pass address in a3 to107C6; keep both roles.')
    put([0xD7A4,0xD7B0,0xD7BC,0xD7C8], 'address_argument_through_D8E2_D90E','Two sites each: address is a0 toD8E2, or a1 toD90E. Raw helpers D8E2/D90E pass the address as a0 to9124 on selected branches. Neither helper directly loads/stores through this address. Adjacent12B gaps do not prove a12B data object or ABI.')
    put([0x174EE], 'stored_pointer_field_for_unknown_indirect_callee','17644 forms address in a5;1764C stores it tosp+16;17658 passes sp to indirect callee at1765A. Pointer field role observed, target execution/record ABI/extent unknown.')
    put([0x1979A,0x197BE,0x197F0], 'stored_pointer_field','Address stored atsp+72/sp+76/sp+60 respectively in199E2 body. Nearby record passed bypointer to18F56 and later unknown ROM callees; pointer role alone does not identify code/data or target ABI.')
    put([0x19CA8], 'argument_to_unprovided_direct_callee','129A4 forms a1;129B0 calls19BF0 witha0=sp. No caller-local load from this address; length96 is argument to a later different call128FE, not extent proof for19CA8.')
    put([0x19DE0,0x19DEC,0x19DFC,0x1A0D8,0x1A69C,0x1AB1C], 'argument_to_unknown_ROM_or_indirect_callee','Address passed as a register argument to an unknown indirect/ROM target; nearby constants13/16/3/etc remain argument observations, not a proved read/write extent.')
    put([0x19EA8,0x19EB8,0x19EC8], 'direct_indexed_LBU_local16B_candidate','Caller directly reads one byte at base plus masked low-nibble index. Visible AND15 establishes a local0..15 candidate16B carrier; full incoming-path/alias review is not included in the sealed61B carrier proof, so this ledger proposes further proof rather than generating a provider.')
    put([0x19ED8,0x1A018], 'direct_indexed_LBU_multireg_domain_not_closed','Direct LBU atCB32 uses base plus row/column arithmetic and sharedCB2E tail. Raw add/shift/masks visible, but this bounded ledger does not claim an exact full table extent from adjacency or row assumptions.')
    put([0x1A078], 'direct_indexed_LBU_domain_not_closed','CF5A loadsbase+shifted a4+a3. a4 originates from a RAM byte; a later REM3/writeback does not bound its first loaded value. No adjacent96B table extent inferred.')
    put([0x1A4E4,0x1A518,0x1A528,0x1A538], 'proved_local_finite_LBU_carrier','Included in four-carrier61B raw operand/domain proof. Extent is exactly the caller-local read coverage; not original complete object/type.')
    put([0x1AAE8], 'direct_LW_unclosed_lifetime_index','Prior sealed writer-review remains authoritative: first LW precedes REM7/writeback; u8 index0..255 requires1024B but only280B source remain. Missing744B must not be filled. No new global writer/alias closure claimed.')
    put([0x1AB48], 'direct_indexed_LHU_unclosed_lifetime_index','A146 LBU gp+176, A14A scalesby2, A158 LHU. Caller-local raw u8 domain0..255 would require512B, source184B; earlier other-path AND3 writeback is not a lifetime invariant for this fresh load.')
    put([0x1AB50], 'direct_indexed_LBU_local8B_candidate','F8BE re-reads a byte from pointera2, F8C6 logical right-shifts5 =>index0..7, F8D4 readsbase+index. Branch checked an earlier byte load, so cannot assume reread indexnonzero or reuse earlier value without memory stability; conservative8B candidate, not part of61B seal.')
    assert len(summaries)==49 and set(summaries)=={e['address']for e in raw['ledger']}
    ledger=[]
    for e in raw['ledger']:
        classification=summaries[e['address']]
        ledger.append(dict(address=e['address'],symbol=e['symbol'],reference_sites=[dict(highPC=r['highPC'],lowPC=r['lowPC'],register=r['register'],section=r['section'],raw_pair_hex=r['raw_pair_hex'],context_end_exclusive=r['context_end_exclusive'])for r in e['references']],raw_context_source='raw-ledger.json ledger matching address/references/context',**classification,in_current_allocated_storage=e['in_current_allocated_storage'],image_remaining_bytes=e['image_remaining_bytes'],whole_object_extent_or_ABI_proved=False))
    # Additional raw contexts pin the shared consumers, not merely a guessed object appearance.
    wins=[(0x90B0,0x9124),(0x1083C,0x10848),(0xD8E2,0xD956),(0x10900,0x10920),(0x10A38,0x10AC6),(0xC976,0xC99A),(0xCC10,0xCC3E),(0xF8AE,0xF8E2),(0xA146,0xA15C)]
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in wins)+'; q',str(FW)]
    run=subprocess.run(cmd,capture_output=True,check=True);text=run.stdout.decode();jd=json.JSONDecoder();parts=[];p=0
    while p<len(text):
        while p<len(text)and text[p].isspace():p+=1
        if p==len(text):break
        rows,p=jd.raw_decode(text,p);parts.append(rows)
    assert len(parts)==len(wins);contexts=[]
    for (a,z),rows in zip(wins,parts):
        pc=a
        for row in rows:
            n=4 if int.from_bytes(image[pc-0x8000:pc-0x8000+2],'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==image[pc-0x8000:pc-0x8000+n].hex()and 'invalid'not in row['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,sha256=SHA(image[a-0x8000:z-0x8000]),instructions=rows))
    result=dict(schema='ID2966-materialized49-consumer-review-v1',passed=True,raw_ledger_sha256=SHA(rawpath.read_bytes()),source=raw['firmware'],actual_C_object=raw['actual_C_object'],baseline_receipt=raw['baseline_receipt'],classification_count=len(ledger),ledger=ledger,proved_readonly_carriers=carriers,proved_readonly_carrier_bytes=sum(x['bytes']for x in carriers),raw_operand_checks=[dict(PC=pc,raw_hex=hx)for pc,hx in expected.items()],known_direct_inbound_edges=inbound,inbound_scan_scope='actual315 captured instruction boundaries only, not whole image or arbitrary indirect entry',decoder=dict(path=str(decoderpath),sha256=SHA(decoderpath.read_bytes())),negative=negatives,supplemental_raw_contexts=contexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),script_sha256=SHA(Path(__file__).read_bytes()),bounded_contexts_not_full_def_use_or_global_alias_proof=True,target_execution=False,emulation=False,network=False,native_generated=False)
    (OUT/'review.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,addresses=len(ledger),references=raw['reference_count'],proved_carriers=len(carriers),proved_carrier_bytes=sum(x['bytes']for x in carriers))))
if __name__=='__main__':main()
