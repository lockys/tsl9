"""Independent static combined-current audit; --check never writes."""
import argparse, importlib.util, json, re, struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
loader=importlib.util.spec_from_file_location('materialized_preparation',HERE/'inspect.py');prep=importlib.util.module_from_spec(loader);loader.loader.exec_module(prep)
need,sha=prep.need,prep.sha
direct,indirect,signed=prep.helper.direct,prep.helper.indirect,prep.helper.signed
SCOPE=Path('apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20')
ROOT_ID='data-anchor-extension-de76ad7bf40a4255b34fffe96032ec85';ROOT_SHA='acb8df0bcef0e3d104c9c2b79735811d664fa6a8c44d0e7742b23127f77c8865'
NATIVE_ID='b42f6ce3796e433c896c9eaac22d18b0';NATIVE_SHA='09f3d31209b83b76d68f5fc147b497d7b50d73dcf097197b809b15d849d7a136'
PINS=['4a89d3d5d9c59e3594c4cf3c6996b7a68dbfc6a0a64730373f1e72a4d10d7ec5','9dab48568a48822fac4b200838eb3e9304d7c7c923713b16ea22d4499e9f89e3','bb882742dc04498dd68db763e55fde15cc69495c8353fe15865cfd36c29fbc9b','381935f087daabd5d373c5e8814d6bd40dee9830762fc234d222a298f01de4ea']


class Audit(prep.Preparation):
    def reused_storage(self,plan,before,elf,witness,alloc,addresses,added,old,now):
        ledger=[]
        for v in plan['required_existing_code_storage']:
            name=v['section'];s=elf.bysection[name];prior=before.bysection[name];p=elf.symbol(v['real_provider']);linked=witness.symbol(v['real_provider'])
            need(name in self.authoritative['allocations'] and name not in added and alloc[name]['originalVA']==v['originalVA'],'Required-code-is-actual-old-storage-not-new-allocation')
            need((s['type'],s['flags'],s['size'])==(1,6,v['bytes']) and s['data']==prior['data'] and sha(s['data'])==v['sha256'],'Required-old-code-original-bytes-type-flags-size')
            need(v['baseline_receipt_sha256']==prep.BASELINE_SHA and v['baseline_actual_object_sha256']==sha(before.raw),'Required-old-code-exact-baseline-provenance')
            need((p['index'],p['type'],p['size'],p['value'],p['binding'],p['other'])==(s['index'],v['provider_elf_type'],v['provider_size'],v['provider_section_value'],1,0),'Required-old-provider-preserves-FUNC-or-NOTYPE-view-role')
            need(linked['index']==witness.bysection[name]['index'] and linked['value']==v['originalVA']+p['value'] and linked['type']==p['type'] and linked['size']==p['size'],'Required-old-provider-actual-section-relative-numeric-witness')
            a=Counter({k:n for k,n in old.items()if k[0]==name});b=Counter({k:n for k,n in now.items()if k[0]==name});need(a==b and sum(a.values())==v['existing_RELA_count'] and v['new_module_must_not_reemit_existing_RELA'],'Required-old-full-semantic-RELA-retained-once')
            edges=[]
            for e in v['new_to_old_control_edges']:
                pc=e['sourcePC'];raw=self.current_snapshot['rows'][pc];d=direct(pc,len(raw),int.from_bytes(raw,'little'));need(raw.hex()==e['raw_hex'] and len(raw)==e['source_width'] and d is not None and d[1]==e['targetPC']==v['originalVA']+e['provider_addend'] and not e['is_fallthrough'],'Required-new-to-old-encoded-control-with-real-provider')
                edges.append(dict(sourcePC=pc,target=e['targetPC'],raw_hex=raw.hex()))
            ledger.append(dict(section=name,originalVA=v['originalVA'],bytes=v['bytes'],sha256=sha(s['data']),provider=v['real_provider'],provider_elf_type=p['type'],provider_size=p['size'],preserved_semantic_RELA=sum(a.values()),new_to_old_controls=edges))
        need(len(ledger)==64,'All64-required-old-code-storage-rows-explicitly-rechecked');return ledger

    def references(self,elf,alloc,addresses,added):
        by={}
        for r in elf.relocations:by.setdefault((r['section'],r['offset']),[]).append(r)
        controls=[];pairs=[];highs=set();instruction_rows={}
        for name,a in added.items():
            if a['kind']!='code':continue
            data=elf.bysection[name]['data'];offset=0
            while offset<len(data):
                width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2;raw=data[offset:offset+width];pc=a['originalVA']+offset;word=int.from_bytes(raw,'little');need(len(raw)==width,'Whole-new-instruction');instruction_rows[pc]=raw
                d=direct(pc,width,word)
                if d:
                    rs=[r for r in by.get((name,offset),[]) if(r['type'],self.normalize(elf,r,alloc,addresses))==d];need(len(rs)==1,'Every-new-raw-control-has-actual-exact-semantic-reference');controls.append(dict(sourcePC=pc,target=d[1],type=d[0],symbol=rs[0]['symbol']['name'],source_section=name))
                j=indirect(pc,width,word);need(j is None or j['kind']=='return-via-ra','No-new-unknown-indirect-site')
                if width==4 and word&127==0x17:highs.add(pc)
                offset+=width
            for r in elf.relocations:
                if r['section']!=name or r['type']not in(24,25):continue
                high=self.normalize(elf,r,alloc,addresses);owners=[(n,x)for n,x in added.items() if x['kind']=='code' and x['originalVA']<=high< x['originalVA']+x['bytes']];need(len(owners)==1,'LOW-anchors-own-new-code-HI');hn,ha=owners[0];ho=high-ha['originalVA'];hs=[x for x in by.get((hn,ho),[]) if x['type']==23];need(len(hs)==1,'One-own-HI20-record')
                hw=int.from_bytes(elf.bysection[hn]['data'][ho:ho+4],'little');lw=int.from_bytes(data[r['offset']:r['offset']+4],'little');need(hw&127==0x17 and(hw>>7)&31==(lw>>15)&31,'Raw-HI-LOW-register-chain');need(lw&127 in(3,0x13,0x67)if r['type']==24 else lw&127==0x23,'Raw-LOW-I-or-S-format')
                imm=signed(lw>>20,12)if r['type']==24 else signed(((lw>>25)<<5)|((lw>>7)&31),12);target=(high+signed(hw&0xfffff000,32)+imm)&0xffffffff;need(target==self.normalize(elf,hs[0],alloc,addresses),'Raw-PCREL-numeric-target-including-addend')
                pairs.append(dict(highPC=high,lowPC=a['originalVA']+r['offset'],low_type=r['type'],target=target,symbol=hs[0]['symbol']['name'],addend=hs[0]['addend']))
        need(len(controls)==188 and len(pairs)==91 and highs=={p['highPC']for p in pairs},'Every188-control-and91-own-pair-covered')
        need(Counter(p['low_type']for p in pairs)==Counter({24:67,25:24}),'Actual67-I24-S-pairs');return dict(controls=controls,pairs=pairs,instruction_rows=instruction_rows)

    def coverage(self,proof,rows,allrows):
        unique={i['va']:i for i in proof['instructions']};need(len(unique)==865 and set(unique)==set(rows),'Exact865-unique-instruction-union')
        for pc,i in unique.items():need(rows[pc].hex()==i['raw_hex'] and len(rows[pc])==i['bytes'],'All-proof-rows-equal-actual-original-instructions')
        union=set();graphs=[]
        for g in proof['graphs']:
            own={i['va']:i for i in g['instructions']};seen=set();pending=[g['entry']];external=[]
            while pending:
                pc=pending.pop()
                if pc in seen:continue
                if pc not in own:need(pc in allrows,'Every-external-tail-is-current-captured-code');external.append(pc);continue
                seen.add(pc);i=own[pc];raw=rows[pc];word=int.from_bytes(raw,'little');d=direct(pc,len(raw),word);j=indirect(pc,len(raw),word)
                if j:need(j['kind']=='return-via-ra','Only-return-indirect-in-new-body');edges=[]
                elif d:
                    call=(len(raw)==4 and word&127==0x6f and(word>>7)&31!=0)or(len(raw)==2 and word&0xe003==0x2001)
                    edges=[pc+len(raw)]if call else[d[1],pc+len(raw)]if d[0]in(16,44)else[d[1]]
                else:edges=[pc+len(raw)]
                need(set(edges)==set(i['successors']),'Raw-complete-CFG-successors-under-call-return-premise');pending+=edges
            need(seen==set(own),'Every-local-graph-node-reachable-no-span-filling');union|=seen;graphs.append(dict(entry=g['entry'],instructions=len(seen),external_tails=sorted(set(external)),recorded_span_hole_bytes=g['hole_bytes'],original_C_function_extent_proved=False))
        need(len(graphs)==43 and union==set(unique),'All43-entry-graphs-cover-the-same-physical-union');return dict(graphs=graphs,unique_instructions=len(unique),code_bytes=sum(len(v)for v in rows.values()),physical_code_fragments=44,shared_starts=proof['shared_instruction_starts'],holes_are_not_allocated=True)

    def native_audit(self,plan):
        base=self.workspace/SCOPE/'native';path=base/'build'/NATIVE_ID/'verification.json';need(sha(self.read(path))==NATIVE_SHA,'Final-native-receipt-pin');row=self.json(path)
        for n,d in row['source_files'].items():need(sha(self.read(base/n))==d,'Native-source-script-layout-pins')
        for n,d in row['tools'].items():self.pin_file(n,d)
        alloc={s['name']:dict(s,flags=6 if s['kind']=='code' else 2)for s in plan['sections']};defs={d['name']:d for d in plan['defined_symbols']};addresses={n:p['originalVA']for n,p in plan['expected_undefined_symbols'].items()};addresses.update({n:p['originalVA']for n,p in defs.items()});expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])for r in plan['relocations'])
        def gate(e):
            self.allocations(e,alloc);self.providers(e,defs,alloc);need(e.und()==set(plan['expected_undefined_symbols']),'All68-real-standalone-obligations-no-ABS-substitution');need(self.canonical(e,alloc,addresses)==expected,'Exact370-native-semantic-RELA-Counter')
            for name in defs:need(e.symbol(name)['binding']==1 and e.symbol(name)['other']==0,'Every-native-defined-view-or-helper-global-default-visibility')
        modes={}
        for mode in('c','cpp'):
            m=row['modes'][mode];folder=path.parent/mode;good=self.elf(m['object']);witness=self.elf(m['numeric_witness']);need(sha(good.raw)==m['object_sha256'] and sha(witness.raw)==m['numeric_witness_sha256'],'Native-actual-object-witness-hashes');gate(good);self.allocations(witness,alloc,True);fixtures=[]
            need(len(m['negative_fixture_records'])==49,'Final49-actual-negatives-each-language')
            for rec in m['negative_fixture_records']:
                bad=self.elf(rec['path']);need(sha(bad.raw)==rec['sha256'],'Negative-actual-file-hash');reason=None
                try:gate(bad)
                except ValueError as error:reason=str(error)
                need(reason is not None,'Every-actual-negative-rejected-by-independent-gate')
                for field in('original','mutated','symbol'):
                    if isinstance(rec.get(field),dict)and 'name'in rec[field]:
                        actual=(good if field=='original'else bad).symbol(rec[field]['name']);need(all(actual[k]==v for k,v in rec[field].items()),'Negative-metadata-reopened-exact')
                if rec.get('only_st_type_changed'):
                    s=good.symbol(rec['original']['name']);changed=bytearray(good.raw);changed[s['record_offset']+12]=(s['binding']<<4)|2;need(bad.raw==changed and s['type']==s['size']==0,'Canonical-address-negative-is-only-type-promotion')
                if rec['case']=='captured_actual_FUNC_section_changed_to_ABS':
                    s=good.symbol(rec['original']['name']);changed=bytearray(good.raw);struct.pack_into('<H',changed,s['record_offset']+14,prep.helper.SHN_ABS);need(bad.raw==changed and s['type']==2 and s['size']>0,'Real-captured-FUNC-only-SHNDX-mutated')
                fixtures.append(dict(case=rec['case'],path=rec['path'],sha256=sha(bad.raw),independent_rejection=reason))
            log=self.read(folder/'strict-link.log');need(not(folder/'strict-incomplete.elf').exists() and {n.decode()for n in re.findall(rb'undefined symbol: (\w+)',log)}==good.und(),'Native-strict-exact68-missing-and-no-ELF')
            modes[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),actual_negative_count=len(fixtures),fixtures=fixtures,strict_no_ELF=True)
        need(modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Native-C-CPP-byte-equality');return dict(receipt=str(path),receipt_sha256=NATIVE_SHA,modes=modes,total_actual_negatives=sum(m['actual_negative_count']for m in modes.values()),producer_executed=False)

    def consumer_proofs(self,plan,proof,rows,alloc,elf,witness,addresses):
        base=self.workspace/SCOPE/'consumer-proof';need(sha(self.read(base/'review.json'))=='a6c98ef2ccaec1f72102dd9dbefcc7118c718ae119def04c15c0f17ff9697373' and sha(self.read(base/'seal.json'))=='f6d9630e6d39ef4adac07ce1ed4582ef80321992452552708880ba14156319ee','Consumer-final-review-and-seal')
        seal=self.json(base/'seal.json');need(seal['passed'] and seal['sealed'],'Consumer-terminal-seal')
        for m in seal['members']:
            raw=self.read(base/m['path']);need(len(raw)==m['bytes'] and sha(raw)==m['sha256'],'Every-consumer-sealed-file')
        seeds=self.json(base/'seeds.json');need(len(seeds['confirmed_callable_seeds'])==35,'Thirty-five-conditioned-callable-seeds')
        for item in seeds['critical_raw_fields']:need(self.raw[item['PC']-0x8000:item['PC']-0x8000+len(item['raw_hex'])//2].hex()==item['raw_hex'],'Every-critical-raw-callable-consumer-field')
        for seed in seeds['confirmed_callable_seeds']:
            sym=elf.symbol(seed['canonical_symbol']);need(sym['type']==sym['size']==0 and sym['index']not in(0,prep.helper.SHN_ABS),'Original-callable-identities-remain-real-NOTYPE0')
            for p in seed['consumer_paths']:
                pc=p['source_HI_PC'];pair=self.raw[pc-0x8000:pc-0x8000+8];need(pair.hex()==p['raw_pair_hex'],'Callable-source-raw-pair');hi,low=struct.unpack('<II',pair);need(hi&127==0x17 and (hi>>7)&31==(low>>15)&31==(low>>7)&31==p['source_register'],'Callable-value-register-HI-LOW');need((pc+signed(hi&0xfffff000,32)+signed(low>>20,12))&0xffffffff==seed['address'],'Callable-materialization-exact-address')
                for q in p['path']:need(self.raw[q['PC']-0x8000:q['PC']-0x8000+q['bytes']].hex()==q['raw_hex'],'Selected-conditional-value-flow-path-actual-bytes')
        registration=seeds['registration_to_call'];need(registration['conditional_value_flow_only'] and not registration['slot_lifetime_alias_or_ROM_ordering_proved'],'Registration-consumer-is-conditional-not-global-closure')
        sink=registration['selected_slot_consumer'];raw=self.raw[sink['indirect_call_PC']-0x8000:sink['indirect_call_PC']-0x8000+2];j=indirect(sink['indirect_call_PC'],2,int.from_bytes(raw,'little'));need(j['kind']=='indirect-call' and j['target_register']==sink['pointer_register']==13,'Actual-selected-slot-JALR-a3')
        literal=self.json(base/'literal-proof.json');need(sha(self.read(base/'literal-proof.json'))=='3efabf4c99dccf3efbc27f849d7aeb35161dd8f91e8fe92902f740588e3b2322','Final-literal-proof-pin')
        for i in literal['critical_raw_fields']:need(rows[i['PC']].hex()==i['raw_hex'],'Every-literal-critical-field-current-actual-code')
        at=lambda pc:int.from_bytes(rows[pc],'little')
        z=at(0x10648);need(z&127==0x33 and(z>>7)&31==14 and(z>>15)&31==0 and(z>>20)&31==14 and(z>>12)&7==3 and z>>25==0,'Raw-SLTU-a4-zero-a4-is-SNEZ')
        need(at(0x1064c)==0x47c5,'Actual-LI-a5-17');z=at(0x1064e);need(z&127==0x33 and(z>>7)&31==15 and(z>>15)&31==14 and(z>>20)&31==15 and(z>>12)&7==0 and z>>25==1,'Actual-MUL-boolean-by17')
        hi,lo=at(0x10652),at(0x10656);need((0x10652+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff==0x1a4f4,'Actual-observed-RO-base')
        for pc,rd,rs,imm in[(0x1066e,15,14,0),(0x10676,15,13,0),(0x1067c,14,14,1)]:
            z=at(pc);need(z&0x707f==0x4003 and(z>>7)&31==rd and(z>>15)&31==rs and signed(z>>20,12)==imm,'Raw-one-byte-table-or-counter-load')
        need(at(0x1066c)==at(0x1067a)==0x973e and at(0x10686)==0x8bbd and 0x10676<0x1067c<0x10686,'Unscaled-ADD-and-u8-read-before-AND15')
        first={17*b for b in(0,1)};second={17*b+c+1 for b in(0,1)for c in range(256)};domain=first|second;need(domain==set(range(274)) and 17+255+1==273,'Conservative274-byte-union-from-all-u8-samples')
        for g in literal['local_CFG']:need(rows[g['PC']].hex()==g['raw_hex'],'Complete-current-10630-local-body-source')
        incoming=self.current_snapshot['direct_edges'];inside=[e for e in incoming if 0x10630<e['target']<0x1069e and not 0x10630<=e['sourcePC']<0x1069e];need(not inside,'No-current-combined-known-direct-bypass-into10630')
        need(not any(0x10630<e['target_originalVA']+e['target_addend']<0x1069e for e in self.expressions),'No-known-computed-relative-entry-bypasses-new-read-normalization')
        linear=[pc for pc,raw in rows.items()if not 0x10630<=pc<0x1069e and 0x10630<pc+len(raw)<0x1069e and direct(pc,len(raw),int.from_bytes(raw,'little'))is None and indirect(pc,len(raw),int.from_bytes(raw,'little'))is None];need(not linear,'No-current-combined-linear-bypass-into10630')
        ownhighs={p['highPC']for p in self.current_refs['pairs']};pointer_entries=[r for r in elf.relocations if r['type']not in(16,17,44,45) and 0x10630<self.normalize(elf,r,alloc,addresses)<0x1069e];need(all(r['type']in(24,25)and self.normalize(elf,r,alloc,addresses)in ownhighs for r in pointer_entries),'No-unexplained-materialized-interior-entry-into10630')
        selfedges=self.json(self.workspace/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json')['current_known_ingress']['self_PC_computed_edges'];need(len(selfedges)==32 and not any(0x10630<e['target']<0x1069e for e in selfedges),'Known-self-PC-edges-do-not-bypass10630-normalizer')
        copied=[];pieces=plan['observed_readonly_domains'][0]['coverage'];need(len(pieces)==7,'Seven-physical-domain-fragments');cursor=0x1a4f4;oldbytes=newbytes=0
        for p in pieces:
            a=alloc[p['section']];need(p['originalVA']==cursor and(a['originalVA'],a['bytes'],a['kind'])==(cursor,p['bytes'],'RO'),'Exact-union-once-without-hole-or-duplicate');cursor+=p['bytes'];oldbytes+=p['bytes']if p['existing']else 0;newbytes+=0 if p['existing']else p['bytes']
            for obj in(elf,witness):
                s=obj.bysection[p['section']];need((s['type'],s['flags'],s['size'])==(1,2,p['bytes']) and s['data']==self.raw[p['originalVA']-0x8000:cursor-0x8000],'Every-union-byte-original-including-one-byte-fragments')
                if obj is witness:need(s['address']==p['originalVA'],'Original-cross-section-read-union-placement')
            copied.append(dict(section=p['section'],originalVA=p['originalVA'],bytes=p['bytes'],existing=p['existing']))
        need(cursor==0x1a606 and oldbytes==45 and newbytes==229,'Exact274-union-old45-new229')
        for v in plan['required_existing_readonly_storage']:
            s=elf.bysection[v['section']];need(v['section'] in self.authoritative['allocations'] and sha(s['data'])==v['sha256'] and sum(r['section']==v['section']for r in elf.relocations)==v['existing_RELA_count'],'Three-old-readonly-carriers-and-full-RELA-retained')
            for item in v['symbols']:
                a=elf.symbol(item['name']);need((a['index'],a['type'],a['binding'],a['size'],a['value'],a['other'])==(s['index'],item['elf_type'],item['bind'],item['size'],item['section_value'],item['visibility']),'Old-OBJECT15-and-NOTYPE0-full-identities-preserved')
        canonical=elf.symbol('__tsl9v4160_address_1a4f4');firstsection=elf.bysection[pieces[0]['section']];need((canonical['index'],canonical['type'],canonical['size'],canonical['value'],canonical['binding'],canonical['other'])==(firstsection['index'],0,0,0,1,0) and firstsection['size']==36,'New-read-base-only-NOTYPE0-on-first-real36B-not-OBJECT274')
        return dict(conditional_callable_seeds=35,entry_helpers=43,original_C_ABI_or_global_slot_lifetime_proved=False,scheduler_consumer_is_retained_raw_evidence_not_new_provider=True,readonly_domain=dict(originalVA=0x1a4f4,bytes=274,read_width=1,read_offsets=list(range(274)),existing_bytes=oldbytes,new_bytes=newbytes,coverage=copied,current_known_direct_interior_bypass=[],counter255_offset=273,post_read_AND15_not_used_to_narrow_domain=True,original_C_same_object_proved=False))

    def anchor_ingress(self,elf,witness,alloc,addresses,added,refs,mode):
        snapshot=self.current_snapshot;rows=snapshot['rows'];before=self.authoritative['snapshot'];need(all(rows[p]==raw for p,raw in before['rows'].items()),'All-old-anchor-consumer-and-sink-code-still-exact')
        same=[r for r in elf.relocations if self.normalize(elf,r,alloc,addresses)&0xffffffff==0x1ab58];need(len(same)==1 and same[0]['type']==23 and same[0]['symbol']['name']=='__tsl9v4160_address_1ab58' and alloc[same[0]['section']]['originalVA']+same[0]['offset']==0xf9fa,'All-current-6672-base-references-exactly-one-original-HI')
        external=[e for e in snapshot['direct_edges']if 0xf9ec<=e['target']<0xfa24 and not 0xf9ec<=e['sourcePC']<0xfa24];need([(e['sourcePC'],e['target'])for e in external]==[(0xd022,0xf9ec)],'Current-all-code-known-direct-anchor-entry-only-original-normal-entry')
        fall=[]
        for pc,raw in rows.items():
            if not 0xf9ec<=pc<0xfa24 and 0xf9ec<=pc+len(raw)<0xfa24 and direct(pc,len(raw),int.from_bytes(raw,'little'))is None and indirect(pc,len(raw),int.from_bytes(raw,'little'))is None:fall.append(dict(sourcePC=pc,target=pc+len(raw)))
        need(not fall,'Current-all-code-no-external-linear-guard-bypass')
        pointers=[dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],target=self.normalize(elf,r,alloc,addresses),type=r['type'])for r in elf.relocations if r['type']not in(16,17,44,45) and 0xf9ec<=self.normalize(elf,r,alloc,addresses)<0xfa24];need(all(p['type']==24 and p['target']==0xf9fa for p in pointers),'No-new-unexplained-materialized-entry-into-anchor-consumer')
        need(not any(0xf9ec<=e['target_originalVA']+e['target_addend']<0xfa24 for e in self.expressions),'All534-relative-targets-avoid-anchor-consumer')
        earlier=self.json(self.workspace/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json');selfedges=earlier['current_known_ingress']['self_PC_computed_edges'];need(len(selfedges)==32 and not any(0xf9ec<=e['target']<0xfa24 for e in selfedges),'All-known-self-PC-edges-avoid-anchor-consumer')
        need(not any(0x1ab50<=p['target']<0x1ab60 for p in refs['pairs']),'All91-new-materializations-avoid-inherited-anchor-and-RO7-domain')
        sections=[dict(section=n,originalVA=a['originalVA'],bytes=a['bytes'],sha256=sha(elf.bysection[n]['data']))for n,a in alloc.items()if a['kind']=='code']
        return dict(passed=True,integrated_object_sha256=sha(elf.raw),numeric_witness_sha256=sha(witness.raw),captured_code_sections=sections,captured_code_section_count=len(sections),captured_instruction_count=len(rows),actual_RELA_count=len(elf.relocations),actual_canonical_base_HI_refs=len(same),actual_base_HI_PC=0xf9fa,known_external_direct_entries=external,known_external_linear_entries=fall,actual_noncontrol_consumer_references=pointers,new_materializations=refs['pairs'],new_materializations_to_anchor_domain=[],known_relative_targets_checked=len(self.expressions),known_self_PC_edges_checked=len(selfedges),known_finite_domains=16,known_guard_bypass=[],source='Independent full combined-current raw/RELA/provider scan; frozen CLI anchor proof itself covers only its baseline549',unknown_limits=['Arbitrary dynamic callers, register aliases/IRQ/context corruption, runtime mutation and opaque memory effects remain unknown.','Numeric anchor is zero-storage; no original C same-object or physical-unmapped claim.'])

    def run(self):
        preparation=super().run();base=self.authoritative;path=self.project/'build'/ROOT_ID/'verification.json';need(sha(self.read(path))==ROOT_SHA,'Final-ROOT-receipt-pin');self.chain(path);row=self.json(path);spec=self.json(self.project/'evidence/materialized-callbacks-integration.json');oldspec=self.json(self.project/'evidence/data-anchor-integration.json')
        need(spec['modules'][:-1]==oldspec['modules'] and len(spec['modules'])==2,'Only-inherited-RO7-plus-new-callback-module');m=spec['modules'][-1];need([m[k]for k in('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==PINS,'Four-frozen-native-core-pins')
        for key,digest in[('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:need(sha(self.read(self.project/m[key]))==m[digest],'Actual-staged-core-input-digest')
        plan=self.json(self.project/m['plan']);proof=self.json(self.project/m['cfg_evidence']);self.plan=plan;self.spec=base['callback_spec'];self.expressions=base['relative_expressions'];alloc=row['allocations'];providers=row['new_providers'];views=row['existing_code_views'];added={x['name']:dict(x,flags=6 if x['kind']=='code'else 2)for x in plan['sections']};defs={x['name']:x for x in plan['defined_symbols']}
        need(set(alloc)-set(base['allocations'])==set(added) and all(alloc[n]==v for n,v in base['allocations'].items()),'All550-old-allocations-plus-only48-declared-new-fragments')
        need(all(providers[n]==v for n,v in base['row']['new_providers'].items())and set(providers)-set(base['row']['new_providers'])==set(defs),'Every-old-provider-plus-exact-new83')
        need(Counter(x['elf_type']for x in defs.values())==Counter({2:43,0:36,1:4})and views==base['row']['existing_code_views']and row['existing_data_anchors']==base['row']['existing_data_anchors'],'Typed-helper-canonical-data-roles-and-existing-views-anchor-unchanged')
        addresses=dict(base['addresses']);addresses.update(spec['expected_undefined_symbols']);addresses.update({n:x['originalVA']for n,x in providers.items()});addresses.update({n:x['originalVA']for n,x in plan['expected_undefined_symbols'].items()})
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])for r in plan['relocations']);need(sum(delta.values())==370,'Declared370-new-semantic-RELA');native=self.native_audit(plan);modes={};certs={};sources=None
        for mode in('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;elf=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=base['objects'][mode];need(sha(elf.raw)==meta['integrated_sha256']and sha(witness.raw)==meta['numeric_witness_sha256'],'Final-actual-ROOT-artifact-pins')
            preserved=self.preserve_prior(before,elf);intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);self.providers(elf,providers,alloc);self.providers(witness,providers,alloc,True);self.relative(elf,alloc,addresses);self.anchor(elf);self.anchor(witness,True);self.code_views(elf,views,alloc,before);self.ram(elf,meta['RAM_views'],alloc);need(meta['RAM_views']==base['row']['modes'][mode]['RAM_views'],'All27-RAM-views-unchanged');self.fixed_layout(elf,witness,alloc,base['contracts'])
            for name in defs:need(elf.symbol(name)['binding']==1 and elf.symbol(name)['other']==0,'All-new-helper-canonical-and-RO-symbols-global-default-visibility')
            old=self.canonical(before,alloc,addresses);now=self.canonical(elf,alloc,addresses);need(not(old-now)and now-old==delta and sum(old.values())==6302,'Old6302-full-semantic-multiset-plus-only370')
            self.current_snapshot=self.control_snapshot(elf,alloc,addresses,before);refs=self.references(elf,alloc,addresses,added);self.current_refs=refs;reused=self.reused_storage(plan,before,elf,witness,alloc,addresses,added,old,now);coverage=self.coverage(proof,refs['instruction_rows'],self.current_snapshot['rows']);source=self.consumer_proofs(plan,proof,self.current_snapshot['rows'],alloc,elf,witness,addresses);cert=self.anchor_ingress(elf,witness,alloc,addresses,added,refs,mode)
            need(elf.und()==set(spec['expected_undefined_symbols'])and len(elf.und())==len(set(spec['expected_undefined_symbols'].values()))==25,'Exactly25-current-named-UND-and-distinct-addresses');roles=Counter()
            for name in elf.und():
                types={r['type']for r in elf.relocations if r['symbol']['name']==name};need(types,'Each-named-UND-used');d=bool(types&{16,17,44,45});mat=23 in types;roles['ROM'if name=='__tsl9v4160_rom_entry'else'mixed'if d and mat else'direct_only'if d else'materialized_only']+=1
            need(roles==Counter(materialized_only=24,ROM=1),'Actual-current-UND-use-classification')
            log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists()and {n.decode()for n in re.findall(rb'undefined symbol: (\w+)',log)}==elf.und(),'Strict-exact25-missing-fatal-no-ELF')
            globals_=[s for s in elf.symbols if s['binding']and s['index']not in(0,prep.helper.SHN_ABS)and elf.sections[s['index']]['flags']&2];locals_=[s for s in elf.symbols if not s['binding']and s['index']not in(0,prep.helper.SHN_ABS)and elf.sections[s['index']]['flags']&2];ind=Counter(x['kind']for x in self.current_snapshot['indirect_transfers'])
            modes[mode]=dict(object_sha256=sha(elf.raw),numeric_witness_sha256=sha(witness.raw),old_preservation=preserved,required_existing_code_storage=reused,allocated_global_symbols=len(globals_),allocated_full_locals=len(locals_),allocated_named_locals=sum(bool(s['name'])for s in locals_),allocated_unnamed_SECTION_locals=sum(not s['name']and s['type']==3 for s in locals_),file_backed_sections=len(intervals),old_semantic_RELA=sum(old.values()),new_semantic_RELA=sum(delta.values()),semantic_RELA=sum(now.values()),indirect_counts=dict(ind),undefined_roles=dict(roles),strict_no_ELF=True,CFG_coverage=coverage)
            certs[mode]=cert
            if sources is None:sources=source
            else:need(sources==source,'C-CPP-source-domain-evidence-identical')
        need(modes['c']==modes['cpp']and certs['c']==certs['cpp'],'C-CPP-current-artifact-metadata-and-full-ingress-equality');c=modes['c'];ind=c['indirect_counts']
        counts=dict(allocation_sections=len(alloc),file_backed_sections=c['file_backed_sections'],code_bytes=sum(a['bytes']for a in alloc.values()if a['kind']=='code'),RO_bytes=sum(a['bytes']for a in alloc.values()if a['kind']=='RO'),old_semantic_relocations=c['old_semantic_RELA'],new_semantic_relocations=c['new_semantic_RELA'],semantic_relocations=c['semantic_RELA'],allocated_global_symbols=c['allocated_global_symbols'],allocated_local_symbols=c['allocated_full_locals'],allocated_named_local_symbols=c['allocated_named_locals'],allocated_unnamed_SECTION_symbols=c['allocated_unnamed_SECTION_locals'],module_providers=len(providers),existing_code_views=len(views),existing_data_anchors=1,data_anchor_storage_bytes=0,RAM_views=27,RAM_NOBITS_bytes=35160,relative32_expressions=534,known_local_computed_dispatch_sites=16,indirect_call_sites=ind['indirect-call'],indirect_tail_sites=ind['non-return-indirect-jump'],return_sites=ind['return-via-ra'],undefined_symbols=25,undefined_roles=c['undefined_roles'],new_code_bytes=2658,new_RO_bytes=229,new_module_providers=len(defs),native_actual_negative_cases=native['total_actual_negatives'])
        docs=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/MATERIALIZED-CALLBACKS.md']+[str(SCOPE/x).replace('\\','/')for x in('README.md','REPLAY-NOTES.md','NEXT-WORK.md','native/README.md','consumer-proof/README.md')];document_hashes={p:sha(self.read(self.workspace/p))for p in docs};helpers={p:sha(self.read(self.workspace/p))for p in('scripts/stage-v4160-materialized-callbacks.py','scripts/deliver-v4160-materialized-callbacks.py')}
        return dict(schema='ID2966-independent-materialized-callbacks-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=ROOT_SHA,baseline_receipt=str(self.workspace/prep.BASELINE),baseline_receipt_sha256=prep.BASELINE_SHA,counts=counts,modes=modes,current_anchor_ingress=certs['c'],consumer_and_readonly_evidence=sources,standalone_native_review=native,reviewed_document_hashes=document_hashes,reviewed_delivery_helper_hashes=helpers,inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['Callable evidence is conditional selected value flow; original C ABI, global slot lifetime/alias/ROM/IRQ ordering remain unproved.','Read274 is a finite byte union across seven real fragments, not an original OBJECT274.','Anchor certificate scans combined current artifacts independently; frozen CLI anchor proof still covers only its baseline549.','Arbitrary dynamic entries, physical hardware/RAM/stack/BOOT/ROM and OTA acceptance remain unknown.'],target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=prep.WORKSPACE);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();need(a.workspace.is_absolute()and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-scope-write')
    report=Audit(a.workspace.resolve()).run();data=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if a.write:(HERE/'review.json').write_bytes(data)
    else:
        need((HERE/'review.json').read_bytes()==data,'Native-readonly-byte-exact-final-review');seal=json.loads((HERE/'final-audit.json').read_bytes());need(seal['passed']and seal['sealed']and seal['review_sha256']==sha(data),'Final-sealed-review-identity')
        for item in seal['members']:
            raw=(HERE/item['path']).read_bytes();need(len(raw)==item['bytes']and sha(raw)==item['sha256'],'All-final-sealed-checker-helper-members')
    print(json.dumps(dict(passed=True,readonly_byte_exact=bool(a.check),receipt=report['receipt'],receipt_sha256=report['receipt_sha256'],review_sha256=sha(data),counts=report['counts']),sort_keys=True))


if __name__=='__main__':
    try:main()
    except Exception as e:print(json.dumps(dict(passed=False,error_class=type(e).__name__,code=str(e))));raise SystemExit(1)
