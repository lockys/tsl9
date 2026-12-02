"""Finite reconstruction contract, no provider generation or target execution."""
import argparse, importlib.util, json, struct
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
s=importlib.util.spec_from_file_location('opaque_contract_ELF',HERE/'elf_review.py');elfmod=importlib.util.module_from_spec(s);s.loader.exec_module(elfmod)
need,sha=elfmod.need,elfmod.sha
SEEDS=[0x901a,0xb0d0,0x11442,0x119c8,0x17476,0x174ee,0x1979a,0x197be,0x197f0,0x1995c,0x19de0,0x19dec,0x19dfc,0x1a0d8,0x1a69c,0x1ab1c]


def inspect(workspace):
    parser=elfmod.Review(workspace);read,js=parser.read,parser.json;need(sha(read(HERE/'elf_review.py'))=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Sealed-pure-parser-provenance')
    previous=workspace/'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/integration-review';need(sha(read(previous/'review.json'))=='1ed499219e06294bb5aa62896b0a3b7fbc65ac3f76205caf61c3aaf9c32fc5fc'and sha(read(previous/'final-audit.json'))=='3498f63c857d7cee34526dad241e30a2628ab1e620058bf12560d549b7da42e3','Latest599-independent-authority')
    prior=js(previous/'review.json');seal=js(previous/'final-audit.json');need(seal['passed']and seal['sealed'],'Prior-terminal-seal')
    for m in seal['members']:
        b=read(previous/m['path']);need(len(b)==m['bytes']and sha(b)==m['sha256'],'Every-prior-sealed-member')
    path=Path(prior['receipt']);need(sha(read(path))==prior['receipt_sha256']=='fac5f7b420cf6666539a9c460affa20e48f7d01131634f4e4ac69331607db40b','Actual599-receipt-not-new-label');receipt=js(path);objects={}
    for mode in('c','cpp'):
        e=parser.elf(receipt['modes'][mode]['integrated_object']);w=parser.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf');need(sha(e.raw)==prior['modes'][mode]['object_sha256']and sha(w.raw)==prior['modes'][mode]['witness_sha256'],'Actual599-object-and-witness-pins');objects[mode]=e
    need(objects['c'].raw==objects['cpp'].raw,'Actual-C-CPP-baseline-equality');e=objects['c'];alloc=receipt['allocations'];raw=parser.raw
    spec=js(workspace/'experiments/tsl9-v4160-startup/evidence/data-contracts-integration.json');addresses=dict(spec['expected_undefined_symbols'])
    for key in('new_providers','existing_code_views','existing_data_anchors'):addresses.update({n:x['originalVA']for n,x in receipt[key].items()})
    opaque=[]
    for address in SEEDS:
        name=f'__tsl9v4160_address_{address:x}';sym=e.symbol(name);need((sym['index'],sym['type'],sym['size'],sym['binding'],sym['other'])==(0,0,0,1,0),'All16-opaque-identities-remain-real-GLOBAL-NOTYPE0-UND')
        owners=[n for n,a in alloc.items()if a['kind']!='RAM'and a['originalVA']<=address<a['originalVA']+a['bytes']];need(not owners,'No-existing-opaque-target-storage')
        refs=[dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],type=r['type'],symbol=r['symbol']['name'])for r in e.relocations if parser.normalize(e,r,alloc,addresses)==address and r['type']not in(24,25)]
        need(refs and all(x['type']==23 for x in refs),'Current16-have-only-materialization-not-direct-control-evidence');opaque.append(dict(address=address,canonical=name,original_type=0,original_size=0,bind=1,visibility=0,actual_references=refs))
    need(sum(len(x['actual_references'])for x in opaque)==17,'Exact17-remaining-opaque-HI-references')
    startup=js(workspace/'experiments/tsl9-v4160-startup/evidence/startup-evidence.json')['rows'][0];need(startup['FirmwareID']==2966 and startup['sha256']==elfmod.FW_SHA and startup['initializer_bytes']==128,'Original-ID2966-startup-copy-evidence')
    initial=raw[0x1ab60-0x8000:0x1abe0-0x8000];need(len(initial)==128 and sha(initial)==startup['initializer_sha256']=='d2f2eac71b3c4f04686d1179aebb430b70088394c46552914bec908c98558e0c','Exact-original128-initializer-bytes')
    pointer_matches=[dict(source_offset=i,word=struct.unpack_from('<I',initial,i)[0],aligned=i%4==0)for i in range(125)if struct.unpack_from('<I',initial,i)[0]in SEEDS];need(not pointer_matches,'No-direct-LE32-seed-literals-in-this128-byte-copy')
    resident=js(workspace/'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/resident-interface/resident-review.json');boot=next(x for x in resident['raw_source_payload_carriers']if x['path'].endswith('TSL9-boot-api-payload.bin'));need(sha(read(boot['path']))==boot['sha256']and boot['bytes']==12288 and(boot['prior_model_base'],boot['prior_model_end_exclusive'])==(0x1000,0x4000),'Retained-BOOT-carrier-identity-and-model-only')
    current_code=[(a['originalVA'],a['originalVA']+a['bytes'],n)for n,a in alloc.items()if a['kind']=='code'];direct_into=[]
    for start,end,name in current_code:
        pc=start
        while pc<end:
            h=int.from_bytes(raw[pc-0x8000:pc-0x8000+2],'little');width=4 if h&3==3 else 2;d=elfmod.direct(pc,width,int.from_bytes(raw[pc-0x8000:pc-0x8000+width],'little'))
            if d and d[1]in SEEDS:direct_into.append(dict(sourcePC=pc,target=d[1],section=name,type=d[0]))
            pc+=width
    need(not direct_into,'No-actual-current-captured-direct-flow-proves16-entry-callability')
    pending=[0x901a];rows={};indirect=[];callees=[];oldtails=[]
    while pending:
        pc=pending.pop()
        if pc in rows:continue
        owners=[n for a,b,n in current_code if a<=pc<b]
        if owners:oldtails.append(dict(target=pc,actual_sections=owners));continue
        need(0x8000<=pc<0x1ac00 and pc%2==0 and len(rows)<512,'Finite-in-image-conditional-structural-CFG-budget')
        half=int.from_bytes(raw[pc-0x8000:pc-0x8000+2],'little');need(half!=0 and half&31!=31,'No-zero-padding-or-unsupported-long-instruction');width=4 if half&3==3 else 2;bits=raw[pc-0x8000:pc-0x8000+width];word=int.from_bytes(bits,'little');d=elfmod.direct(pc,width,word);j=elfmod.indirect(pc,width,word)
        if j:indirect.append(j);edges=[pc+width]if j['kind']=='indirect-call'else[]
        elif d:
            call=(width==4 and word&127==0x6f and(word>>7)&31!=0)or(width==2 and word&0xe003==0x2001)
            if call:callees.append(dict(sourcePC=pc,target=d[1]));edges=[pc+width]
            else:edges=[d[1],pc+width]if d[0]in(16,44)else[d[1]]
        else:edges=[pc+width]
        rows[pc]=dict(PC=pc,bytes=width,raw_hex=bits.hex(),direct=d,indirect=j,successors=edges);pending+=edges
    intervals=[]
    for pc,row in sorted(rows.items()):
        if intervals and intervals[-1]['end_exclusive']==pc:intervals[-1]['end_exclusive']=pc+row['bytes'];intervals[-1]['bytes']+=row['bytes']
        else:intervals.append(dict(originalVA=pc,end_exclusive=pc+row['bytes'],bytes=row['bytes']))
    need(len(rows)==38 and intervals==[dict(originalVA=0x901a,end_exclusive=0x907a,bytes=96)]and not oldtails and not callees,'Actual-visited-union96B38-instructions-with-no-old-overlap-or-direct-callee')
    need(Counter(x['kind']for x in indirect)==Counter({'indirect-call':1,'return-via-ra':1})and any(x['pc']==0x9058 and x['target_register']==13 for x in indirect),'Known9058-slot-callback-consumer-remains-indirect-domain-open')
    high=struct.unpack_from('<I',raw,0x9034-0x8000)[0];low=struct.unpack_from('<I',raw,0x9038-0x8000)[0];target=(0x9034+elfmod.signed(high&0xfffff000,32)+elfmod.signed(low>>20,12))&0xffffffff
    need(high&127==0x17 and(low&127)==0x13 and(high>>7)&31==(low>>7)&31==(low>>15)&31==15 and target==0x2000be08,'Conditional-fragment-one-actual-RAM-HI-ownLOW-pair')
    engine=workspace/'experiments/tsl9-v4160-startup/verify-data-anchor-extension.py';need(sha(read(engine))=='53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe','Frozen-engine-static-source-identity')
    dp=Path('C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-data-contracts-2026-10-20/destination-verification.json');need(sha(read(dp))=='9d06bb1c915c1cb2a22c25ef8692e0b25c52045acfedebb3e78c21e510afed14'and js(dp)['passed'],'Prior-D-delivery-pin-only')
    return dict(schema='ID2966-independent-opaque-conditional-reconstruction-contract-v1',passed=True,scope_complete=True,baseline_receipt_sha256=prior['receipt_sha256'],baseline_object_sha256=sha(e.raw),opaque_seeds=opaque,baseline_captured_direct_edges_into_seeds=direct_into,initializer_link=dict(source=0x1ab60,bytes=128,sha256=sha(initial),destination_start=0x20004000,destination_end_exclusive=0x20004080,checked_LE32_windows=125,aligned_windows=32,direct_seed_literal_matches=pointer_matches,low_RAM_resident_installation_proved=False,arbitrary_encoded_or_later_pointer_writes_excluded=False),BOOT_link=dict(payload_sha256=boot['sha256'],model_base=0x1000,end_exclusive=0x4000,seed_bodies_in_that_model=False,ID2966_matching_pair_identity_proved=False,BOOT_control_calls_not_rescanned=True),conditional901A=dict(positive_consumer_evidence='Prior sealed conditional registration-store/9040-load/9058-JALR value flow supporting35seeds; not proof ROM40080 enters901A.',entry=0x901a,physical_intervals=intervals,structural_instruction_count=len(rows),instructions=[rows[pc]for pc in sorted(rows)],direct_callees=callees,old_tails=oldtails,indirect_sites=indirect,RAM_pair=dict(highPC=0x9034,lowPC=0x9038,target=target,carrier_addend=target-0x20004000,role='existing_actual_RAM_carrier_address_reference'),full_instruction_semantics_crosscheck_still_required=True,canonical_closure_allowed=False,canonical_must_remain_UND=True,private_label_proposal=dict(name='__tsl9v4160_conditional_code_901a',elf_type=0,size=0,binding=1,visibility=0,storage_kind='code',flags=6,C_call_signature_declared=False)),engine_contract=dict(new_engine_model_required=False,frozen_entry_sha256=sha(read(engine)),source_evidence=['285..287 ordinary defined symbols without FUNC-only restriction','322 remaining uses symbol-name sets, not originalVA equality','394..396 module provider checks declared ELFtype/size/offset','429..447 exact originalbytes and all direct semantic relocations'],no_canonical_promotion_or_closure=True),required_admission_gates=['Validate all38 complete original instruction semantics/CFG with independent static decoder; preserve exact96B visited union and all true control/PCREL references.','Canonical901A and every other16opaque name must remain one GLOBAL NOTYPE0,size0,other0 UND in actual partial artifact, even at same numeric address as conditional storage.','Private conditional label only GLOBAL NOTYPE0,size0; no FUNC/C signature, no original-callability/ROM/ABI claim.','Require exact moduleglobals/allocations and negative artifacts for accidental canonicaldefinition/localalias/ABS/FUNC promotion/extra storage.','Keep indirect9058 target domain open;35selected seed paths do not close all slot writers/alias/IRQ/lifetime.','Preserve all599oldstorage/6672semanticCounter/fullsymbols/534relative/two codeviews/typedanchor and current-known ingress for1AB58/10630/local readers.','Strict final frontier must not shrink merely because originalVA falls in conditional storage; diagnostic witness same numbers are not providers.'],priorities=['First:901A96B conditional dispatcher capture, canonical unresolved; this reconstructs a previously used actual consumer CFG.','Next: independent consumer/direct-flow evidence for other15; candidate slot40080/400A4/header resemblance alone is not callable or dataextent proof.','External required: exact installed resident table/body and lowRAM initialization/ABI/context evidence for original16opaque contracts.'],unproved=['Original16callability/wholefunctionextent/C prototypes and original resident ABI.','Physical target/BOOT pairing, full-image or arbitrary indirect entry, opaque writer/IRQ/alias lifetime.','Runtime/BOOT copied or transformed seed pointers outside the checked128B GP initializer.'],inputs=sorted(parser.inputs.values(),key=lambda x:x['path']),native_generated=False,ROOT_written=False,D_written=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,ota_verified=False,target_ready=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=W);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();need(a.workspace.is_absolute()and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write:need(not(HERE/'seal.json').exists(),'Refuse-sealed-scope-write')
    r=inspect(a.workspace.resolve());raw=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode();path=HERE/'contract.json'
    if a.write:path.write_bytes(raw)
    else:
        need(path.read_bytes()==raw,'Readonly-byte-exact-contract');seal=json.loads((HERE/'seal.json').read_bytes());need(seal['passed']and seal['sealed']and seal['contract_sha256']==sha(raw),'Final-contract-seal')
        for x in seal['members']:
            b=(HERE/x['path']).read_bytes();need(len(b)==x['bytes']and sha(b)==x['sha256'],'Every-sealed-contract-member')
    print(json.dumps(dict(passed=True,readonly_byte_exact=bool(a.check),contract_sha256=sha(raw),conditional_bytes=96,canonical_closure_allowed=False,native_generated=False)))

if __name__=='__main__':
    try:main()
    except Exception as error:print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
