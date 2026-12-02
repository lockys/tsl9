"""Independent callback-bodies baseline preparation; native read-only byte-exact --check."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
BASE=0x8000
SHN_ABS=0xfff1
FW_REL=Path('exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin')
FW_SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASELINE_RECEIPT=Path('experiments/tsl9-v4160-startup/build/table-extension-fbae5cf1888447b5b1efbf9f1554c67c/verification.json')
BASELINE_RECEIPT_SHA='683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee'
BASELINE_REVIEW_SHA='4124ac08ba80c47c542fb2084bf7650e9b4a69bf5eb5d4f26406541e6da69e42'
BASELINE_SEAL_SHA='3ae35b40db77965c2bc75d71735a69fb0f2ccafcf75c7a8b6ddb68031158be42'
PARSER_PROVENANCE_SHA='8da63f253dc740ffe1cc3259b550d4531a2cf12b36c6a7dfec4691d2525f9d1b'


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

    def preserve_prior(self,before,merged):
        for old in before.sections:
            if not old['flags']&2:continue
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
            return Counter((elf.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['other']) for s in elf.symbols if not s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2)
        old_locals=locals_of(before)
        need(not(old_locals-locals_of(merged)),'All-frontier-local-symbol-view-multiset-preserved')
        literals={'__tsl9v4160_sp_address':0x20010000,'__tsl9v4160_ram0_address':0x20000000,'__tsl9v4160_ram4_address':0x20000004,'__tsl9v4160_ram8_address':0x20000008}
        need({s['name'] for s in merged.symbols if s['name'] and s['binding'] and s['index']==SHN_ABS}==set(literals),'No-new-global-ABS-body-or-storage-shortcut')
        for name,value in literals.items():
            for elf in (before,merged):
                sym=elf.symbol(name)
                need((sym['index'],sym['type'],sym['size'],sym['value'])==(SHN_ABS,0,0,value),'Existing-ABS-literal-is-only-address')
            need((before.symbol(name)['binding'],before.symbol(name)['other'])==(merged.symbol(name)['binding'],merged.symbol(name)['other']),'Existing-ABS-literal-binding-and-visibility-preserved')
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

    def control_snapshot(self,elf,allocations,addresses,before):
        """Raw/current-RELA control inventory; no CPU execution or verdict."""
        rows={};locations={};relby={};edges=[];fixed=[];indirects=[]
        for r in elf.relocations:relby.setdefault((r['section'],r['offset']),[]).append(r)
        exact={0x186ca:'63fac500',0x186da:'e3eac5fe',0x186ea:'6377b500',0x186f4:'e36db5fe'}
        for name,a in allocations.items():
            if a['kind']!='code':continue
            data=elf.bysection[name]['data'];offset=0
            while offset<len(data):
                width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2;pc=a['originalVA']+offset;raw=data[offset:offset+width]
                need(len(raw)==width and raw==self.raw[pc-BASE:pc-BASE+width] and pc not in rows,'Current-original-code-single-instruction-partition')
                rows[pc]=raw;locations[pc]=(name,offset);value=int.from_bytes(raw,'little');d=direct(pc,width,value);j=indirect(pc,width,value)
                if j:indirects.append(j)
                if d:
                    matches=[r for r in relby.get((name,offset),[]) if r['type']==d[0] and self.normalize(elf,r,allocations,addresses)==d[1]]
                    if len(matches)==1:kind='actual_raw_direct_and_RELA';symbol=matches[0]['symbol']['name']
                    else:
                        need(not matches and pc in exact and raw.hex()==exact[pc] and name=='.text.tsl9v4160.reset' and d[0]==16,'Only-four-exact-old-reset-branches-can-lack-RELA')
                        prior=before.bysection[name]
                        need(prior['data']==data and prior['size']==a['bytes']==138 and prior['data'][offset:offset+width]==raw and a['originalVA']<=d[1]<a['originalVA']+138,'Prior-same-reset-section-offset-raw-and-internal-target')
                        kind='retained_reset_section_local_fixed_branch_no_RELA';symbol=None
                    edge=dict(sourcePC=pc,target=d[1],type=d[0],source_section=name,source_offset=offset,relocation_symbol=symbol,edge_kind=kind);edges.append(edge)
                    if kind.endswith('no_RELA'):fixed.append(edge)
                offset+=width
        need({e['sourcePC'] for e in fixed}==set(exact) and all(e['target'] in rows and locations[e['target']][0]==e['source_section'] for e in fixed),'Four-fixed-branches-only-to-prior-internal-instruction-boundaries')
        return dict(rows=rows,locations=locations,direct_edges=edges,fixed_internal_branches=fixed,indirect_transfers=indirects)

    def code_views(self,elf,views,alloc,before,linked=False):
        out=[]
        for name,v in views.items():
            old=before.bysection[v['section']];sec=elf.bysection[v['section']];sym=elf.symbol(name)
            need(old['flags']&4 and sec['data']==old['data'],'Code-view-reuses-exact-existing-executable-storage')
            need((sym['index'],sym['value'],sym['size'],sym['type'],sym['binding'])==(sec['index'],v['originalVA'] if linked else v['offset'],0,0,1),'Code-view-real-section-NOTYPE0-not-ABS')
            need(alloc[v['section']]['originalVA']+v['offset']==v['originalVA'],'Code-view-original-address-offset')
            digest=v.get('existing_section_sha256',v.get('original_section_sha256'));need(sha(old['data'])==digest,'Code-view-existing-storage-hash')
            module=next(x for x in self.spec['modules'] if x['name']==v['boundary_cfg_module']);raw=self.read(self.project/module['cfg_evidence']);need(sha(raw)==v['boundary_cfg_sha256'],'Old-code-boundary-CFG-pin')
            proof=json.loads(raw);graph=next(g for g in proof['graphs'] if g['entry']==v['boundary_root_originalVA']);rows=[i for i in graph['instructions'] if i['va']==v['originalVA']]
            need(len(rows)==1 and rows[0]['raw_hex']==v['boundary_raw_hex'] and sec['data'][v['offset']:v['offset']+rows[0]['bytes']].hex()==rows[0]['raw_hex'],'Code-view-true-instruction-boundary')
            need(name not in {x['name'] for x in self.plan['defined_symbols']},'Existing-view-does-not-add-module-storage')
            out.append(dict(name=name,section=v['section'],originalVA=v['originalVA'],offset=v['offset'],bytes=len(old['data']),size=0,type=0,new_storage=False,sha256=sha(old['data'])))
        return out

    def fixed_layout(self,elf,witness,alloc,contracts):
        output=[]
        for item in contracts:
            pc,target=item['sourcePC'],item['target'];width=item['source_bytes']
            sources=[(n,a) for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=pc<a['originalVA']+a['bytes']]
            targets=[(n,a) for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=target<a['originalVA']+a['bytes']]
            need(len(sources)==len(targets)==1,'Fixed-layout-source-and-target-real-physical-code-sections');ns,src=sources[0];nt,dst=targets[0];offset=pc-src['originalVA'];raw=elf.bysection[ns]['data'][offset:offset+width]
            need(ns!=nt and pc+width==target==src['originalVA']+src['bytes']==dst['originalVA'] and len(raw)==width and raw==self.raw[pc-BASE:target-BASE],'Retained-fallthrough-original-instruction-and-section-boundaries')
            need(raw.hex()==item.get('source_raw_hex',raw.hex()),'Retained-fixed-layout-declared-raw-witness')
            a,b=witness.bysection[ns],witness.bysection[nt];need(a['address']+a['size']==b['address']==target and a['data'][offset:offset+width]==raw,'Retained-numeric-witness-actual-adjacency')
            output.append(dict(sourcePC=pc,target=target,source_bytes=width,source_section=ns,target_section=nt,raw_sha256=sha(raw),requires_original_VA_adjacency=True,arbitrary_fragment_layout_safe=False))
        return output

    def baseline_contract(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review'
        need(sha(self.read(folder/'final-audit.json'))==BASELINE_SEAL_SHA,'Authority-residual-seal');seal=self.json(folder/'final-audit.json');need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Authority-prior-seal-state')
        for m in seal['members']:
            raw=self.read(folder/m['path']);need(len(raw)==m['bytes'] and sha(raw)==m['sha256'],'All-four-residual-sealed-members')
        need(sha(self.read(folder/'review.json'))==BASELINE_REVIEW_SHA,'Authority-residual-review');report=self.json(folder/'review.json');need(report['passed'] and not report['blocking_findings'],'Authority-prior-review-state')
        path=self.workspace/BASELINE_RECEIPT;need(sha(self.read(path))==BASELINE_RECEIPT_SHA,'Authority-current-ROOT-receipt')
        need(Path(report['receipt']['path']).resolve()==path.resolve() and report['receipt']['sha256']==BASELINE_RECEIPT_SHA,'Explicit-old-receipt-object-format-to-new-flat-fields')
        self.chain(path);row=self.json(path);_,self.spec=self.spec_for(row);self.plan=self.json(self.project/self.spec['modules'][-1]['plan'])
        self.expressions=[];contracts=[]
        for module in self.spec['modules']:
            p=self.json(self.project/module['plan']);self.expressions.extend(p.get('relative32_expressions',[]));contracts.extend(p.get('fixed_layout_fallthrough_contracts',[]))
        need(len(self.expressions)==row['relative32_expression_count']==534 and len(contracts)==6,'All534-relative-and6-layout-contracts')
        inherited_path=Path(report['baseline_review']['path']);need(sha(self.read(inherited_path))==report['baseline_review']['sha256']=='7f075ccb3b856284a3f853d9f69176164862f24dcb3ba54515e9ee5f8279b078','Authority-inherited-finite-ingress-review');inherited=self.json(inherited_path)
        inherited_seal=self.json(inherited_path.parent/'final-audit.json');need(sha(self.read(inherited_path.parent/'final-audit.json'))=='8b8e146e9b2894f8ae989cee260dfb2297faa637665df351d63b1bcd0c2159ba' and inherited_seal['sealed'],'Inherited-finite-contract-seal')
        for m in inherited_seal['members']:
            raw=self.read(inherited_path.parent/m['path']);need(len(raw)==m['bytes'] and sha(raw)==m['sha256'],'Inherited-sealed-parser-and-report-identity')
        need(sha(self.read(inherited_path.parent/'inspect.py'))==PARSER_PROVENANCE_SHA,'Pure-parser-provenance-not-producer-import')
        earlier_path=Path(inherited['receipt']);need(sha(self.read(earlier_path))==inherited['receipt_sha256'],'Inherited-actual-receipt');earlier=self.json(earlier_path)
        preimages=[]
        for name,meta in report['historical_document_preimages'].items():
            p=Path('C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-residual-code-2026-10-20/backups/startup-README.before.md') if name=='experiments/tsl9-v4160-startup/README.md' else self.workspace/name
            need(sha(self.read(p))==meta['sha256'],'Historical-document-preimage-without-mutating-sealed-review');preimages.append(dict(document=name,path=str(p),sha256=meta['sha256']))
        dreport=Path('C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-residual-code-2026-10-20/destination-verification.json');need(sha(self.read(dreport))=='75a27b2999c2318b40dcd8c2e5b43653dfd434c945f35f976f98b7bf24aed912','Previously-completed-D-report-identity-only')
        alloc=row['allocations'];addresses=dict(self.spec['expected_undefined_symbols']);addresses.update({n:s['originalVA'] for n,s in row['new_providers'].items()});addresses.update({n:s['originalVA'] for n,s in row['existing_code_views'].items()})
        modes={};objects={};witnesses={};counters={};layout_result=None
        for mode in('c','cpp'):
            meta=row['modes'][mode];elf=self.elf(meta['integrated_object']);witness=self.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(earlier['modes'][mode]['integrated_object'])
            need(sha(elf.raw)==meta['integrated_sha256']==report['modes'][mode]['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256']==report['modes'][mode]['numeric_witness_sha256'],'Current-C-CPP-actual-artifact-pins')
            intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);self.providers(elf,row['new_providers'],alloc);self.providers(witness,row['new_providers'],alloc,True);self.relative(elf,alloc,addresses)
            self.code_views(elf,row['existing_code_views'],alloc,before);self.code_views(witness,row['existing_code_views'],alloc,before,True);self.ram(elf,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True)
            identity=self.preserve_prior(before,elf);old=self.canonical(before,alloc,addresses);now=self.canonical(elf,alloc,addresses)
            declared=Counter({(n,o,t,v):multiplicity for n,o,t,v,multiplicity in report['modes'][mode]['added_semantic_RELA']})
            need(sum(old.values())==6256 and not(old-now) and now-old==declared and sum(now.values())==6258,'Residual-stage-actual6256-plus2-Counter-not-old-report-substitution')
            globals_=[s for s in elf.symbols if s['binding'] and s['index'] not in(0,SHN_ABS) and elf.sections[s['index']]['flags']&2];locals_=[s for s in elf.symbols if not s['binding'] and s['index'] not in(0,SHN_ABS) and elf.sections[s['index']]['flags']&2]
            snapshot=self.control_snapshot(elf,alloc,addresses,before);old_snapshot=self.control_snapshot(before,earlier['allocations'],addresses,before)
            need(Counter((e['sourcePC'],e['target'],e['type']) for e in snapshot['direct_edges'])==Counter((e['sourcePC'],e['target'],e['type']) for e in old_snapshot['direct_edges']),'Residual-bodies-add-no-new-direct-ingress-to-prior-domains')
            domain=inherited['modes'][mode]['current_domain_and_incoming_evidence'];tables=domain['finite_relative_tables'];known={t['consumer_PC'] for t in tables}|{0x8556,0x85b6};need(len(tables)==14 and len(known)==16 and sorted(known)==sorted(report['preserved_computed_dispatch_sites']),'Inherited14-tables-plus2-self-PC-domains')
            for pc in known:
                raw=snapshot['rows'][pc];decoded=indirect(pc,len(raw),int.from_bytes(raw,'little'))
                if pc==0x8556:need(raw.hex()=='6780a600' and(decoded['kind'],decoded['link_register'],decoded['target_register'],decoded['immediate'])==('non-return-indirect-jump',0,13,10),'Exact-retained8556-self-PC-JR')
                elif pc==0x85b6:need(raw.hex()=='e78086fa' and(decoded['kind'],decoded['link_register'],decoded['target_register'],decoded['immediate'])==('indirect-call',1,13,-88),'Exact-retained85B6-self-PC-JALR-with-link')
                else:need(decoded['kind']=='non-return-indirect-jump','Each-of14-retained-relative-consumers-is-actual-JR')
            roles=Counter()
            for name in elf.und():
                types={r['type'] for r in elf.relocations if r['symbol']['name']==name};need(types,'Each-named-UND-actually-referenced');direct_use=bool(types&{16,17,44,45});materialized=23 in types
                roles['ROM' if name=='__tsl9v4160_rom_entry' else 'mixed' if direct_use and materialized else 'direct_only' if direct_use else 'materialized_only']+=1
            callbacks=[]
            for name in('__tsl9v4160_address_f4d0','__tsl9v4160_address_f578'):
                sym=elf.symbol(name);need((sym['index'],sym['type'],sym['size'],sym['value'])==(0,0,0,0),'Current-callback-address-identity-UND-NOTYPE0-no-body-yet');callbacks.append(name)
            layout=self.fixed_layout(elf,witness,alloc,contracts)
            if layout_result is None:layout_result=layout
            else:need(layout_result==layout,'C-CPP-layout-contract-equality')
            need(len(alloc)==547 and len(intervals)==546 and len(globals_)==669 and len(locals_)==3466 and len(row['new_providers'])==535 and len(row['existing_code_views'])==2 and len(meta['RAM_views'])==27,'Pinned-authoritative-baseline-actual-storage-and-view-counts')
            need(elf.und()==set(self.spec['expected_undefined_symbols']) and roles==Counter({'materialized_only':62,'ROM':1}),'No-nonROM-direct-UND-or-mixed-baseline-dependencies')
            ind=Counter(x['kind'] for x in snapshot['indirect_transfers']);need(ind==Counter({'indirect-call':178,'non-return-indirect-jump':56,'return-via-ra':438}),'Actual-current-baseline-indirect-counts')
            modes[mode]=dict(integrated_sha256=sha(elf.raw),witness_sha256=sha(witness.raw),allocated_sections=len(alloc),file_backed_sections=len(intervals),semantic_RELA_records=sum(now.values()),allocated_global_symbol_views=len(globals_),allocated_local_symbol_views=len(locals_),allocated_named_local_symbol_views=sum(bool(s['name']) for s in locals_),allocated_unnamed_SECTION_views=sum(not s['name'] and s['type']==3 for s in locals_),relative32_expressions=len(self.expressions),module_providers=len(row['new_providers']),existing_code_views=len(row['existing_code_views']),RAM_views=len(meta['RAM_views']),indirect_counts=dict(ind),undefined_role_counts=dict(roles),pending_callback_NOTYPE_identities=callbacks,prior_finite_and_literal_ingress_contract_sha256=sha(json.dumps(domain,sort_keys=True,separators=(',',':')).encode()),known_finite_domains=len(known),fixed_layout_contracts=len(layout),residual_stage_added_semantic_RELA=sum(declared.values()),prior_storage_and_symbol_identity=identity)
            objects[mode]=elf;witnesses[mode]=witness;counters[mode]=now
        need(modes['c']==modes['cpp'],'Actual-C-CPP-baseline-byte-and-metadata-equality')
        self.retained=dict(receipt=path,row=row,spec=self.spec,report=report,objects=objects,witnesses=witnesses,counters=counters,allocations=alloc,addresses=addresses,relative_expressions=list(self.expressions),fixed_layout_contracts=contracts,inherited_domain_review=inherited)
        return dict(schema='ID2966-callback-bodies-baseline-contract-v1',status='baseline_verified_awaiting_final_callback_inputs',baseline_verified=True,integration_passed=None,current_integration_review_complete=False,sealed=False,receipt=str(path),receipt_sha256=BASELINE_RECEIPT_SHA,prior_review_sha256=BASELINE_REVIEW_SHA,prior_seal_sha256=BASELINE_SEAL_SHA,modes=modes,fixed_layout_contracts=layout_result,historical_document_preimages=preimages,existing_D_report_sha256='75a27b2999c2318b40dcd8c2e5b43653dfd434c945f35f976f98b7bf24aed912',D_compile_rerun=False,limits=['Current callback bodies/typed views/new data and actual merged artifacts are not reviewed until final inputs arrive.','All future old/global/local Counter values derive from actual objects; historical metadata corrections stay scoped to their old reports.','Final combined known direct/computed ingress must be rescanned after adding callback bodies; arbitrary entries/runtime values/physical ABI remain unknown.'],target_ready=False,native_bin=False,ota_verified=False,target_execution=False,emulation=False,network=False,hardware=False)


    def preserve_candidate(self,mode,candidate,witness,alloc,addresses,providers,views,expressions,new_counter):
        need(hasattr(self,'retained') and mode in('c','cpp'),'Verified-residual-baseline-required');base=self.retained;before=base['objects'][mode]
        need(all(alloc.get(n)==v for n,v in base['allocations'].items()),'Every-old547-allocation-definition-preserved')
        need(all(providers.get(n)==v for n,v in base['row']['new_providers'].items()) and all(views.get(n)==v for n,v in base['row']['existing_code_views'].items()),'Every-old-provider-and-view-definition-preserved')
        identity=self.preserve_prior(before,candidate);self.providers(candidate,base['row']['new_providers'],alloc);self.code_views(candidate,base['row']['existing_code_views'],alloc,before);self.ram(candidate,base['row']['modes'][mode]['RAM_views'],alloc)
        old=self.canonical(before,alloc,addresses);now=self.canonical(candidate,alloc,addresses);need(sum(old.values())==sum(base['counters'][mode].values()) and not(old-now) and now-old==new_counter,'All-actual-old-semantic-Counter-and-only-declared-new-difference')
        need(Counter(json.dumps(e,sort_keys=True) for e in base['relative_expressions'])<=Counter(json.dumps(e,sort_keys=True) for e in expressions),'All534-existing-relative-expression-identities-preserved')
        for e in base['relative_expressions']:need(struct.unpack_from('<I',candidate.bysection[e['section']]['data'],e['offset'])[0]==0,'Every-old-relative-initial-word-remains-zero')
        for name in('__tsl9v4160_address_f4d0','__tsl9v4160_address_f578'):
            sym=candidate.symbol(name);need(sym['type']==sym['size']==0,'Original-callback-address-NOTYPE0-identity-never-promoted-to-FUNC')
        self.fixed_layout(candidate,witness,alloc,base['fixed_layout_contracts']);snapshot=self.control_snapshot(candidate,alloc,addresses,before)
        return dict(old_allocations_preserved=len(base['allocations']),old_semantic_relocations=sum(old.values()),new_semantic_relocations=sum(new_counter.values()),total_semantic_relocations=sum(now.values()),global_local_preservation=identity,retained_exact_reset_internal_branches=snapshot['fixed_internal_branches'],final_current_known_direct_computed_ingress_rescan_required=True,current_integration_review_complete=False)


def main():
    args=argparse.ArgumentParser(description='Baseline preparation; --check is natively byte-exact and read-only.');args.add_argument('--workspace',type=Path,default=WORKSPACE);g=args.add_mutually_exclusive_group(required=True);g.add_argument('--check-baseline',action='store_true');g.add_argument('--write-baseline',action='store_true');g.add_argument('--check',action='store_true');a=args.parse_args()
    need(a.workspace.is_absolute() and a.workspace.is_dir(),'Explicit-existing-workspace-required')
    if a.write_baseline:need(not(HERE/'final-audit.json').exists(),'Refuse-write-after-seal')
    report=Review(a.workspace.resolve()).baseline_contract();encoded=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8');p=HERE/'baseline-contract.json'
    if a.write_baseline:p.write_bytes(encoded)
    if a.check:need(p.read_bytes()==encoded,'Read-only-byte-exact-baseline-contract-replay')
    print(json.dumps(dict(status=report['status'],baseline_verified=True,integration_passed=None,sealed=False,readonly_byte_exact=bool(a.check),receipt=report['receipt'],receipt_sha256=report['receipt_sha256'],baseline_contract_sha256=sha(encoded),modes=report['modes']),sort_keys=True))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print(json.dumps(dict(status='baseline_preparation_failed',error_class=type(error).__name__,code=str(error),integration_passed=None)));raise SystemExit(1)
