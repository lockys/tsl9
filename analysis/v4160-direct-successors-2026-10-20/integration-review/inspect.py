"""Independent host-only direct-successors artifact review.
Stdlib ELF/raw-control parsing and finite integer algebra only.
No producer/compiler/linker/target/emulator/network/hardware/D operation runs here.
"""
from pathlib import Path
from collections import Counter
import argparse, hashlib, json, re, struct
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
BASE=0x8000
SHN_ABS=0xfff1
FW_REL="exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
FW_SHA="0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
BASELINE_RECEIPT="experiments/tsl9-v4160-startup/build/table-extension-2767800224b5423e908e515501c1a862/verification.json"
BASELINE_RECEIPT_SHA="86ca0554708a6f058d7d86caaf0c1c5c7828a93fcd3676c3264c0a74949ab84d"
BASELINE_REVIEW_SHA="5d479a8b01dfb1f9b0a6d70ac0ac1ae2ddab4d4b22eeb5b0982d741dd6e440ff"
BASELINE_SEAL_SHA="6d703181887294b94f0d2a88780c0fc49d88a8abea277bcda4faa8912daa66b0"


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

def relative32_value(initial_word, records):
    """Finite host arithmetic over a list, retaining repeated ADD/SUB records.
    Caller must additionally compare exact record multiplicities/providers.
    This does not execute a linker or target instruction.
    """
    need(isinstance(initial_word,int) and 0<=initial_word<=0xffffffff,'Initial-real-word-is-u32')
    value=initial_word
    for record in records:
        kind=record['type'];need(kind in (35,39),'Only-ADD32-or-SUB32-at-relative-site')
        term=record['symbol_value']+record['addend']
        value+=term if kind==35 else -term
    return value&0xffffffff

class Review:
    def retained_posttable(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-post-table-code-2026-10-20/integration-review'
        need(sha(self.read(folder/'review.json'))==BASELINE_REVIEW_SHA,'Pinned-direct-closure-independent-review')
        need(sha(self.read(folder/'final-audit.json'))==BASELINE_SEAL_SHA,'Pinned-direct-closure-independent-seal')
        seal=self.json(folder/'final-audit.json')
        need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Direct-closure-sealed-state')
        for member in seal['members']:
            raw=self.read(folder/member['path'])
            need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Direct-closure-seal-member')
        path=self.workspace/BASELINE_RECEIPT
        need(sha(self.read(path))==BASELINE_RECEIPT_SHA,'Authoritative-direct-closure-receipt')
        report=self.json(folder/'review.json');receipt=self.json(path)
        need(report['passed'] and not report['blocking_findings'],'Direct-closure-review-passed')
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
            if obj.get('schema') in ('ID2966-native-extension-spec-v1','ID2966-native-table-extension-spec-v1'):matches.append((path,obj))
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
        need(actual==set(allocations),'No-hidden-or-missing-allocated-section')
        intervals=[]
        for name,row in allocations.items():
            section=elf.bysection[name]
            need(section['size']==row['bytes'] and section['flags']==row['flags'],'Exact-allocation-size-flags')
            if linked:need(section['address']==row['originalVA'],'Exact-witness-original-VA')
            if row['kind']=='RAM':
                need(section['type']==8 and not section['data'],'RAM-no-fabricated-initializer');continue
            start=row['originalVA']-BASE;end=start+row['bytes'];need(0<=start<=end<=len(self.raw),'Carrier-bounds')
            expected=bytearray(self.raw[start:end])
            if not linked:
                for e in getattr(self,'expressions',[]):
                    if e['section']==name:struct.pack_into('<I',expected,e['offset'],e['initial_u32'])
            need(section['data']==expected,'Exact-real-bytes-with-explicit-relative-initial-words')
            intervals.append(dict(section=name,start=row['originalVA'],end=row['originalVA']+row['bytes'],kind=row['kind'],unlinked_sha256=sha(section['data']),original_sha256=sha(self.raw[start:end])))
        intervals.sort(key=lambda x:x['start'])
        need(all(a['end']<=b['start'] for a,b in zip(intervals,intervals[1:])),'No-old-new-physical-overlap')
        return intervals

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
                if j:j.update(section=name,new_section=name in added,known_local_computed_dispatch=pc in [0x8556,0x85b6,0x12b56,0x14d50,0x15362,0xc158,0xc1bc,0xc2a4,0xdbfe,0xe244,0xe27e,0xe974,0xe826,0xea6c],source_table_bounded_dispatch=pc in [0x12b56,0x14d50,0x15362,0xc158,0xc1bc,0xc2a4,0xdbfe,0xe244,0xe27e,0xe974,0xe826,0xea6c]);indirects.append(j)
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
        need(len(directs)==780 and len(pairs)==152 and sum(p['low_type']==25 for p in pairs)==46,'780-controls-152-pairs-46-S-low')
        return dict(direct_controls=directs,PC_relative_pairs=pairs,self_PC_bases=self_bases,all_indirect_transfers=indirects)

    def relative(self,elf,allocations,addresses,providers_required=True):
        by={}
        for r in elf.relocations:
            if r['type'] in (35,39):by.setdefault((r['section'],r['offset']),[]).append(r)
        expected={(e['section'],e['offset']):e for e in self.expressions if e['section'] in allocations}
        need(set(by)==set(expected),'All-relative-sites-match-declared-words')
        output=[]
        for site,e in expected.items():
            section=elf.bysection[site[0]];initial=struct.unpack_from('<I',section['data'],site[1])[0];rs=by[site]
            need(initial==e['initial_u32']==0 and Counter(r['type'] for r in rs)==Counter({35:1,39:1}),'Actual-zero-initial-and-exact-one-ADD-one-SUB')
            records=[]
            for r in rs:
                typ=r['type'];target=e['target_originalVA']+e['target_addend'] if typ==35 else e['base_originalVA']+e['base_addend']
                value=self.normalize(elf,r,allocations,addresses)
                need(value==target,'Relative-operand-semantic-value-including-addend')
                sym=r['symbol'];need(sym['index'] not in (0,SHN_ABS),'Relative-operands-have-real-storage')
                owner=elf.sections[sym['index']];base=allocations[owner['name']]['originalVA']
                need(0<=sym['value']+r['addend']<owner['size'],'Relative-operand-stays-in-actual-section')
                need(bool(owner['flags']&4) if typ==35 else owner['name']==site[0] and target==allocations[site[0]]['originalVA'],'ADD-real-code-SUB-own-table-base')
                records.append(dict(type=typ,symbol=sym['name'],symbol_section=owner['name'],symbol_value=value-r['addend'],addend=r['addend'],actual_non_ABS=True))
            final=relative32_value(initial,records);pc=e['originalPC'];original=struct.unpack_from('<I',self.raw,pc-BASE)[0]
            need(pc==allocations[site[0]]['originalVA']+site[1] and final==original==e['original_u32'],'Real-initial-plus-all-records-equals-original-u32')
            need((e['base_originalVA']+signed(original,32))&0xffffffff==e['original_target'],'Original-table-word-computed-target')
            output.append(dict(section=site[0],offset=site[1],originalPC=pc,initial_u32=initial,relocations=records,final_u32=final,original_target=e['original_target']))
        return output

    def code_views(self,elf,rows,allocations,before,proof,linked=False):
        output=[]
        for name,p in rows.items():
            need(p['section'] in before.bysection and before.bysection[p['section']]['flags']&4,'Code-view-only-existing-executable-storage')
            old=before.bysection[p['section']];sym=elf.symbol(name);sec=elf.bysection[p['section']]
            need((sym['index'],sym['type'],sym['size'],sym['binding'])==(sec['index'],0,0,1),'Existing-code-view-real-section-NOTYPE-zero-size')
            need(sym['value']==(p['originalVA'] if linked else p['offset']) and p['originalVA']==allocations[p['section']]['originalVA']+p['offset'],'Existing-code-view-address-and-offset')
            need(len(old['data'])==p['existing_section_bytes'] and sha(old['data'])==p['existing_section_sha256'],'Existing-code-view-old-storage-identity')
            module=next(m for m in self.spec['modules'] if m['name']==p['boundary_cfg_module']);cfg=self.json(self.project/module['cfg_evidence'])
            need(sha(self.read(self.project/module['cfg_evidence']))==p['boundary_cfg_sha256'],'Boundary-proof-pin')
            graphs=cfg.get('graphs',[]);g=next(g for g in graphs if g['entry']==p['boundary_root_originalVA'])
            rows_at=[i for i in g['instructions'] if i['va']==p['originalVA']]
            need(len(rows_at)==1 and rows_at[0]['raw_hex']==p['boundary_raw_hex']==self.raw[p['originalVA']-BASE:p['originalVA']-BASE+2].hex(),'Existing-cold-view-actual-instruction-start-not-alignment-only')
            need(sec['data']==old['data'] and name not in {d['name'] for d in self.plan['defined_symbols']},'No-new-capture-or-module-defined-fake-body-for-code-view')
            output.append(dict(name=name,section=p['section'],originalVA=p['originalVA'],offset=p['offset'],size=0,elf_type=0,old_storage_bytes=len(old['data']),instruction_boundary_raw=p['boundary_raw_hex'],new_storage=False,ABI_proved=False))
        need(len(output)==1,'Exactly-one-old-cold-code-view');return output

    def negatives(self,plan):
        base=self.workspace/'apk-analysis/tsl9-v4160-direct-successors-2026-10-20/native';path=base/'build/32e5d12054384140a97f78fc340342b4/verification.json'
        need(sha(self.read(path))=='f8292f63d8ca4f33c2d382dd46512cdb742c65f0d8d818ce4b81307082c3636a','Final-native-receipt-pin');row=self.json(path)
        need(row['passed'] and row['source_firmware_sha256']==FW_SHA and self.json(base/'plan.json')==plan,'Native-and-composite-plan-exact')
        for n,d in row['source_files'].items():need(sha(self.read(base/n))==d,'Native-source-pin')
        for n,d in row['tools'].items():self.pin_file(n,d)
        alloc={s['name']:dict(s,flags=6 if s['kind']=='code' else 2) for s in plan['sections']};defs={s['name']:s for s in plan['defined_symbols']}
        addresses={n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()};addresses.update({n:s['originalVA'] for n,s in defs.items()})
        expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        def gate(elf):
            self.allocations(elf,alloc);self.providers(elf,defs,alloc)
            need(elf.und()==set(plan['expected_undefined_symbols']),'No-ABS-masquerade-for-standalone-dependency')
            need(len(elf.und())==len({r['originalVA'] for r in plan['expected_undefined_symbols'].values()})==102,'Canonical102-UND-identities-and-distinct-VAs')
            for name in ['__tsl9v4160_address_ab02','__tsl9v4160_address_137c0']:
                sym=elf.symbol(name);need((sym['index'],sym['type'],sym['size'])==(0,0,0),'Mixed-UND-retains-NOTYPE0-no-ABI-promotion')
            need(self.canonical(elf,alloc,addresses)==expected,'Exact-standalone-semantic-RELA-Counter')
            self.relative(elf,alloc,addresses)
        modes={}
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;good=self.elf(meta['object']);witness=self.elf(meta['numeric_witness'])
            need(sha(good.raw)==meta['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Native-actual-hashes');gate(good);self.allocations(witness,alloc,True)
            need(len(meta['negative_fixture_records'])==23,'Exactly23-actual-native-negative-artifacts');fixtures=[]
            for record in meta['negative_fixture_records']:
                bad=self.elf(record['path']);need(Path(record['path']).parent.resolve()==folder.resolve() and sha(bad.raw)==record['sha256'],'Each-negative-reopened-actual-path-and-hash')
                rejected=False;reason=''
                try:gate(bad)
                except ValueError as e:rejected=True;reason=str(e)
                need(rejected,'Each-actual-negative-rejected-by-independent-gate')
                case=record['case'];details={}
                if case=='relative_same_site_cancelling_extra_pair':
                    need({s['name']:s['data'] for s in good.sections if s['flags']&2 and s['size']}=={s['name']:s['data'] for s in bad.sections if s['flags']&2 and s['size']},'Cancelling-pair-keeps-all-initial-bytes')
                    extras=self.canonical(bad,alloc,addresses)-expected
                    need(sum(extras.values())==2 and {x[2] for x in extras}=={35,39} and len({(x[0],x[1],x[3]) for x in extras})==1,'Real-extra-same-site-ADD-SUB-pair')
                    site=next(iter(extras));rs=[r for r in bad.relocations if (r['section'],r['offset'])==site[:2]];need(len(rs)==4,'Four-actual-RELA-at-one-word')
                    terms=[dict(type=r['type'],symbol_value=self.normalize(bad,r,alloc,addresses)-r['addend'],addend=r['addend']) for r in rs]
                    initial=struct.unpack_from('<I',bad.bysection[site[0]]['data'],site[1])[0]
                    original=struct.unpack_from('<I',self.raw,alloc[site[0]]['originalVA']+site[1]-BASE)[0]
                    need(relative32_value(initial,terms)==original,'Extra-pair-algebra-cancels-despite-invalid-Counter')
                    bad_w=self.elf(folder/'relative-cancelling-pair.ADDRESS-WITNESS-ONLY.elf');self.allocations(bad_w,alloc,True)
                    need(all(bad_w.bysection[n]['data']==witness.bysection[n]['data'] for n in alloc),'Cancelling-pair-all-linked-bytes-still-equal')
                    details=dict(same_site_actual_RELA=4,initial_bytes_equal=True,final_bytes_equal=True,exact_multiplicity_rejected=True)
                if 'captured' in case.lower() and 'ABS' in case:
                    sym=good.symbol('__tsl9v4160_call_81ee');changed=bytearray(good.raw);struct.pack_into('<H',changed,sym['record_offset']+14,SHN_ABS)
                    need(bad.raw==changed and (sym['type'],sym['size'],sym['value'])==(2,10,0),'Captured-FUNC-only-st-shndx-mutated')
                if Path(record['path']).name.endswith('-FUNC.negative-fixture'):
                    name=record['original']['name'];sym=good.symbol(name);changed=bytearray(good.raw);changed[sym['record_offset']+12]=(sym['binding']<<4)|2
                    need(bad.raw==changed and sym['type']==0 and sym['size']==0,'Original-address-view-only-type-promoted-to-FUNC')
                if case=='missing_callee_ABS_masquerade':
                    name=record['symbol']['name'];sym=bad.symbol(name)
                    need(good.symbol(name)['index']==0 and all(sym[k]==v for k,v in record['symbol'].items()) and sym['index']==SHN_ABS and sym['type']==2 and sym['size']==0,'Actual-ABS-missing-callee-no-body')
                    need({s['name']:s['data'] for s in good.sections if s['flags']&2 and s['size']}=={s['name']:s['data'] for s in bad.sections if s['flags']&2 and s['size']},'ABS-masquerade-adds-no-storage')
                for field in ('original','mutated','helper'):
                    if field in record and isinstance(record[field],dict) and 'name' in record[field]:
                        el=bad if field=='mutated' else good;declared=record[field];actual=el.symbol(declared['name']);need(all(actual[k]==v for k,v in declared.items()),'Serialized-negative-symbol-metadata-is-actual')
                fixtures.append(dict(case=case,path=str(Path(record['path'])),sha256=sha(bad.raw),rejected=True,independent_gate=reason,details=details))
            log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Native-strict-exact-declared102-UND-no-ELF')
            modes[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),fixtures=fixtures,strict_no_ELF=True)
        need(modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Native-C-CPP-byte-equal')
        return dict(receipt=str(path),receipt_sha256=sha(self.read(path)),modes=modes,producer_executed=False)

    def coverage(self,plan,proof,before):
        need(proof['passed'] and proof['source']['sha256']==FW_SHA and proof['model_base']==BASE and proof['baseline_receipt_sha256']==BASELINE_RECEIPT_SHA,'Case-CFG-source-baseline-pins')
        for pin in proof['evidence_pins']:need(sha(self.read(pin['path']))==pin['sha256'],'Each-source-evidence-pin')
        need(not proof['overlaps_with_baseline'] and proof['root_local_holes_not_zero_filled'],'No-old-storage-overlap-or-gap-fill')
        physical={};owners={};all_rows={};summaries=[];primary=[];cases=[]
        for g in proof['graphs']:
            rows={i['va']:i for i in g['instructions']};need(len(rows)==len(g['instructions']) and not g.get('limits',[]),'Unique-finite-CFG-instruction-list')
            case='symbol' not in g;edges={};byte_set=set();calls=[]
            for pc,i in rows.items():
                data=bytes.fromhex(i['raw_hex']);word=int.from_bytes(data,'little');width=4 if word&3==3 else 2;nextpc=pc+width
                need(width==len(data)==i['bytes'] and data==self.raw[pc-BASE:pc-BASE+width],'Every-new-instruction-original-width-and-bytes')
                if pc in all_rows:need(all_rows[pc]==i,'Shared-raw-instruction-views-identical')
                all_rows[pc]=i;j=indirect(pc,width,word);d=direct(pc,width,word)
                if j:
                    flow={'indirect-call':'indirect_call','return-via-ra':'return','non-return-indirect-jump':'indirect_tail'}[j['kind']];successors=[nextpc] if flow=='indirect_call' else []
                elif d:
                    conditional=d[0] in (16,44);call=d[0]==17 and (word>>7)&31!=0 or d[0]==45 and word&0xe003==0x2001
                    flow='conditional_branch' if conditional else 'direct_call' if call else 'direct_jump';successors=[d[1],nextpc] if conditional else [nextpc] if call else [d[1]]
                    if call:calls.append((pc,d[1],nextpc))
                else:flow='linear';successors=[nextpc]
                need(i['flow']==flow and i['successors']==successors,'Raw-control-and-CFG-successor-agreement');edges[pc]=set(successors)
                for n,v in enumerate(data):
                    need(pc+n not in owners or owners[pc+n]==pc,'No-contradictory-instruction-boundaries');owners[pc+n]=pc
                    need(pc+n not in physical or physical[pc+n]==v,'Shared-byte-identity');physical[pc+n]=v;byte_set.add(pc+n)
            reached=set();todo=[g['entry']]
            while todo:
                pc=todo.pop()
                if pc not in rows or pc in reached:continue
                reached.add(pc);todo.extend(edges[pc]-reached)
            need(reached==set(rows),'All-selected-instructions-reachable-under-explicit-local-premises')
            outside={(pc,t) for pc,ts in edges.items() for t in ts if t not in rows}
            if case:
                if not rows:
                    need(g['reachable_bytes']==0 and len(g['outgoing'])==1 and g['outgoing'][0]['kind']=='already_known_entry' and g['outgoing'][0]['target']==g['entry'],'Already-captured-table-entry-has-no-duplicate-body')
                else:need(outside=={(e['sourcePC'],e['target']) for e in g['outgoing']},'Every-case-outgoing-edge-preserved')
                cases.append(g['entry'])
            else:
                need({t for pc,t in outside}==set(g['outside_local_domain_targets']),'Every-primary-outgoing-target-preserved')
                declared=set()
                for r in g['reachable_ranges']:
                    a,b=r['start'],r['end_exclusive'];need(b-a==r['bytes'] and sha(self.raw[a-BASE:b-BASE])==r['sha256'],'Primary-reachable-range-hash');declared.update(range(a,b))
                need(declared==byte_set and g['span']['bytes']-len(byte_set)==g['hole_bytes'],'Primary-range-and-gap-accounting')
                if g['entry']==0x1069e:
                    need(not g['full_original_function_extent_or_ABI_proved'] and not g['unsupported_sites'] and not g['instruction_overlap_sites'],'Separate1069E-proof-no-whole-function-or-ABI-claim')
                else:
                    need(not g['full_original_function_extent_proved'] and not g['unclosed_linear_boundary'] and not g['unsupported_sites'] and not g['instruction_overlap_sites'] and not g['r2_mismatch_sites'],'No-hidden-incomplete-decode-or-logical-function-claim')
                entry=next(d for d in plan['defined_symbols'] if d['elf_type']==2 and d['originalVA']==g['entry']);section=next(s for s in plan['sections'] if s['name']==entry['section'])
                need(entry['size']==section['originalVA']+section['bytes']-entry['originalVA'] and entry['bounded_reachable_bytes']==len(byte_set),'Entry-FUNC-size-only-physical-fragment-tail')
                primary.append(g['entry'])
            need((case or len(byte_set)==g['reachable_bytes']) and Counter(calls)==Counter((c['site'],c['target'],c['return_address']) for c in g['calls'] if 'target' in c),'Exact-graph-bytes-and-direct-call-continuations')
            declared_indirect={(c['site'],c['register'],c['return_address']) for c in g['calls'] if 'target' not in c};raw_indirect=set()
            for pc,i in rows.items():
                if i['flow']=='indirect_call':
                    j=indirect(pc,i['bytes'],int.from_bytes(bytes.fromhex(i['raw_hex']),'little'));raw_indirect.add((pc,j['target_register'],pc+i['bytes']))
            need(declared_indirect==raw_indirect,'Indirect-call-register-and-continuation-declarations')
            summaries.append(dict(entry=g['entry'],source_graph=g.get('source_graph','sealed_actual66_direct_roots'),reachable_bytes=len(byte_set),instruction_count=len(rows),outgoing_edges=sorted(outside),hole_bytes=g.get('hole_bytes'),full_function_or_ABI_proved=False))
        need(all_rows=={i['va']:i for i in proof['instructions']} and len(all_rows)==2713 and len(primary)==66 and len(cases)==72,'Exact66-primary-plus72-case-graph-union')
        old_targets={r['symbol']['name'] for r in before.relocations if r['symbol']['index']==0 and r['type'] in (16,17,44,45)}-{'__tsl9v4160_rom_entry'}
        need(len(old_targets)==66 and {r['name'] for r in proof['requested_entry_symbols']}==old_targets,'All66-actual-direct-UND-roots')
        allocated={};starts=set();code_sections=[s for s in plan['sections'] if s['kind']=='code']
        for section in code_sections:
            data=self.raw[section['originalVA']-BASE:section['originalVA']-BASE+section['bytes']];need(sha(data)==section['sha256'],'Every-physical-code-fragment-original-hash')
            offset=0
            while offset<len(data):
                pc=section['originalVA']+offset;starts.add(pc);width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2;need(offset+width<=len(data),'Whole-fragment-instruction-partition');offset+=width
            for n,v in enumerate(data):need(section['originalVA']+n not in allocated,'No-duplicate-physical-allocation');allocated[section['originalVA']+n]=v
        need(allocated==physical and starts==set(all_rows) and len(physical)==8204 and len(code_sections)==68,'Exact8204B68-code-fragment-union-no-holes-filled')
        boundary_contracts=[]
        def section_at(pc):
            rows=[s for s in code_sections if s['originalVA']<=pc<s['originalVA']+s['bytes']];need(len(rows)==1,'One-real-code-fragment-for-PC');return rows[0]
        for e in plan['fixed_layout_fallthrough_contracts']:
            pc=e['sourcePC'];i=all_rows[pc];target=e['target']
            need(i['bytes']==e['source_bytes'] and i['flow']=='linear' and i['successors']==[target] and pc+i['bytes']==target and section_at(pc)['name']!=section_at(target)['name'],'Fixed-original-VA-adjacency-only-not-arbitrary-placement')
            boundary_contracts.append(dict(sourcePC=pc,target=target,original_VA_adjacency_required=True,arbitrary_placement_proved=False))
        need(len(boundary_contracts)==0,'No-new-cross-section-linear-fallthroughs')
        need(proof['shared_storage_once'] and not proof['remaining_indirect_transfer_sites']==[],'New-seven-callsite-obligations-remain-explicit')
        return dict(primary_entry_count=66,finite_case_graph_count=72,code_fragments=68,unique_instructions=2713,reachable_code_bytes=8204,graphs=summaries,root_hole_inventory=proof['root_local_hole_inventory'],shared_bytes_allocated_once=True,new_fixed_layout_fallthrough_contracts=boundary_contracts,new_unresolved_indirect_sites=proof['remaining_indirect_transfer_sites'],full_function_extent_or_C_ABI_proved=False)

    def current_domains(self,elf,allocations,addresses,plan):
        base=self.workspace/'apk-analysis/tsl9-v4160-direct-successors-2026-10-20/materialized-review'
        need(sha(self.read(base/'dispatch-proof.json'))=='005da8cfcea812c2aeef9729266a11cae25c7922f601050638756126dd415766','Frozen-five-dispatch-proof')
        need(sha(self.read(base/'review.json'))=='f69148b2eb0ce52faffce5a11e0caf45dddbed12e54bd941e3aea2768c874a39','Frozen49-materialized-ledger-and61literal-proof')
        dispatch=self.json(base/'dispatch-proof.json');mat=self.json(base/'review.json')
        need(dispatch['passed'] and mat['passed'] and len(dispatch['tables'])==5 and len(mat['proved_readonly_carriers'])==4,'Five-finite-and-four-literal-domains')
        rows={};locations={};relby={};directs=[]
        for r in elf.relocations:relby.setdefault((r['section'],r['offset']),[]).append(r)
        for name,a in allocations.items():
            if a['kind']!='code':continue
            data=elf.bysection[name]['data'];offset=0
            while offset<len(data):
                width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2;pc=a['originalVA']+offset;b=data[offset:offset+width]
                need(width==len(b) and b==self.raw[pc-BASE:pc-BASE+width] and pc not in rows,'Actual-current-code-one-original-instruction-partition')
                rows[pc]=b;locations[pc]=(name,offset);d=direct(pc,width,int.from_bytes(b,'little'))
                if d:
                    rs=[r for r in relby.get((name,offset),[]) if r['type']==d[0] and self.normalize(elf,r,allocations,addresses)==d[1]]
                    if len(rs)==1:edge_kind='actual_raw_direct_and_RELA';symbol=rs[0]['symbol']['name']
                    else:
                        fixed={0x186ca:'63fac500',0x186da:'e3eac5fe',0x186ea:'6377b500',0x186f4:'e36db5fe'}
                        need(not rs and pc in fixed and b.hex()==fixed[pc] and name=='.text.tsl9v4160.reset' and d[0]==16 and a['originalVA']<=d[1]<a['originalVA']+a['bytes'],'Only-four-retained-reset-internal-fixed-branches-omit-RELA')
                        old=self.before_current.bysection[name]
                        need(old['data']==data and old['size']==a['bytes']==138 and old['data'][offset:offset+width]==b,'Fixed-branch-same-prior-section-offset-raw-bytes')
                        edge_kind='retained_reset_section_local_fixed_branch_no_RELA';symbol=None
                    directs.append(dict(sourcePC=pc,target=d[1],type=d[0],source_section=name,source_offset=offset,relocation_symbol=symbol,edge_kind=edge_kind))
                offset+=width
        fixed_edges=[e for e in directs if e['edge_kind']=='retained_reset_section_local_fixed_branch_no_RELA']
        need({e['sourcePC'] for e in fixed_edges}=={0x186ca,0x186da,0x186ea,0x186f4} and all(e['target'] in rows and locations[e['target']][0]==e['source_section'] for e in fixed_edges),'Exact-four-fixed-branch-sites-and-internal-instruction-targets')
        def word(pc):need(pc in rows,'Domain-instruction-in-actual-current-code');return int.from_bytes(rows[pc],'little')
        tables=[];targets=set();consumer_map={0x1a680:0x12b56,0x1a6b8:0x14d50,0x1a6d4:0x15362,0x19e08:0xc158,0x19e50:0xc1bc,0x19e7c:0xc2a4,0x1a0dc:0xdbfe}
        regions=[dict(kind='literal16',start=0x10900,end=0x10920,allowed={0x10900}),dict(kind='literal15x3',start=0x10a38,end=0x10ac6,allowed={0x10a38,0x10abe,0x10ac0,0x10ac2,0x10ac4})]
        for t in dispatch['tables']:
            guard=word(t['guard']);need(guard&127==0x63 and (guard>>12)&7==6 and (guard>>15)&31==t['limitreg'] and (guard>>20)&31==t['indexreg'],'Actual-unsigned-limit-index-guard')
            li=word(t['limitPC'])
            if len(rows[t['limitPC']])==2:
                limit=signed(((li>>12)&1)<<5|((li>>2)&31),6);need(li&0xe003==0x4001 and (li>>7)&31==t['limitreg'],'Actual-compressed-LI-guard-limit')
            else:
                limit=signed(li>>20,12);need(li&0x707f==0x13 and (li>>15)&31==0 and (li>>7)&31==t['limitreg'],'Actual-ADDI-zero-guard-limit')
            need(limit==t['limit'] and t['bytes']==4*(limit+1),'Exact-finite-guard-domain-size')
            hi=word(t['high']);lo=word(t['high']+4);br=t['baseReg'];need(hi&127==0x17 and (hi>>7)&31==br and lo&0x707f==0x13 and (lo>>15)&31==(lo>>7)&31==br,'Actual-domain-AUIPC-own-ADDI')
            va=(t['high']+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff;need(va==t['base'],'Original-PC-table-base')
            v=word(t['shift']);need(v&0xe003==2 and (v>>7)&31==t['indexreg'] and (((v>>12)&1)<<5|((v>>2)&31))==2,'Actual-scale-four-index-register')
            v=word(t['addr']);need(v&0xf003==0x9002 and (v>>7)&31==t['indexreg'] and (v>>2)&31==br,'Actual-index-plus-base-registers')
            v=word(t['load']);imm=((v>>5)&1)<<6|((v>>10)&7)<<3|((v>>6)&1)<<2
            need(v&0xe003==0x4000 and 8+((v>>7)&7)==t['indexreg'] and 8+((v>>2)&7)==t['loadedreg'] and imm==0,'Actual-LW-indexed-relative-word')
            v=word(t['addbase']);need(v&0xf003==0x9002 and (v>>7)&31==t['loadedreg'] and (v>>2)&31==br,'Actual-loaded-delta-plus-same-base')
            v=word(t['site']);need(v&0xf07f==0x8002 and (v>>7)&31==t['loadedreg'],'Actual-JR-loaded-target-register')
            for pc,hexraw in t['extra'].items():need(rows[int(pc)].hex()==hexraw,'Domain-normalization-and-extra-instructions-original')
            data=self.raw[va-BASE:va-BASE+t['bytes']];need(sha(data)==t['sha256'],'Actual-original-relative-table-hash')
            selected=[]
            for n,e in enumerate(t['entries']):
                u=struct.unpack_from('<I',data,n*4)[0];target=(va+u)&0xffffffff
                need(e['index']==n and e['raw_u32']==u and e['target']==target and target%2==0 and target in rows,'Every-original-table-entry-real-current-instruction')
                selected.append(target);targets.add(target)
            start=min([t['limitPC']]+[int(x) for x in t['extra'] if int(x)<t['guard']]);regions.append(dict(kind='finite_guard_'+hex(t['site']),start=start,end=t['site']+2,allowed={start}))
            consumer_map[va]=t['site'];tables.append(dict(consumer_PC=t['site'],base=va,bytes=t['bytes'],index_domain=[0,limit],entries=len(selected),unique_targets=len(set(selected)),targets=selected,sha256=sha(data),guard_entry_start=start,arbitrary_entry_or_corruption_proved=False))
        need(sum(x['bytes'] for x in tables)==756 and sum(x['entries'] for x in tables)==189 and len(targets)==72,'Five-tables189words756B72targets')
        literal=[]
        for check in mat['raw_operand_checks']:need(rows[check['PC']].hex()==check['raw_hex'],'Literal-def-use-operand-bits-in-actual-current-code')
        need(word(68160)==0x02e7e7b3 and word(68156)==0x473d and word(68158)==0x0785 and word(67864)==0x8391,'Actual-positive-REM15-and-SRLI4-normalization')
        for c in mat['proved_readonly_carriers']:
            data=self.raw[c['originalVA']-BASE:c['end_exclusive']-BASE];need(len(data)==c['bytes'] and sha(data)==c['sha256'],'Literal-bounded-original-bytes')
            pc=c['materialization_PC'];hi=word(pc);lo=word(pc+4);va=(pc+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff;need(va==c['originalVA'],'Literal-PC-relative-source-address')
            read=word(c['read_PC']);need(read&0x707f==0x4003 and (read>>15)&31==(read>>7)&31==15 and signed(read>>20,12)==0,'Literal-one-byte-unsigned-read')
            domain=sorted({(((b+16)&255)>>4) if c['bytes']==16 else ((b+1)%15) for b in range(256)})
            need(domain==c['index_domain'] and len(domain)==c['bytes'],'Host-all256-source-values-literal-read-union')
            literal.append(dict(originalVA=va,bytes=len(data),sha256=sha(data),read_PC=c['read_PC'],read_width=1,index_domain=domain,whole_original_object_extent=False))
        need(sum(x['bytes'] for x in literal)==61 and len(plan['literal_readonly_views'])==4,'Four-literal-carriers61B')
        # The two external branches land only on a restore/RET epilogue.
        epilogue={0x10abe:'b240',0x10ac0:'2244',0x10ac2:'4101',0x10ac4:'8280'}
        need(all(rows[pc].hex()==bits for pc,bits in epilogue.items()),'Allowed-external-literal-region-targets-only-restore-and-RET')
        computed=[]
        for e in self.expressions:
            need(e['base_originalVA'] in consumer_map,'Every-current-relative-expression-has-retained-or-new-finite-consumer')
            source=consumer_map[e['base_originalVA']];need(indirect(source,len(rows[source]),word(source))['kind']=='non-return-indirect-jump','Finite-table-source-actual-JR')
            computed.append(dict(sourcePC=source,target=e['original_target'],table_word_PC=e['originalPC'],table_base=e['base_originalVA'],edge_kind='actual_declared_finite_relative32_control'))
        need(len(computed)==275,'All86-old-plus189-new-known-computed-control-records')
        case_calls={c['site']:c['target'] for g in dispatch['graphs'] for c in g['calls']};call_ledger=[];target_classes={}
        for pc,target in sorted(case_calls.items()):
            name,offset=locations[pc];rs=[r for r in relby.get((name,offset),[]) if r['type'] in (17,45) and self.normalize(elf,r,allocations,addresses)==target]
            need(len(rs)==1,'Each-case-call-has-one-actual-current-target-reference');r=rs[0];sym=r['symbol'];kind='UND' if sym['index']==0 else 'actual allocated provider/view'
            need(sym['index']!=SHN_ABS,'Case-callee-never-supplied-by-ABS');target_classes.setdefault(target,set()).add(kind)
            call_ledger.append(dict(sourcePC=pc,target=target,symbol=sym['name'],provider=kind,target_section=None if sym['index']==0 else elf.sections[sym['index']]['name']))
        need(len(call_ledger)==64 and len(target_classes)==38 and Counter(x['provider'] for x in call_ledger)==Counter({'UND':33,'actual allocated provider/view':31}) and Counter(tuple(sorted(x)) for x in target_classes.values())==Counter({('UND',):22,('actual allocated provider/view',):16}),'Actual64-case-calls38-targets-16-provided22-UND')
        incoming=[]
        for region in regions:
            hits=[]
            for edge in directs+computed:
                if not region['start']<=edge['target']<region['end']:continue
                entry=dict(edge,source_inside_same_region=region['start']<=edge['sourcePC']<region['end'],allowed_normal_entry_or_terminal_epilogue=edge['target'] in region['allowed']);hits.append(entry)
            unsafe=[e for e in hits if not e['source_inside_same_region'] and not e['allowed_normal_entry_or_terminal_epilogue']]
            need(not unsafe,'Actual-current-known-control-cannot-bypass-index-definition-or-guard')
            incoming.append(dict(kind=region['kind'],start=region['start'],end_exclusive=region['end'],allowed_entry_targets=sorted(region['allowed']),incoming_edges=hits,unsafe_known_edges=unsafe))
        return dict(actual_current_code_bytes=sum(len(b) for b in rows.values()),actual_current_instruction_count=len(rows),actual_known_direct_sites=len(directs),actual_known_computed_expression_records=len(computed),retained_fixed_internal_branches_without_RELA=fixed_edges,finite_tables=tables,literal_read_windows=literal,new_case_call_provider_ledger=call_ledger,new_case_call_counts=dict(sites=64,distinct_targets=38,provided_sites=31,provided_distinct_targets=16,UND_sites=33,UND_distinct_targets=22),current_known_incoming_regions=incoming,scan_includes='all actual old315 plus new66 plus finite cases; actual semantic RELA for all controls except four exact unchanged internal reset branches, plus all275 declared finite table controls',arbitrary_indirect_entry_or_global_alias_proved=False)

    def prior_report_corrections(self,prior_review,prior_path,prior,allocations,addresses):
        report_path=self.workspace/'apk-analysis/tsl9-v4160-post-table-code-2026-10-20/integration-review/review.json'
        checker_path=report_path.parent/'inspect.py';source=self.read(checker_path).decode('utf-8');lines=source.splitlines()
        gate=[i+1 for i,line in enumerate(lines) if 'need(sum(oldrel.values())==1559 and not(oldrel-currel) and currel-oldrel==delta and sum(currel.values())==3174' in line]
        need(len(gate)==1 and all(prior_review['modes'][mode]['old_semantic_relocations']==3174 for mode in ('c','cpp')),'Known-prior-report-metadata-typo-with-original-correct-gate')
        older_path=self.workspace/'experiments/tsl9-v4160-startup/build/table-extension-1b1d208c38b248898a845717c0917c98/verification.json'
        need(sha(self.read(older_path))=='f00e6bfa2153423a262544d03642b7b290b87fe5328295d1b2f7b0d4e550f360','Correction-authoritative-earlier-actual-receipt')
        older=self.json(older_path);actual=[];post_plan=self.json(self.project/'evidence/post-table-code-plan.json')
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in post_plan['relocations'])
        for mode in ('c','cpp'):
            old=self.elf(older['modes'][mode]['integrated_object']);post=self.elf(prior['modes'][mode]['integrated_object'])
            need(sha(old.raw)==older['modes'][mode]['integrated_sha256'] and sha(post.raw)==prior['modes'][mode]['integrated_sha256'],'Correction-actual-ELF-digests')
            a=self.canonical(old,allocations,addresses);b=self.canonical(post,allocations,addresses)
            need(sum(a.values())==1559 and sum(delta.values())==1615 and sum(b.values())==3174 and not(a-b) and b-a==delta,'Independent-prior-actual1559-plus1615-equals3174-Counter')
            actual.append(dict(mode=mode,old_object_sha256=sha(old.raw),result_object_sha256=sha(post.raw),actual_old_Counter=sum(a.values()),actual_new_Counter=sum(delta.values()),actual_result_Counter=sum(b.values())))
        return [dict(prior_report_path=str(report_path),fields=['modes.c.old_semantic_relocations','modes.cpp.old_semantic_relocations'],reported_value=3174,correct_value=1559,actual_old_Counter=1559,actual_new_Counter=1615,actual_result_Counter=3174,checker_path=str(checker_path),checker_sha256=sha(source.encode()),actual_gate_line=gate[0],actual_gate_expression=lines[gate[0]-1].strip(),earlier_actual_receipt=str(older_path),earlier_receipt_sha256=sha(self.read(older_path)),result_actual_receipt=str(prior_path),result_receipt_sha256=sha(self.read(prior_path)),actual_mode_evidence=actual,classification='prior report metadata typo only; original actual semantic gate was correct',old_report_and_seal_modified=False,current_baseline_semantic_RELA=3174)]

    def run(self,receipt,documents):
        self.read(Path(__file__).resolve());prior_path,prior,prior_review=self.retained_posttable();self.chain(receipt)
        path,row=self.stages[-1];need(sha(self.read(path))=='55ce65555d340f7d82b766c4ee2bc962f909fe7f26416b36d788faef5169d546' and row['schema']=='ID2966-native-table-extension-v1','Authoritative-final-table-stage')
        _,spec=self.spec_for(row);self.spec=spec;_,prior_spec=self.spec_for(prior)
        need(spec['modules'][:8]==prior_spec['modules'] and len(spec['modules'])==9,'All-eight-prior-module-inputs-unchanged')
        need(sha(self.read(self.project/'verify-extension.py'))=='f632d71b2129dd855fa4f47309da150d27d918c97c105c60a2add6a756896d53','Old-generic-verifier-frozen')
        need(sha(self.read(self.project/'verify-table-extension.py'))=='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd','Table-fork-reviewed-fixed-source')
        module=spec['modules'][-1];need(module['name']=='direct-successors','Explicit-new-module')
        for item in spec['modules']:
            for k,d in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:need(sha(self.read(self.project/item[k]))==item[d],'All-composite-input-pins')
        plan=self.json(self.project/module['plan']);proof=self.json(self.project/module['cfg_evidence']);self.plan=plan;self.expressions=[]
        for item in spec['modules']:self.expressions.extend(self.json(self.project/item['plan']).get('relative32_expressions',[]))
        need(len(self.expressions)==275 and len(plan['relative32_expressions'])==189 and row['relative32_expression_count']==275,'Preserved86-plus189-new-relative-expressions')
        need(plan['source_firmware_sha256']==FW_SHA and plan['CFG_review_sha256']==module['cfg_sha256'],'Plan-source-CFG-pin')
        alloc=row['allocations'];new=row['new_providers'];added={s['name']:s for s in plan['sections']};defs={s['name']:s for s in plan['defined_symbols']};views=row['existing_code_views']
        need(all(alloc[n]==v for n,v in prior['allocations'].items()) and all(new[n]==v for n,v in prior['new_providers'].items()),'All-old-storage-provider-metadata-preserved')
        need(set(alloc)-set(prior['allocations'])==set(added) and set(new)-set(prior['new_providers'])==set(defs),'Only77-new-physical-sections-84-new-symbols')
        need(len(defs)==84 and Counter(s['elf_type'] for s in defs.values())==Counter({2:66,1:9,0:9}) and len(new)==365 and len(views)==1 and views==prior['existing_code_views'],'Actual84-declaration-roles-plus-retained-old-code-view')
        need(all(s['size_role']=='entry_to_shared_physical_fragment_end_not_original_function_extent' for s in defs.values() if s['elf_type']==2),'FUNCs-are-fragment-views-not-original-C-function-types')
        remaining=spec['expected_undefined_symbols'];addresses=dict(remaining);addresses.update({n:s['originalVA'] for n,s in new.items()});addresses.update({n:s['originalVA'] for n,s in views.items()});addresses.update({n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()})
        for mode in ('c','cpp'):
            old_w=self.elf(prior_path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            for n in prior['modes'][mode]['undefined_symbols']:addresses[n]=old_w.symbol(n)['value']
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        need(sum(delta.values())==1462 and Counter(r['type_number'] for r in plan['relocations'])==Counter({17:208,16:250,45:183,44:139,23:152,24:106,25:46,35:189,39:189}),'All1462-new-RELA-types-and-multiplicity')
        nonzero=[r for r in plan['relocations'] if r['addend']]
        need(len(nonzero)==107 and all(r['target']=='__tsl9v4160_ram' and r['type_number']==23 and 0<=r['addend']<35160 for r in nonzero),'107-true-RAM-carrier-HI-addends-no-control-offset-shortcuts')
        coverage=self.coverage(plan,proof,self.elf(prior['modes']['c']['integrated_object']));modes={};reference=None;roles=None;intervals=None
        gp_sites=[]
        for i in proof['instructions']:
            if i['bytes']!=4:continue
            word=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');opcode=word&127
            if (word>>15)&31!=3 or opcode not in (3,0x13,0x23):continue
            imm=signed(((word>>25)<<5)|((word>>7)&31),12) if opcode==0x23 else signed(word>>20,12);address=0x20004000+imm
            need(0x20004000<=address<0x20004000+35160,'New-GP-reference-within-existing-RAM-carrier')
            gp_sites.append(dict(originalPC=i['va'],numeric_address=address,kind='store' if opcode==0x23 else 'load' if opcode==3 else 'address-materialization',runtime_value_proved=False))
        need(len(gp_sites)==len(plan['GP_RAM_contract']['sites']) and {(x['originalPC'],x['numeric_address']) for x in gp_sites}=={(x['originalPC'],x['numeric_address']) for x in plan['GP_RAM_contract']['sites']},'All128-raw-GP-sites-addresses-only-no-RAM-value-provider')
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;merged=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(prior['modes'][mode]['integrated_object'])
            need(sha(before.raw)==prior_review['modes'][mode]['integrated_sha256'] and sha(merged.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Prior-and-current-actual-object-hashes')
            identity=self.preserve_prior(before,merged);oldrel=self.canonical(before,alloc,addresses);currel=self.canonical(merged,alloc,addresses)
            need(sum(oldrel.values())==3174 and not(oldrel-currel) and currel-oldrel==delta and sum(currel.values())==4636,'All3174-old-RELA-plus-exact1462-Counter')
            intervals=self.allocations(merged,alloc);self.allocations(witness,alloc,True);providers=self.providers(merged,new,alloc);self.providers(witness,new,alloc,True)
            codeviews=self.code_views(merged,views,alloc,before,proof);self.code_views(witness,views,alloc,before,proof,True)
            ram=self.ram(merged,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True);need(len(ram)==27 and meta['RAM_views']==prior['modes'][mode]['RAM_views'],'27-RAM-views-unchanged')
            need(merged.und()==set(remaining) and len(remaining)==len(set(remaining.values()))==116,'116-exact-distinct-UND-addresses')
            for n,v in remaining.items():sym=witness.symbol(n);need(sym['index']==SHN_ABS and sym['value']==v,'Numeric-witness-not-code-provider')
            log=self.read(folder/'strict-final-link.log');errors=re.findall(rb'^.*error: (.+)$',log,re.M)
            need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(remaining) and all(e.startswith(b'undefined symbol: ') for e in errors),'Strict-exact116-missing-symbol-fatal-no-ELF')
            commands=[c for c in meta['commands'] if any(str(a).endswith('strict-incomplete.elf') for a in c['argv'])];need(len(commands)==1 and commands[0]['exit']!=0 and commands[0]['log_sha256']==sha(log),'Actual-strict-command-receipt')
            chosen=sorted(new)[0];bad=self.elf(folder/'COUNTERCASE-ABS-provider.o');sym=merged.symbol(chosen);changed=bytearray(merged.raw);struct.pack_into('<H',changed,sym['record_offset']+14,SHN_ABS)
            need(bad.raw==changed and new[chosen]['elf_type']==0,'Composite-ABS-countercase-actually-NOTYPE-view')
            rejected=False
            try:self.providers(bad,new,alloc)
            except ValueError:rejected=True
            need(rejected,'Composite-actual-ABS-view-rejected')
            old_bad=self.elf(meta['existing_code_view_ABS_countercase']['path']);name=next(iter(views));sym=merged.symbol(name);changed=bytearray(merged.raw);struct.pack_into('<H',changed,sym['record_offset']+14,SHN_ABS)
            need(old_bad.raw==changed and sha(old_bad.raw)==meta['existing_code_view_ABS_countercase']['sha256'],'Existing-code-view-only-section-index-mutated')
            rejected=False
            try:self.code_views(old_bad,views,alloc,before,proof)
            except ValueError:rejected=True
            need(rejected,'Existing-code-view-ABS-actual-countercase-rejected')
            for neg in meta['relative32_actual_countercases']:
                wrong=self.elf(neg['path']);need(sha(wrong.raw)==neg['sha256'],'Composite-relative-countercase-actual-hash');rejected=False
                matching=[]
                actualnames={s['name'] for s in wrong.sections if s['flags']&2 and s['size']}
                for item in spec['modules']:
                    mp=self.json(self.project/item['plan'])
                    if mp.get('relative32_expressions') and {s['name'] for s in mp['sections']}==actualnames:matching.append(mp)
                need(len(matching)==1,'Negative-module-actual-storage-selects-one-declared-plan')
                mp=matching[0];ma={s['name']:dict(s,flags=6 if s['kind']=='code' else 2) for s in mp['sections']};me=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in mp['relocations'])
                try:
                    self.allocations(wrong,ma);need(self.canonical(wrong,ma,addresses)==me,'Exact-negative-module-RELA-Counter');self.relative(wrong,ma,addresses)
                except ValueError:rejected=True
                need(rejected,'Actual-fork-relative-countercase-rejected')
            algebra=self.relative(merged,alloc,addresses);current=self.references(merged,alloc,addresses,added);current_roles=[]
            actual_new_calls={j['pc'] for j in current['all_indirect_transfers'] if j['new_section'] and j['kind']=='indirect-call'}
            need(actual_new_calls=={j['originalPC'] for j in proof['remaining_indirect_transfer_sites']} and len(actual_new_calls)==7,'Seven-new-unknown-call-sites-match-actual-raw-instructions')
            need({j['pc'] for j in current['all_indirect_transfers'] if j['new_section'] and j['kind']=='non-return-indirect-jump'}=={0xe244,0xe27e,0xe826,0xe974,0xea6c},'All-five-new-indirect-tails-have-finite-guarded-domains')
            for n,v in sorted(remaining.items()):
                rs=[r for r in merged.relocations if r['symbol']['name']==n];types=sorted({r['type'] for r in rs});current_roles.append(dict(name=n,originalVA=v,direct_control_reference=bool(set(types)&{16,17,44,45}),materialized_reference=23 in types,relocation_types=types,sites=[dict(section=r['section'],offset=r['offset'],type=r['type']) for r in rs]))
            role_counts=Counter('resident_ROM' if r['name']=='__tsl9v4160_rom_entry' else 'mixed' if r['direct_control_reference'] and r['materialized_reference'] else 'direct_only' if r['direct_control_reference'] else 'materialized_only' for r in current_roles)
            need(role_counts==Counter({'direct_only':47,'materialized_only':66,'mixed':2,'resident_ROM':1}),'Actual-site-based-UND-roles-not-name-heuristics')
            mixed_names={r['name'] for r in current_roles if r['direct_control_reference'] and r['materialized_reference']}
            need(mixed_names=={'__tsl9v4160_address_ab02','__tsl9v4160_address_137c0'},'Exactly-two-canonical-mixed-identity-roles')
            for name in mixed_names:
                sym=merged.symbol(name);need((sym['index'],sym['type'],sym['size'])==(0,0,0),'Actual-mixed-UND-NOTYPE0-never-FUNC-provider')
            self.before_current=before
            domain_evidence=self.current_domains(merged,alloc,addresses,plan)

            if reference is None:reference=current;roles=current_roles
            else:need(reference==current and roles==current_roles,'C-CPP-reference-role-equality')
            modes[mode]=dict(integrated_sha256=sha(merged.raw),witness_sha256=sha(witness.raw),prior_actual_sha256=sha(before.raw),prior_preservation=identity,old_semantic_relocations=sum(oldrel.values()),new_semantic_relocations=sum(delta.values()),total_semantic_relocations=sum(currel.values()),providers=providers,existing_code_views=codeviews,RAM_views=ram,relative32_algebra=algebra,strict_no_ELF=True,strict_log_sha256=sha(log),strict_error_records=len(errors),ABS_countercase_selected_symbol=chosen,ABS_countercase_role='NOTYPE address view; native standalone separately mutates captured FUNC',ABS_countercase_rejected=True,old_code_view_ABS_rejected=True,current_domain_and_incoming_evidence=domain_evidence)
        need(modes['c']['integrated_sha256']==modes['cpp']['integrated_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Merged-and-witness-C-CPP-byte-equality')
        for mode in ('c','cpp'):
            need(modes[mode]['old_semantic_relocations']==prior['modes'][mode]['relocations']==3174 and modes[mode]['new_semantic_relocations']==len(plan['relocations'])==1462 and modes[mode]['total_semantic_relocations']==row['modes'][mode]['relocations']==4636,'Report-count-fields-derived-from-actual-Counters-match-receipts-and-plan')
        indirect_counts=Counter(x['kind'] for x in reference['all_indirect_transfers']);native_known=[x for x in reference['all_indirect_transfers'] if x['known_local_computed_dispatch']]
        need(len(native_known)==14,'Fourteen-native-finite-dispatch-sites-prior9-plus-new5')
        need(indirect_counts==Counter({'indirect-call':174,'non-return-indirect-jump':51,'return-via-ra':315}),'Actual-all-code-indirect-transfer-counts')
        counts=dict(code_bytes=sum(s['bytes'] for s in alloc.values() if s['kind']=='code'),RO_bytes=sum(s['bytes'] for s in alloc.values() if s['kind'] not in ['code','RAM']),allocation_sections=len(alloc),file_backed_sections=len(intervals),allocated_file_bytes=sum(x['end']-x['start'] for x in intervals),relocations=sum(currel.values()),indirect_call_sites=indirect_counts['indirect-call'],indirect_tail_sites=indirect_counts['non-return-indirect-jump'],return_via_ra_sites=indirect_counts['return-via-ra'],known_local_computed_dispatch_sites=14,source_table_bounded_dispatch_sites=12,relative32_expression_count=275,relative32_RELA_count=550,RAM_views=27,RAM_NOBITS_bytes=35160,composite_module_providers=365,additional_existing_code_views=1)
        need(all(counts[k]==v for k,v in spec['expected_counts'].items()),'Actual-composite-counts')
        standalone=self.negatives(plan)
        return dict(schema='ID2966-independent-direct-successors-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=sha(self.read(path)),prior_receipt=str(prior_path),prior_receipt_sha256=BASELINE_RECEIPT_SHA,firmware_sha256=FW_SHA,counts=counts,modes=modes,coverage=coverage,prior_report_corrections=self.prior_report_corrections(prior_review,prior_path,prior,alloc,addresses),undefined_frontier_delta=dict(previous_names=sorted(prior['modes']['c']['undefined_symbols']),resolved_prior_names=sorted(set(prior['modes']['c']['undefined_symbols'])-set(remaining)),new_unresolved_names=sorted(set(remaining)-set(prior['modes']['c']['undefined_symbols']))),new_reference_ledger=reference,undefined_role_ledger=roles,GP_RAM_address_only_ledger=gp_sites,RAM_carrier_addend_references=nonzero,standalone_negative_artifacts=standalone,original_interval_ledger=intervals,table_native_RO_and_target_closure_provided=True,known_local_computed_dispatch_scope='Fourteen native finite domains: retained nine plus five new guarded relative tables. Four literal read windows have separate normalization and actual-current-known incoming checks. Unknown calls, arbitrary indirect entries, pointer domains, original ABI and physical acceptance remain unproved.',reviewed_document_hashes={n:sha(self.read(self.workspace/n)) for n in documents},source_and_artifact_inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['66 FUNCs identify captured entry fragments, not complete original functions or ABI. Shared physical bytes are allocated once.','817 new RO bytes are756B relative tables plus61B literal windows, not original whole-object extents. All86 prior expressions remain.','47 direct-only,66 materialized-only,two canonical NOTYPE mixed identities andROM remain UND; dynamic/physical acceptance is not closed. No runnable/flashable BIN.'],producer_executed=False,compiler_or_linker_executed=False,target_execution=False,emulation=False,network=False,D_mutated=False,target_ready=False,native_bin=False)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--receipt',type=Path,required=True);parser.add_argument('--workspace',type=Path,default=WORKSPACE);parser.add_argument('--document',action='append',default=[]);parser.add_argument('--write',action='store_true');args=parser.parse_args()
    need(args.workspace.is_absolute() and args.workspace.is_dir(),'Existing-explicit-workspace');need(not args.write or not(HERE/'final-audit.json').exists(),'Sealed-review-is-read-only')
    review=Review(args.workspace.resolve()).run(args.receipt,args.document);data=(json.dumps(review,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    if args.write:(HERE/'review.json').write_bytes(data)
    else:need((HERE/'review.json').read_bytes()==data,'Read-only-byte-exact-review-replay')
    if(HERE/'final-audit.json').exists():
        seal=json.loads((HERE/'final-audit.json').read_bytes());need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Seal-state')
        need({p.name for p in HERE.iterdir() if p.is_file()}=={m['path'] for m in seal['members']}|{'final-audit.json'},'Seal-member-set')
        for member in seal['members']:
            raw=(HERE/member['path']).read_bytes();need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Seal-member-hash')
    print(json.dumps(dict(passed=True,review_sha256=sha(data),**review['counts'],remaining_undefined=len(review['undefined_role_ledger']),target_ready=False,native_bin=False)))

if __name__=='__main__':
    try:main()
    except Exception as e:
        print(json.dumps(dict(passed=False,error_class=type(e).__name__,code=str(e))));raise SystemExit(1)
