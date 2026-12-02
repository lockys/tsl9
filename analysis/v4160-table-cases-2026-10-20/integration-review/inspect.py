"""Independent, host-only ID2966 finite table-case artifact review.
Stdlib ELF/rawbit parsing and finite integer algebra only: no compiler, linker,
producer import, target/CPU execution, emulation, network or hardware operations.
"""
from pathlib import Path

from collections import Counter
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
FW_REL="exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
FW_SHA="0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
BASE=0x8000
SHN_ABS=0xfff1
CLOSURE_RECEIPT="experiments/tsl9-v4160-startup/build/extension-21c482fa6a114710b2f38cb4d082fa10/verification.json"
CLOSURE_RECEIPT_SHA="f9ffe27c3a912b44695c093cf53bb1034db2850d02cb4f5ecea2cafd20f4e912"
CLOSURE_REVIEW_SHA="9833fe580fa766febf2c0c82b95b67f2b2c89d2fcdfd44effb79730168640095"
CLOSURE_AUDIT_SHA="36d49e9562e3a606cb6dbd74cdb727316fb35c0cc7708a7c750af95f7b8cafe4"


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
    def retained_direct_closure(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/integration-review'
        need(sha(self.read(folder/'review.json'))==CLOSURE_REVIEW_SHA,'Pinned-direct-closure-independent-review')
        need(sha(self.read(folder/'final-audit.json'))==CLOSURE_AUDIT_SHA,'Pinned-direct-closure-independent-seal')
        seal=self.json(folder/'final-audit.json')
        need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Direct-closure-sealed-state')
        for member in seal['members']:
            raw=self.read(folder/member['path'])
            need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Direct-closure-seal-member')
        path=self.workspace/CLOSURE_RECEIPT
        need(sha(self.read(path))==CLOSURE_RECEIPT_SHA,'Authoritative-direct-closure-receipt')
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
                if j:j.update(section=name,new_section=name in added,known_local_computed_dispatch=pc in [0x8556,0x85b6,0x12b56,0x14d50,0x15362],source_table_bounded_dispatch=pc in [0x12b56,0x14d50,0x15362]);indirects.append(j)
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
        need(len(directs)==216 and len(pairs)==3 and sum(p['low_type']==25 for p in pairs)==0,'181-controls-64-pairs-nine-S-low')
        return dict(direct_controls=directs,PC_relative_pairs=pairs,self_PC_bases=self_bases,all_indirect_transfers=indirects)

    def relative(self,elf,allocations,addresses,providers_required=True):
        by={}
        for r in elf.relocations:
            if r['type'] in (35,39):by.setdefault((r['section'],r['offset']),[]).append(r)
        expected={(e['section'],e['offset']):e for e in self.expressions}
        need(len(expected)==22 and set(by)==set(expected),'All-relative-sites-exactly-22-declared-words')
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

    def coverage(self,plan,proof):
        need(proof['passed'] and proof['source']['sha256']==FW_SHA and proof['model_base']==BASE and proof['baseline_receipt_sha256']==CLOSURE_RECEIPT_SHA,'Pinned-case-CFG-source-and-baseline')
        for pin in proof['evidence_pins']:need(sha(self.read(pin['path']))==pin['sha256'],'CFG-evidence-pin')
        need(not proof['overlaps_with_baseline'] and not proof['limits'] and proof['shared_storage_captured_once'],'Finite-case-range-no-overlap-or-unresolved-limit')
        nested=proof['nested_dispatch_proof'];computed_pc=nested['consumer_JR_PC'];targets={x['target'] for x in nested['entries']}
        all_rows={};physical={};owners={};summaries=[]
        for g in proof['graphs']:
            rows={i['va']:i for i in g['instructions']};need(len(rows)==len(g['instructions']),'Unique-CFG-instruction-PCs')
            edges={};byte_set=set();calls=[]
            for pc,i in rows.items():
                data=bytes.fromhex(i['raw_hex']);word=int.from_bytes(data,'little');width=4 if word&3==3 else 2;nextpc=pc+width
                need(width==i['bytes']==len(data) and data==self.raw[pc-BASE:pc-BASE+width],'Every-case-instruction-exact-original-byte')
                if pc in all_rows:need(all_rows[pc]==i,'Shared-instructions-one-identical-view')
                all_rows[pc]=i;j=indirect(pc,width,word);d=direct(pc,width,word)
                if j:
                    if pc==computed_pc:
                        need(j['kind']=='non-return-indirect-jump','Nested-table-consumer-is-real-JR');flow='certified_finite_local_table_dispatch';successors=sorted(targets)
                    else:
                        flow={'indirect-call':'indirect_call','return-via-ra':'return','non-return-indirect-jump':'indirect_tail'}[j['kind']];successors=[nextpc] if flow=='indirect_call' else []
                elif d:
                    conditional=d[0] in (16,44);call=d[0]==17 and (word>>7)&31!=0 or d[0]==45 and word&0xe003==0x2001
                    flow='conditional_branch' if conditional else 'direct_call' if call else 'direct_jump';successors=[d[1],nextpc] if conditional else [nextpc] if call else [d[1]]
                    if call:calls.append((pc,d[1],nextpc))
                else:flow='linear';successors=[nextpc]
                need(i['flow']==flow and i['successors']==successors,'Raw-control-instruction-and-CFG-successors')
                edges[pc]=set(successors)
                for n,v in enumerate(data):
                    need(pc+n not in owners or owners[pc+n]==pc,'No-overlapping-instruction-boundaries');owners[pc+n]=pc
                    need(pc+n not in physical or physical[pc+n]==v,'Shared-physical-byte-agrees');physical[pc+n]=v;byte_set.add(pc+n)
            todo=[g['entry']];reached=set()
            while todo:
                pc=todo.pop()
                if pc not in rows or pc in reached:continue
                reached.add(pc);todo.extend(edges[pc]-reached)
            need(reached==set(rows),'All-and-only-admitted-instructions-reachable-from-case-entry')
            outside={(pc,t) for pc,ts in edges.items() for t in ts if t not in rows}
            need(outside=={(e['sourcePC'],e['target']) for e in g['outgoing']},'Every-outgoing-edge-preserved-not-assumed-closed')
            need(Counter(calls)==Counter((c['site'],c['target'],c['return_address']) for c in g['calls']),'All-call-and-return-continuation-premises-explicit')
            ranges=set()
            for a,b in g['reachable_ranges']:ranges.update(range(a,b))
            need(ranges==byte_set and len(byte_set)==g['reachable_bytes'],'Reachable-range-is-exact-byte-partition')
            entry=next(d for d in plan['defined_symbols'] if d['elf_type']==2 and d['originalVA']==g['entry']);section=next(s for s in plan['sections'] if s['name']==entry['section'])
            need(entry['size']==section['originalVA']+section['bytes']-entry['originalVA'] and entry['bounded_reachable_bytes']==len(byte_set) and entry['original_C_ABI_unproved'],'FUNC-size-entry-to-shared-fragment-end-only')
            summaries.append(dict(entry=g['entry'],reachable_bytes=len(byte_set),instructions=len(rows),entry_to_fragment_end_size=entry['size'],outside_edges=sorted(outside),full_original_function_or_C_ABI_proved=False))
        globalrows={i['va']:i for i in proof['instructions']};need(globalrows==all_rows and len(all_rows)==683,'One-canonical-shared-instruction-union')
        allocated={};starts=set()
        for section in plan['sections']:
            if section['kind']!='code':continue
            data=self.raw[section['originalVA']-BASE:section['originalVA']-BASE+section['bytes']];need(sha(data)==section['sha256'],'Captured-case-fragment-original-hash')
            offset=0
            while offset<len(data):
                pc=section['originalVA']+offset;starts.add(pc);width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2;need(offset+width<=len(data),'Whole-fragment-instruction-partition');offset+=width
            for n,v in enumerate(data):need(section['originalVA']+n not in allocated,'No-duplicate-case-storage');allocated[section['originalVA']+n]=v
        need(allocated==physical and starts==set(all_rows) and len(physical)==1968 and len(summaries)==13,'Exact-case-reachable-union-1968B-no-hole-fill')
        tables=[]
        for table in proof['tables']:
            pc=table['originalVA'];data=self.raw[pc-BASE:pc-BASE+table['bytes']]
            need(data.hex()==table['raw_hex'] and sha(data)==table['sha256'] and len(table['entries'])*4==len(data),'Three-finite-table-raw-source')
            actual=[]
            for index,e in enumerate(table['entries']):
                word=struct.unpack_from('<I',data,index*4)[0];target=(pc+signed(word,32))&0xffffffff
                need(e['index']==index and word==e['raw_u32'] and target==e['target'] and target in starts,'Every-relative-table-case-target-is-real-captured-instruction')
                actual.append(target)
            need(not table['full_original_object_extent_proved'],'Finite-read-carrier-not-original-object-size');tables.append(dict(originalVA=pc,bytes=len(data),sha256=sha(data),entries=len(actual),unique_targets=len(set(actual)),targets=actual,native_RO_and_case_storage=True))
        # Decode this exact admitted straight-line bit-selection sequence, not a CPU emulator.
        expected={0x1534a:'83475400',0x1534e:'17570000',0x15352:'13076738',0x15356:'8983',0x15358:'9d8b',0x1535a:'8a07',0x1535c:'ba97',0x1535e:'9c43',0x15360:'ba97',0x15362:'8287'}
        need(all(all_rows[pc]['raw_hex']==raw for pc,raw in expected.items()),'Nested-LBU-AUIPC-SRLI-ANDI-SLLI-ADD-LW-ADD-JR-original-bits')
        vals={(b>>2)&7 for b in range(256)};need(vals==set(range(8)) and nested['finite_index_domain']==[0,7] and nested['table']==0x1a6d4 and nested['bytes']==32,'Finite-u8-bit-selection-domain-0-through-7')
        # Prior two guards/table-address computations were independently sealed in direct-closure.
        secondary=self.json(self.workspace/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/materialization-review/review.json')
        need(secondary['status']=='BOUNDED_OBSERVATIONS_TWO_RELATIVE_TABLE_READ_VIEWS' and len(secondary['table_proofs'])==2,'Retained-two-source-table-domain-proof')
        return dict(case_roots=13,code_fragments=3,unique_instructions=683,reachable_code_bytes=1968,graphs=summaries,tables=tables,nested_dispatch=dict(pc=computed_pc,source_LBU_PC=nested['source_LBU_PC'],input_domain=[0,255],index_domain=sorted(vals),unique_targets=sorted(targets),native_storage=True,actual_input_observed=False),shared_bytes_allocated_once=True,original_function_extent_or_C_ABI_proved=False)

    def negatives(self,plan):
        base=self.workspace/'apk-analysis/tsl9-v4160-table-cases-2026-10-20/native';path=base/'build/9f1b3b0b3dd94daebac81aeb745c4ebd/verification.json'
        need(sha(self.read(path))=='bbe6d1e87322705481b0b3786f2079620f7aac1ef0e9721d16436030316cbdf4','Final-native-receipt-pin');row=self.json(path)
        need(row['passed'] and row['source_firmware_sha256']==FW_SHA and self.json(base/'plan.json')==plan,'Native-and-composite-plan-exact')
        for n,d in row['source_files'].items():need(sha(self.read(base/n))==d,'Native-source-pin')
        for n,d in row['tools'].items():self.pin_file(n,d)
        alloc={s['name']:dict(s,flags=6 if s['kind']=='code' else 2) for s in plan['sections']};defs={s['name']:s for s in plan['defined_symbols']}
        addresses={n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()};addresses.update({n:s['originalVA'] for n,s in defs.items()})
        expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        def gate(elf):
            self.allocations(elf,alloc);self.providers(elf,defs,alloc)
            need(elf.und()==set(plan['expected_undefined_symbols']),'No-ABS-masquerade-for-standalone-dependency')
            need(self.canonical(elf,alloc,addresses)==expected,'Exact-standalone-semantic-RELA-Counter')
            self.relative(elf,alloc,addresses)
        modes={}
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;good=self.elf(meta['object']);witness=self.elf(meta['numeric_witness'])
            need(sha(good.raw)==meta['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Native-actual-hashes');gate(good);self.allocations(witness,alloc,True)
            need(len(meta['negative_fixture_records'])==16,'Exactly16-actual-native-negative-artifacts');fixtures=[]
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
                    sym=good.symbol('__tsl9v4160_table_case_12b58');changed=bytearray(good.raw);struct.pack_into('<H',changed,sym['record_offset']+14,SHN_ABS)
                    need(bad.raw==changed and (sym['type'],sym['size'],sym['value'])==(2,34,0),'Captured-FUNC-only-st-shndx-mutated')
                if Path(record['path']).name.endswith('-FUNC.negative-fixture'):
                    name=Path(record['path']).name.removesuffix('-FUNC.negative-fixture');sym=good.symbol(name);changed=bytearray(good.raw);changed[sym['record_offset']+12]=(sym['binding']<<4)|2
                    need(bad.raw==changed and sym['type']==0 and sym['size']==0,'Original-address-view-only-type-promoted-to-FUNC')
                if case in ('missing_callee_ABS_masquerade','existing_code_view_numeric_ABS_masquerade'):
                    name='__tsl9v4160_call_128fe' if case=='missing_callee_ABS_masquerade' else '__tsl9v4160_existing_code_12b7a';typ=2 if case=='missing_callee_ABS_masquerade' else 0;value=0x128fe if typ==2 else 0x12b7a
                    sym=bad.symbol(name);need(good.symbol(name)['index']==0 and (sym['index'],sym['type'],sym['size'],sym['value'])==(SHN_ABS,typ,0,value),'Actual-numeric-ABS-masquerade-symbol-has-no-body')
                    need({s['name']:s['data'] for s in good.sections if s['flags']&2 and s['size']}=={s['name']:s['data'] for s in bad.sections if s['flags']&2 and s['size']},'ABS-masquerade-adds-no-real-storage')
                for field in ('original','mutated','helper'):
                    if field in record and isinstance(record[field],dict) and 'name' in record[field]:
                        el=bad if field=='mutated' else good;declared=record[field];actual=el.symbol(declared['name']);need(all(actual[k]==v for k,v in declared.items()),'Serialized-negative-symbol-metadata-is-actual')
                fixtures.append(dict(case=case,path=str(Path(record['path'])),sha256=sha(bad.raw),rejected=True,independent_gate=reason,details=details))
            log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Native-strict-exact75-UND-no-ELF')
            modes[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),fixtures=fixtures,strict_no_ELF=True)
        need(modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Native-C-CPP-byte-equal')
        return dict(receipt=str(path),receipt_sha256=sha(self.read(path)),modes=modes,producer_executed=False)

    def run(self,receipt,documents):
        self.read(Path(__file__).resolve());prior_path,prior,prior_review=self.retained_direct_closure();self.chain(receipt)
        path,row=self.stages[-1];need(sha(self.read(path))=='f00e6bfa2153423a262544d03642b7b290b87fe5328295d1b2f7b0d4e550f360' and row['schema']=='ID2966-native-table-extension-v1','Authoritative-final-table-stage')
        _,spec=self.spec_for(row);self.spec=spec;_,prior_spec=self.spec_for(prior)
        need(spec['modules'][:6]==prior_spec['modules'] and len(spec['modules'])==7,'All-six-prior-module-inputs-unchanged')
        need(sha(self.read(self.project/'verify-extension.py'))=='f632d71b2129dd855fa4f47309da150d27d918c97c105c60a2add6a756896d53','Old-generic-verifier-frozen')
        need(sha(self.read(self.project/'verify-table-extension.py'))=='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd','Table-fork-reviewed-fixed-source')
        module=spec['modules'][-1];need(module['name']=='table-cases','Explicit-new-module')
        for item in spec['modules']:
            for k,d in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:need(sha(self.read(self.project/item[k]))==item[d],'All-composite-input-pins')
        plan=self.json(self.project/module['plan']);proof=self.json(self.project/module['cfg_evidence']);self.plan=plan;self.expressions=plan['relative32_expressions']
        need(plan['source_firmware_sha256']==FW_SHA and plan['CFG_review_sha256']==module['cfg_sha256'],'Plan-source-CFG-pin')
        alloc=row['allocations'];new=row['new_providers'];added={s['name']:s for s in plan['sections']};defs={s['name']:s for s in plan['defined_symbols']};views=row['existing_code_views']
        need(all(alloc[n]==v for n,v in prior['allocations'].items()) and all(new[n]==v for n,v in prior['new_providers'].items()),'All-old-storage-provider-metadata-preserved')
        need(set(alloc)-set(prior['allocations'])==set(added) and set(new)-set(prior['new_providers'])==set(defs),'Only-six-new-physical-sections-19-new-symbols')
        need(len(defs)==19 and Counter(s['elf_type'] for s in defs.values())==Counter({2:13,1:3,0:3}) and len(new)==202 and len(views)==1,'Actual19-declaration-roles-plus-separate-one-old-code-view')
        need(all(s['size_role']=='entry_to_shared_physical_fragment_end_not_original_function_extent' for s in defs.values() if s['elf_type']==2),'FUNCs-are-fragment-views-not-original-C-function-types')
        remaining=spec['expected_undefined_symbols'];addresses=dict(remaining);addresses.update({n:s['originalVA'] for n,s in new.items()});addresses.update({n:s['originalVA'] for n,s in views.items()});addresses.update({n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()})
        for mode in ('c','cpp'):
            old_w=self.elf(prior_path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            for n in prior['modes'][mode]['undefined_symbols']:addresses[n]=old_w.symbol(n)['value']
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        need(sum(delta.values())==266 and Counter(r['type_number'] for r in plan['relocations'])==Counter({17:84,16:97,45:27,44:8,23:3,24:3,35:22,39:22}),'All266-new-RELA-types-and-multiplicity')
        need(not any(r['addend'] for r in plan['relocations']),'This-module-no-nonzero-addend-claim')
        coverage=self.coverage(plan,proof);modes={};reference=None;roles=None;intervals=None
        gp_sites=[]
        for i in proof['instructions']:
            if i['bytes']!=4:continue
            word=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');opcode=word&127
            if (word>>15)&31!=3 or opcode not in (3,0x13,0x23):continue
            imm=signed(((word>>25)<<5)|((word>>7)&31),12) if opcode==0x23 else signed(word>>20,12);address=0x20004000+imm
            need(0x20004000<=address<0x20004000+35160,'New-GP-reference-within-existing-RAM-carrier')
            gp_sites.append(dict(originalPC=i['va'],numeric_address=address,kind='store' if opcode==0x23 else 'load' if opcode==3 else 'address-materialization',runtime_value_proved=False))
        need(len(gp_sites)==14 and len({x['numeric_address'] for x in gp_sites})==9 and {(x['originalPC'],x['numeric_address']) for x in gp_sites}=={(x['originalPC'],x['numeric_address']) for x in plan['GP_RAM_contract']['sites']},'All14-raw-GP-sites-and-nine-addresses-only-no-RAM-value-provider')
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;merged=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(prior['modes'][mode]['integrated_object'])
            need(sha(before.raw)==prior_review['modes'][mode]['integrated_sha256'] and sha(merged.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Prior-and-current-actual-object-hashes')
            identity=self.preserve_prior(before,merged);oldrel=self.canonical(before,alloc,addresses);currel=self.canonical(merged,alloc,addresses)
            need(sum(oldrel.values())==1293 and not(oldrel-currel) and currel-oldrel==delta and sum(currel.values())==1559,'All1293-old-RELA-plus-exact266-Counter')
            intervals=self.allocations(merged,alloc);self.allocations(witness,alloc,True);providers=self.providers(merged,new,alloc);self.providers(witness,new,alloc,True)
            codeviews=self.code_views(merged,views,alloc,before,proof);self.code_views(witness,views,alloc,before,proof,True)
            ram=self.ram(merged,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True);need(len(ram)==27 and meta['RAM_views']==prior['modes'][mode]['RAM_views'],'27-RAM-views-unchanged')
            need(merged.und()==set(remaining) and len(remaining)==len(set(remaining.values()))==92,'92-exact-distinct-UND-addresses')
            for n,v in remaining.items():sym=witness.symbol(n);need(sym['index']==SHN_ABS and sym['value']==v,'Numeric-witness-not-code-provider')
            log=self.read(folder/'strict-final-link.log');errors=re.findall(rb'^.*error: (.+)$',log,re.M)
            need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(remaining) and all(e.startswith(b'undefined symbol: ') for e in errors),'Strict-exact92-missing-symbol-fatal-no-ELF')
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
            mod=self.elf(folder/'table-cases.o');mod_alloc={n:alloc[n] for n in added};mod_addresses={n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()};mod_addresses.update(addresses)
            for neg in meta['relative32_actual_countercases']:
                wrong=self.elf(neg['path']);need(sha(wrong.raw)==neg['sha256'],'Composite-relative-countercase-actual-hash');rejected=False
                try:
                    self.allocations(wrong,mod_alloc);need(self.canonical(wrong,mod_alloc,mod_addresses)==delta,'Exact-new-module-RELA-Counter');self.relative(wrong,mod_alloc,mod_addresses)
                except ValueError:rejected=True
                need(rejected,'Actual-fork-relative-countercase-rejected')
            algebra=self.relative(merged,alloc,addresses);current=self.references(merged,alloc,addresses,added);current_roles=[]
            for n,v in sorted(remaining.items()):
                rs=[r for r in merged.relocations if r['symbol']['name']==n];types=sorted({r['type'] for r in rs});current_roles.append(dict(name=n,originalVA=v,direct_control_reference=bool(set(types)&{16,17,44,45}),materialized_reference=23 in types,relocation_types=types,sites=[dict(section=r['section'],offset=r['offset'],type=r['type']) for r in rs]))
            role_counts=Counter('resident_ROM' if r['name']=='__tsl9v4160_rom_entry' else 'mixed' if r['direct_control_reference'] and r['materialized_reference'] else 'direct_only' if r['direct_control_reference'] else 'materialized_only' for r in current_roles)
            need(role_counts==Counter({'direct_only':69,'materialized_only':22,'resident_ROM':1}),'Actual-site-based-UND-roles-not-name-heuristics')
            if reference is None:reference=current;roles=current_roles
            else:need(reference==current and roles==current_roles,'C-CPP-reference-role-equality')
            modes[mode]=dict(integrated_sha256=sha(merged.raw),witness_sha256=sha(witness.raw),prior_actual_sha256=sha(before.raw),prior_preservation=identity,old_semantic_relocations=1293,new_semantic_relocations=266,total_semantic_relocations=1559,providers=providers,existing_code_views=codeviews,RAM_views=ram,relative32_algebra=algebra,strict_no_ELF=True,strict_log_sha256=sha(log),strict_error_records=len(errors),ABS_countercase_selected_symbol=chosen,ABS_countercase_role='NOTYPE address view; native standalone separately mutates captured FUNC',ABS_countercase_rejected=True,old_code_view_ABS_rejected=True)
        need(modes['c']['integrated_sha256']==modes['cpp']['integrated_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Merged-and-witness-C-CPP-byte-equality')
        indirect_counts=Counter(x['kind'] for x in reference['all_indirect_transfers']);native_known=[x for x in reference['all_indirect_transfers'] if x['known_local_computed_dispatch']]
        need(len(native_known)==5,'Five-native-finite-dispatch-sites-prior2-plus-table3')
        counts=dict(code_bytes=sum(s['bytes'] for s in alloc.values() if s['kind']=='code'),RO_bytes=sum(s['bytes'] for s in alloc.values() if s['kind'] not in ['code','RAM']),allocation_sections=len(alloc),file_backed_sections=len(intervals),allocated_file_bytes=sum(x['end']-x['start'] for x in intervals),relocations=1559,indirect_call_sites=indirect_counts['indirect-call'],indirect_tail_sites=indirect_counts['non-return-indirect-jump'],return_via_ra_sites=indirect_counts['return-via-ra'],known_local_computed_dispatch_sites=5,source_table_bounded_dispatch_sites=3,relative32_expression_count=22,relative32_RELA_count=44,RAM_views=27,RAM_NOBITS_bytes=35160,composite_module_providers=202,additional_existing_code_views=1)
        need(all(counts[k]==v for k,v in spec['expected_counts'].items()),'Actual-composite-counts')
        standalone=self.negatives(plan)
        return dict(schema='ID2966-independent-table-cases-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=sha(self.read(path)),prior_receipt=str(prior_path),prior_receipt_sha256=CLOSURE_RECEIPT_SHA,firmware_sha256=FW_SHA,counts=counts,modes=modes,coverage=coverage,new_reference_ledger=reference,undefined_role_ledger=roles,GP_RAM_address_only_ledger=gp_sites,standalone_negative_artifacts=standalone,original_interval_ledger=intervals,table_native_RO_and_target_closure_provided=True,known_local_computed_dispatch_scope='Five captured-native domains: prior8520 two, two inherited guarded relative tables and one new bit-selected nested table. Runtime input values, arbitrary entries, unproved table mutations, remaining indirect ABI/domain and whole-program closure are not proved.',reviewed_document_hashes={n:sha(self.read(self.workspace/n)) for n in documents},source_and_artifact_inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['13 FUNC helpers are entry-to-shared-physical-fragment-end views, not original C functions or ABI claims.','88B is the union of three finite relative32 read domains, not full original object extent.','All ordinary69 direct targets,22 materialized-only identities,residentROM and remaining dynamic/physical acceptance gates remain. No ready final BIN.'],producer_executed=False,compiler_or_linker_executed=False,target_execution=False,emulation=False,network=False,D_mutated=False,target_ready=False,native_bin=False)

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
