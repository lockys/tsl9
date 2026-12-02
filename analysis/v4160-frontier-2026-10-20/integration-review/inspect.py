"""Independent finite ID2966 direct-frontier integration metadata review.
Host-only stdlib parser; no producer/compiler/target/emulation/network calls.
ELF32 and raw-control decoders reuse the sealed prior independent parser text;
only this new scope is writable. A successful receipt is required before run.
"""
from pathlib import Path
from collections import Counter
import argparse, hashlib, json, re, struct
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
FW_REL="exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
FW_SHA="0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
PRIOR_REVIEW_SHA="15b7b58c9acd306e39c11c84543a9a53bb4b225bef32c16f9c957a30ad7fc526"
PRIOR_AUDIT_SHA="1ffe16a6264028b7601246153f2c058230a32172b248c171b70371f0b303298c"
MATERIALIZED_RECEIPT="experiments/tsl9-v4160-startup/build/extension-07107db8a99d4ded9f6f4c1bdcc5dd85/verification.json"
MATERIALIZED_RECEIPT_SHA="a5287fc00c69738ce6accdb4cf6d3050b5c1baeec37e8b91c2e3a8986db3f96e"
MATERIALIZED_REVIEW_SHA="1d7e9b12141ae9333346fc071435d791021cd548a69c78c84dcad39a13e0dcd7"
MATERIALIZED_AUDIT_SHA="5b8ce59db41a801474a2c32cd47d6098d4ec71c0c5269fdd1f55a962a8aec1c6"
BASE=0x8000
SHN_ABS=0xfff1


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
    def frontier_CFG(self,plan,proof):
        need(proof['source']['sha256']==FW_SHA and proof['model_base']==BASE,'CFG-source-and-model')
        results=[]
        for graph in proof['graphs']:
            extent=graph['captured_extent'];start=extent['original_va'];end=extent['end_exclusive']
            need(extent['file_offset']==start-BASE and end-start==extent['bytes'],'CFG-original-file-coordinates')
            data=self.raw[start-BASE:end-BASE]
            need(sha(data)==extent['sha256'] and bytes.fromhex(extent['raw_hex'])==data,'CFG-exact-original-instruction-body')
            rows={i['va']:i for i in graph['instructions']};edges={};pc=start;terminals=[];flows=Counter()
            while pc<end:
                half=int.from_bytes(self.raw[pc-BASE:pc-BASE+2],'little');width=4 if half&3==3 else 2
                raw=self.raw[pc-BASE:pc-BASE+width];word=int.from_bytes(raw,'little');following=pc+width
                need(following<=end and pc in rows and rows[pc]['bytes']==width and rows[pc]['raw_hex']==raw.hex(),'CFG-every-original-instruction-row')
                branch=direct(pc,width,word);jump=indirect(pc,width,word)
                if jump:
                    flow={'indirect-call':'indirect_call','return-via-ra':'return','non-return-indirect-jump':'indirect_tail'}[jump['kind']]
                    successors=[following] if jump['kind']=='indirect-call' else []
                elif branch:
                    conditional=branch[0] in (16,44)
                    call=branch[0]==17 and (word>>7)&31!=0 or branch[0]==45 and word&0xe003==0x2001
                    flow='conditional_branch' if conditional else 'direct_call' if call else 'direct_jump'
                    successors=[branch[1],following] if conditional else [following] if call else [branch[1]]
                elif width==4 and word==0x30200073:flow='mret';successors=[]
                else:flow='linear';successors=[following]
                need(rows[pc]['flow']==flow and rows[pc]['successors']==successors,'CFG-native-control-flow-and-successors')
                edges[pc]=set(successors);flows[flow]+=1
                if not successors:terminals.append(dict(pc=pc,flow=flow))
                pc=following
            need(set(rows)==set(edges),'CFG-no-extra-or-missing-original-row')
            reached=set();todo=[graph['entry']]
            while todo:
                node=todo.pop()
                if node in reached or node not in edges:continue
                reached.add(node);todo.extend(edges[node]-reached)
            need(reached==set(rows) and sum(rows[x]['bytes'] for x in reached)==extent['bytes'],'CFG-all-captured-bytes-reachable-under-call-return-premise')
            outside=[dict(pc=p,target=t) for p,targets in edges.items() for t in targets if t not in edges]
            need(not outside and not graph['direct_edges_outside_bound'] and not graph['unvisited_bytes_within_extent'],'CFG-finite-range-no-fallthrough-truncation')
            results.append(dict(entry=graph['entry'],start=start,end=end,bytes=len(data),sha256=sha(data),instruction_count=len(rows),flows=dict(flows),terminals=terminals,callee_return_continuation_assumption=True,indirect_target_or_ABI_proved=False))
        need(len(results)==10 and sum(x['bytes'] for x in results)==762,'CFG-ten-exact-frontier-bodies')
        return results

    def standalone_negatives(self,plan):
        base=self.workspace/'apk-analysis/tsl9-v4160-frontier-2026-10-20/native'
        path=base/'build/b3b40766b43445809e90421ed3c4931b/verification.json'
        need(sha(self.read(path))=='fb0293a106c72dcf6cfb6886ff4e4d89d133c57796e69dc306a74fdb753ca7b0','Final-native-negative-receipt-pin')
        receipt=self.json(path)
        need(receipt['passed'] and receipt['source_firmware_sha256']==FW_SHA and receipt['plan_sha256']==sha(self.read(base/'plan.json')),'Standalone-source-plan-receipt')
        for name,digest in receipt['source_files'].items():need(sha(self.read(base/name))==digest,'Standalone-input-pin')
        for name,digest in receipt['tools'].items():self.pin_file(name,digest)
        allocated={s['name']:dict(s,flags=6) for s in plan['sections']}
        definitions={s['name']:s for s in plan['defined_symbols']}
        addresses={n:r['originalVA'] for n,r in plan['expected_undefined_symbols'].items()}
        addresses.update({n:r['originalVA'] for n,r in definitions.items()})
        expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        def gate(elf):
            self.allocations(elf,allocated);self.providers(elf,definitions,allocated)
            need(elf.und()==set(plan['expected_undefined_symbols']),'Standalone-frontier-cannot-be-replaced-by-numeric-provider')
            need(self.canonical(elf,allocated,addresses)==expected,'Standalone-exact-33-semantic-RELA')
        out={}
        for mode in ('c','cpp'):
            meta=receipt['modes'][mode];folder=path.parent/mode;good=self.elf(meta['object'])
            need(sha(good.raw)==meta['object_sha256'],'Actual-standalone-positive-hash');gate(good)
            witness=self.elf(meta['numeric_witness']);self.allocations(witness,allocated,True)
            need(sha(witness.raw)==meta['numeric_witness_sha256'],'Actual-standalone-witness-hash')
            names=['drop_control_relocation.negative-fixture','PCREL_HI_addend.negative-fixture','ABS-provider-combined.o','captured-FUNC-SHN-ABS.negative-fixture']
            checks=[]
            for name in names:
                bad=self.elf(folder/name);rejected=False
                try:gate(bad)
                except ValueError as error:rejected=True;why=str(error)
                need(rejected,'Each-actual-native-negative-rejected')
                if name=='captured-FUNC-SHN-ABS.negative-fixture':
                    chosen=good.symbol('__tsl9v4160_call_18e1c');changed=bytearray(good.raw)
                    struct.pack_into('<H',changed,chosen['record_offset']+14,SHN_ABS)
                    need(bad.raw==changed and chosen['type']==2 and chosen['size']==106 and chosen['value']==0,'Captured-FUNC-only-section-index-mutated')
                if name=='ABS-provider-combined.o':
                    spoof=bad.symbol('__tsl9v4160_call_18f56')
                    need(good.symbol(spoof['name'])['index']==0 and (spoof['index'],spoof['type'],spoof['size'],spoof['value'])==(SHN_ABS,2,0,0x18f56),'Missing-callee-ABS-FUNC-masquerade')
                    need({s['name']:s['data'] for s in bad.sections if s['flags']&2 and s['size']}=={s['name']:s['data'] for s in good.sections if s['flags']&2 and s['size']},'Masquerade-supplies-no-new-body')
                checks.append(dict(file=name,sha256=sha(bad.raw),rejected=True,independent_gate_reason=why))
            strict=folder/'strict-incomplete.elf';log=self.read(folder/'strict-final-link.log')
            need(not strict.exists() and {x.decode() for x in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Standalone-exact-missing-frontier-no-ELF')
            out[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),countercases=checks,strict_no_ELF=True)
        need(out['c']['object_sha256']==out['cpp']['object_sha256'] and out['c']['witness_sha256']==out['cpp']['witness_sha256'],'Standalone-C-CPP-byte-equality')
        return dict(receipt=str(path),receipt_sha256=sha(self.read(path)),modes=out,producer_or_compiler_executed=False)

    def native_references(self,elf,allocations,addresses,added):
        relby={}
        for r in elf.relocations:relby.setdefault((r['section'],r['offset']),[]).append(r)
        directs=[];pairs=[];indirects=[];highs=set()
        for name,row in allocations.items():
            if row['kind']!='code':continue
            data=elf.bysection[name]['data'];offset=0
            while offset<len(data):
                half=int.from_bytes(data[offset:offset+2],'little');width=4 if half&3==3 else 2
                need(offset+width<=len(data),'Whole-captured-instruction-boundary')
                word=int.from_bytes(data[offset:offset+width],'little');pc=row['originalVA']+offset
                transfer=indirect(pc,width,word)
                if transfer:transfer.update(section=name,new_section=name in added);indirects.append(transfer)
                if name in added:
                    target=direct(pc,width,word)
                    if target:
                        matches=[r for r in relby.get((name,offset),[]) if (r['type'],self.normalize(elf,r,allocations,addresses))==target]
                        need(len(matches)==1,'Each-new-raw-control-has-one-semantic-reference')
                        directs.append(dict(pc=pc,width=width,type=target[0],target=target[1]))
                    if width==4 and word&127==0x17:highs.add(pc)
                offset+=width
            if name not in added:continue
            for r in elf.relocations:
                if r['section']!=name or r['type'] not in (24,25):continue
                highpc=self.normalize(elf,r,allocations,addresses);ho=highpc-row['originalVA']
                need(0<=ho<=len(data)-4 and 0<=r['offset']<=len(data)-4,'PCREL-own-section-instruction-range')
                his=[h for h in relby.get((name,ho),[]) if h['type']==23]
                need(len(his)==1,'PCREL-single-HI20-anchor')
                h=his[0];hw=int.from_bytes(data[ho:ho+4],'little');lw=int.from_bytes(data[r['offset']:r['offset']+4],'little')
                need(hw&127==0x17 and (hw>>7)&31==(lw>>15)&31,'AUIPC-result-is-low-base-register')
                need(lw&127 in (3,0x13,0x67) if r['type']==24 else lw&127==0x23,'I-or-S-low-native-opcode')
                imm=signed(lw>>20,12) if r['type']==24 else signed(((lw>>25)<<5)|((lw>>7)&31),12)
                target=(highpc+signed(hw&0xfffff000,32)+imm)&0xffffffff
                need(target==self.normalize(elf,h,allocations,addresses),'Original-PCREL-bits-match-semantic-target')
                pairs.append(dict(highPC=highpc,lowPC=row['originalVA']+r['offset'],low_type=r['type'],original_target=target,target_symbol=h['symbol']['name'],raw_high=f'{hw:08x}',raw_low=f'{lw:08x}',runtime_value_or_ABI_proved=False))
        need(highs=={p['highPC'] for p in pairs},'All-new-raw-AUIPC-sites-have-pairs')
        return dict(direct_controls=directs,PC_relative_pairs=pairs,all_indirect_transfers=indirects)

    def retained_materialized(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-materialized-2026-10-20/integration-review'
        need(sha(self.read(folder/'review.json'))==MATERIALIZED_REVIEW_SHA,'Pinned-materialized-independent-review')
        need(sha(self.read(folder/'final-audit.json'))==MATERIALIZED_AUDIT_SHA,'Pinned-materialized-independent-seal')
        seal=self.json(folder/'final-audit.json')
        need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Materialized-sealed-state')
        for member in seal['members']:
            raw=self.read(folder/member['path'])
            need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Materialized-seal-member')
        path=self.workspace/MATERIALIZED_RECEIPT
        need(sha(self.read(path))==MATERIALIZED_RECEIPT_SHA,'Authoritative-materialized-receipt')
        report=self.json(folder/'review.json');receipt=self.json(path)
        need(report['passed'] and not report['blocking_findings'],'Materialized-review-passed')
        return path,receipt,report

    def preserve_prior(self,before,merged):
        for old in before.sections:
            if not old['flags']&2 or not old['size']:continue
            need(old['name'] in merged.bysection,'Retained-allocated-section-present')
            now=merged.bysection[old['name']]
            need((now['type'],now['size'],now['flags'],now['data'])==(old['type'],old['size'],old['flags'],old['data']),'Materialized-all-storage-byte-type-flags-preserved')
        count=0
        for old in before.symbols:
            if not old['name'] or not old['binding'] or old['index'] in (0,SHN_ABS) or not before.sections[old['index']]['flags']&2:continue
            now=merged.symbol(old['name']);section=before.sections[old['index']]['name']
            need(now['index']==merged.bysection[section]['index'] and (now['value'],now['size'],now['type'],now['other'],now['binding'])==(old['value'],old['size'],old['type'],old['other'],old['binding']),'All-materialized-global-provider-view-identities')
            count+=1
        def locals_of(elf):
            return Counter((elf.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['other']) for s in elf.symbols if s['name'] and not s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2)
        old_locals=locals_of(before)
        need(not(old_locals-locals_of(merged)),'All-materialized-local-symbol-view-multiset-preserved')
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

    def prior_snapshot(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-core-flow-2026-10-20/integration-review'
        need(sha(self.read(folder/'review.json'))==PRIOR_REVIEW_SHA,'Pinned-prior-independent-review')
        need(sha(self.read(folder/'final-audit.json'))==PRIOR_AUDIT_SHA,'Pinned-prior-independent-seal')
        seal=self.json(folder/'final-audit.json')
        for member in seal['members']:
            data=self.read(folder/member['path'])
            need(len(data)==member['bytes'] and sha(data)==member['sha256'],'Old-scope-remains-sealed')
        prior=self.json(folder/'review.json');need(prior['passed'] and not prior['blocking_findings'],'Prior-snapshot-passed')
        return prior['stages'][0]

    def bounded_read(self):
        # Static instruction/CFG algebra only, not a target interpreter.
        start,end=0x8e88,0x9008;instructions={};pc=start
        while pc<end:
            h=int.from_bytes(self.raw[pc-BASE:pc-BASE+2],'little');width=4 if h&3==3 else 2
            need(pc+width<=end,'Bounded-caller-instruction-range')
            word=int.from_bytes(self.raw[pc-BASE:pc-BASE+width],'little')
            instructions[pc]=(width,word);pc+=width
        li=instructions[0x8f38][1];load=instructions[0x8f3a][1];mask=instructions[0x8f3e][1]
        branch=instructions[0x8f40][1];high=instructions[0x8f44][1];low=instructions[0x8f48][1]
        add=instructions[0x8f4c][1];lb=instructions[0x8f4e][1]
        need(li&0xe003==0x4001,'Read-bound-C-LI')
        constant_reg=(li>>7)&31;constant=signed(((li>>12)&1)<<5|((li>>2)&31),6)
        need(constant==3,'Read-bound-literal-three')
        need(mask&0xec03==0x8801,'Read-bound-C-ANDI')
        index_reg=8+((mask>>7)&7);immediate=signed(((mask>>12)&1)<<5|((mask>>2)&31),6)
        need(immediate==3 and load&0x707f==0x4003 and (load>>7)&31==index_reg,'Runtime-LBU-then-ANDI-three')
        need(branch&0x707f==0x63 and {(branch>>15)&31,(branch>>20)&31}=={constant_reg,index_reg},'BEQ-index-three')
        skip=direct(0x8f40,4,branch)[1]
        base_reg=(high>>7)&31
        need(high&0x7f==0x17 and low&0x707f==0x13 and (low>>7)&31==base_reg and (low>>15)&31==base_reg,'Read-base-original-AUIPC-ADDI')
        address=(0x8f44+signed(high&0xfffff000,32)+signed(low>>20,12))&0xffffffff
        need(address==0x1ab34 and add&0xf003==0x9002 and (add>>7)&31==index_reg and (add>>2)&31==base_reg,'Read-address-is-base-plus-masked-index')
        need(lb&0x707f==0x03 and (lb>>15)&31==index_reg and signed(lb>>20,12)==0 and (lb>>7)&31==11,'Signed-LB-a1-zero-offset')
        # The exact straight-line chain proves no call/register clobber between
        # the mask/guard and address+LB; only AUIPC/ADDI base and C.ADD pointer.
        need([p for p in instructions if 0x8f38<=p<=0x8f4e]==[0x8f38,0x8f3a,0x8f3e,0x8f40,0x8f44,0x8f48,0x8f4c,0x8f4e],'Exact-uninterrupted-read-proof-chain')
        graph={}
        for pc,(width,word) in instructions.items():
            target=direct(pc,width,word);ind=indirect(pc,width,word);nextpc=pc+width
            if ind:
                destinations=[nextpc] if ind['kind']=='indirect-call' else []
            elif target:
                conditional=target[0] in (16,44)
                call=target[0]==17 and (word>>7)&31!=0 or target[0]==45 and word&0xe003==0x2001
                destinations=[target[1],nextpc] if conditional else [nextpc] if call else [target[1]]
            else:destinations=[] if width==4 and word==0x30200073 else [nextpc]
            graph[pc]={x for x in destinations if x in instructions}
        def reachable(origin,blocked=None):
            seen=set();todo=[origin]
            while todo:
                node=todo.pop()
                if node==blocked or node in seen or node not in graph:continue
                seen.add(node);todo.extend(graph[node]-seen)
            return seen
        nodes=reachable(start);need(0x8f4e in nodes,'Observed-read-locally-reachable')
        preds={n:{p for p in nodes if n in graph[p]} for n in nodes}
        dom={n:({start} if n==start else set(nodes)) for n in nodes}
        for iteration in range(len(nodes)+1):
            changed=False
            for node in nodes-{start}:
                incoming=preds[node]
                updated={node}|(set.intersection(*(dom[p] for p in incoming)) if incoming else set())
                if updated!=dom[node]:dom[node]=updated;changed=True
            if not changed:break
        else:need(False,'Finite-static-dominator-convergence')
        witnesses={0x8f38,0x8f3a,0x8f3e,0x8f40,0x8f44,0x8f48,0x8f4c}
        need(witnesses<=dom[0x8f4e] and 0x8f4e not in reachable(skip,0x8f3e),'Guard-dominates-LB-and-three-skips-read')
        domain=sorted(set(range(4))-{constant});need(domain==[0,1,2],'Masked-domain-algebra')
        return dict(caller_entry=start,caller_end=end,source_pcs=sorted(witnesses|{0x8f4e}),
                    source_words={hex(p):hex(instructions[p][1]) for p in sorted(witnesses|{0x8f4e})},
                    original_base=address,BEQ_skip_target=skip,index_register=index_reg,base_register=base_reg,
                    local_index_domain=domain,load_width=1,signed_LB=True,observed_read_interval=[address,address+3],
                    sha256=sha(self.raw[address-BASE:address-BASE+3]),mask_guard_and_base_dominate_read=True,
                    no_intervening_call_or_index_clobber=True,static_CFG_node_count=len(nodes),
                    original_complete_object_extent_or_C_type_proved=False,
                    model_limit='Caller-entry local CFG with callee-return continuation assumption; no RV32 execution/emulation or arbitrary-entry/ROM memory-effect claim')

    def review_current(self,path,row,prior_path,prior,old,documents):
        mat_path,mat,mat_review=self.retained_materialized()
        spec_path,spec=self.spec_for(row);allocations=row['allocations'];new=row['new_providers']
        need(prior['extension_name']=='core-flow-and-initialization','Reviewed-core-baseline-role')
        _,mat_spec=self.spec_for(mat)
        need(spec['preserved_materialized_stage_sha256']==MATERIALIZED_RECEIPT_SHA,'Composite-pins-authoritative-materialized-stage')
        need(spec['modules'][:2]==mat_spec['modules'] and len(spec['modules'])==3,'Callback-and-RO-modules-identical-metadata')
        need(all(allocations[n]==v for n,v in mat['allocations'].items()),'All-materialized-allocation-addresses-types-sizes-retained')
        need(all(new[n]==v for n,v in mat['new_providers'].items()),'All-materialized-provider-declarations-identical')
        new_sections={};plans=[];unknown={};expected=Counter();modules=[]
        for item in spec['modules']:
            plan=self.json(self.project/item['plan'])
            need(sha(self.read(self.project/item['plan']))==item['plan_sha256'] and plan['source_firmware_sha256']==FW_SHA,'New-plan-pin')
            for key,hkey in [('source','source_sha256'),('header','header_sha256'),('cfg_evidence','cfg_sha256')]:
                need(sha(self.read(self.project/item[key]))==item[hkey],'Module-source-header-proof-pin')
            need(plan['CFG_review_sha256']==item['cfg_sha256'],'Plan-proof-link')
            proof=self.json(self.project/item['cfg_evidence'])
            if any(s['kind']=='code' for s in plan['sections']):
                ranges=Counter((g['captured_extent']['original_va'],g['captured_extent']['bytes'],g['captured_extent']['sha256']) for g in proof['graphs'])
                need(proof['passed'] and not proof['overlaps_with_baseline'] and all(g['unvisited_bytes_within_extent']==0 and g['reachable_bytes']==g['captured_extent']['bytes'] for g in proof['graphs']),'Finite-callback-CFG-ranges')
                need(ranges==Counter((s['originalVA'],s['bytes'],s['sha256']) for s in plan['sections']),'Exact-CFG-section-union')
            else:
                need(plan['caller_local_index_domain']==[0,1,2] and plan['original_complete_object_extent_proved'] is False,'RO-only-observed-read-contract')
                need(plan['unknown_ROM_read_extent_preserved'] and plan['source_types_proved'] is False,'No-ROM-argument-extent-or-C-type-invention')
                need(proof['only_bounded_data_provider']==dict(address=0x1ab34,bytes=3,sha256='688c32f638b6c4acbea9cb9fbe21fdd69151b95dc2e41735b06eb80090390e07'),'Exact-three-byte-proof-provider')
            for name,target in plan['expected_undefined_symbols'].items():
                need(name not in unknown or unknown[name]['originalVA']==target['originalVA'],'Consistent-unknown-address')
                unknown[name]=target
            for r in plan['relocations']:expected[(r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])]+=1
            new_sections.update({s['name']:s for s in plan['sections']});plans.append((item,plan))
            modules.append(dict(name=item['name'],plan_sha256=item['plan_sha256'],proof_sha256=item['cfg_sha256'],bytes=sum(s['bytes'] for s in plan['sections']),relocations=len(plan['relocations'])))
        need(set(new)==set(spec['required_providers'])=={s['name'] for _,p in plans for s in p['defined_symbols']},'Exact-new-declarations')
        need(Counter(p['elf_type'] for p in new.values())==Counter({2:17,0:6,1:1}),'Seventeen-FUNC-six-address-views-one-carrier')
        need(sorted((s['originalVA'],s['bytes']) for s in new_sections.values() if s['kind']!='code')==[(0x1ab34,3)],'Only-three-byte-new-RO')
        for address in [0x8614,0x8c82,0x9ad2,0x16f00,0x172b6]:
            view=new[f'__tsl9v4160_address_{address:x}'];body=new[f'__tsl9v4160_captured_body_{address:x}']
            need(view['elf_type']==0 and view['size']==0 and body['elf_type']==2 and view['section']==body['section'] and view['originalVA']==body['originalVA']==address,'Opaque-NOTYPE-view-not-upgraded')
        need(new['__tsl9v4160_address_1ab34']['elf_type']==0 and new['__tsl9v4160_address_1ab34']['size']==0,'RO-opaque-address-view-only')
        remaining=spec['expected_undefined_symbols'];addresses=dict(remaining)
        addresses.update({n:s['originalVA'] for n,s in unknown.items()});addresses.update({n:s['originalVA'] for n,s in new.items()})
        for mode in ('c','cpp'):
            need(prior['modes'][mode]['integrated_sha256']==old['modes'][mode]['integrated_sha256'] and prior['modes'][mode]['numeric_witness_sha256']==old['modes'][mode]['witness_sha256'],'Baseline-same-actual-reviewed-artifacts')
            previous=self.elf(prior_path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            for name in prior['modes'][mode]['undefined_symbols']:addresses[name]=previous.symbol(name)['value']
        for name,va in [('__tsl9v4160_address_19dec',0x19dec),('__tsl9v4160_address_19dfc',0x19dfc),('__tsl9v4160_rom_entry',0x40000)]:
            need(remaining.get(name)==va and name not in new,'Keep-unproved-ROM-data-and-ROM-body-UND')
        frontier_plan=next(p for item,p in plans if item['name']=='frontier')
        frontier_sections={s['name']:s for s in frontier_plan['sections']}
        frontier_delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in frontier_plan['relocations'])
        need(set(allocations)-set(mat['allocations'])==set(frontier_sections) and len(frontier_sections)==10 and sum(s['bytes'] for s in frontier_sections.values())==762,'Exactly-ten-new-physical-bodies-762B')
        for mode in ('c','cpp'):
            previous=self.elf(mat_path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            for name in mat['modes'][mode]['undefined_symbols']:addresses[name]=previous.symbol(name)['value']
        modes={};pairs=[];directs=[];indirects=[];resolution=[]
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode
            merged=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(prior['modes'][mode]['integrated_object'])
            need(sha(merged.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Actual-artifact-digests')
            need(sha(before.raw)==prior['modes'][mode]['integrated_sha256'],'Prior-actual-object-digest')
            materialized=self.elf(mat['modes'][mode]['integrated_object'])
            need(sha(materialized.raw)==mat_review['modes'][mode]['integrated_sha256'],'Actual-materialized-object-same-as-sealed-review')
            materialized_identity=self.preserve_prior(materialized,merged)
            mat_rel=self.canonical(materialized,allocations,addresses);cur_rel=self.canonical(merged,allocations,addresses)
            need(sum(mat_rel.values())==554 and not(mat_rel-cur_rel) and cur_rel-mat_rel==frontier_delta,'Entire-materialized-554-multiset-plus-exact-new-33')
            materialized_identity.update(old_semantic_relocations=554,new_frontier_relocations=sum(frontier_delta.values()))
            intervals=self.allocations(merged,allocations);self.allocations(witness,allocations,True)
            providers=self.providers(merged,new,allocations);self.providers(witness,new,allocations,True)
            views=self.ram(merged,meta['RAM_views'],allocations);self.ram(witness,meta['RAM_views'],allocations,True)
            need(len(views)==spec['expected_RAM_view_count']==27,'Exact-address-only-RAM-views')
            oldrel=self.canonical(before,allocations,addresses);nowrel=self.canonical(merged,allocations,addresses)
            need(not(oldrel-nowrel) and nowrel-oldrel==expected and sum(nowrel.values())==meta['relocations'],'Core-437-plus-composite-150-semantic-RELA-multiset')
            for section in before.sections:
                if not section['flags']&2 or not section['size']:continue
                current=merged.bysection[section['name']]
                need((current['type'],current['size'],current['flags'],current['data'])==(section['type'],section['size'],section['flags'],section['data']),'Old-physical-storage-unchanged')
            globals_preserved=0
            for sym in before.symbols:
                if not sym['name'] or not sym['binding'] or sym['index'] in (0,SHN_ABS) or not before.sections[sym['index']]['flags']&2:continue
                current=merged.symbol(sym['name']);sec=before.sections[sym['index']]['name']
                need(current['index']==merged.bysection[sec]['index'] and (current['value'],current['size'],current['type'])==(sym['value'],sym['size'],sym['type']),'All-old-global-providers-and-views-retained')
                globals_preserved+=1
            def locals_of(elf):
                return Counter((elf.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['other']) for s in elf.symbols if s['name'] and not s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2)
            local_before=locals_of(before);need(not(local_before-locals_of(merged)),'Old-local-view-multiset-preserved')
            literals={'__tsl9v4160_sp_address':0x20010000,'__tsl9v4160_ram0_address':0x20000000,'__tsl9v4160_ram4_address':0x20000004,'__tsl9v4160_ram8_address':0x20000008}
            need({s['name'] for s in merged.symbols if s['name'] and s['binding'] and s['index']==SHN_ABS}==set(literals),'No-new-ABS-implementation-shortcut')
            for name,value in literals.items():
                for elf in (before,merged):
                    sym=elf.symbol(name);need((sym['index'],sym['type'],sym['size'],sym['value'])==(SHN_ABS,0,0,value),'Old-ABS-address-literal-not-provider')
            need(merged.und()==set(remaining) and meta['undefined_symbols']==sorted(remaining),'Exact-current-UND-frontier')
            opaque_names={f'__tsl9v4160_address_{a:x}' for a in [0x17666,0x1979a,0x197b8,0x197be,0x197f0,0x1995c,0x19de0,0x19dec,0x19dfc,0x1aae8,0x1ab1c]}
            direct_names={r['symbol']['name'] for r in merged.relocations if r['symbol']['name'] in remaining and r['type'] in (16,17,44,45)}
            rom_name='__tsl9v4160_rom_entry'
            need(rom_name in direct_names and len(direct_names-{rom_name})==71 and set(remaining)-direct_names==opaque_names,'Actual-UND-71-direct-eleven-opaque-one-ROM')
            need(len(set(remaining.values()))==83 and all({r['type'] for r in merged.relocations if r['symbol']['name']==n}=={23} for n in opaque_names),'Distinct-UND-and-opaque-materialized-HI20-role')
            strict=folder/'strict-incomplete.elf';log=self.read(folder/'strict-final-link.log')
            errors=re.findall(rb'^.*error: (.+)$',log,re.M)
            need(not strict.exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(remaining) and all(e.startswith(b'undefined symbol: ') for e in errors),'Exact-strict-failure-no-ELF')
            commands=[c for c in meta['commands'] if any(str(a).endswith('strict-incomplete.elf') for a in c['argv'])]
            need(len(commands)==1 and commands[0]['exit']!=0 and commands[0]['log_sha256']==sha(log),'Actual-strict-command-log')
            for name,va in remaining.items():
                sym=witness.symbol(name);need(sym['index']==SHN_ABS and sym['value']==va,'Witness-numbers-not-bodies')
            bad=self.elf(folder/'COUNTERCASE-ABS-provider.o');chosen=sorted(new)[0];symbol=merged.symbol(chosen)
            expected_bad=bytearray(merged.raw);struct.pack_into('<H',expected_bad,symbol['record_offset']+14,SHN_ABS)
            need(bad.raw==expected_bad and new[chosen]['elf_type']==0,'Actual-ABS-countercase-is-address-view-not-FUNC')
            rejected=False
            try:self.providers(bad,new,allocations)
            except ValueError:rejected=True
            need(rejected and meta['ABS_provider_countercase_rejected'],'Actual-address-view-ABS-countercase-rejected')
            relby={}
            for r in merged.relocations:relby.setdefault((r['section'],r['offset']),[]).append(r)
            current_pairs=[];current_directs=[];current_indirects=[];high_sites=set()
            for name,section in allocations.items():
                if section['kind']!='code':continue
                data=merged.bysection[name]['data'];offset=0
                while offset<len(data):
                    half=int.from_bytes(data[offset:offset+2],'little');width=4 if half&3==3 else 2
                    need(offset+width<=len(data),'Native-instruction-boundary')
                    word=int.from_bytes(data[offset:offset+width],'little');pc=section['originalVA']+offset;transfer=indirect(pc,width,word)
                    if transfer:transfer.update(section=name,new_section=name in new_sections);current_indirects.append(transfer)
                    if name in new_sections:
                        target=direct(pc,width,word)
                        if target:
                            need(any((r['type'],self.normalize(merged,r,allocations,addresses))==target for r in relby.get((name,offset),[])),'Every-new-original-direct-control-reference')
                            current_directs.append(dict(pc=pc,width=width,type=target[0],target=target[1]))
                        if width==4 and word&0x7f==0x17:high_sites.add(pc)
                    offset+=width
                if name not in new_sections:continue
                for r in merged.relocations:
                    if r['section']!=name or r['type'] not in (24,25):continue
                    highpc=self.normalize(merged,r,allocations,addresses);ho=highpc-section['originalVA']
                    need(0<=ho<=len(data)-4,'Own-section-PCREL-anchor')
                    his=[h for h in relby.get((name,ho),[]) if h['type']==23];need(len(his)==1,'One-real-HI20-pair')
                    h=his[0];hw=int.from_bytes(data[ho:ho+4],'little');lw=int.from_bytes(data[r['offset']:r['offset']+4],'little')
                    need(hw&127==0x17 and (hw>>7)&31==(lw>>15)&31,'AUIPC-low-register-pair')
                    imm=signed(lw>>20,12) if r['type']==24 else signed(((lw>>25)<<5)|((lw>>7)&31),12)
                    value=(highpc+signed(hw&0xfffff000,32)+imm)&0xffffffff
                    need(value==self.normalize(merged,h,allocations,addresses),'Original-HI-LO-I-or-S-bits-target')
                    current_pairs.append(dict(highPC=highpc,lowPC=section['originalVA']+r['offset'],low_type=r['type'],original_target=value,target_symbol=h['symbol']['name'],raw_high=f'{hw:08x}',raw_low=f'{lw:08x}',runtime_value_or_ABI_proved=False))
            need(high_sites=={p['highPC'] for p in current_pairs} and len(current_pairs)==19 and sum(p['low_type']==25 for p in current_pairs)==2 and len(current_directs)==112,'All-19-composite-PCREL-pairs-two-stores-and-112-directs')
            need(Counter(t['kind'] for t in current_indirects)==Counter({'indirect-call':83,'return-via-ra':45,'non-return-indirect-jump':1}),'Actual-83-indirect-calls-45-returns-one-tail-jump')
            current_resolution=[]
            for name,target in sorted(unknown.items()):
                sym=merged.symbol(name)
                classification='true UND; no provider' if sym['index']==0 else 'NOBITS zero-size address view; no value or extent' if name in meta['RAM_views'] else 'existing real allocated provider/view; semantics not inferred'
                need(sym['index']!=SHN_ABS,'No-numeric-ABS-shortcut-for-new-reference')
                current_resolution.append(dict(name=name,**target,resolution=classification))
            if mode=='c':pairs=current_pairs;directs=current_directs;indirects=current_indirects;resolution=current_resolution
            else:need((pairs,directs,indirects,resolution)==(current_pairs,current_directs,current_indirects,current_resolution),'C-CPP-reference-ledgers-equal')
            modes[mode]=dict(materialized_preservation=materialized_identity,integrated_sha256=sha(merged.raw),witness_sha256=sha(witness.raw),countercase_sha256=sha(bad.raw),relocations=len(merged.relocations),old_relocations=len(before.relocations),new_relocations=sum(expected.values()),old_global_providers_preserved=globals_preserved,old_local_views_preserved=sum(local_before.values()),new_declarations=providers,RAM_views=views,undefined_roles=dict(direct_code=71,opaque_materialized=11,resident_ROM=1,distinct_address_count=83),strict_error_records=len(errors),strict_no_ELF=True,strict_log_sha256=sha(log),ABS_countercase_selected_symbol=chosen,ABS_countercase_symbol_type='NOTYPE address view, not FUNC',ABS_countercase_rejected=True,unchanged_baseline_ABS_literals=literals)
        need(modes['c']['integrated_sha256']==modes['cpp']['integrated_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Actual-C-CPP-byte-equality')
        counts=dict(code_bytes=sum(s['bytes'] for s in allocations.values() if s['kind']=='code'),RO_bytes=sum(s['bytes'] for s in allocations.values() if s['kind'] not in ('RAM','code')),relocations=modes['c']['relocations'],allocation_sections=len(allocations),file_backed_sections=len(intervals),allocated_file_bytes=sum(x['end']-x['start'] for x in intervals))
        need(all(counts[k]==v for k,v in spec['expected_counts'].items()),'Exact-current-integration-counts')
        proof=self.bounded_read()
        need(proof['sha256']==new_sections['.rodata.tsl9v4160.readonly_1ab34_view']['sha256'],'Raw-local-read-proves-exact-three-byte-carrier')
        for name in ['__tsl9v4160_address_19dec','__tsl9v4160_address_19dfc']:need(name in remaining,'Two-ROM-argument-extents-remain-unknown')
        frontier_item=next(item for item,_ in plans if item['name']=='frontier')
        frontier_CFG=self.frontier_CFG(frontier_plan,self.json(self.project/frontier_item['cfg_evidence']))
        need(frontier_plan==self.json(self.workspace/'apk-analysis/tsl9-v4160-frontier-2026-10-20/native/plan.json'),'Standalone-and-composite-frontier-plan-identical')
        standalone=self.standalone_negatives(frontier_plan)
        return dict(schema='ID2966-independent-frontier-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=sha(self.read(path)),baseline_receipt=str(prior_path),baseline_receipt_sha256=sha(self.read(prior_path)),prior_independent_review_sha256=PRIOR_REVIEW_SHA,materialized_receipt=str(mat_path),materialized_receipt_sha256=MATERIALIZED_RECEIPT_SHA,materialized_review_sha256=MATERIALIZED_REVIEW_SHA,firmware_sha256=FW_SHA,counts=counts,modes=modes,module_evidence=modules,new_PC_relative_pairs=pairs,new_direct_controls=directs,all_captured_indirect_transfers=indirects,new_reference_resolution_ledger=resolution,frontier_raw_references=self.native_references(self.elf(row['modes']['c']['integrated_object']),allocations,addresses,frontier_sections),undefined_symbols=[dict(name=n,originalVA=v) for n,v in sorted(remaining.items())],bounded_read_proof=proof,frontier_CFG=frontier_CFG,standalone_negative_artifacts=standalone,original_interval_ledger=intervals,reviewed_document_hashes={rel:sha(self.read(self.workspace/rel)) for rel in documents},source_and_artifact_inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['Only bounded observed caller-local read span is proved; no complete original data-object extent or C/ROM ABI.', 'Opaque NOTYPE code views name real captured storage only; caller registration patterns do not prove dispatch semantics.', '19DEC/19DFC and ROM40000 remain UND; arguments13/16 do not prove read lengths.', 'Numeric witness is not executable or flashable firmware; indirect targets, hardware/ROM/IRQ/OTA remain unknown.'],producer_executed=False,compiler_or_linker_executed=False,target_execution=False,emulation=False,network=False,D_mutated=False,target_ready=False,native_bin=False)

    def run(self,receipt,documents):
        self.read(Path(__file__).resolve());old=self.prior_snapshot();self.chain(receipt)
        need(len(self.stages)>=2,'New-stage-has-core-baseline')
        path,row=self.stages[-1];prior_path,prior=self.stages[-2]
        need(row['schema']=='ID2966-native-extension-v1' and row['extension_name']=='direct-frontier-ten-bodies-with-prior-materialized-storage','Explicit-successful-materialized-stage')
        return self.review_current(path,row,prior_path,prior,old,documents)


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
    print(json.dumps(dict(passed=True,review_sha256=sha(data),**review['counts'],remaining_undefined=len(review['undefined_symbols']),captured_indirect_calls=sum(t['kind']=='indirect-call' for t in review['all_captured_indirect_transfers']),target_ready=False,native_bin=False)))


if __name__=='__main__':
    try:main()
    except Exception as error:
        print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error) if type(error) is ValueError else 'host-metadata-review-failed')))
        raise SystemExit(1)
