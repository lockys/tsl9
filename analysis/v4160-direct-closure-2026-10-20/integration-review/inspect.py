"""Independent finite direct-closure artifact and typed-view review.
Host-only stdlib parser; no producer, compiler, target, emulator or network calls.
Stdlib ELF/rawbit helpers retained from the separately sealed frontier review.
"""
from pathlib import Path

from collections import Counter
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
FW_REL="exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
FW_SHA="0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
DIRECT_RECEIPT="experiments/tsl9-v4160-startup/build/extension-630c4e02212949b9b3484eb870ae1b82/verification.json"
DIRECT_RECEIPT_SHA="42c6f3383696ed21eae27ef61631d070379ef84f5de811aff783cc2e07da900a"
DIRECT_REVIEW_SHA="d3d37c1a9d48a27dd454d97bdcc72e2d82ee0fc7781999f27d36faac82ebdde5"
DIRECT_AUDIT_SHA="544f154c8ecd8905951ed888b23b80cbddb4de69c28e8c79c8e8f59c5319e949"
CONTINUATION_RECEIPT="experiments/tsl9-v4160-startup/build/extension-eb46b3d5c531432a8406c2a844792041/verification.json"
CONTINUATION_RECEIPT_SHA="1c95f5cb5960a767ee58ca4e0e488f60cc4d58c4b9ad5d2e2efb1a2591c1db85"
CONTINUATION_REVIEW_SHA="35a259f6699aa1b348f071c75dfe9d425d64dbeda1e26dbbf098ef8277840b23"
CONTINUATION_AUDIT_SHA="499e435f65126b9ffa9b247741976f83c73ba6165939151c54471b2217293a5a"
BASE=0x8000
SHN_ABS=0xfff1
FRONTIER_RECEIPT="experiments/tsl9-v4160-startup/build/extension-3218cddfb4a445f7b6bc48cbcea9144f/verification.json"
FRONTIER_RECEIPT_SHA="c24635aae7a2ef36f8322e313a5fb5f8eec85d9976a1c41d2e4c06a3133ddefc"
FRONTIER_REVIEW_SHA="321433caa64813a908fbc7159e18664944bc358e8a47a69cc4394344883b6071"
FRONTIER_AUDIT_SHA="e6ff764d7fc29766260e089a95a5b339656cb968d591b789d46d5cfa4f727fe2"


import argparse, hashlib, json, re, struct

def need(ok, code):
    if not ok: raise ValueError(code)

def sha(data): return hashlib.sha256(data).hexdigest()

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value

def direct(pc, width, word):
    if width == 4 and word & 0x7F == 0x6F:
        imm = ((word>>31)&1)<<20 | ((word>>21)&1023)<<1 | ((word>>20)&1)<<11 | ((word>>12)&255)<<12
        return 17, pc+signed(imm,21)
    if width == 4 and word & 0x7F == 0x63:
        imm = ((word>>31)&1)<<12 | ((word>>25)&63)<<5 | ((word>>8)&15)<<1 | ((word>>7)&1)<<11
        return 16, pc+signed(imm,13)
    if width == 2 and word & 0xE003 in (0xA001,0x2001):
        imm = ((word>>12)&1)<<11 | ((word>>11)&1)<<4 | ((word>>9)&3)<<8 | ((word>>8)&1)<<10 | ((word>>7)&1)<<6 | ((word>>6)&1)<<7 | ((word>>3)&7)<<1 | ((word>>2)&1)<<5
        return 45, pc+signed(imm,12)
    if width == 2 and word & 0xE003 in (0xC001,0xE001):
        imm = ((word>>12)&1)<<8 | ((word>>10)&3)<<3 | ((word>>5)&3)<<6 | ((word>>3)&3)<<1 | ((word>>2)&1)<<5
        return 44, pc+signed(imm,9)
    return None

def indirect(pc,width,word):
    if width==4 and word&0x7F==0x67:
        rd,rs1,imm=(word>>7)&31,(word>>15)&31,signed(word>>20,12)
        kind='return-via-ra' if rd==0 and rs1==1 and imm==0 else 'indirect-call' if rd else 'non-return-indirect-jump'
        return dict(pc=pc,width=width,kind=kind,link_register=rd,target_register=rs1,immediate=imm,raw_word=f'{word:08x}')
    if width==2 and word&0xF07F in (0x8002,0x9002) and (word>>7)&31:
        rs1=(word>>7)&31;rd=1 if word&0x1000 else 0
        kind='return-via-ra' if rd==0 and rs1==1 else 'indirect-call' if rd else 'non-return-indirect-jump'
        return dict(pc=pc,width=width,kind=kind,link_register=rd,target_register=rs1,immediate=0,raw_word=f'{word:04x}')
    return None

class ELF32:
    """Independent finite ELF32 LE/RISC-V section/symbol/RELA parser."""
    def __init__(self, path):
        self.path = Path(path)
        self.raw = self.path.read_bytes()
        need(len(self.raw)>=52 and self.raw[:7] == b"\x7fELF\x01\x01\x01", "ELF32-LE-header")
        header = struct.unpack_from("<16sHHIIIIIHHHHHH", self.raw)
        self.kind, machine = header[1:3]
        need(machine == 243 and self.kind in (1,2), "ELF-kind-machine")
        shoff, shentsize, shnum, shstr = header[6], header[11], header[12], header[13]
        need(shentsize==40 and 0<shnum<10000 and shstr<shnum and shoff+40*shnum<=len(self.raw), "ELF-section-table")
        rows = [struct.unpack_from("<10I",self.raw,shoff+i*40) for i in range(shnum)]
        stringrow = rows[shstr]
        strings = self.slice(stringrow[4],stringrow[5])
        def cstring(table, at):
            need(0<=at<len(table), "ELF-string-offset")
            end = table.find(b"\0",at)
            need(end>=0,"ELF-string-end")
            return table[at:end].decode("utf-8")
        self.sections=[]
        for i,r in enumerate(rows):
            self.sections.append(dict(index=i,name=cstring(strings,r[0]),type=r[1],flags=r[2],address=r[3],offset=r[4],size=r[5],link=r[6],info=r[7],align=r[8],entsize=r[9],data=b"" if r[1]==8 else self.slice(r[4],r[5])))
        need(len({s['name'] for s in self.sections if s['name']}) == len([s for s in self.sections if s['name']]),"ELF-unique-section-names")
        self.bysection={s['name']:s for s in self.sections}
        self.symbols=[]
        self.tables={}
        for section in self.sections:
            if section['type']!=2: continue
            need(section['entsize']==16 and section['size']%16==0 and section['link']<shnum,"ELF-symbol-table")
            strings=self.sections[section['link']]['data']; syms=[]
            for off in range(0,section['size'],16):
                n,v,z,info,other,index=struct.unpack_from('<IIIBBH',section['data'],off)
                need(index in (0,SHN_ABS) or index<shnum,"ELF-symbol-section")
                sym=dict(name=cstring(strings,n),value=v,size=z,type=info&15,binding=info>>4,other=other,index=index,
                         table_index=len(syms),symtab_section=section['index'],record_offset=section['offset']+off)
                syms.append(sym);self.symbols.append(sym)
            self.tables[section['index']]=syms
        self.relocations=[]
        for section in self.sections:
            need(section['type']!=9 or not section['size'],"No-unreviewed-REL-format")
            if section['type']!=4:continue
            need(section['entsize']==12 and section['size']%12==0 and section['link'] in self.tables and section['info']<shnum,"ELF-RELA-table")
            syms=self.tables[section['link']]
            for off in range(0,section['size'],12):
                at,info,addend=struct.unpack_from('<IIi',section['data'],off)
                si,typ=info>>8,info&255
                need(si<len(syms),"ELF-RELA-symbol-index")
                self.relocations.append(dict(section=self.sections[section['info']]['name'],offset=at,type=typ,addend=addend,symbol=syms[si],symbol_index=si))

    def slice(self, offset, size):
        need(offset+size<=len(self.raw),"ELF-body-range")
        return self.raw[offset:offset+size]

    def symbol(self, name):
        rows=[s for s in self.symbols if s['name']==name]
        need(len(rows)==1,"Unique-declared-symbol-"+name)
        return rows[0]

    def und(self): return {s['name'] for s in self.symbols if s['name'] and s['index']==0}

class Review:
    def secondary_evidence(self):
        base=self.workspace/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/materialization-review'
        path=base/'review.json';checker=base/'hostchecker.py'
        need(sha(self.read(path))=='0abb1bd0f026ee6a0a545d1b12c95167520c7beb45276db0e269f2a2706dcb3d','Secondary-materialization-evidence-pin')
        need(sha(self.read(checker))=='bf71bbb3dfc4219cb7d9cf2724f43b3ed4c350888c0af355cfdfba9e94224652','Secondary-hostchecker-pin')
        evidence=self.json(path)
        need(evidence['source_sha256']==FW_SHA and evidence['receipt_sha256']==CONTINUATION_RECEIPT_SHA and evidence['actual_object_sha256']=='6cca5e2805b1bd9b6efde3ac1f4b43ddd8827d290b22645dfa4cfc3e9e07a333','Secondary-uses-old-eb46b-snapshot')
        need(evidence['actual_UND_count']==61 and evidence['materialized_UND_count']==24 and len(evidence['materialization_references'])==26 and len(evidence['per_address_ledger'])==24,'Old24-materialized-identities-26-references-not-latest23')
        need(not evidence['target_execution'] and not evidence['CPU_stepper_or_emulation'] and all(not r['native_provider_generated'] and not r['original_complete_object_extent_proved'] for r in evidence['per_address_ledger']),'No-secondary-native-provider-or-original-object-inference')
        for context in evidence['reference_contexts']:
            start,end=context['start'],context['end_exclusive'];need(sha(self.raw[start-BASE:end-BASE])==context['sha256'],'Materialization-original-context-hash')
            for instruction in context['instructions']:
                pc=instruction['addr'];data=bytes.fromhex(instruction['bytes']);need(len(data)==instruction['size'] and data==self.raw[pc-BASE:pc-BASE+len(data)],'Materialization-original-context-instruction')
        allocations=self.stages[-1][1]['allocations'];tables=[]
        def word(pc,n):return int.from_bytes(self.raw[pc-BASE:pc-BASE+n],'little')
        for table in evidence['table_proofs']:
            address=table['table'];pc=table['materialization_PC'];idx=table['index_register'];guard=table['guard_PC']
            need(address in [0x1a680,0x1a6b8] and table['minimum_observed_read_bytes']==28 and len(table['entries'])==7,'Two-seven-entry-minimum-read-views')
            need(word(guard-2,2)==0x4799 and table['guard_limit']==6,'Original-limit-six-C-LI-a5')
            branch=word(guard,4);need(branch&0x707f==0x6063 and (branch>>15)&31==15 and (branch>>20)&31==idx and direct(guard,4,branch)[1]==table['guard_taken_target'],'Unsigned-BLTU-bound-guard')
            high,low=word(pc,4),word(pc+4,4)
            need(high&127==0x17 and (high>>7)&31==14 and low&0x707f==0x13 and (low>>7)&31==(low>>15)&31==14,'Original-table-base-AUIPC-ADDI')
            need((pc+signed(high&0xfffff000,32)+signed(low>>20,12))&0xffffffff==address,'Original-table-numeric-base')
            shift,add,lw,addbase,jr=[word(pc+x,2) for x in [8,10,12,14,16]]
            need(shift&0xe003==2 and (shift>>7)&31==idx and (((shift>>12)&1)<<5|((shift>>2)&31))==2,'Original-index-times-four')
            need(add&0xf003==0x9002 and (add>>7)&31==idx and (add>>2)&31==14,'Original-index-plus-table-base')
            lwimm=((lw>>10)&7)<<3|((lw>>6)&1)<<2|((lw>>5)&1)<<6
            need(lw&0xe003==0x4000 and 8+((lw>>7)&7)==idx and 8+((lw>>2)&7)==15 and lwimm==0,'Original-LW-relative-entry')
            need(addbase&0xf003==0x9002 and (addbase>>7)&31==15 and (addbase>>2)&31==14 and indirect(pc+16,2,jr)['kind']=='non-return-indirect-jump' and (jr>>7)&31==15,'Original-add-base-and-JR-a5')
            data=self.raw[address-BASE:address-BASE+28];need(sha(data)==table['sha256'] and data.hex()==table['raw_hex'],'Original28B-relative-table')
            targets=[]
            for n,entry in enumerate(table['entries']):
                raw=int.from_bytes(data[4*n:4*n+4],'little');target=((address+raw)&0xffffffff)&~1
                need(entry['index']==n and entry['raw_u32']==raw and entry['signed_printing']==signed(raw,32) and entry['load_address']==address+4*n and entry['target']==target,'Every-signed-offset-add-base-mod32-target')
                width=4 if word(target,2)&3==3 else 2
                need(entry['first_instruction_width']==width and self.raw[target-BASE:target-BASE+width].hex()==entry['first_instruction_bytes'],'Only-bounded-target-first-instruction-evidence')
                need(not any(s['kind']!='RAM' and s['originalVA']<=target<s['originalVA']+s['bytes'] for s in allocations.values()),'Case-targets-not-current-native-providers')
                targets.append(target)
            need(not any(s['kind']!='RAM' and s['originalVA']<address+28 and address<s['originalVA']+s['bytes'] for s in allocations.values()),'Tables-not-native-RO-carriers')
            tables.append(dict(table=address,bytes=28,sha256=sha(data),guard_PC=guard,index_domain=[0,6],JR_PC=pc+16,targets=targets,unique_targets=len(set(targets)),minimum_observed_read_only=True,original_complete_object_extent_proved=False,native_RO_or_case_providers=False))
        need(len(tables)==2 and sorted(t['unique_targets'] for t in tables)==[6,7] and len(evidence['raw_mutation_rejections'])==3 and len(evidence['outside_index_rejections'])==6,'Finite-source-table-evidence-and-recorded-countercases')
        return dict(evidence=str(path),sha256=sha(self.read(path)),hostchecker_sha256=sha(self.read(checker)),hostchecker_executed=False,baseline_receipt_sha256=CONTINUATION_RECEIPT_SHA,baseline_materialized_identities=24,latest_materialized_identities=23,latest191C6_provider_audited_separately=True,tables=tables,recorded_raw_rejections=evidence['raw_mutation_rejections'],recorded_index_rejections=evidence['outside_index_rejections'],limits=evidence['limits'],native_RO_and_target_closure_provided=False)


    def retained_continuation(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-code-continuation-2026-10-20/integration-review'
        need(sha(self.read(folder/'review.json'))==CONTINUATION_REVIEW_SHA,'Pinned-continuation-independent-review')
        need(sha(self.read(folder/'final-audit.json'))==CONTINUATION_AUDIT_SHA,'Pinned-continuation-independent-seal')
        seal=self.json(folder/'final-audit.json')
        need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Continuation-sealed-state')
        for member in seal['members']:
            raw=self.read(folder/member['path'])
            need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Continuation-seal-member')
        path=self.workspace/CONTINUATION_RECEIPT
        need(sha(self.read(path))==CONTINUATION_RECEIPT_SHA,'Authoritative-continuation-receipt')
        report=self.json(folder/'review.json');receipt=self.json(path)
        need(report['passed'] and not report['blocking_findings'],'Continuation-review-passed')
        return path,receipt,report

    def index_writer(self):
        base=self.workspace/'apk-analysis/tsl9-v4160-code-continuation-2026-10-20/index-writer-review'
        path=base/'review.json';checker=base/'hoststaticchecker.py'
        need(sha(self.read(path))=='c751463c27860a0e3563beff3b145619501b711789d06adc1b6d4f88607e2f44','Index-writer-evidence-pin')
        need(sha(self.read(checker))=='2381c60a1bf8502cc1034f003a279b2efccc1bb43feb765a2860909700764b8c','Index-writer-hostchecker-pin')
        evidence=self.json(path);p=evidence['local_numeric_proof'];conclusion=evidence['conclusion']
        need(evidence['source_sha256']==FW_SHA and evidence['model_base']==BASE and not evidence['target_execution'] and not evidence['CPU_stepper_or_emulation'],'Index-writer-offline-source')
        need(not p['actual_lifetime_invariant_proved'] and not conclusion['all_lifetime_writers_known'] and not conclusion['first_index_0_to_6_proved_for_original'] and not conclusion['actual_out_of_bounds_observed'] and not conclusion['native_provider_generated'],'Lifetime-or-data-provider-closure-not-inferred')
        for context in evidence['raw_contexts']:
            start,end=context['start'],context['end_exclusive']
            need(sha(self.raw[start-BASE:end-BASE])==context['sha256'],'Index-context-original-span')
            for instruction in context['instructions']:
                pc=instruction['addr'];raw=bytes.fromhex(instruction['bytes'])
                need(len(raw)==instruction['size'] and raw==self.raw[pc-BASE:pc-BASE+len(raw)],'Index-context-original-instruction')
        need(p['reset_GP']==0x20004000 and p['clear_start']==0x20004080 and p['clear_end_exclusive']==0x2000c958,'Normal-reset-index-byte-in-cleared-range')
        need(p['zero_store_covering_word']==0x20004170 and p['normal_completed_reset_value']==0 and p['post_writer_byte_domain']==[0,6] and p['source_byte_domain']==[0,255],'Conditional-local-zero-and-writer-domain')
        need(p['u8_domain_required_read_span_bytes']==1024 and p['available_original_suffix_bytes']==280 and p['missing_suffix_bytes_for_unrestricted_u8']==744 and p['last_fully_in_image_index']==69,'Unrestricted-first-read-span-not-seven-entry-table')
        suffix=evidence['original_suffix_view']
        need(sha(self.raw[suffix['start']-BASE:suffix['end_exclusive']-BASE])==suffix['sha256'],'Existing-suffix-hash-only-no-new-provider')
        return dict(evidence=str(path),sha256=sha(self.read(path)),hostchecker_sha256=sha(self.read(checker)),checker_executed=False,local_numeric_proof=p,conclusion=conclusion,alias_search_limits=evidence['alias_search_limits'],unproved_lifetime_assumptions=evidence['necessary_unproved_assumptions_for_lifetime_0_to_6'],source_payload_copied=False)

    def retained_direct_expansion(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/integration-review'
        need(sha(self.read(folder/'review.json'))==DIRECT_REVIEW_SHA,'Pinned-direct-expansion-independent-review')
        need(sha(self.read(folder/'final-audit.json'))==DIRECT_AUDIT_SHA,'Pinned-direct-expansion-independent-seal')
        seal=self.json(folder/'final-audit.json')
        need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Direct-expansion-sealed-state')
        for member in seal['members']:
            raw=self.read(folder/member['path'])
            need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Direct-expansion-seal-member')
        path=self.workspace/DIRECT_RECEIPT
        need(sha(self.read(path))==DIRECT_RECEIPT_SHA,'Authoritative-direct-expansion-receipt')
        report=self.json(folder/'review.json');receipt=self.json(path)
        need(report['passed'] and not report['blocking_findings'],'Direct-expansion-review-passed')
        return path,receipt,report

    def negatives(self,plan):
        base=self.workspace/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/native'
        path=base/'build/83960b3beba74223ab8e0bb9389f4ef3/verification.json'
        need(sha(self.read(path))=='78659f84310dd183c4a442e0063a8ffb2a9b2e528ac42f326462cf1667ea768f','Standalone-final-receipt-pin')
        row=self.json(path)
        need(row['passed'] and row['source_firmware_sha256']==FW_SHA and row['plan_sha256']==sha(self.read(base/'plan.json')),'Standalone-fixed-source-and-plan')
        need(plan==self.json(base/'plan.json'),'Standalone-and-composite-same-plan')
        for n,d in row['source_files'].items():need(sha(self.read(base/n))==d,'Standalone-source-pin')
        for n,d in row['tools'].items():self.pin_file(n,d)
        allocations={s['name']:dict(s,flags=6) for s in plan['sections']};providers={s['name']:s for s in plan['defined_symbols']}
        addresses={n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()};addresses.update({n:s['originalVA'] for n,s in providers.items()})
        expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        def gate(elf):
            self.allocations(elf,allocations);self.providers(elf,providers,allocations)
            need(elf.und()==set(plan['expected_undefined_symbols']),'Missing-frontier-not-supplied-by-numeric-ABS')
            need(self.canonical(elf,allocations,addresses)==expected,'Exact-standalone-311-semantic-multiset')
        modes={}
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;good=self.elf(meta['object']);witness=self.elf(meta['numeric_witness'])
            need(sha(good.raw)==meta['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Standalone-actual-artifact-hashes')
            gate(good);self.allocations(witness,allocations,True)
            captured=meta['captured_FUNC_ABS_countercase'];captured_path=folder/'captured-FUNC-SHN-ABS.negative-fixture'
            need(Path(captured['path']).resolve()==captured_path.resolve() and captured['sha256']==sha(self.read(captured_path)),'Corrected-captured-FUNC-receipt-path-and-hash')
            fixtures=[]
            for name in ['drop_control_relocation.negative-fixture','PCREL_store_addend.negative-fixture','unproved-hole-zero-provider-combined.o','ABS-provider-combined.o','captured-FUNC-SHN-ABS.negative-fixture','opaque-address-191c6-FUNC.negative-fixture']:
                bad=self.elf(folder/name);rejected=False
                try:gate(bad)
                except ValueError as e:rejected=True;reason=str(e)
                need(rejected,'Actual-negative-artifact-rejected')
                if name=='captured-FUNC-SHN-ABS.negative-fixture':
                    sym=good.symbol('__tsl9v4160_call_8202');changed=bytearray(good.raw);struct.pack_into('<H',changed,sym['record_offset']+14,SHN_ABS)
                    need(bad.raw==changed and (sym['type'],sym['size'],sym['value'])==(2,10,0),'Only-captured-entry-FUNC-section-index-mutated')
                    for field,elf in [('original',good),('mutated',bad)]:
                        declared=meta['captured_FUNC_ABS_countercase'][field];actual=elf.symbol(declared['name']);need(all(actual[k]==v for k,v in declared.items()),'Captured-FUNC-receipt-actual-symbol-record')
                if name.startswith('opaque-address-'):
                    address=name.split('-')[2];original=good.symbol('__tsl9v4160_address_'+address);changed=bytearray(good.raw);changed[original['record_offset']+12]=(changed[original['record_offset']+12]&0xf0)|2
                    need(bad.raw==changed and original['type']==0 and original['size']==0,'Actual-opaque-view-only-type-field-mutated')
                    records=[r for r in meta['typed_view_countercases'] if Path(r['path']).name==name];need(len(records)==1,'Unique-typed-view-receipt-row');record=records[0]
                    need(Path(record['path']).resolve()==(folder/name).resolve() and record['sha256']==sha(bad.raw),'Typed-view-receipt-actual-path-hash')
                    for field,elf in [('original',good),('mutated',bad),('helper',good)]:
                        declared=record[field];actual=elf.symbol(declared['name']);need(all(actual[k]==v for k,v in declared.items()),'Typed-view-receipt-actual-symbol-record')
                if name=='ABS-provider-combined.o':
                    sym=bad.symbol('__tsl9v4160_call_16cc4')
                    need(good.symbol(sym['name'])['index']==0 and (sym['index'],sym['type'],sym['size'],sym['value'])==(SHN_ABS,2,0,0x16cc4),'Actual-missing-callee-ABS-masquerade')
                    need({s['name']:s['data'] for s in bad.sections if s['flags']&2 and s['size']}=={s['name']:s['data'] for s in good.sections if s['flags']&2 and s['size']},'ABS-masquerade-supplies-no-body')
                records=[r for r in meta['negative_fixture_records'] if Path(r['path']).name==name];need(len(records)==1,'One-serialized-negative-path');record=records[0]
                need(Path(record['path']).resolve()==(folder/name).resolve() and record['sha256']==sha(bad.raw),'Each-negative-serialized-path-and-hash')
                fixtures.append(dict(path=str(folder/name),sha256=sha(bad.raw),rejected=True,independent_gate=reason))
            log=self.read(folder/'strict-final-link.log')
            need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Standalone-exact-UND-and-no-strict-ELF')
            modes[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),fixtures=fixtures,strict_no_ELF=True)
        need(modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Standalone-C-CPP-byte-equality')
        return dict(receipt=str(path),receipt_sha256=sha(self.read(path)),modes=modes,producer_executed=False)

    def run(self,receipt,documents):
        self.read(Path(__file__).resolve());prior_path,prior,prior_review=self.retained_continuation();self.chain(receipt)
        path,row=self.stages[-1]
        need(row['schema']=='ID2966-native-extension-v1' and row['extension_name']=='direct-closure-with-preserved-RAM-references','Explicit-successful-direct-expansion-stage')
        spec_path,spec=self.spec_for(row);_,prior_spec=self.spec_for(prior)
        need(spec['preserved_code_continuation_stage_sha256']==CONTINUATION_RECEIPT_SHA and spec['modules'][:5]==prior_spec['modules'] and len(spec['modules'])==6,'Previous-three-module-inputs-unchanged')
        need(all(row['allocations'][n]==v for n,v in prior['allocations'].items()) and all(row['new_providers'][n]==v for n,v in prior['new_providers'].items()),'Old-storage-and-provider-plan-metadata-preserved')
        module=spec['modules'][-1];need(module['name']=='direct-closure','Explicit-new-module')
        for item in spec['modules']:
            for k,d in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:need(sha(self.read(self.project/item[k]))==item[d],'All-module-pins')
        plan=self.json(self.project/module['plan']);proof=self.json(self.project/module['cfg_evidence'])
        need(plan['source_firmware_sha256']==FW_SHA and plan['CFG_review_sha256']==module['cfg_sha256'],'Plan-source-CFG-pin')
        allocations=row['allocations'];new=row['new_providers'];added={s['name']:s for s in plan['sections']};definitions={s['name']:s for s in plan['defined_symbols']}
        need(set(allocations)-set(prior['allocations'])==set(added) and set(new)-set(prior['new_providers'])==set(definitions),'Only73-physical-fragments-and71-new-entry-symbols')
        need(set(new)==set(spec['required_providers']) and len(new)==183 and len(definitions)==38 and Counter(s['elf_type'] for s in definitions.values())==Counter({2:37,0:1}) and all(s['size_role']=='entry_actual_fragment_only_not_full_original_function_extent' for s in definitions.values() if s['elf_type']==2),'95-composite-providers-71-fragment-only-FUNC')
        need(plan['FUNC_sizes_only_actual_entry_fragment'] and plan['holes_not_allocated'] and plan['all_actual36_direct_identities_included'],'Partial-CFG-scope-contract')
        for address in [0x191c6]:
            view=definitions[f'__tsl9v4160_address_{address:x}'];helper=definitions[f'__tsl9v4160_captured_body_{address:x}']
            need((view['elf_type'],view['size'])==(0,0) and helper['elf_type']==2 and helper['size']>0 and view['originalVA']==helper['originalVA']==address and view['section']==helper['section'],'Three-opaque-NOTYPE-views-share-real-body-with-helper-FUNC')
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        remaining=spec['expected_undefined_symbols'];addresses=dict(remaining)
        addresses.update({n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()});addresses.update({n:s['originalVA'] for n,s in new.items()})
        nonzero=[r for r in plan['relocations'] if r['addend']]
        need(len(nonzero)==15 and all(r['target']=='__tsl9v4160_ram' and r['type_number']==23 and 0<=r['addend']<35160 for r in nonzero) and len({r['final_original_target'] for r in nonzero})==15,'36-real-RAM-carrier-offsets-30-targets')
        need(plan['expected_undefined_symbols']['__tsl9v4160_ram']['role']=='existing_actual_RAM_carrier_address_reference','RAM-carrier-is-real-OBJECT-storage')
        views_in_plan=[n for n,s in plan['expected_undefined_symbols'].items() if s['role']=='data_address_only_reference_existing_section_relative_view_no_storage_or_value_provider']
        need(len(views_in_plan)==0,'Ten-existing-address-only-RAM-views')
        for mode in ('c','cpp'):
            previous=self.elf(prior_path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            for name in prior['modes'][mode]['undefined_symbols']:addresses[name]=previous.symbol(name)['value']
        dispatch=dict(sites=[],retained_prior_known_domains=prior_review['coverage']['computed_dispatch_evidence'],new_known_domains_proved=False);modes={};reference=None;coverage=None;roles=None;intervals=None
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;merged=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(prior['modes'][mode]['integrated_object'])
            need(sha(before.raw)==prior_review['modes'][mode]['integrated_sha256'],'Authoritative-actual-frontier-object')
            need(sha(merged.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Current-actual-object-witness-hashes')
            identity=self.preserve_prior(before,merged);oldrel=self.canonical(before,allocations,addresses);currel=self.canonical(merged,allocations,addresses)
            need(sum(oldrel.values())==1191 and not(oldrel-currel) and currel-oldrel==delta and sum(delta.values())==102 and sum(currel.values())==1293,'Entire-old587-plus-exact-new311-semantic-multiset')
            intervals=self.allocations(merged,allocations);self.allocations(witness,allocations,True)
            providers=self.providers(merged,new,allocations);self.providers(witness,new,allocations,True)
            ram=self.ram(merged,meta['RAM_views'],allocations);self.ram(witness,meta['RAM_views'],allocations,True)
            need(len(ram)==27 and meta['RAM_views']==prior['modes'][mode]['RAM_views'],'27-unchanged-RAM-address-views')
            need(merged.und()==set(remaining) and len(remaining)==len(set(remaining.values()))==24,'Exact69-distinct-UND-addresses')
            for name,value in remaining.items():sym=witness.symbol(name);need(sym['index']==SHN_ABS and sym['value']==value,'Numeric-witness-is-not-an-implementation')
            log=self.read(folder/'strict-final-link.log');errors=re.findall(rb'^.*error: (.+)$',log,re.M)
            need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(remaining) and all(e.startswith(b'undefined symbol: ') for e in errors),'Exact-missing-symbol-fatal-and-no-strict-ELF')
            commands=[c for c in meta['commands'] if any(str(a).endswith('strict-incomplete.elf') for a in c['argv'])]
            need(len(commands)==1 and commands[0]['exit']!=0 and commands[0]['log_sha256']==sha(log),'Actual-strict-command-log')
            bad=self.elf(folder/'COUNTERCASE-ABS-provider.o');chosen=sorted(new)[0];sym=merged.symbol(chosen);expected_bad=bytearray(merged.raw);struct.pack_into('<H',expected_bad,sym['record_offset']+14,SHN_ABS)
            need(bad.raw==expected_bad and new[chosen]['elf_type']==0,'Actual-composite-countercase-remains-NOTYPE-view')
            rejected=False
            try:self.providers(bad,new,allocations)
            except ValueError:rejected=True
            need(rejected and meta['ABS_provider_countercase_rejected'],'Actual-composite-ABS-view-rejected')
            current=self.references(merged,allocations,addresses,added)
            counts=Counter(x['kind'] for x in current['all_indirect_transfers'])
            need(counts==Counter({'indirect-call':163,'non-return-indirect-jump':39,'return-via-ra':167}),'All-captured-native-indirect-transfer-kinds')
            current_roles=[]
            for name,value in sorted(remaining.items()):
                rs=[r for r in merged.relocations if r['symbol']['name']==name]
                types=sorted({r['type'] for r in rs});direct_role=bool(set(types)&{16,17,44,45});materialized=23 in types
                current_roles.append(dict(name=name,originalVA=value,direct_control_reference=direct_role,materialized_reference=materialized,relocation_types=types,sites=[dict(section=r['section'],offset=r['offset'],type=r['type']) for r in rs]))
            mixed={r['name'] for r in current_roles if r['direct_control_reference'] and r['materialized_reference']}
            need(not mixed,'Three-address-identities-have-actual-mixed-uses')
            role_counts=Counter('resident_ROM' if r['name']=='__tsl9v4160_rom_entry' else 'mixed' if r['direct_control_reference'] and r['materialized_reference'] else 'direct_only' if r['direct_control_reference'] else 'materialized_only' for r in current_roles)
            need(role_counts==Counter({'materialized_only':23,'resident_ROM':1}),'Actual-reference-based-UND-role-ledger')
            if reference is None:reference=current;roles=current_roles;coverage=self.coverage(plan,proof,before,dispatch)
            else:need(reference==current and roles==current_roles,'C-CPP-reference-and-role-ledgers-equal')
            modes[mode]=dict(integrated_sha256=sha(merged.raw),witness_sha256=sha(witness.raw),prior_actual_sha256=sha(before.raw),frontier_preservation=identity,old_semantic_relocations=1191,new_semantic_relocations=102,total_semantic_relocations=1293,new_declarations=providers,RAM_views=ram,strict_no_ELF=True,strict_error_records=len(errors),strict_log_sha256=sha(log),ABS_countercase_selected_symbol=chosen,ABS_countercase_role='NOTYPE view, not a new FUNC mutation',ABS_countercase_rejected=True)
        need(modes['c']['integrated_sha256']==modes['cpp']['integrated_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Actual-C-CPP-byte-equality')
        counts=dict(code_bytes=sum(s['bytes'] for s in allocations.values() if s['kind']=='code'),RO_bytes=sum(s['bytes'] for s in allocations.values() if s['kind'] not in ['code','RAM']),allocation_sections=len(allocations),file_backed_sections=len(intervals),allocated_file_bytes=sum(r['end']-r['start'] for r in intervals),relocations=1293,indirect_call_sites=163,indirect_tail_sites=39,known_local_computed_dispatch_sites=2,source_table_bounded_dispatch_sites=2)
        need(all(counts[k]==v for k,v in spec['expected_counts'].items()),'Exact-integration-counts')
        appended=plan['appended_followup_roots'];need(plan['requested_base_direct_roots']==36 and len(appended)==1 and appended[0]['identity']=='__tsl9v4160_address_191c6','Exactly36-base-roots-and191C6-followup')
        follow=appended[0];proof_path=Path(follow['proof_path']).resolve();need(proof_path.is_relative_to(self.workspace/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/native'),'Followup-proof-local-scope')
        need(sha(self.read(proof_path))==follow['proof_sha256']=='6f495f8140883650f9a4dd670e6b26afc0a204802a60256640f6815783f364b0','Followup-proof-pin')
        expected_sites={r['originalPC'] for r in follow['raw_JAL_incoming_sites']};actual_sites={r['pc'] for r in reference['direct_controls'] if r['target']==0x191c6}
        need(len(expected_sites)==6 and expected_sites==actual_sites,'Six-original-new-direct-incoming-sites')
        for entry in follow['raw_JAL_incoming_sites']:
            pc=entry['originalPC'];word=int.from_bytes(self.raw[pc-BASE:pc-BASE+4],'little');need(direct(pc,4,word)==(17,0x191c6) and (word>>7)&31==1 and self.raw[pc-BASE:pc-BASE+4].hex()==entry['raw_hex'],'Each-followup-JAL-original-bits')
        need(any(r['symbol']['name']=='__tsl9v4160_address_191c6' and r['type']==23 and r['symbol']['index']==0 for r in before.relocations),'Prior191C6-materialized-identity-preserved')
        standalone=self.negatives(plan)
        secondary=self.secondary_evidence()
        return dict(schema='ID2966-independent-direct-closure-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=sha(self.read(path)),frontier_receipt=str(prior_path),frontier_receipt_sha256=CONTINUATION_RECEIPT_SHA,frontier_review_sha256=CONTINUATION_REVIEW_SHA,firmware_sha256=FW_SHA,counts=counts,modes=modes,coverage=coverage,secondary_materialization_review=secondary,table_native_RO_and_target_closure_provided=False,known_local_computed_dispatch_scope='Two prior8520 domains whose native body is captured; two source-table domains are separate',new_reference_ledger=reference,undefined_role_ledger=roles,RAM_addend_references=nonzero,standalone_negative_artifacts=standalone,original_interval_ledger=intervals,reviewed_document_hashes={n:sha(self.read(self.workspace/n)) for n in documents},source_and_artifact_inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['All36 prior ordinary direct roots plus191C6 have bounded captures; FUNC size is only its actual entry fragment, not a logical whole function; original191C6 stays NOTYPE0 view.', 'Two prior8520 native-body domains and two source-table domains have bounded proof; the new tables/case bodies are not native providers, and remaining indirect/physical ABI acceptance is not closed.', 'No zero-filled holes, guessed data, opaque body, ROM implementation, target execution or final native BIN.'],producer_executed=False,compiler_or_linker_executed=False,target_execution=False,emulation=False,network=False,D_mutated=False,target_ready=False,native_bin=False)

    def coverage(self,plan,proof,old,dispatch):
        need(proof['passed'] and proof['source']['sha256']==FW_SHA and proof['model_base']==BASE,'Source-bound-partial-CFG-proof')
        need(proof['baseline_receipt_sha256']==CONTINUATION_RECEIPT_SHA and not proof['overlaps_with_baseline'],'CFG-authoritative-frontier-baseline')
        computed={s['pc']:set(s['target_PCs']) for s in dispatch['sites']}
        physical={};summaries=[];all_pcs={};instruction_owners={}
        sections={s['name']:s for s in plan['sections']}
        for g in proof['graphs']:
            rows={i['va']:i for i in g['instructions']};edges={};byte_set=set();flows=Counter()
            need(len(rows)==len(g['instructions']) and not g['full_original_function_extent_proved'],'Unique-partial-instruction-list-not-full-function')
            for pc,i in rows.items():
                data=bytes.fromhex(i['raw_hex']);width=4 if int.from_bytes(data[:2],'little')&3==3 else 2
                need(width==i['bytes']==len(data) and data==self.raw[pc-BASE:pc-BASE+width],'Every-reachable-instruction-is-original')
                if pc in all_pcs:need(all_pcs[pc]==data,'Shared-instructions-agree')
                all_pcs[pc]=data;word=int.from_bytes(data,'little');nextpc=pc+width
                d=direct(pc,width,word);j=indirect(pc,width,word)
                if j:
                    flow={'indirect-call':'indirect_call','return-via-ra':'return','non-return-indirect-jump':'indirect_tail'}[j['kind']]
                    successors=[nextpc] if flow=='indirect_call' else []
                elif d:
                    conditional=d[0] in (16,44);call=d[0]==17 and (word>>7)&31!=0 or d[0]==45 and word&0xe003==0x2001
                    flow='conditional_branch' if conditional else 'direct_call' if call else 'direct_jump'
                    successors=[d[1],nextpc] if conditional else [nextpc] if call else [d[1]]
                else:flow='linear';successors=[nextpc]
                need(i['flow']==flow and i['successors']==successors,'Original-CFG-flow-and-raw-successors')
                edges[pc]=set(successors)|computed.get(pc,set());flows[flow]+=1
                for offset,value in enumerate(data):
                    address=pc+offset
                    need(address not in physical or physical[address]==value,'No-conflicting-physical-byte-views')
                    need(address not in instruction_owners or instruction_owners[address]==pc,'No-overlapping-different-instruction-boundaries')
                    instruction_owners[address]=pc
                    physical[address]=value;byte_set.add(address)
            reached=set();todo=[g['entry']]
            while todo:
                pc=todo.pop()
                if pc in reached or pc not in rows:continue
                reached.add(pc);todo.extend(edges[pc]-reached)
            need(reached==set(rows),'Every-selected-instruction-is-reachable-under-partial-CFG-premises')
            outside={t for targets in edges.values() for t in targets if t not in rows}
            need(outside==set(g['outside_local_domain_targets']),'Exact-preserved-outside-local-domain-edges')
            range_bytes=set()
            ranges=g.get('reachable_ranges')
            if ranges is None:
                need(g['entry']==0x191c6 and g['hole_bytes']==0 and g['reachable_bytes']==g['span']['bytes'],'Appended-root-declares-one-complete-reachable-span')
                ranges=[g['span']]
            for r in ranges:
                start,end=r['start'],r['end_exclusive'];data=self.raw[start-BASE:end-BASE]
                need(end-start==r['bytes'] and sha(data)==r['sha256'],'Reachable-range-original-hash')
                range_bytes.update(range(start,end))
            need(range_bytes==byte_set and len(byte_set)==g['reachable_bytes'],'Reachable-ranges-partition-instructions')
            span=g['span'];need(span['end_exclusive']-span['start']==span['bytes'] and span['bytes']-len(byte_set)==g['hole_bytes'],'Hole-count-is-metadata-not-zero-filled-storage')
            entry=next(s for s in plan['defined_symbols'] if s['name']==g['symbol'])
            if entry['elf_type']==0:entry=next(s for s in plan['defined_symbols'] if s['name']==entry['captured_body_helper'])
            fragment=sections[entry['section']]
            need(entry['originalVA']==g['entry'] and entry['size']==fragment['bytes'] and fragment['originalVA']==g['entry'],'FUNC-size-only-entry-physical-fragment')
            need(entry['total_bounded_reachable_bytes']==len(byte_set) and entry['hole_bytes']==g['hole_bytes'] and entry['original_C_ABI_unproved'],'No-logical-function-size-or-ABI-invention')
            summaries.append(dict(entry=g['entry'],symbol=g['symbol'],reachable_bytes=len(byte_set),hole_bytes=g['hole_bytes'],entry_fragment_bytes=entry['size'],outside_targets=sorted(outside),flows=dict(flows),logical_full_function_proved=False))
        allocated={};physical_instruction_starts=set()
        for s in plan['sections']:
            data=self.raw[s['originalVA']-BASE:s['originalVA']-BASE+s['bytes']]
            need(sha(data)==s['sha256'],'Physical-fragment-original-hash')
            offset=0
            while offset<len(data):
                width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2
                need(offset+width<=len(data),'Physical-fragment-whole-instruction-partition')
                physical_instruction_starts.add(s['originalVA']+offset);offset+=width
            for n,v in enumerate(data):
                pc=s['originalVA']+n;need(pc not in allocated,'No-duplicate-physical-fragment-allocation');allocated[pc]=v
        need(allocated==physical and len(physical)==2360 and len(sections)==37 and len(summaries)==37,'Exact-reachable-byte-union-no-allocated-holes')
        need(physical_instruction_starts==set(all_pcs),'Physical-and-CFG-instruction-partitions-identical')
        need({s['originalVA'] for s in plan['defined_symbols']}=={g['entry'] for g in proof['graphs']},'All71-root-symbols-and-graphs')
        # The set equality below is against actual old control-relocation targets,
        # rather than name-prefix heuristics or selecting only easy graphs.
        targets={r['symbol']['name'] for r in old.relocations if r['symbol']['index']==0 and r['type'] in (16,17,44,45)}-{'__tsl9v4160_rom_entry'}
        need(targets|{'__tsl9v4160_address_191c6'}=={g['symbol'] for g in proof['graphs']} and len(targets)==36,'Every-current-direct-root-admitted')
        return dict(root_count=37,physical_fragments=37,reachable_bytes=2360,unique_instructions=len(all_pcs),cold_fragments=[s for s in plan['sections'] if s['capture_role'].startswith('cold')],graphs=summaries,computed_dispatch_evidence=dispatch,range_partition_is_complete_for_admitted_partial_CFG_only=True)

    def references(self,elf,allocations,addresses,added):
        relby={}
        for r in elf.relocations:relby.setdefault((r['section'],r['offset']),[]).append(r)
        directs=[];pairs=[];indirects=[];highs=set();self_bases=[]
        def location(pc):
            matches=[(n,s,pc-s['originalVA']) for n,s in allocations.items() if s['kind']=='code' and s['originalVA']<=pc and pc+4<=s['originalVA']+s['bytes']]
            need(len(matches)==1,'PCREL-anchor-in-one-real-code-fragment');return matches[0]
        for name,row in allocations.items():
            if row['kind']!='code':continue
            data=elf.bysection[name]['data'];offset=0
            while offset<len(data):
                half=int.from_bytes(data[offset:offset+2],'little');width=4 if half&3==3 else 2
                need(offset+width<=len(data),'Whole-captured-instruction-boundary')
                word=int.from_bytes(data[offset:offset+width],'little');pc=row['originalVA']+offset;j=indirect(pc,width,word)
                if j:j.update(section=name,new_section=name in added,known_local_computed_dispatch=pc in [0x8556,0x85b6],source_table_bounded_dispatch=pc in [0x12b56,0x14d50]);indirects.append(j)
                if name in added:
                    target=direct(pc,width,word)
                    if target:
                        rs=[r for r in relby.get((name,offset),[]) if (r['type'],self.normalize(elf,r,allocations,addresses))==target]
                        need(len(rs)==1,'Each-raw-direct-reference-has-exact-semantic-target')
                        directs.append(dict(pc=pc,width=width,type=target[0],target=target[1],symbol=rs[0]['symbol']['name'],provider='UND' if rs[0]['symbol']['index']==0 else 'actual allocated provider/view'))
                    if width==4 and word&127==0x17:highs.add(pc)
                offset+=width
            if name not in added:continue
            for r in elf.relocations:
                if r['section']!=name or r['type'] not in (24,25):continue
                highpc=self.normalize(elf,r,allocations,addresses);hn,hs,ho=location(highpc)
                his=[h for h in relby.get((hn,ho),[]) if h['type']==23];need(len(his)==1,'One-own-HI20-anchor')
                h=his[0];hw=int.from_bytes(elf.bysection[hn]['data'][ho:ho+4],'little');lw=int.from_bytes(data[r['offset']:r['offset']+4],'little')
                need(hw&127==0x17 and (hw>>7)&31==(lw>>15)&31,'Native-AUIPC-low-register-relation')
                need(lw&127 in (3,0x13,0x67) if r['type']==24 else lw&127==0x23,'Native-LOW-I-or-S-opcode')
                imm=signed(lw>>20,12) if r['type']==24 else signed(((lw>>25)<<5)|((lw>>7)&31),12)
                target=(highpc+signed(hw&0xfffff000,32)+imm)&0xffffffff
                need(target==self.normalize(elf,h,allocations,addresses),'Original-paired-PC-relative-target')
                pairs.append(dict(highPC=highpc,lowPC=row['originalVA']+r['offset'],low_type=r['type'],target=target,symbol=h['symbol']['name'],addend=h['addend']))
        need(highs=={p['highPC'] for p in pairs},'Every-AUIPC-is-paired-or-explicit-self-PC')
        need(len(directs)==72 and len(pairs)==15 and sum(p['low_type']==25 for p in pairs)==1,'181-controls-64-pairs-nine-S-low')
        return dict(direct_controls=directs,PC_relative_pairs=pairs,self_PC_bases=self_bases,all_indirect_transfers=indirects)

    def dispatch_evidence(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/dispatch-review'
        proof_path=folder/'proof.json';checker=folder/'hostchecker.py'
        need(sha(self.read(proof_path))=='652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9','Sealed-local-dispatch-proof-pin')
        need(sha(self.read(checker))=='8f7469d2232fa74fb4fdf59a0010e5ec9ece43acc0abde986289bfaba9f0ea9c','Sealed-host-checker-pin')
        proof=self.json(proof_path)
        need(proof['passed'] and proof['static_only_not_CPU_emulation'] and proof['firmware_sha256']==FW_SHA and proof['model_base']==BASE,'Admitted-static-domain-evidence')
        start,end=proof['span_start'],proof['span_end_exclusive'];data=self.raw[start-BASE:end-BASE]
        need((start,end)==(0x8520,0x85c8) and sha(data)==proof['span_sha256'],'Exact-local-dispatch-span')
        rows=proof['partition'];pc=start;by_pc={}
        for row in rows:
            raw=bytes.fromhex(row['bytes']);width=4 if int.from_bytes(raw[:2],'little')&3==3 else 2
            need(row['PC']==pc and row['size']==len(raw)==width and raw==self.raw[pc-BASE:pc-BASE+width],'Exact-55-instruction-domain-partition')
            by_pc[pc]=(width,int.from_bytes(raw,'little'));pc+=width
        need(pc==end and len(rows)==55,'Complete-168-byte-domain-partition')
        incoming={0x854a:set(),0x85aa:set()}
        for pc,(width,word) in by_pc.items():
            edge=direct(pc,width,word)
            if edge and edge[1] in incoming:incoming[edge[1]].add(pc)
        need(incoming=={0x854a:{0x8524,0x8546,0x85c2},0x85aa:{0x852c}},'Local-direct-incoming-ledger')
        for pc in [0x8524,0x85c2]:
            word=by_pc[pc][1]
            need(word&0x707f==0x7063 and (word>>15)&31==6 and (word>>20)&31==12 and direct(pc,4,word)[1]==0x854a,'Unsigned-first-dispatch-guard-bits')
        need(by_pc[0x8520]==(2,0x433d) and by_pc[0x8534]==(2,0x8a3d) and by_pc[0x8528]==(4,0x00f77793),'Literal15-and-low-nibble-domain-masks')
        table=self.raw[0x855a-BASE:0x8598-BASE]
        need(len(table)==62 and sha(table)==proof['table_sha256'] and table.hex()==proof['table_hex'],'New-62B-is-original-instructions')
        for i in range(15):
            word=int.from_bytes(table[i*4:i*4+4],'little');imm=signed(((word>>25)<<5)|((word>>7)&31),12)
            need(word&0x707f==0x23 and (word>>15)&31==14 and (word>>20)&31==11 and imm==14-i,'Fifteen-register-preserving-SB-instructions')
        need(table[-2:]==b'\x82\x80','Original-table-RET')
        sites=[]
        for anchor,site,imm,link,key in [(0x8550,0x8556,10,0,'first_dispatch'),(0x85ae,0x85b6,-88,1,'second_dispatch')]:
            need(by_pc[anchor]==(4,0x297) and by_pc[anchor+4]==(2,0x9696),'Self-PC-AUIPC-t0-and-CADD-a3')
            word=by_pc[site][1]
            need(word&127==0x67 and (word>>7)&31==link and (word>>15)&31==13 and signed(word>>20,12)==imm,'Original-computed-JR-or-JALR-bits')
            values=range(16) if not link else range(1,16)
            targets=[dict(index=n,target=anchor+(15-n)*4+imm if not link else anchor+n*4+imm) for n in values]
            need(proof[key]['finite_targets']==targets and all(t['target'] in by_pc for t in targets),'Finite-domain-algebraic-targets-are-instructions')
            sites.append(dict(pc=site,anchor=anchor,raw_transfer='indirect-tail' if not link else 'indirect-call',domain=list(values),target_PCs=[t['target'] for t in targets],local_return_PC=None if not link else 0x85ba))
        return dict(proof=str(proof_path),proof_sha256=sha(self.read(proof_path)),hostchecker_sha256=sha(self.read(checker)),checker_executed=False,static_only=True,sites=sites,newly_reachable_instruction_interval=[0x855a,0x8598],newly_reachable_bytes=62,model_limit=proof['limits'],conditional_return_context=proof['conditional_control_semantics']['RET_contexts'])

    def retained_frontier(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-frontier-2026-10-20/integration-review'
        need(sha(self.read(folder/'review.json'))==FRONTIER_REVIEW_SHA,'Pinned-frontier-independent-review')
        need(sha(self.read(folder/'final-audit.json'))==FRONTIER_AUDIT_SHA,'Pinned-frontier-independent-seal')
        seal=self.json(folder/'final-audit.json')
        need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Frontier-sealed-state')
        for member in seal['members']:
            raw=self.read(folder/member['path'])
            need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Frontier-seal-member')
        path=self.workspace/FRONTIER_RECEIPT
        need(sha(self.read(path))==FRONTIER_RECEIPT_SHA,'Authoritative-frontier-receipt')
        report=self.json(folder/'review.json');receipt=self.json(path)
        need(report['passed'] and not report['blocking_findings'],'Frontier-review-passed')
        return path,receipt,report

    def preserve_prior(self,before,merged):
            for old in before.sections:
                if not old['flags']&2 or not old['size']:continue
                need(old['name'] in merged.bysection,'Retained-allocated-section-present')
                now=merged.bysection[old['name']]
                need((now['type'],now['size'],now['flags'],now['data'])==(old['type'],old['size'],old['flags'],old['data']),'Frontier-all-storage-byte-type-flags-preserved')
            count=0
            for old in before.symbols:
                if not old['name'] or not old['binding'] or old['index'] in (0,SHN_ABS) or not before.sections[old['index']]['flags']&2:continue
                now=merged.symbol(old['name']);section=before.sections[old['index']]['name']
                need(now['index']==merged.bysection[section]['index'] and (now['value'],now['size'],now['type'],now['other'],now['binding'])==(old['value'],old['size'],old['type'],old['other'],old['binding']),'All-frontier-global-provider-view-identities')
                count+=1
            def locals_of(elf):
                return Counter((elf.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['other']) for s in elf.symbols if s['name'] and not s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2)
            old_locals=locals_of(before)
            need(not(old_locals-locals_of(merged)),'All-frontier-local-symbol-view-multiset-preserved')
            literals={'__tsl9v4160_sp_address':0x20010000,'__tsl9v4160_ram0_address':0x20000000,'__tsl9v4160_ram4_address':0x20000004,'__tsl9v4160_ram8_address':0x20000008}
            need({s['name'] for s in merged.symbols if s['name'] and s['binding'] and s['index']==SHN_ABS}==set(literals),'No-new-global-ABS-body-or-storage-shortcut')
            for name,value in literals.items():
                for elf in (before,merged):
                    sym=elf.symbol(name)
                    need((sym['index'],sym['type'],sym['size'],sym['value'])==(SHN_ABS,0,0,value),'Existing-ABS-literal-is-only-address')
            return dict(allocated_global_symbols_preserved=count,allocated_local_symbol_views_preserved=sum(old_locals.values()),old_ABS_literals=literals)

    def __init__(self, workspace):
                self.workspace=workspace
                self.project=workspace/'experiments/tsl9-v4160-startup'
                self.inputs={}
                self.raw=self.read(workspace/FW_REL)
                need(len(self.raw)==76800 and sha(self.raw)==FW_SHA,"Pinned-fixed-ID2966-carrier")
                self.stages=[]

    def read(self,path):
                path=Path(path).resolve();data=path.read_bytes()
                self.inputs[str(path)]={'path':str(path),'bytes':len(data),'sha256':sha(data)}
                return data

    def json(self,path): return json.loads(self.read(path))

    def pin_file(self,path,digest):
                path=Path(path).resolve()
                if str(path) in self.inputs:
                    need(self.inputs[str(path)]['sha256']==digest,'Repeated-input-pin-consistent')
                    return
                h=hashlib.sha256();size=0
                with path.open('rb') as stream:
                    for block in iter(lambda:stream.read(1024*1024),b''):
                        h.update(block);size+=len(block)
                need(h.hexdigest()==digest,'Receipt-tool-pin')
                self.inputs[str(path)]={'path':str(path),'bytes':size,'sha256':h.hexdigest()}

    def elf(self,path):
                obj=ELF32(path);self.inputs[str(obj.path.resolve())]={'path':str(obj.path.resolve()),'bytes':len(obj.raw),'sha256':sha(obj.raw)}
                return obj

    def chain(self,path,seen=None):
                seen=set() if seen is None else seen
                path=Path(path).resolve()
                need(path.is_relative_to(self.project/'build') and path not in seen,"Receipt-build-tree-no-cycle")
                seen.add(path);receipt=self.json(path)
                need(receipt['passed'] and receipt['firmware_sha256']==FW_SHA,"Receipt-source-identity")
                for name,digest in receipt['source_files'].items():
                    source=(self.project/name).resolve()
                    need(source.is_relative_to(self.project) and sha(self.read(source))==digest,"Receipt-current-source-pin")
                for name,digest in receipt['tools'].items(): self.pin_file(name,digest)
                if 'baseline_receipt' in receipt:
                    prior=Path(receipt['baseline_receipt'])
                    need(sha(self.read(prior))==receipt['baseline_receipt_sha256'],"Receipt-chain-digest")
                    self.chain(prior,seen)
                self.stages.append((path,receipt))

    def spec_for(self,receipt):
                matches=[]
                for name in receipt['source_files']:
                    if not name.endswith('.json'):continue
                    path=self.project/name;obj=self.json(path)
                    if obj.get('schema')=='ID2966-native-extension-spec-v1':matches.append((path,obj))
                need(len(matches)==1,"One-explicit-extension-spec")
                return matches[0]

    def normalize(self,elf,r,allocations,addresses):
                symbol=r['symbol'];index=symbol['index']
                if index==0:
                    if not r['symbol_index']: return r['addend']
                    need(symbol['name'] in addresses,"Unresolved-numeric-role-known")
                    return addresses[symbol['name']]+r['addend']
                if index==SHN_ABS:return symbol['value']+r['addend']
                section=elf.sections[index]
                need(section['name'] in allocations,"Reloc-target-actual-allocation")
                value=symbol['value'] if elf.kind==2 else allocations[section['name']]['originalVA']+symbol['value']
                return value+r['addend']

    def canonical(self,elf,allocations,addresses):
                return Counter((r['section'],r['offset'],r['type'],self.normalize(elf,r,allocations,addresses)) for r in elf.relocations)

    def providers(self,elf,rows,allocations,linked=False):
                out=[]
                for name,p in rows.items():
                    symbol=elf.symbol(name);section=elf.bysection[p['section']]
                    need(symbol['index']==section['index'] and symbol['type']==p['elf_type'] and symbol['size']==p['size'],"Actual-non-ABS-provider-"+name)
                    expected=p['originalVA'] if linked else p['originalVA']-allocations[p['section']]['originalVA']
                    need(symbol['value']==expected,"Provider-exact-offset-"+name)
                    offset=p['originalVA']-allocations[p['section']]['originalVA']
                    need(0<=offset<section['size'] and offset+p['size']<=section['size'],'Provider-view-within-real-body')
                    if p['elf_type']==2:need(section['flags']&4 and p['size']>0,"FUNC-has-real-executable-body")
                    out.append(dict(name=name,originalVA=p['originalVA'],size=p['size'],elf_type=p['elf_type'],section=p['section'],symbol_section_index=symbol['index'],ABS=False))
                return out

    def ram(self,elf,views,allocations,linked=False):
                base=elf.symbol('__tsl9v4160_ram');section=elf.sections[base['index']]
                need(base['index'] not in (0,SHN_ABS) and base['size']==35160 and section['type']==8 and section['size']==35160,"Single-real-NOBITS-RAM-storage")
                result=[]
                for name,offset in views.items():
                    sym=elf.symbol(name)
                    need(sym['index']==base['index'] and sym['type']==0 and sym['size']==0 and sym['value']-base['value']==offset,"RAM-address-view-only-"+name)
                    result.append(dict(name=name,offset=offset,originalVA=0x20004000+offset,type='section-relative NOTYPE zero-size address view',runtime_value_or_type_proved=False))
                return result

    def allocations(self,elf,allocations,linked=False):
                actual={s['name'] for s in elf.sections if s['flags']&2 and s['size']}
                need(actual==set(allocations),"No-hidden-or-missing-allocated-section")
                intervals=[]
                for name,row in allocations.items():
                    section=elf.bysection[name]
                    need(section['size']==row['bytes'] and section['flags']==row['flags'],"Exact-allocation-size-flags")
                    if linked:need(section['address']==row['originalVA'],"Exact-witness-original-VA")
                    if row['kind']=='RAM':
                        need(section['type']==8 and not section['data'],"RAM-no-fabricated-initializer")
                        continue
                    start=row['originalVA']-BASE;end=start+row['bytes']
                    need(0<=start<=end<=len(self.raw) and section['data']==self.raw[start:end],"All-original-carrier-bytes-exact")
                    intervals.append(dict(section=name,start=row['originalVA'],end=row['originalVA']+row['bytes'],kind=row['kind'],sha256=sha(section['data'])))
                intervals.sort(key=lambda x:x['start'])
                need(all(a['end']<=b['start'] for a,b in zip(intervals,intervals[1:])),"No-old-new-physical-overlap")
                return intervals


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--receipt',type=Path,required=True);parser.add_argument('--workspace',type=Path,default=WORKSPACE);parser.add_argument('--document',action='append',default=[]);parser.add_argument('--write',action='store_true');args=parser.parse_args()
    need(args.workspace.is_absolute() and args.workspace.is_dir(),'Existing-explicit-workspace')
    need(not args.write or not(HERE/'final-audit.json').exists(),'Sealed-review-is-read-only')
    review=Review(args.workspace.resolve()).run(args.receipt,args.document);data=(json.dumps(review,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    if args.write:(HERE/'review.json').write_bytes(data)
    else:need((HERE/'review.json').read_bytes()==data,'Read-only-byte-exact-review-replay')
    if(HERE/'final-audit.json').exists():
        seal=json.loads((HERE/'final-audit.json').read_bytes());need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Seal-state')
        need({p.name for p in HERE.iterdir() if p.is_file()}=={m['path'] for m in seal['members']}|{'final-audit.json'},'Seal-member-set')
        for member in seal['members']:
            raw=(HERE/member['path']).read_bytes();need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Seal-member-hash')
    print(json.dumps(dict(passed=True,review_sha256=sha(data),**review['counts'],remaining_undefined=len(review['undefined_role_ledger']),target_ready=False,native_bin=False)))

if __name__=="__main__":
    try:main()
    except Exception as e:
        print(json.dumps(dict(passed=False,error_class=type(e).__name__,code=str(e))));raise SystemExit(1)
