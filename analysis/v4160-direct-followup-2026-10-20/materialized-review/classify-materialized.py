"""Bounded consumer classifications, keyed to actual ELF references and raw contexts."""
from pathlib import Path
import hashlib,json,subprocess
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
def main():
    raw_path=OUT/'raw-ledger.json';raw=json.loads(raw_path.read_text())
    previous_path=W/'apk-analysis/tsl9-v4160-direct-successors-2026-10-20/materialized-review/review.json'
    assert SHA(previous_path.read_bytes())=='f69148b2eb0ce52faffce5a11e0caf45dddbed12e54bd941e3aea2768c874a39'
    previous=json.loads(previous_path.read_text());prior={e['address']:e for e in previous['ledger']}
    proof_path=OUT/'readonly-proof.json';readonly=json.loads(proof_path.read_text());assert readonly['passed']and readonly['readonly_bytes']==56
    summaries={}
    for address,row in prior.items():summaries[address]=dict(category=row['category'],observation=row['observation'],prior_review_provenance=dict(path=str(previous_path),sha256=SHA(previous_path.read_bytes())))
    def put(addresses,category,text):
        for a in addresses:summaries[a]=dict(category=category,observation=text)
    put([0x19EA8,0x19EB8,0x19EC8,0x1AB50],'proved_finite_local_readonly_carrier','Formal raw mask/LBU/shift/read-width, CFG dominator, actual392 incoming-direct-edge and nonoverlap proof inreadonly-proof.json. Carrier16/16/16/8 bytes, NOTYPE0 original address view plus separate observed-byte OBJECT only. No complete original object/type/ABI claim.')
    put([0x954E,0x95BC],'code_pointer_use_via_94EE','Original case forms a0 and passes it to94EE (EB02, withEB22 local continuation for95BC). Raw94F8 copies a0 tot1 and9506 C.JR t1, so this is a code-pointer use without proving target body/ABI. New1564E-case expansion additionally has raw direct tail16242->954E /16252->95BC; preserve original address NOTYPE identity as mixed when integrating, do not invent a replacement call symbol.')
    put([0x99E8],'stored_pointer_argument_and_key','EAF2/EB12 materialize a1 passed to94EE, whose9502 storesa1 at12(a5); this pointer field role alone does not prove target execution. Newcase1639E materializesa0 and tails9124 at163A8. Keep separate stored pointer/key observations; no target body/ABI inference.')
    put([0xA3CC,0xA4D8,0xAAD8,0xB29A,0xD810,0xE0BA,0xEEE0,0xF468,0xFB1E,0xFB5E,0xFE08,0x17CF4,0x181A0],'address_key_argument_to_9124_or_90B0','Actual AUIPC/ADDI flows as a0 to9124 and/or90B0, sometimes through a local continuation. The known90B0 body compares input with RAM slot+4. Address-key use does not independently prove callback ABI or object extent. D810 is additionally directly used atDED0 innew49 followup; FE08 gains direct tail15F4E in1564E cases; preserve original NOTYPE address identities for those mixed uses.')
    put([0xAAE2,0xAAF2],'address_argument_through_AB08','AFD0/AFA0 forms a4, passed toAB08 atAFF0/AFC0. RawAB1C copiesa4 tos2, AB36 copies it toa0 andAB38 calls90B0 on a selected branch. Thus visible address-key use; no direct target dereference, complete record or callback ABI proof.')
    put([0xAB02,0x137C0],'baseline_mixed_direct_and_materialized','Actual baseline ELF already has both HI/ownLOW address formation and JAL/JUMP direct control relocation against this same UND NOTYPE symbol. Original metadata identity must stay NOTYPE0; a later captured helper FUNC can be separate, section-backed with a view. Neither role may be erased.')
    put([0x19CA8,0x19D08,0x19D68],'source_pointer_to_provided_direct_helper_read_extent_not_certified','Address formed ina1 and passed to19BF0. Helper is provided inactual392, with visible alignment-dependent byte/word copying paths; this ledger does not certify all those path bounds. 19D08/19D68 calls havea2=94/106; these are call arguments, not standalone proof that every actual helper read is exactly that range. No carrier generated on this observation alone.')
    put([0x1AB58],'direct_LBU_masked7_then_nonzero_candidate','F9F2 loadsfreshbyte, F9F6 masks a4 by7, F9F8 zero escapes; F9FA base plusa4 thenFA04 LBU. On the normal guarded path index1..7, caller reads1AB59..1AB60. Not in the formal56B carrier set; an eventual base-address provider must explicitly handle its unread offset0 and avoid claiming a complete original object.')
    # Existing unknown lifecycle/ROM statements are preserved, never replaced by adjacency guesses.
    ledger=[]
    for e in raw['ledger']:
        assert e['address']in summaries,hex(e['address'])
        row=dict(address=e['address'],symbol=e['symbol'],baseline_role=e['role'],**summaries[e['address']],reference_sites=[dict(highPC=r['highPC'],lowPC=r['lowPC'],register=r['register'],section=r['section'],raw_pair_hex=r['raw_pair_hex'],context_end_exclusive=r['context_end_exclusive'])for r in e['references']],mixed_control_references=e['mixed_control_references'],in_current_allocated_storage=e['in_current_allocated_storage'],image_remaining_bytes=e['image_remaining_bytes'],raw_context_source='raw-ledger.json same address/reference/context',whole_original_object_extent_or_ABI_proved=False)
        old=prior.get(e['address'])
        if old:
            oldsites={r['highPC']:r['raw_pair_hex']for r in old['reference_sites']}
            for r in e['references']:
                if r['highPC']in oldsites:assert r['raw_pair_hex']==oldsites[r['highPC']]
            row['additional_HI_sites_vs_previous_review']=[r['highPC']for r in e['references']if r['highPC']not in oldsites]
        ledger.append(row)
    assert len(ledger)==68 and sum(e['baseline_role']=='mixed_direct_and_materialized'for e in ledger)==2
    # A few supplementary callees/continuations needed for the consumer chains above.
    FW=Path(raw['firmware']['path']);image=FW.read_bytes();assert SHA(image)==raw['firmware']['sha256']
    wins=[(0x94EE,0x9508),(0xAB08,0xAB40),(0xA576,0xA59A),(0xEB12,0xEB24),(0xF9EC,0xFA24),(0x19BF0,0x19C1A)]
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
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    result=dict(schema='ID2966-materialized66-plus-mixed2-consumer-review-v1',passed=True,source=raw['firmware'],baseline_receipt=raw['baseline_receipt'],actual_C_object=raw['actual_C_object'],raw_ledger=dict(path=str(raw_path),sha256=SHA(raw_path.read_bytes())),readonly_proof=dict(path=str(proof_path),sha256=SHA(proof_path.read_bytes())),materialized_only_count=66,mixed_count=2,HI_own_LOW_reference_count=raw['reference_count'],ledger=ledger,supplemental_raw_contexts=contexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),script_sha256=SHA(Path(__file__).read_bytes()),classification_scope='actual392 ELF references and bounded raw contexts; no whole-image reference/alias absence proof, no original callback ABI claim',target_execution=False,emulation=False,network=False,native_generated=False)
    (OUT/'review.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,materialized_only=66,mixed=2,HI_own_LOW=raw['reference_count'],readonly_bytes=readonly['readonly_bytes'])))
if __name__=='__main__':main()
