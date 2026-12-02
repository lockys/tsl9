"""Independent static artifact audit; --check is entirely read-only and byte exact."""
import argparse
import importlib.util
import json
import re
import struct
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
loader = importlib.util.spec_from_file_location('callback_baseline_parser', HERE / 'inspect.py')
common = importlib.util.module_from_spec(loader)
loader.loader.exec_module(common)
need, sha, signed, direct, indirect = common.need, common.sha, common.signed, common.direct, common.indirect
BASE = common.BASE
SCOPE = Path('apk-analysis/tsl9-v4160-callback-bodies-2026-10-20')
ROOT_RECEIPT = 'table-extension-c0d5de329b174882b7261bdce816e4ab'
ROOT_SHA = 'd4317cde86dbfcb0d5d0822119c7a9d5d9767af9789e0559fe26e89396fb22e8'
NATIVE_RECEIPT = 'b4494a3ada44425bb61a0071951b11eb'
NATIVE_SHA = '612b4d073ffd4676070b94c20afd12442db11f46c2d2a3d72d977e7d5e2f3b62'
PINS = ['4dbc0ab9a6caf71649cbeec11c06fcf6a30db1dc418fe1bc25856d838bfe6af8', 'd5b17feb7240a3b7772c6786546c9af07be27433f92549d153b29fa4484442ca', '7a956070926e51f0f2156d9a9adaa7a3ee41adde1b5e619448ee5214de849269', '85ac8af58a61656af9f3c02c0db3963c9f759d78504b69da97cb9d96c3a5e48b']


class Audit(common.Review):
    def references(self, elf, alloc, addresses, added):
        relby = {}
        for r in elf.relocations: relby.setdefault((r['section'], r['offset']), []).append(r)
        controls, pairs, highs = [], [], set()
        for name, a in added.items():
            data = elf.bysection[name]['data']; offset = 0
            while offset < len(data):
                width = 4 if int.from_bytes(data[offset:offset+2], 'little') & 3 == 3 else 2
                need(offset+width <= len(data), 'New-instruction-complete')
                pc = a['originalVA']+offset; word = int.from_bytes(data[offset:offset+width], 'little')
                d = direct(pc, width, word)
                if d:
                    rs = [r for r in relby.get((name, offset), []) if (r['type'], self.normalize(elf, r, alloc, addresses)) == d]
                    need(len(rs) == 1, 'Every-new-raw-direct-has-one-actual-semantic-RELA')
                    controls.append(dict(pc=pc, width=width, type=d[0], target=d[1], symbol=rs[0]['symbol']['name']))
                need(indirect(pc, width, word) is None or indirect(pc, width, word)['kind'] == 'return-via-ra', 'No-new-unknown-indirect-transfer')
                if width == 4 and word & 127 == 0x17: highs.add(pc)
                offset += width
            for r in elf.relocations:
                if r['section'] != name or r['type'] not in (24,25): continue
                highpc = self.normalize(elf,r,alloc,addresses)
                owners = [(n,x) for n,x in added.items() if x['originalVA'] <= highpc < x['originalVA']+x['bytes']]
                need(len(owners)==1,'New-LOW-anchors-actual-own-HI')
                hn,ha = owners[0]; ho = highpc-ha['originalVA']
                hs = [h for h in relby.get((hn,ho),[]) if h['type']==23]; need(len(hs)==1,'Exactly-one-HI20-record')
                hw = int.from_bytes(elf.bysection[hn]['data'][ho:ho+4],'little'); lw = int.from_bytes(data[r['offset']:r['offset']+4],'little')
                need(hw & 127 == 0x17 and (hw>>7)&31 == (lw>>15)&31, 'Raw-AUIPC-LOW-register-chain')
                need(lw&127 in (3,0x13,0x67) if r['type']==24 else lw&127==0x23, 'Raw-LOW-I-or-S-opcode')
                imm = signed(lw>>20,12) if r['type']==24 else signed(((lw>>25)<<5)|((lw>>7)&31),12)
                target = (highpc+signed(hw&0xfffff000,32)+imm)&0xffffffff
                need(target==self.normalize(elf,hs[0],alloc,addresses),'Raw-PCREL-target-including-addend')
                pairs.append(dict(highPC=highpc,lowPC=a['originalVA']+r['offset'],low_type=r['type'],target=target,symbol=hs[0]['symbol']['name'],addend=hs[0]['addend']))
        need(highs=={p['highPC'] for p in pairs} and len(controls)==12 and len(pairs)==16,'Complete12-controls-and16-HI-LOW-pairs')
        need(Counter(p['low_type'] for p in pairs)==Counter({24:9,25:7}),'Nine-I-seven-S-pairs')
        need(sum(p['symbol']=='__tsl9v4160_ram' for p in pairs)==14,'Exactly14-real-RAM-carrier-address-references')
        return dict(direct_controls=controls,PC_relative_pairs=pairs)

    def standalone(self, plan):
        base=self.workspace/SCOPE/'native'; path=base/'build'/NATIVE_RECEIPT/'verification.json'
        need(sha(self.read(path))==NATIVE_SHA,'Final-component-receipt-pin'); row=self.json(path)
        need(row['passed'] and row['source_firmware_sha256']==common.FW_SHA,'Component-fixed-carrier')
        for n,d in row['source_files'].items(): need(sha(self.read(base/n))==d,'Component-source-pin')
        for n,d in row['tools'].items(): self.pin_file(n,d)
        alloc={s['name']:dict(s,flags=6) for s in plan['sections']}; defs={s['name']:s for s in plan['defined_symbols']}
        addresses={n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()}; addresses.update({n:s['originalVA'] for n,s in defs.items()})
        expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        def gate(elf):
            self.allocations(elf,alloc); self.providers(elf,defs,alloc)
            need(elf.und()==set(plan['expected_undefined_symbols']),'Component-no-numeric-ABS-dependency-provider')
            for n,d in plan['expected_undefined_symbols'].items():
                sym=elf.symbol(n); need(sym['index']==0 and sym['size']==0,'Strict-component-UND-no-body')
            need(self.canonical(elf,alloc,addresses)==expected,'Exact-component-semantic-RELA-Counter')
        out={}
        for mode in ('c','cpp'):
            meta=row['modes'][mode]; folder=path.parent/mode; good=self.elf(meta['object']); witness=self.elf(meta['numeric_witness'])
            need(sha(good.raw)==meta['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Component-artifact-hashes'); gate(good); self.allocations(witness,alloc,True)
            need(len(meta['negative_fixture_records'])==12,'Exactly12-actual-fixtures-per-language'); fixtures=[]
            for record in meta['negative_fixture_records']:
                bad=self.elf(record['path']); need(Path(record['path']).parent.resolve()==folder.resolve() and sha(bad.raw)==record['sha256'],'Actual-negative-path-and-hash')
                reason=None
                try: gate(bad)
                except ValueError as e: reason=str(e)
                need(reason is not None,'Every-actual-negative-independently-rejected')
                if record['case']=='captured_actual_FUNC_section_changed_to_ABS':
                    sym=good.symbol(record['original']['name']); mutation=bytearray(good.raw); struct.pack_into('<H',mutation,sym['record_offset']+14,common.SHN_ABS)
                    need(bad.raw==mutation and sym['type']==2 and sym['size']==168,'Actual-FUNC-only-st-shndx-ABS-mutation')
                if record.get('only_st_type_changed'):
                    sym=good.symbol(record['original']['name']); mutation=bytearray(good.raw); mutation[sym['record_offset']+12]=(sym['binding']<<4)|2
                    need(bad.raw==mutation and sym['type']==sym['size']==0,'Original-canonical-view-only-type-mutated')
                for field in ('original','mutated','symbol'):
                    if field in record:
                        declared=record[field]; actual=(good if field=='original' else bad).symbol(declared['name'])
                        need(all(actual[k]==v for k,v in declared.items()),'Negative-serialized-metadata-reopened-and-exact')
                fixtures.append(dict(case=record['case'],path=record['path'],sha256=sha(bad.raw),independent_rejection=reason))
            log=self.read(folder/'strict-link.log')
            strict=[c for c in meta['commands'] if c['exit'] and any('strict' in a and a.endswith('.elf') for a in c['argv'])]
            need(len(strict)==1 and strict[0]['exit']!=0,'Recorded-strict-link-failed')
            outputs=[Path(c['argv'][c['argv'].index('-o')+1]) for c in strict]
            need(all(not x.exists() for x in outputs) and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Exact-four-missing-strict-fatal-and-no-ELF')
            out[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),actual_negative_cases=fixtures,strict_no_ELF=True)
        need(out['c']['object_sha256']==out['cpp']['object_sha256'] and out['c']['witness_sha256']==out['cpp']['witness_sha256'],'Component-C-CPP-byte-equality')
        return dict(receipt=str(path),receipt_sha256=NATIVE_SHA,modes=out)

    def source_proofs(self, plan, proof, snapshot, references, elf, alloc, addresses):
        folder=self.workspace/SCOPE; pins={'triage/triage.json':'90299c2dbd34f6127113848aea946bd8ac9830ce147f610eb87e559e13c698a2','triage/relationships.json':'c3dd6418c2907c1cfd1f465accd1b91e480b01d105c907bbbcb605e11877f7d6','materialized-review/review.json':'e3a52835ccec2cc2f64dec016a4b42104a7000844684bafbebf71c0e4663131d','materialized-review/seal.json':'b63bf07406e370566eff2b8f18ea2179cc614519beb79278eec4ecd9740ec233'}
        for n,d in pins.items(): need(sha(self.read(folder/n))==d,'Sealed-source-proof-pin')
        material=self.json(folder/'materialized-review/review.json'); seal=self.json(folder/'materialized-review/seal.json')
        need(seal['passed'] and seal['sealed'],'Consumer-proof-sealed')
        for m in seal['members']:
            data=self.read(folder/'materialized-review'/m['path']); need(len(data)==m['bytes'] and sha(data)==m['sha256'],'Consumer-proof-every-sealed-member')
        triage=self.json(folder/'triage/triage.json'); relations=self.json(folder/'triage/relationships.json')
        need(triage['passed'] and len(triage['graphs'])==2 and len(proof['instructions'])==115,'Two-sealed-raw-callback-graphs')
        rows=snapshot['rows']; graphs=[]
        for graph in triage['graphs']:
            own={i['va']:i for i in graph['instructions']}; visited=set(); pending=[graph['entry']]
            while pending:
                pc=pending.pop()
                if pc in visited: continue
                need(pc in own,'Every-callback-local-successor-captured'); visited.add(pc); i=own[pc]; raw=bytes.fromhex(i['raw_hex'])
                need(rows[pc]==raw and len(raw)==i['bytes'],'Sealed-CFG-row-current-original-byte-equality')
                d=direct(pc,len(raw),int.from_bytes(raw,'little')); j=indirect(pc,len(raw),int.from_bytes(raw,'little'))
                if j: need(j['kind']=='return-via-ra' and not i['successors'],'Only-RET-terminal')
                elif d:
                    word=int.from_bytes(raw,'little'); call=(len(raw)==4 and word&127==0x6f and (word>>7)&31!=0) or (len(raw)==2 and word&0xe003==0x2001)
                    expected=[pc+len(raw)] if call else [d[1],pc+len(raw)] if d[0] in(16,44) else [d[1]]
                    need(set(i['successors'])==set(expected),'Raw-CFG-control-successors-exact-call-return-premise')
                else: need(i['successors']==[pc+len(raw)],'Raw-linear-successor')
                pending.extend(i['successors'])
            need(visited==set(own) and not graph['hole_bytes'],'All-reachable-instructions-no-filled-holes')
            graphs.append(dict(entry=graph['entry'],bytes=sum(i['bytes'] for i in own.values()),instructions=len(own),all_local_successors_captured=True,source_C_ABI_proved=False))
        need([g['bytes'] for g in graphs]==[168,184] and sum(g['instructions'] for g in graphs)==115,'168-plus184-exact-reachable-union')
        reuse=[]
        for v in plan['required_existing_code_storage']:
            sec=elf.bysection[v['section']]; old=self.retained['objects']['c'].bysection[v['section']]; sym=elf.symbol(v['real_provider'])
            need(sec['data']==old['data'] and len(sec['data'])==v['bytes'] and sha(sec['data'])==v['sha256'],'Whole-required-old-provider-storage-reused-once')
            need((sym['type'],sym['size'],sym['value'],sym['index'])==(2,v['bytes'],0,sec['index']),'True-FUNC-provider-not-numeric-address')
            need(len([r for r in elf.relocations if r['section']==v['section']])==v['existing_RELA_count'],'Whole-old-provider-RELA-preserved')
            for e in v['new_to_old_control_edges']:
                raw=rows[e['sourcePC']]; need(raw.hex()==e['raw_hex'] and direct(e['sourcePC'],len(raw),int.from_bytes(raw,'little'))==(17,e['targetPC']),'Six-raw-calls-to-actual-old-providers')
            reuse.append(dict(originalVA=v['originalVA'],bytes=v['bytes'],RELA=v['existing_RELA_count'],encoded_new_calls=len(v['new_to_old_control_edges'])))
        need(sorted((p['highPC'],p['lowPC'],p['target'],p['low_type']) for p in references['PC_relative_pairs'])==sorted((p['highPC'],p['lowPC'],p['target'],24 if p['low_format']=='I' else 25) for p in plan['PCREL_pairs']),'Independent-raw-pair-ledger-matches-source-plan')
        chains=[]
        for chain in material['callback_proof']['wrapper_chains']:
            start=chain['entry']; end=chain['tail_PC']+4; raw=b''.join(rows[pc] for pc in sorted(rows) if start<=pc<end)
            need(raw.hex()==chain['raw_hex'] and raw[:4].hex()=='ae862a86','Actual-wrapper-argument-moves-and-all-bytes')
            hi=int.from_bytes(rows[chain['materialization_HI_PC']],'little'); low=int.from_bytes(rows[chain['LOW_PC']],'little')
            need((hi&127,(hi>>7)&31,low&127,(low>>7)&31,(low>>15)&31)==(0x17,15,0x13,15,15),'Wrapper-materializes-actual-a5')
            need((chain['materialization_HI_PC']+signed(hi&0xfffff000,32)+signed(low>>20,12))&0xffffffff==chain['address'],'Wrapper-a5-exact-callback-address')
            for pc in sorted(p for p in rows if chain['LOW_PC']<p<chain['tail_PC']):
                word=int.from_bytes(rows[pc],'little'); need(len(rows[pc])==4 and word&127 in(3,0x13,0x17) and (word>>7)&31 not in(12,13,15),'Wrapper-post-materialization-does-not-clobber-a2-a3-a5-or-call')
            tail=rows[chain['tail_PC']]; need(direct(chain['tail_PC'],4,int.from_bytes(tail,'little'))==(17,0xf47e) and (int.from_bytes(tail,'little')>>7)&31==0,'Actual-unlinked-wrapper-tail-to-F47E'); chains.append(dict(entry=start,callback=chain['address'],tailPC=chain['tail_PC']))
        exact={0xf48e:'0dc2',0xf490:'09e7',0xf498:'8297',0xf4ba:'3ec6',0xf4bc:'3ac4',0xf4c2:'2247',0xf4c4:'b247',0xf4c6:'71fb',0xf4c8:'3e85'}
        for pc,raw in exact.items(): need(rows[pc].hex()==raw,'Actual-F47E-selected-path-guard-register-and-stack-token')
        need(direct(0xf48e,2,int.from_bytes(rows[0xf48e],'little'))==(44,0xf4b0) and direct(0xf490,2,int.from_bytes(rows[0xf490],'little'))==(44,0xf49a),'Entry-a2-zero-and-a4-nonzero-skip-F498')
        call=indirect(0xf498,2,int.from_bytes(rows[0xf498],'little')); need(call['target_register']==15 and call['link_register']==1,'Selected-C-JALR-a5')
        external=[e for e in snapshot['direct_edges'] if 0xf47e<=e['target']<0xf4d0 and not 0xf47e<=e['sourcePC']<0xf4d0]
        need({(e['sourcePC'],e['target']) for e in external}=={(c['tailPC'],0xf47e) for c in chains},'Current-all-known-direct-F47E-incoming-only-four-normal-entries')
        # Every declared relative expression is already checked against true native providers.
        relative_entries=[e['target_originalVA']+e['target_addend'] for e in self.expressions]
        need(not any(0xf47e<=t<0xf4d0 for t in relative_entries),'No-current-known-relative-table-bypasses-F47E-guards')
        setters=[]
        for item in material['pointer_setters']:
            pc=item['HI_PC']; word=int.from_bytes(rows[pc],'little'); low=int.from_bytes(rows[pc+4],'little')
            need(word&127==0x17 and (word>>7)&31==15 and low&127==0x13 and (low>>7)&31==(low>>15)&31==15,'Actual-pointer-setter-HI-LOW-a5')
            need((pc+signed(word&0xfffff000,32)+signed(low>>20,12))&0xffffffff==item['address'],'Actual-1A430-454-478-pointer-value')
            pstorepc=item['pointer_store_PC']; pstore=int.from_bytes(rows[pstorepc],'little'); phigh=int.from_bytes(rows[pstorepc-4],'little')
            need(pstore&0x707f==0x2023 and (pstore>>20)&31==15 and (pstore>>15)&31==(phigh>>7)&31==14 and phigh&127==0x17,'Actual-pointer-SW-a5-via-AUIPC-a4')
            pimm=signed(((pstore>>25)<<5)|((pstore>>7)&31),12)
            need((pstorepc-4+signed(phigh&0xfffff000,32)+pimm)&0xffffffff==0x2000bf88,'Actual-local-pointer-address-BF88')
            raw=rows[item['limit_constant_PC']]; v=int.from_bytes(raw,'little')
            if len(raw)==2: need(v&0xe003==0x4001 and (v>>7)&31==15,'Limit-C-LI-a5'); value=signed(((v>>12)&1)<<5|((v>>2)&31),6)
            else: need(v&0x707f==0x13 and (v>>7)&31==15 and (v>>15)&31==0,'Limit-LI-a5'); value=signed(v>>20,12)
            need(value==item['limit'],'Per-pointer-exact17-17-53')
            if item.get('tail_PC'): need(direct(item['tail_PC'],len(rows[item['tail_PC']]),int.from_bytes(rows[item['tail_PC']],'little'))[1]==(0xefb4 if item['limit']==17 else 0xefbe),'Actual-shared-setter-tail')
            storepc=item['limit_store_PC']; store=int.from_bytes(rows[storepc],'little'); high=int.from_bytes(rows[storepc-4],'little')
            need(store&0x707f==0x1023 and (store>>20)&31==15 and (store>>15)&31==(high>>7)&31==14 and high&127==0x17,'Actual-shared-SH-a5-via-AUIPC-a4')
            storeimm=signed(((store>>25)<<5)|((store>>7)&31),12)
            need((storepc-4+signed(high&0xfffff000,32)+storeimm)&0xffffffff==0x2000bf86,'Actual-local-limit-address-BF86')
            setters.append(dict(address=item['address'],limit=value,limit_constant_PC=item['limit_constant_PC'],limit_store_PC=item['limit_store_PC']))
        return dict(graphs=graphs,required_old_providers=reuse,wrapper_chains=chains,selected_F498_condition='entry_a2 != 0 and entry_a4 == 0; a5 is wrapper-selected and unchanged on that local path',zero_a2_path='saved a5 is reloaded after F1C2 and passed to90B0 as key; no F498 call on this branch',current_known_external_direct_entries=external,known_relative_bypass_count=0,arbitrary_indirect_entry_or_ABI_proved=False,pointer_setters=setters,documented_corrections=[material['erratum']],future_1AB58_proposal_not_admitted=True)

    def root_negatives(self, row, path, alloc, providers, views, addresses):
        output={}
        for mode in ('c','cpp'):
            folder=path.parent/mode; results=[]
            for name in ('COUNTERCASE-ABS-provider.o','COUNTERCASE-ABS-existing-code-view.o'):
                bad=self.elf(folder/name); reason=None
                try:
                    self.providers(bad,providers,alloc)
                    self.code_views(bad,views,alloc,self.retained['objects'][mode])
                except ValueError as error: reason=str(error)
                need(reason is not None,'Actual-ROOT-ABS-provider-or-code-view-rejected')
                actual_abs=[dict(name=s['name'],type=s['type'],size=s['size']) for s in bad.symbols if s['name'] in set(providers)|set(views) and s['index']==common.SHN_ABS]
                need(len(actual_abs)==1,'One-actual-ROOT-provider-view-made-ABS')
                results.append(dict(path=str(folder/name),sha256=sha(bad.raw),mutated=actual_abs[0],independent_rejection=reason))
            for record in row['modes'][mode]['relative32_actual_countercases']:
                bad=self.elf(record['path']); need(sha(bad.raw)==record['sha256'],'Actual-ROOT-relative-negative-hash')
                names={s['name'] for s in bad.sections if s['flags']&2 and s['size']}
                matches=[]
                for m in self.spec['modules']:
                    mp=self.json(self.project/m['plan'])
                    if {s['name'] for s in mp['sections']}==names: matches.append(mp)
                need(len(matches)==1,'Negative-owns-one-actual-module-plan'); mp=matches[0]
                ma={s['name']:dict(s,flags=6 if s['kind']=='code' else 2) for s in mp['sections']}; expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in mp['relocations']); reason=None
                try:
                    self.allocations(bad,ma)
                    need(self.canonical(bad,ma,addresses)==expected,'Exact-ROOT-module-semantic-RELA-multiset')
                    self.relative(bad,ma,addresses)
                except ValueError as error: reason=str(error)
                need(reason is not None,'Actual-ROOT-relative-negative-rejected')
                results.append(dict(path=record['path'],sha256=sha(bad.raw),kind=record['kind'],independent_rejection=reason))
            output[mode]=results
        return output

    def run(self):
        baseline=self.baseline_contract(); prior=self.retained['row']; before=self.retained['objects']
        path=self.project/'build'/ROOT_RECEIPT/'verification.json'; need(sha(self.read(path))==ROOT_SHA,'Final-ROOT-receipt-pin'); self.chain(path); row=self.json(path); _,self.spec=self.spec_for(row)
        need(self.spec['modules'][:-1]==self.retained['spec']['modules'],'Every-old-module-exact-preserved')
        need(sha(self.read(self.project/'verify-table-extension.py'))=='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd','Frozen-generic-unchanged')
        module=self.spec['modules'][-1]; need([module[k] for k in('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==PINS,'Four-final-native-pins')
        for k,d in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]: need(sha(self.read(self.project/module[k]))==module[d],'Actual-source-pin')
        plan=self.json(self.project/module['plan']); proof=self.json(self.project/module['cfg_evidence']); self.plan=plan
        self.expressions=[]
        for m in self.spec['modules']: self.expressions.extend(self.json(self.project/m['plan']).get('relative32_expressions',[]))
        need(self.expressions==self.retained['relative_expressions'] and len(self.expressions)==534,'All534-old-relative-expressions-exact-no-new-words')
        alloc=row['allocations']; providers=row['new_providers']; views=row['existing_code_views']; added={s['name']:dict(s,flags=6) for s in plan['sections']}; defs={s['name']:s for s in plan['defined_symbols']}
        need(set(alloc)-set(prior['allocations'])==set(added) and len(added)==2 and views==prior['existing_code_views'],'Only-two-new-code-storage-no-view-or-RO-changes')
        need(set(providers)-set(prior['new_providers'])==set(defs) and Counter(d['elf_type'] for d in defs.values())==Counter({2:2,0:2}),'Two-FUNC-helpers-two-original-NOTYPE-identities')
        addresses=dict(self.spec['expected_undefined_symbols']); addresses.update({n:s['originalVA'] for n,s in providers.items()}); addresses.update({n:s['originalVA'] for n,s in views.items()}); addresses.update(self.retained['addresses'])
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations']); need(sum(delta.values())==44,'Actual44-new-RELA-records')
        native=self.standalone(plan); root_negative=self.root_negatives(row,path,alloc,providers,views,addresses); modes={}; current_ref=None; source_result=None
        for mode in ('c','cpp'):
            meta=row['modes'][mode]; folder=path.parent/mode; elf=self.elf(meta['integrated_object']); witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf')
            need(sha(elf.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Current-actual-ROOT-object-witness-hashes')
            preserved=self.preserve_candidate(mode,elf,witness,alloc,addresses,providers,views,self.expressions,delta)
            intervals=self.allocations(elf,alloc); self.allocations(witness,alloc,True); self.providers(elf,providers,alloc); self.providers(witness,providers,alloc,True); self.relative(elf,alloc,addresses)
            self.ram(elf,meta['RAM_views'],alloc); self.ram(witness,meta['RAM_views'],alloc,True); need(meta['RAM_views']==prior['modes'][mode]['RAM_views'],'Every27-old-RAM-view-preserved')
            snapshot=self.control_snapshot(elf,alloc,addresses,before[mode]); references=self.references(elf,alloc,addresses,added)
            old_snapshot=self.control_snapshot(before[mode],prior['allocations'],addresses,before[mode]); new_direct=[e for e in snapshot['direct_edges'] if e['source_section'] in added]
            need(Counter((e['sourcePC'],e['target'],e['type']) for e in snapshot['direct_edges'])==Counter((e['sourcePC'],e['target'],e['type']) for e in old_snapshot['direct_edges'])+Counter((e['sourcePC'],e['target'],e['type']) for e in new_direct),'Only-twelve-declared-new-controls-added')
            source=self.source_proofs(plan,proof,snapshot,references,elf,alloc,addresses)
            # Adding these bodies gives only6 external calls, all to unchanged true providers;
            # the other6 edges stay within their new local CFGs. Thus no inherited guard/read region gains a new ingress.
            external=[e for e in new_direct if e['target'] not in {i['va'] for i in proof['instructions']}]
            need(len(external)==6 and {e['target'] for e in external}=={0x82a8,0x9124,0xf1c2},'Current-new-external-ingress-only-three-old-normal-entry-providers')
            need(elf.und()==set(self.spec['expected_undefined_symbols']) and len(elf.und())==61 and len(set(self.spec['expected_undefined_symbols'].values()))==61,'Actual61-named-UND-distinct-VA')
            roles=Counter(); undledger=[]
            for name in sorted(elf.und()):
                ts=sorted({r['type'] for r in elf.relocations if r['symbol']['name']==name}); need(ts,'Every-named-UND-actually-used'); d=bool(set(ts)&{16,17,44,45}); m=23 in ts
                role='ROM' if name=='__tsl9v4160_rom_entry' else 'mixed' if d and m else 'direct_only' if d else 'materialized_only'; roles[role]+=1; undledger.append(dict(name=name,originalVA=self.spec['expected_undefined_symbols'][name],types=ts,role=role))
            need(roles==Counter({'materialized_only':60,'ROM':1}),'Actual-current-UND-use-role-classification')
            log=self.read(folder/'strict-final-link.log'); need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==elf.und(),'Current-strict-exact61-missing-no-ELF')
            all_globals=[s for s in elf.symbols if s['binding'] and s['index'] not in(0,common.SHN_ABS) and elf.sections[s['index']]['flags']&2]; locals_=[s for s in elf.symbols if not s['binding'] and s['index'] not in(0,common.SHN_ABS) and elf.sections[s['index']]['flags']&2]
            ind=Counter(j['kind'] for j in snapshot['indirect_transfers'])
            modes[mode]=dict(object_sha256=sha(elf.raw),numeric_witness_sha256=sha(witness.raw),preservation=preserved,allocated_sections=len(alloc),file_backed_sections=len(intervals),code_bytes=sum(a['bytes'] for a in alloc.values() if a['kind']=='code'),RO_bytes=sum(a['bytes'] for a in alloc.values() if a['kind'] not in('code','RAM')),globals=len(all_globals),full_locals=len(locals_),named_locals=sum(bool(s['name']) for s in locals_),unnamed_SECTION_locals=sum(not s['name'] and s['type']==3 for s in locals_),indirect_counts=dict(ind),undefined_roles=dict(roles),undefined_ledger=undledger,current_known_ingress=dict(new_direct_controls=len(new_direct),new_external_edges=external,no_new_ingress_into_inherited_finite_or_literal_guard_regions=True,arbitrary_indirect_incoming_unknown=True),strict_no_ELF=True)
            if current_ref is None: current_ref=references; source_result=source
            else: need(current_ref==references and source_result==source,'C-CPP-source-proof-and-reference-equality')
        need(modes['c']==modes['cpp'],'All-current-C-CPP-bytes-metadata-equal')
        c=modes['c']; ind=c['indirect_counts']; counts=dict(allocation_sections=c['allocated_sections'],file_backed_sections=c['file_backed_sections'],code_bytes=c['code_bytes'],RO_bytes=c['RO_bytes'],file_payload_bytes=c['code_bytes']+c['RO_bytes'],old_semantic_relocations=sum(self.retained['counters']['c'].values()),new_semantic_relocations=sum(delta.values()),semantic_relocations=sum(self.retained['counters']['c'].values())+sum(delta.values()),allocated_global_symbols=c['globals'],allocated_local_symbols=c['full_locals'],allocated_named_local_symbols=c['named_locals'],allocated_unnamed_SECTION_symbols=c['unnamed_SECTION_locals'],module_providers=len(providers),existing_code_views=len(views),RAM_views=len(row['modes']['c']['RAM_views']),RAM_NOBITS_bytes=35160,relative32_expressions=len(self.expressions),indirect_call_sites=ind.get('indirect-call',0),indirect_tail_sites=ind.get('non-return-indirect-jump',0),return_sites=ind.get('return-via-ra',0),known_local_computed_dispatch_sites=16,known_relative_table_dispatch_sites=14,self_PC_dispatch_sites=2,undefined_symbols=len(c['undefined_ledger']),undefined_role_counts=c['undefined_roles'],new_callback_bytes=352,new_callback_instructions=115,new_callback_symbols=4)
        docs=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/CALLBACK-BODIES.md']+[str(SCOPE/x).replace('\\','/') for x in ['README.md','REPLAY-NOTES.md','NEXT-WORK.md','native/README.md','triage/README.md','materialized-review/README.md']]
        documents={p:sha(self.read(self.workspace/p)) for p in docs}
        return dict(schema='ID2966-independent-callback-bodies-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=ROOT_SHA,counts=counts,baseline_receipt=str(self.retained['receipt']),baseline_receipt_sha256=common.BASELINE_RECEIPT_SHA,modes=modes,new_reference_evidence=current_ref,callback_source_evidence=source_result,standalone_native_review=native,ROOT_actual_countercases=root_negative,documented_corrections=source_result['documented_corrections'],reviewed_document_hashes=documents,baseline_historical_document_preimages=baseline['historical_document_preimages'],inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['Static original-address model and numeric witness only; no target execution, device ABI, physical memory, hardware or OTA validation.','Four wrapper chains prove a conditional local F498 path only; arbitrary a5/global pointer lifetime/alias/IRQ ordering remain unknown.','17/17/53 setter correction is scoped to raw local paths; no34/106B whole-object or new pointer-table provider is admitted.','1AB58 remains UND; separate synthetic anchor proposal is not part of this artifact.'],target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--workspace',type=Path,default=common.WORKSPACE); g=p.add_mutually_exclusive_group(required=True); g.add_argument('--write',action='store_true'); g.add_argument('--check',action='store_true'); a=p.parse_args()
    need(a.workspace.is_absolute() and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write: need(not(HERE/'final-audit.json').exists(),'Refuse-write-after-seal')
    report=Audit(a.workspace.resolve()).run(); data=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if a.write: (HERE/'review.json').write_bytes(data)
    else:
        need((HERE/'review.json').read_bytes()==data,'Readonly-byte-exact-current-review-replay')
        if (HERE/'final-audit.json').exists():
            seal=json.loads((HERE/'final-audit.json').read_bytes())
            need(seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(data),'Sealed-current-review-identity')
            for member in seal['members']:
                raw=(HERE/member['path']).read_bytes(); need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'All-sealed-checker-and-helper-members-readback')
    print(json.dumps(dict(passed=True,readonly_byte_exact=bool(a.check),receipt=report['receipt'],receipt_sha256=report['receipt_sha256'],review_sha256=sha(data),counts=report['counts']),sort_keys=True))


if __name__=='__main__':
    try: main()
    except Exception as error:
        print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error)))); raise SystemExit(1)
