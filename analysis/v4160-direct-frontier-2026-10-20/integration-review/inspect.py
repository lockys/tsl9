"""Independent direct-frontier ELF/raw-field audit; no producer/target/network execution."""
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
BASELINE_RECEIPT=Path('experiments/tsl9-v4160-startup/build/table-extension-fbd62902b4e24698974e11070d800cfb/verification.json')
BASELINE_RECEIPT_SHA='6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25'
BASELINE_REVIEW_SHA='8a6a84abcbae2b73d6549d0315627e79cd07ced22a5e730de2517ffc09762884'
BASELINE_SEAL_SHA='9f6e5937f2ce450d8d65114bf3cc71d03ebba94b497c8b889ae3d97106e20935'
PARSER_PROVENANCE_SHA='aa330dd56a24004e72db44625a25d05917189ff6e72347a148fb15d77d354d5f'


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
        folder=self.workspace/'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/integration-review'
        need(sha(self.read(folder/'final-audit.json'))==BASELINE_SEAL_SHA,'Authoritative-prior-seal')
        seal=self.json(folder/'final-audit.json');need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Retained-seal-state')
        for member in seal['members']:
            raw=self.read(folder/member['path']);need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Retained-three-seal-members')
        need(sha(self.read(folder/'inspect.py'))==PARSER_PROVENANCE_SHA,'Pure-parser-preservation-provenance-pin')
        need(sha(self.read(folder/'review.json'))==BASELINE_REVIEW_SHA,'Authoritative-prior-review');report=self.json(folder/'review.json')
        need(report['passed'] and not report['blocking_findings'],'Prior-complete-review-state')
        path=self.workspace/BASELINE_RECEIPT;need(sha(self.read(path))==BASELINE_RECEIPT_SHA,'Authoritative-baseline-receipt');self.chain(path);row=self.json(path);_,spec=self.spec_for(row);self.spec=spec
        self.plan=self.json(self.project/spec['modules'][-1]['plan']);self.expressions=[];contracts=[]
        for module in spec['modules']:
            p=self.json(self.project/module['plan']);self.expressions.extend(p.get('relative32_expressions',[]));contracts.extend(p.get('fixed_layout_fallthrough_contracts',[]))
        need(len(self.expressions)==row['relative32_expression_count']==528,'Authoritative528-expression-identities')
        alloc=row['allocations'];addresses=dict(spec['expected_undefined_symbols']);addresses.update({n:s['originalVA'] for n,s in row['new_providers'].items()});addresses.update({n:s['originalVA'] for n,s in row['existing_code_views'].items()})
        objects={};witnesses={};modes={};counters={};layouts=None
        for mode in ('c','cpp'):
            meta=row['modes'][mode];elf=self.elf(meta['integrated_object']);witness=self.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            need(sha(elf.raw)==meta['integrated_sha256']==report['modes'][mode]['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256']==report['modes'][mode]['witness_sha256'],'Actual-C-CPP-ELF-and-witness-pins')
            intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);self.providers(elf,row['new_providers'],alloc);self.providers(witness,row['new_providers'],alloc,True);self.relative(elf,alloc,addresses)
            self.code_views(elf,row['existing_code_views'],alloc,elf);self.code_views(witness,row['existing_code_views'],alloc,elf,True);self.ram(elf,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True)
            snapshot=self.control_snapshot(elf,alloc,addresses,elf);counter=self.canonical(elf,alloc,addresses)
            globals_=[s for s in elf.symbols if s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2]
            locals_=[s for s in elf.symbols if not s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2]
            roles=Counter();mixed=[]
            for name in elf.und():
                types={r['type'] for r in elf.relocations if r['symbol']['name']==name};need(types,'Every-named-UND-actually-referenced');d=bool(types&{16,17,44,45});mat=23 in types
                role='ROM' if name=='__tsl9v4160_rom_entry' else 'mixed' if d and mat else 'direct_only' if d else 'materialized_only';roles[role]+=1
                if role=='mixed':
                    sym=elf.symbol(name);need(sym['type']==sym['size']==0,'Retained-mixed-UND-NOTYPE0');mixed.append(name)
            layout=self.fixed_layout(elf,witness,alloc,contracts)
            if layouts is None:layouts=layout
            else:need(layouts==layout,'C-CPP-retained-layout-contracts-identical')
            need(len(alloc)==453 and len(intervals)==452 and sum(counter.values())==5765 and len(row['new_providers'])==434 and len(row['existing_code_views'])==2 and len(meta['RAM_views'])==27,'Pinned-baseline-counts-agree-with-actual-objects')
            need(len(globals_)==568 and len(locals_)==3061 and sum(bool(s['name']) for s in locals_)==2607 and sum(not s['name'] and s['type']==3 for s in locals_)==454,'Actual-complete-global-local-definitions')
            need(elf.und()==set(spec['expected_undefined_symbols']) and roles==Counter({'direct_only':82,'materialized_only':60,'mixed':2,'ROM':1}),'Actual-baseline-frontier-by-relocation-role')
            ind=Counter(j['kind'] for j in snapshot['indirect_transfers']);need(ind==Counter({'indirect-call':177,'non-return-indirect-jump':54,'return-via-ra':368}),'Actual-baseline-indirect-site-counts')
            need((report['modes'][mode]['old_semantic_relocations'],report['modes'][mode]['new_semantic_relocations'],report['modes'][mode]['total_semantic_relocations'])==(4636,1129,sum(counter.values())),'Prior-metadata-keeps-correct-stage-specific-Counter-scope')
            retained_domain=report['modes'][mode]['current_domain_and_incoming_evidence'];need(retained_domain['known_finite_native_domains']==15,'Retained-finite-ingress-contract-source')
            modes[mode]=dict(integrated_sha256=sha(elf.raw),witness_sha256=sha(witness.raw),allocated_sections=len(alloc),file_backed_sections=len(intervals),semantic_RELA_records=sum(counter.values()),allocated_global_symbol_views=len(globals_),allocated_local_symbol_views=len(locals_),allocated_named_local_symbol_views=sum(bool(s['name']) for s in locals_),allocated_unnamed_SECTION_views=sum(not s['name'] and s['type']==3 for s in locals_),relative32_expressions=len(self.expressions),module_providers=len(row['new_providers']),existing_code_views=len(row['existing_code_views']),RAM_views=len(meta['RAM_views']),indirect_counts=dict(ind),undefined_role_counts=dict(roles),mixed_NOTYPE_identities=sorted(mixed),retained_finite_and_literal_ingress_contract_sha256=sha(json.dumps(retained_domain,sort_keys=True,separators=(',',':')).encode('utf-8')),fixed_layout_contracts=len(layout))
            objects[mode]=elf;witnesses[mode]=witness;counters[mode]=counter
        need(modes['c']==modes['cpp'],'Actual-C-CPP-baseline-byte-and-metadata-equality')
        self.retained=dict(receipt=path,row=row,spec=spec,report=report,objects=objects,witnesses=witnesses,counters=counters,allocations=alloc,addresses=addresses,relative_expressions=list(self.expressions),fixed_layout_contracts=contracts)
        return dict(status='preparation_only_awaiting_final_new_inputs',baseline_integrity_confirmed=True,integration_passed=None,sealed=False,receipt=str(path),receipt_sha256=BASELINE_RECEIPT_SHA,prior_review_sha256=BASELINE_REVIEW_SHA,prior_seal_sha256=BASELINE_SEAL_SHA,modes=modes,fixed_layout_contracts=layouts,prior_metadata_erratum_scope='Retain prior_report_corrections for the immutable post-table-code report only; current authoritative Counter is5765; immediately prior stage actual4636+1129=5765.',current_new_module_review_complete=False,target_ready=False,native_bin=False)

    def preserve_candidate(self,mode,candidate,witness,alloc,addresses,providers,views,expressions,new_counter):
        need(hasattr(self,'retained') and mode in ('c','cpp'),'Verified-authoritative-baseline-required');base=self.retained;before=base['objects'][mode]
        need(all(alloc.get(n)==v for n,v in base['allocations'].items()),'Every-old-allocation-row-preserved')
        need(all(providers.get(n)==v for n,v in base['row']['new_providers'].items()) and all(views.get(n)==v for n,v in base['row']['existing_code_views'].items()),'Every-old-provider-and-code-view-definition-preserved')
        identity=self.preserve_prior(before,candidate);self.providers(candidate,base['row']['new_providers'],alloc);self.code_views(candidate,base['row']['existing_code_views'],alloc,before);self.ram(candidate,base['row']['modes'][mode]['RAM_views'],alloc)
        old=self.canonical(before,alloc,addresses);now=self.canonical(candidate,alloc,addresses)
        need(sum(old.values())==sum(base['counters'][mode].values()) and not(old-now) and now-old==new_counter,'All-old-semantic-Counter-plus-exact-declared-new-multiset')
        need(Counter(json.dumps(e,sort_keys=True) for e in base['relative_expressions'])<=Counter(json.dumps(e,sort_keys=True) for e in expressions),'All-old-relative-expression-identities-retained')
        for e in base['relative_expressions']:need(struct.unpack_from('<I',candidate.bysection[e['section']]['data'],e['offset'])[0]==0,'Every-old-relative-initial-word-remains-zero')
        for name in ('__tsl9v4160_address_edf2','__tsl9v4160_address_1552a'):
            sym=candidate.symbol(name);need(sym['type']==sym['size']==0,'Original-mixed-address-NOTYPE0-identity-not-FUNC')
        self.fixed_layout(candidate,witness,alloc,base['fixed_layout_contracts']);snapshot=self.control_snapshot(candidate,alloc,addresses,before)
        return dict(old_allocations_preserved=len(base['allocations']),old_semantic_relocations=sum(old.values()),new_semantic_relocations=sum(new_counter.values()),total_semantic_relocations=sum(now.values()),global_local_preservation=identity,retained_fixed_reset_internal_branches=snapshot['fixed_internal_branches'],current_known_direct_computed_ingress_rescan_required=True,current_stage_review_complete=False)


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
                if j:j.update(section=name,new_section=name in added,known_local_computed_dispatch=pc in self.known_sites,source_table_bounded_dispatch=pc in self.consumer_map.values());indirects.append(j)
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
        need(len(directs)==self.plan['total_direct_control_relocations'] and len(pairs)==self.plan['PCREL_pair_count'],'Every-new-control-and-PCREL-pair-actual-plan-coverage')
        return dict(direct_controls=directs,PC_relative_pairs=pairs,self_PC_bases=self_bases,all_indirect_transfers=indirects)

    def negatives(self,plan):
        base=self.workspace/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/native';path=base/'build/f6a8f4f959354f0894700a8a08d53251/verification.json'
        need(sha(self.read(path))=='36c7c1a1f2e43498d33c5208282428854f39009ac6720ea34fe4f90c9d3075a4','Final-native-receipt-pin');row=self.json(path)
        need(row['passed'] and row['source_firmware_sha256']==FW_SHA and self.json(base/'plan.json')==plan,'Native-and-composite-plan-exact')
        for n,d in row['source_files'].items():need(sha(self.read(base/n))==d,'Native-source-pin')
        for n,d in row['tools'].items():self.pin_file(n,d)
        alloc={s['name']:dict(s,flags=6 if s['kind']=='code' else 2) for s in plan['sections']};defs={s['name']:s for s in plan['defined_symbols']}
        addresses={n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()};addresses.update({n:s['originalVA'] for n,s in defs.items()})
        expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        def gate(elf):
            self.allocations(elf,alloc);self.providers(elf,defs,alloc)
            need(elf.und()==set(plan['expected_undefined_symbols']),'No-ABS-masquerade-for-standalone-dependency')
            need(len(elf.und())==len({r['originalVA'] for r in plan['expected_undefined_symbols'].values()})==44,'Canonical44-UND-identities-and-distinct-VAs')
            for name in []:
                sym=elf.symbol(name);need((sym['index'],sym['type'],sym['size'])==(0,0,0),'Mixed-UND-retains-NOTYPE0-no-ABI-promotion')
            need(self.canonical(elf,alloc,addresses)==expected,'Exact-standalone-semantic-RELA-Counter')
            self.relative(elf,alloc,addresses)
        modes={}
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;good=self.elf(meta['object']);witness=self.elf(meta['numeric_witness'])
            need(sha(good.raw)==meta['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Native-actual-hashes');gate(good);self.allocations(witness,alloc,True)
            need(len(meta['negative_fixture_records'])==22,'Exactly22-actual-native-negative-artifacts');fixtures=[]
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
                if case.startswith('conditional_literal_source_byte_changed_'):
                    va=int(case.rsplit('_',1)[1],16);section=next(n for n,a in alloc.items() if a['originalVA']==va and a['kind']!='code');expected_offset=good.bysection[section]['offset']
                    need(len(bad.raw)==len(good.raw) and [i for i,(a,b) in enumerate(zip(good.raw,bad.raw)) if a!=b]==[expected_offset],'Conditional-source-negative-only-first-byte-changed')
                    details=dict(originalVA=va,actual_mutated_file_offset=expected_offset,only_one_source_byte_changed=True,rejected_by_original_byte_gate=True)
                if 'captured' in case.lower() and 'ABS' in case:
                    altered=[x for x in good.symbols if x['name'] in defs and x['type']==2 and bad.symbol(x['name'])['index']==SHN_ABS]
                    need(len(altered)==1,'Exactly-one-captured-FUNC-index-mutated');sym=altered[0];changed=bytearray(good.raw);struct.pack_into('<H',changed,sym['record_offset']+14,SHN_ABS)
                    need(bad.raw==changed and sym['type']==2 and sym['size']>0 and sym['index']!=SHN_ABS,'Captured-FUNC-only-st-shndx-mutated')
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
            log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Native-strict-exact-declared44-UND-no-ELF')
            modes[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),fixtures=fixtures,strict_no_ELF=True)
        need(modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Native-C-CPP-byte-equal')
        return dict(receipt=str(path),receipt_sha256=sha(self.read(path)),modes=modes,producer_executed=False)

    def retained_domains(self,snapshot,elf,alloc,addresses,proof):
        rows=snapshot['rows'];loc=snapshot['locations'];relby={}
        for r in elf.relocations:relby.setdefault((r['section'],r['offset']),[]).append(r)
        def word(pc):need(pc in rows,'Domain-actual-current-instruction');return int.from_bytes(rows[pc],'little')
        def writes(pc):
            v=word(pc)
            if len(rows[pc])==4:return {(v>>7)&31}-{0} if v&127 in (3,0x13,0x17,0x37,0x33,0x67,0x6f) else set()
            q=v&3;f=v>>13
            if q==0 and f in (0,2):return {8+((v>>2)&7)}
            if q==1 and f in (0,2,3):return {(v>>7)&31}-{0}
            if q==1 and f==1:return {1}
            if q==1 and f==4:return {8+((v>>7)&7)}
            if q==2 and f in (0,2):return {(v>>7)&31}-{0}
            if q==2 and f==4:
                return {(v>>7)&31}-{0} if (v>>2)&31 else {1} if v&0x1000 else set()
            return set()
        def flow_successors(pc):
            raw=rows[pc];w=word(pc);nxt=pc+len(raw);d=direct(pc,len(raw),w);j=indirect(pc,len(raw),w)
            if j:return [nxt] if j['kind']=='indirect-call' else [e['original_target'] for e in self.expressions if self.consumer_map[e['base_originalVA']]==pc]
            if d:
                conditional=d[0] in (16,44);call=(d[0]==17 and (w>>7)&31!=0) or (d[0]==45 and w&0xe003==0x2001)
                return [d[1],nxt] if conditional else [nxt] if call else [d[1]]
            return [nxt]
        regions=[dict(kind='retained_literal16',start=0x10900,end_exclusive=0x10920,allowed_entry_targets=[0x10900]),dict(kind='retained_literal15x3',start=0x10a38,end_exclusive=0x10ac6,allowed_entry_targets=[0x10a38,0x10abe,0x10ac0,0x10ac2,0x10ac4])]
        groups={}
        for e in self.expressions:groups.setdefault(e['base_originalVA'],[]).append(e)
        tables=[]
        for base,expressions in sorted(groups.items()):
            pc=self.consumer_map[base];need(pc in rows and indirect(pc,len(rows[pc]),word(pc))['kind']=='non-return-indirect-jump','Every-relative-table-has-actual-JR-consumer')
            if base==0x1a6d4:
                exact={0x1534a:'83475400',0x1534e:'17570000',0x15352:'13076738',0x15356:'8983',0x15358:'9d8b',0x1535a:'8a07',0x1535c:'ba97',0x1535e:'9c43',0x15360:'ba97',0x15362:'8287'}
                need(all(rows[p].hex()==h for p,h in exact.items()) and len(expressions)==8 and {(b>>2)&7 for b in range(256)}==set(range(8)),'Retained-nested-fresh-LBU-SRLI2-AND7-eight-word-domain')
                regions.append(dict(kind='retained_nested_bit_selected',start=0x1534a,end_exclusive=0x15364,allowed_entry_targets=[0x1534a]))
                raw=self.raw[base-BASE:base-BASE+32];tables.append(dict(consumer_PC=pc,base=base,bytes=32,index_domain=[0,7],source_LBU=0x1534a,targets=[e['original_target'] for e in expressions],sha256=sha(raw),full_original_object=False));continue
            guards=[]
            for gp in rows:
                if not pc-64<=gp<pc or len(rows[gp])!=4:continue
                v=word(gp)
                if v&0x707f!=0x6063:continue
                limitreg=(v>>15)&31;indexreg=(v>>20)&31
                for lp in rows:
                    if not gp-12<=lp<gp:continue
                    l=word(lp);imm=None
                    if len(rows[lp])==2 and l&0xe003==0x4001 and (l>>7)&31==limitreg:imm=signed(((l>>12)&1)<<5|((l>>2)&31),6)
                    elif len(rows[lp])==4 and l&0x707f==0x13 and (l>>15)&31==0 and (l>>7)&31==limitreg:imm=signed(l>>20,12)
                    if imm==len(expressions)-1:guards.append((gp,lp,limitreg,indexreg))
            need(len(guards)==1,'Unique-original-unsigned-table-index-guard-and-exact-limit');gp,lp,lr,ir=guards[0]
            d=direct(gp,4,word(gp));need(d[0]==16 and not lp<=d[1]<pc+2,'Guard-out-of-range-path-skips-table-dispatch')
            highs=[]
            for r in elf.relocations:
                if r['type']!=23 or r['section'] not in alloc or self.normalize(elf,r,alloc,addresses)!=base:continue
                hp=alloc[r['section']]['originalVA']+r['offset']
                if gp<hp<pc:highs.append(hp)
            need(len(highs)==1,'Actual-HI20-reference-to-same-table-in-guarded-path');hp=highs[0];hi=word(hp);lo=word(hp+4);br=(hi>>7)&31
            need(hi&127==0x17 and lo&0x707f==0x13 and (lo>>15)&31==(lo>>7)&31==br and (hp+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff==base,'Actual-table-base-AUIPC-ADDI')
            sp=hp+8;v=word(sp);need(len(rows[sp])==2 and v&0xe003==2 and (v>>7)&31==ir and (((v>>12)&1)<<5|((v>>2)&31))==2,'Table-index-scale4')
            ap=sp+2;v=word(ap);need(v&0xf003==0x9002 and (v>>7)&31==ir and (v>>2)&31==br,'Scaled-index-plus-table-base')
            load=ap+2;v=word(load)
            if len(rows[load])==4:need(v&0x707f==0x2003 and (v>>15)&31==ir and signed(v>>20,12)==0,'Actual-indexed-LW32');dest=(v>>7)&31
            else:
                imm=((v>>5)&1)<<6|((v>>10)&7)<<3|((v>>6)&1)<<2;need(v&0xe003==0x4000 and 8+((v>>7)&7)==ir and imm==0,'Actual-indexed-compressed-LW32');dest=8+((v>>2)&7)
            candidates=[p for p in rows if load+len(rows[load])<=p<pc and len(rows[p])==2 and word(p)&0xf003==0x9002 and (word(p)>>7)&31==dest and (word(p)>>2)&31==br]
            need(len(candidates)==1,'Unique-loaded-delta-plus-original-base-before-JR');add=candidates[0]
            need(all(not(writes(p)&{dest,br}) for p in rows if load<p<pc and p!=add),'Intervening-prologue-or-moves-do-not-clobber-target-or-base')
            v=word(pc);need(v&0xf07f==0x8002 and (v>>7)&31==dest,'JR-register-is-loaded-relative-target')
            need(all(e['original_target'] in rows for e in expressions),'Every-relative-target-real-current-instruction-boundary')
            raw=self.raw[base-BASE:base-BASE+4*len(expressions)];need(all((base+struct.unpack_from('<I',raw,4*k)[0])&0xffffffff==e['original_target'] for k,e in enumerate(sorted(expressions,key=lambda e:e['offset']))),'All-original-relative-words-target-calculation')
            regions.append(dict(kind='finite_guard_'+hex(pc),start=lp,end_exclusive=pc+2,allowed_entry_targets=[lp]))
            tables.append(dict(consumer_PC=pc,base=base,bytes=len(raw),index_domain=[0,len(expressions)-1],guard=gp,limit_PC=lp,load_PC=load,targets=[e['original_target'] for e in expressions],sha256=sha(raw),full_original_object=False))
        need(len(tables)==14 and len(groups[0x1a6f4])==253,'All13-retained-plus-new-relative-domains')
        base=self.workspace/'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/materialized-review';dp=self.json(base/'dispatch-proof.json');rp=self.json(base/'readonly-proof.json')
        need(sha(self.read(base/'dispatch-proof.json'))=='64197055c2d21571476aa8b22e0e5e765b758f7558fab1bbb4d80dc6fc858255' and sha(self.read(base/'readonly-proof.json'))=='e200696628705617732a3bd68c22178954ecb593370171ebad77a31e3436b662','New-dispatch-and-literal-proof-pins')
        need(word(0x15630)==0x0ff97913,'New-current-index-AND255-before-guard')
        for x in rp['raw_operand_checks']:need(rows[x['PC']].hex()==x['raw_hex'],'Readonly-def-use-raw-operands-current-code')
        literal=[];literal_incoming=[]
        computed=[dict(sourcePC=self.consumer_map[e['base_originalVA']],target=e['original_target'],edge_kind='admitted_finite_relative32_control') for e in self.expressions]
        for c in rp['proofs']:
            va=c['base'];raw=self.raw[va-BASE:va-BASE+c['bytes']];need(sha(raw)==c['sha256'],'Bounded-literal-original-carrier-hash')
            if c['bytes']==16:
                v=word(c['normalizer']);need(len(rows[c['normalizer']])==2 and v&0xec03==0x8801 and signed(((v>>12)&1)<<5|((v>>2)&31),6)==15,'Actual-AND15-index-bound-for-all-u32');domain=list(range(16))
            else:
                v=word(0xf8be);need(v&0x707f==0x4003 and (v>>7)&31==14 and (v>>15)&31==12,'Fresh-LBU-source-not-earlier-guard-value')
                v=word(0xf8c6);need(v&0x707f==0x5013 and (v>>7)&31==13 and (v>>15)&31==14 and v>>20==5,'Fresh-LBU-SRLI5-index-domain');domain=sorted({b>>5 for b in range(256)})
            need(domain==c['domain'] and len(domain)==c['bytes'],'Exact-local-observed-read-union')
            read=word(c['read']);need(read&0x707f==0x4003 and signed(read>>20,12)==0,'One-byte-unsigned-read')
            path={i['PC']:i for i in c['critical_instruction_paths']};need(all(rows[pc].hex()==i['raw_hex'] and flow_successors(pc)==i['successors'] for pc,i in path.items()),'Every-critical-def-use-path-current-raw-and-successors')
            def reaches_without(start):
                seen=set();todo=[start]
                while todo:
                    pc=todo.pop()
                    if pc==c['normalizer'] or pc in seen or pc not in rows or not c['root']<=pc<c['end']:continue
                    if pc==c['read']:return True
                    seen.add(pc);todo.extend(flow_successors(pc))
                return False
            need(not reaches_without(c['root']),'Normalizer-dominates-local-read-under-call-return-premise')
            incoming=[]
            for edge in snapshot['direct_edges']+computed:
                if c['root']<=edge['target']<c['end'] and not c['root']<=edge['sourcePC']<c['end']:
                    unsafe=reaches_without(edge['target']);need(not unsafe,'Actual-current-external-known-entry-cannot-bypass-literal-normalizer');incoming.append(dict(edge,read_reachable_without_normalizer=unsafe))
            literal_incoming.append(dict(base=va,normalizer=c['normalizer'],read=c['read'],whole_scope=[c['root'],c['end']],external_known_edges=incoming,unsafe_known_edges=[]))
            literal.append(dict(originalVA=va,bytes=c['bytes'],domain=domain,read_PC=c['read'],sha256=sha(raw),read_width=1,whole_original_object=False))
        need(len(literal)==4 and sum(x['bytes'] for x in literal)==56,'Four-literal-windows56B-not-whole-object-extents')
        ingress=self.scan_incoming(snapshot,self.expressions,self.consumer_map,regions);need(all(not r['unsafe_known_edges'] for r in ingress['regions']),'All-current-known-direct-computed-guard-ingress')
        calls={};outgoing=set()
        for g in dp['graphs']:
            calls.update({x['site']:x['target'] for x in g['calls'] if 'target' in x});outgoing|={(x['sourcePC'],x['target']) for x in g['outgoing'] if 'sourcePC' in x}
        ledger=[];continuations=[]
        for pc,target in sorted(set(calls.items())|outgoing):
            if pc not in rows:continue
            n,o=loc[pc];rs=[r for r in relby.get((n,o),[]) if r['type'] in (16,17,44,45) and self.normalize(elf,r,alloc,addresses)==target]
            if not rs:
                need(target==pc+len(rows[pc]) and target in flow_successors(pc),'Case-outgoing-nonoperand-edge-is-exact-raw-continuation');continuations.append(dict(sourcePC=pc,target=target,relocation_required=False));continue
            need(len(rs)==1,'Every-case-external-control-real-current-reference');r=rs[0];need(r['symbol']['index']!=SHN_ABS,'Case-target-not-ABS-body')
            ledger.append(dict(sourcePC=pc,target=target,call=pc in calls,provider='UND' if r['symbol']['index']==0 else 'actual allocated provider/view',symbol=r['symbol']['name']))
        classes={}
        for e in ledger:classes.setdefault(e['target'],set()).add(e['provider'])
        retained=self.retained;old_snapshot=self.control_snapshot(retained['objects']['c'],retained['allocations'],retained['addresses'],retained['objects']['c'])
        old_pairs={(e['sourcePC'],e['target']) for e in old_snapshot['direct_edges']}
        old_pairs|={(self.consumer_map[e['base_originalVA']],e['original_target']) for e in retained['relative_expressions']}
        self_pc_incoming=[dict(e,known_in_baseline=(e['sourcePC'],e['target']) in old_pairs) for e in snapshot['direct_edges']+computed if 0x8520<=e['target']<0x85c8]
        need(all(e['known_in_baseline'] or e['target']==0x8520 for e in self_pc_incoming),'No-new-known-entry-bypasses-retained8520-self-PC-domain-premises')
        return dict(actual_current_instruction_count=len(rows),actual_known_direct_sites=len(snapshot['direct_edges']),known_computed_records=len(computed),retained_fixed_internal_branches=snapshot['fixed_internal_branches'],finite_relative_tables=tables,known_finite_native_domains=16,current_known_incoming_regions=ingress['regions'],retained8520_current_known_incoming=self_pc_incoming,literal_read_windows=literal,current_literal_known_incoming=literal_incoming,case_control_provider_ledger=ledger,case_raw_continuation_edges=continuations,case_control_counts=dict(sites=len(ledger),distinct_targets=len(classes),target_provider_classes=dict(Counter('|'.join(sorted(v)) for v in classes.values()))),arbitrary_indirect_entry_or_global_alias_proved=False)

    def preliminary_source_proofs(self):
        workspace=self.workspace;r=self;need(hasattr(self,'retained'),'Authoritative-baseline-before-source-proof');root=workspace/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20';ret=r.retained;before=ret['objects']['c'];alloc=ret['allocations']
        pins={'triage/triage.json':'5c3c9136562e62f98b2f8f4d257a4b5a87e71e635a085ff43bf445ae0fbc594b','triage/relationships.json':'264a5fcf95fd8858dd58120d60434bfdb38c747a5bbcc9bcdd022526b1405992','triage/validation.json':'adf799e6f24ce4c27b90d33a0e232a953fc5f90f76f8a331eae766ffcf5ede2b','materialized-review/copy-source-proof.json':'239bc1096bd43554712a6e09d7bb79d47ddd3a07ae5847ebc70fd1b02cc1477c','materialized-review/dispatch-proof.json':'ec482c9abc31d95e23c250e54219355cf31d48bd711f3b98c31dfa532a371635','materialized-review/dispatch-relationships.json':'0bd187422d23c56056f5a1de738428a85f5383817b83db28f60156f15137ff58'}
        data={}
        for name,digest in pins.items():
            raw=r.read(root/name);need(sha(raw)==digest,'Exact-frozen-input-'+name);data[name]=json.loads(raw)
        tri=data['triage/triage.json'];rel=data['triage/relationships.json'];val=data['triage/validation.json'];copy=data['materialized-review/copy-source-proof.json'];dispatch=data['materialized-review/dispatch-proof.json']
        for name,digest in val['source_files'].items():need(sha(r.read(root/'triage'/name))==digest,'Triage-validator-source-pin')
        need(tri['source']['sha256']==FW_SHA and tri['baseline_receipt_sha256']==BASELINE_RECEIPT_SHA and tri['existing_allocations']==alloc,'Triage-fixed-source-and-actual-baseline')
        roots={x['symbol']['name'] for x in before.relocations if x['symbol']['index']==0 and x['type'] in(16,17,44,45)}-{'__tsl9v4160_rom_entry'}
        need(len(roots)==84 and {g['symbol'] for g in tri['graphs']}==roots,'All84-actual-ordinary-direct-identities')
        def graph(g):
            rows={x['va']:x for x in g['instructions']};need(len(rows)==len(g['instructions']),'Unique-graph-instruction-starts');edges={};physical={};calls=[]
            for pc,i in rows.items():
                raw=bytes.fromhex(i['raw_hex']);width=4 if int.from_bytes(raw[:2],'little')&3==3 else 2;w=int.from_bytes(raw,'little');nxt=pc+width
                need(width==len(raw)==i['bytes'] and raw==r.raw[pc-BASE:pc-BASE+width],'Original-instruction-size-and-byte-equality')
                j=indirect(pc,width,w);d=direct(pc,width,w)
                if j:flow={'indirect-call':'indirect_call','return-via-ra':'return','non-return-indirect-jump':'indirect_tail'}[j['kind']];successors=[nxt] if flow=='indirect_call' else []
                elif d:
                    conditional=d[0] in(16,44);is_call=(d[0]==17 and(w>>7)&31!=0)or(d[0]==45 and w&0xe003==0x2001)
                    flow='conditional_branch' if conditional else 'direct_call' if is_call else 'direct_jump';successors=[d[1],nxt] if conditional else [nxt] if is_call else [d[1]]
                    if is_call:calls.append((pc,d[1],nxt))
                else:flow='linear';successors=[nxt]
                need((flow,successors)==(i['flow'],i['successors']),'All-raw-CFG-successor-fields');edges[pc]=successors
                for k,b in enumerate(raw):need(pc+k not in physical,'No-overlapping-graph-instructions');physical[pc+k]=b
            reached=set();pending=[g['entry']]
            while pending:
                pc=pending.pop()
                if pc in reached or pc not in rows:continue
                reached.add(pc);pending.extend(edges[pc])
            need(reached==set(rows),'All-selected-nodes-reachable-under-normal-call-return-premise')
            need(Counter(calls)==Counter((x['site'],x['target'],x['return_address']) for x in g['calls'] if 'target'in x),'Raw-direct-calls-and-return-addresses')
            if 'reachable_ranges'in g:
                selected=set()
                for v in g['reachable_ranges']:
                    a,b=v['start'],v['end_exclusive'];need(b-a==v['bytes'] and sha(r.raw[a-BASE:b-BASE])==v['sha256'],'Reachable-interval-hash');selected.update(range(a,b))
                need(selected==set(physical) and len(physical)==g['reachable_bytes'] and g['span']['bytes']-len(physical)==g['hole_bytes'],'All-reachable-ranges-and-unfilled-holes')
                need(not any(g.get(k) for k in('limits','unsupported_sites','instruction_overlap_sites','r2_mismatch_sites','unclosed_linear_boundary')) and not g['full_original_function_extent_proved'],'No-hidden-cutoff-or-whole-function-claim')
            return rows,physical
        main_rows={};main_bytes={}
        for g in tri['graphs']:
            rows,physical=graph(g);need(not(set(rows)&set(main_rows)) and not(set(physical)&set(main_bytes)),'Main84-have-no-shared-physical-storage');main_rows.update(rows);main_bytes.update(physical)
        need(len(main_rows)==1002 and len(main_bytes)==rel['total_unique_reachable_bytes']==rel['proposed_unique_new_bytes']==2992 and len(rel['proposed_physical_fragments'])==84,'Actual2992B84-fragment-union')
        for fragment in rel['proposed_physical_fragments']:
            a,b=fragment['start'],fragment['end_exclusive'];need(b-a==fragment['bytes'] and sha(r.raw[a-BASE:b-BASE])==fragment['sha256'] and set(range(a,b))<=set(main_bytes),'Proposed-physical-range-only-visited-bytes')
        pair_sites=set()
        for p in rel['AUIPC_inventory']:
            pc,lp=p['originalPC'],p['lowPC'];hi=int.from_bytes(bytes.fromhex(main_rows[pc]['raw_hex']),'little');lo=int.from_bytes(bytes.fromhex(main_rows[lp]['raw_hex']),'little')
            need(lp==pc+4 and hi&127==0x17 and(hi>>7)&31==(lo>>15)&31,'Own-adjacent-AUIPC-low-register-pair')
            imm=signed(lo>>20,12) if p['low_type']=='I' else signed(((lo>>25)<<5)|((lo>>7)&31),12)
            need((pc+signed(hi&0xfffff000,32)+imm)&0xffffffff==p['target'],'Raw-PCREL-target-not-guessed-symbol-type');pair_sites.add(pc)
        need(len(pair_sites)==119 and pair_sites=={pc for pc,i in main_rows.items() if i['bytes']==4 and int.from_bytes(bytes.fromhex(i['raw_hex']),'little')&127==0x17},'Every-main-AUIPC-covered')
        all_rows=dict(main_rows);all_bytes=dict(main_bytes);follow=[]
        for v in val['necessary_followups']:
            raw=r.read(v['path']);need(sha(raw)==v['sha256'],'Each-necessary-followup-pin');f=json.loads(raw);rows,physical=graph(f['graph'])
            need(len(physical)==v['bytes'] and not(set(physical)&set(all_bytes)),'Followup-only-new-visited-bytes');all_rows.update(rows);all_bytes.update(physical);follow.append(dict(entry=v['originalVA'],bytes=len(physical),hole_bytes=f['graph']['hole_bytes']))
        need(sum(x['bytes'] for x in follow)==264 and len(all_bytes)==3256,'Four-followups264B-before-finite-cases')
        for g in dispatch['graphs']:
            rows,physical=graph(g)
            for pc,i in rows.items():need(pc not in all_rows or all_rows[pc]['raw_hex']==i['raw_hex'],'Finite-case-shared-instruction-identity');all_rows[pc]=i
            for pc,b in physical.items():need(pc not in all_bytes or all_bytes[pc]==b,'Finite-case-shared-physical-identity');all_bytes[pc]=b
        need(len(all_bytes)==3312 and set(range(0x1805a,0x180f0))<=set(all_bytes),'Proposed3312B-union-and150B-visited-coalescing-not-span-fill')
        old_code=set(pc for a in alloc.values() if a['kind']=='code' for pc in range(a['originalVA'],a['originalVA']+a['bytes']));need(not(set(all_bytes)&old_code),'No-new-code-duplicates453-old-allocations')
        reuse=[]
        for v in val['required_existing_code_storage']:
            s=before.bysection[v['section']];sym=before.symbol(v['real_provider']);records=[x for x in before.relocations if x['section']==v['section']]
            need(sha(s['data'])==v['sha256'] and s['size']==v['bytes']==140 and s['flags']==6 and len(records)==v['existing_RELA_count']==17,'Existing13D48-full140B17RELA')
            need((sym['index'],sym['type'],sym['size'],sym['value'])==(s['index'],2,140,0),'Actual-existing-FUNC-provider-not-ABS')
            for e in v['new_to_old_control_edges']:
                i=all_rows[e['sourcePC']];raw=bytes.fromhex(i['raw_hex']);need(raw.hex()==e['raw_hex'] and direct(e['sourcePC'],len(raw),int.from_bytes(raw,'little'))==(17,v['originalVA']),'Every-new-to-old-edge-real-encoded-JAL')
            need(not any(i['flow'] in('linear','conditional_branch','direct_call','indirect_call') and pc+i['bytes']==v['originalVA'] for pc,i in all_rows.items()),'No-new-to-old-operand-free-fallthrough')
            reuse.append(dict(originalVA=v['originalVA'],bytes=len(s['data']),RELA=len(records),provider=sym['name']))
        helper=copy['helper'];s=before.bysection[helper['section']];need(s['size']==helper['bytes']==182 and sha(s['data'])==helper['sha256'],'Existing19BF0-helper-exact-storage')
        helper_graph=dict(entry=helper['originalVA'],instructions=helper['CFG'],calls=[]);helper_rows,_=graph(helper_graph)
        def w(pc):return int.from_bytes(bytes.fromhex(helper_rows[pc]['raw_hex']),'little')
        source_loads=[]
        for pc,i in helper_rows.items():
            v=w(pc)
            if i['bytes']==4 and v&127==3 and(v>>15)&31==11:
                f=(v>>12)&7;need(f in(2,4),'Only-word-or-unsigned-byte-source-reads');source_loads.append((pc,4 if f==2 else 1,signed(v>>20,12)))
            elif i['bytes']==2 and v&0xe003==0x4000 and 8+((v>>7)&7)==11:
                imm=((v>>5)&1)<<6|((v>>10)&7)<<3|((v>>6)&1)<<2;source_loads.append((pc,4,imm))
        need(source_loads==[(0x19c08,1,0),(0x19c22,1,0)]+[(pc,4,n*4) for n,pc in enumerate(range(0x19c40,0x19c60,4))]+[(0x19c68,4,-4),(0x19c92,4,0)],'All-source-read-widths-prefix-nine-word-unroll-and-tail')
        need(w(0x19bf0)==0x00a5c7b3 and w(0x19bf4)==0x8b8d and w(0x19bf6)==0x00c50733,'Alignment-XOR-mask-and-destination-end')
        need((w(0x19c3c)&0x707f,(w(0x19c3c)>>15)&31,(w(0x19c3c)>>20)&31)==(0x7063,15,12),'Unsigned-unroll-guard-current-destination-versus-rounded-end-minus32')
        need(w(0x19c34)==0xffc77693 and w(0x19c38)==0xfe068613 and w(0x19c60)==0x02458593 and w(0x19c88)==0x02478793 and w(0x19c68)==0xffc5a803,'Round-end-minus32-36B-advances-and-ninth-word-after-advance')
        certificates=[]
        for c in copy['proofs']:
            base,N=c['base'],c['N'];need(N in(96,94,106) and base+N==c['end_exclusive'] and sha(r.raw[base-BASE:base-BASE+N])==c['sha256'],'Exact-conditional-source-carrier-interval')
            hp=c['highPC'];hi=int.from_bytes(r.raw[hp-BASE:hp-BASE+4],'little');lo=int.from_bytes(r.raw[hp+4-BASE:hp+8-BASE],'little');n=int.from_bytes(r.raw[c['N_PC']-BASE:c['N_PC']-BASE+4],'little')
            need(hi&127==0x17 and(hi>>7)&31==(lo>>15)&31==(lo>>7)&31==11 and lo&0x707f==0x13 and(hp+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff==base,'Caller-own-PCREL-source-a1')
            need(n&0x707f==0x13 and(n>>7)&31==12 and(n>>15)&31==0 and signed(n>>20,12)==N,'Actual-caller-N-a2-constant')
            call=c['callPC'];v=int.from_bytes(r.raw[call-BASE:call-BASE+4],'little');need(direct(call,4,v)==(17,0x19bf0) and(v>>7)&31==1,'Actual-caller-JAL-to-real19BF0')
            raw_dest=r.raw[c['destPC']-BASE:c['destPC']-BASE+2].hex();need(raw_dest==c['dest_raw'] and raw_dest in('0a85','4800'),'Actual-SP-or-SP-plus4-destination-expression-not-chosen-address')
            all_cases=[]
            for cert in c['all_alignment_interval_certificate']:
                sm,dm=cert['source_mod4'],cert['destination_mod4'];reads=[]
                if sm!=dm:reads=[(k,k+1,1) for k in range(N)];prefix=groups=words=tail=None
                else:
                    prefix=(-dm)&3;W=(N-prefix)//4*4;groups=W//36;words=(W%36)//4;tail=N-prefix-W
                    reads=[(k,k+1,1) for k in range(prefix)]+[(prefix+k,prefix+k+4,4) for k in range(0,W,4)]+[(k,k+1,1) for k in range(prefix+W,N)]
                declared=[]
                for interval in cert['source_read_intervals']:
                    a,b,z=interval['start_offset'],interval['end_offset_exclusive'],interval['read_width'];need(z in(1,4) and 0<=a<b<=N and(b-a)%z==0,'Each-read-interval-within-source-and-width');declared.extend((k,k+z,z) for k in range(a,b,z))
                need(reads==declared and(prefix,groups,words,tail)==tuple(cert[k] for k in('prefix_bytes','unroll_groups','remaining_words','tail_bytes')),'Independent-all16-alignment-prefix36B-tail-arithmetic')
                need(Counter(k for a,b,_ in reads for k in range(a,b))==Counter(range(N)),'Every-source-byte-exactly-once-no-overread');all_cases.append((sm,dm))
            need(set(all_cases)=={(a,b) for a in range(4) for b in range(4)} and len(all_cases)==16 and c['source_aligned_mod4']==base%4==0,'Every-alignment-case-covered')
            need(not c['physical_destination_validity_or_callee_ABI_proved'] and not c['whole_original_object_extent_proved'],'Conditional-range-not-physical-stack-or-whole-object-claim')
            certificates.append(dict(originalVA=base,bytes=N,alignment_cases=16,read_widths=[1,4],source_read_interval=[base,base+N],destination_conditions=c['destination_conditions'],physical_stack_or_ABI_verified=False))
        need(sum(c['bytes'] for c in certificates)==296,'Three-conditional-readonly-carriers296B')
        self.preliminary_rows=all_rows;self.preliminary_bytes=all_bytes;self.preliminary_roots=roots
        return dict(status='preliminary_frozen_source_proofs_checked_awaiting_final_native',integration_passed=None,sealed=False,frozen_input_hashes=pins,baseline_receipt_sha256=BASELINE_RECEIPT_SHA,source_firmware_sha256=FW_SHA,triage=dict(ordinary_direct_roots=len(roots),main_code_bytes=len(main_bytes),main_instructions=len(main_rows),main_fragments=len(rel['proposed_physical_fragments']),main_AUIPC_pairs=len(pair_sites),necessary_followups=follow,pre_finite_code_bytes=3256,proposed_final_visited_code_union=len(all_bytes),existing_storage_reuse=reuse,final_native_plan_still_required=True),conditional_copy_source_proofs=certificates,source_copy_helper=dict(originalVA=helper['originalVA'],bytes=s['size'],sha256=sha(s['data']),source_load_sites=[dict(PC=pc,width=z,immediate=imm) for pc,z,imm in source_loads],no_instruction_or_CPU_execution=True),limits=['Caller-SP destinations and D>=32/no32wrap are explicit model premises, not physical RAM or ABI verification.','Final actual current code/RELA and finite/literal incoming rescan are pending.','1AB58 remains a base-UND obligation; no full8B object has been admitted.'],target_execution=False,emulation=False,network=False,hardware=False,target_ready=False,native_bin=False)

    def run(self):
        canonical_checker=self.workspace/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/integration-review/inspect.py'
        need(sha(self.read(canonical_checker))==sha(Path(__file__).resolve().read_bytes()),'Running-reviewer-copy-identical-to-workspace-pinned-checker')
        baseline=self.baseline_contract();prior=self.retained['row'];before=self.retained['objects']
        path=self.project/'build/table-extension-e1083b45264141229a6826f85a13b0b4/verification.json'
        need(sha(self.read(path))=='2001fc4b15274f6ce8b7c4ae9c21ab7e18f5010dc70f3a9cfc3ae2abc1e3063c','Final-actual-ROOT-receipt-pin');self.chain(path);row=self.json(path);_,self.spec=self.spec_for(row);spec=self.spec
        need(spec['modules'][:-1]==self.retained['spec']['modules'] and spec['modules'][-1]['name']=='direct-frontier','All-prior-modules-unchanged-only-explicit-current-module-added')
        need(sha(self.read(self.project/'verify-table-extension.py'))=='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd','Generic-table-verifier-remains-frozen')
        for module in spec['modules']:
            for k,d in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:need(sha(self.read(self.project/module[k]))==module[d],'All-module-source-header-plan-CFG-pins')
        module=spec['modules'][-1];plan=self.json(self.project/module['plan']);proof=self.json(self.project/module['cfg_evidence']);self.plan=plan
        need([module[x] for x in ('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==['d61866ecc925ee8fccdab17d9df72d59562a089f0555f2e29b896594d008cc8a','261e75085a11ce0709581478af32603bdb658a5702af8a72111266227aee40d7','e782244f685dfed109f5c01ac63db6b16d4a34bc7b4d53c63070313859da2194','a92f23fa8d64fd4feb7ff81a389519dc28427ae4c13b1ae46534c888911e3e11'],'Final-four-explicit-input-pins')
        need(plan['source_firmware_sha256']==FW_SHA and plan['CFG_review_sha256']==module['cfg_sha256'],'Plan-source-and-proof-identity')
        self.expressions=[]
        for m in spec['modules']:self.expressions.extend(self.json(self.project/m['plan']).get('relative32_expressions',[]))
        need(len(self.expressions)==row['relative32_expression_count']==534 and len(plan['relative32_expressions'])==6,'All528-old-plus6-new-relative-expressions')
        need(self.expressions[:-6]==self.retained['relative_expressions'],'Every-old-relative-expression-identity-preserved')
        alloc=row['allocations'];defs={s['name']:s for s in plan['defined_symbols']};added={s['name']:s for s in plan['sections']};providers=row['new_providers'];views=row['existing_code_views']
        need(set(alloc)-set(prior['allocations'])==set(added) and all(alloc[n]==v for n,v in prior['allocations'].items()),'Only-declared-new-storage-no-old-replacement')
        need(all(providers[n]==v for n,v in prior['new_providers'].items()) and set(providers)-set(prior['new_providers'])==set(defs),'All-old-providers-preserved-only-declared-new-views-added')
        need(len(defs)==99 and Counter(s['elf_type'] for s in defs.values())==Counter({2:88,1:4,0:7}) and len(providers)==533,'Actual99-defined-role-counts')
        need(views==prior['existing_code_views'],'Both-old-code-views-unchanged-no-new-code-view')
        remaining=spec['expected_undefined_symbols'];addresses=dict(remaining);addresses.update({n:s['originalVA'] for n,s in providers.items()});addresses.update({n:s['originalVA'] for n,s in views.items()});addresses.update({n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()})
        addresses.update(self.retained['spec']['expected_undefined_symbols'])
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        need(sum(delta.values())==491 and Counter(r['type_number'] for r in plan['relocations'])==Counter({17:87,16:43,44:61,45:38,23:125,24:84,25:41,35:6,39:6}),'All491-new-semantic-records-by-type')
        nonzero=[r for r in plan['relocations'] if r['addend']]
        need(all(r['target']=='__tsl9v4160_ram' and r['type_number']==23 and 0<=r['addend']<35160 for r in nonzero),'Nonzero-addends-only-true-existing-RAM-carrier-addresses')
        coverage=self.coverage(plan,proof,before['c']);self.consumer_map={0x1a680:0x12b56,0x1a6b8:0x14d50,0x1a6d4:0x15362,0x19e08:0xc158,0x19e50:0xc1bc,0x19e7c:0xc2a4,0x1a0dc:0xdbfe,0x1a13c:0xe244,0x1a150:0xe27e,0x1a1c8:0xe826,0x1a314:0xe974,0x1a33c:0xea6c,0x1a6f4:0x1564e,0x1ab04:0x1808e};self.known_sites=set(self.consumer_map.values())|{0x8556,0x85b6}
        gp=[]
        for i in proof['instructions']:
            if i['bytes']!=4:continue
            v=int.from_bytes(bytes.fromhex(i['raw_hex']),'little');op=v&127
            if (v>>15)&31!=3 or op not in (3,0x13,0x23):continue
            imm=signed(((v>>25)<<5)|((v>>7)&31),12) if op==0x23 else signed(v>>20,12);addr=0x20004000+imm;need(0x20004000<=addr<0x20004000+35160,'All-new-GP-addresses-in-existing-RAM-carrier');gp.append(dict(originalPC=i['va'],numeric_address=addr,runtime_value_proved=False))
        need({(x['originalPC'],x['numeric_address']) for x in gp}=={(x['originalPC'],x['numeric_address']) for x in plan['GP_RAM_contract']['sites']} and len(gp)==len(plan['GP_RAM_contract']['sites']),'Every-raw-GP-address-reference-accounted')
        modes={};reference=None;roles=None;intervals=None;domain_result=None
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;elf=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf')
            need(sha(elf.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Actual-ROOT-artifact-digests')
            identity=self.preserve_candidate(mode,elf,witness,alloc,addresses,providers,views,self.expressions,delta);intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);actual_providers=self.providers(elf,providers,alloc);self.providers(witness,providers,alloc,True)
            for n in defs:need(elf.symbol(n)['binding']==1 and elf.symbol(n)['other']==0,'New-defined-symbol-global-default-visibility')
            codeviews=self.code_views(elf,views,alloc,before[mode]);self.code_views(witness,views,alloc,before[mode],True)
            ram=self.ram(elf,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True);need(meta['RAM_views']==prior['modes'][mode]['RAM_views'] and len(ram)==27,'All27-RAM-views-unchanged')
            for v in plan['required_existing_code_storage']:
                sec=elf.bysection[v['section']];old=before[mode].bysection[v['section']];need(sec['data']==old['data'] and len([r for r in elf.relocations if r['section']==v['section']])==v['existing_RELA_count'] and v['section'] not in added,'Required-old-code-storage-and-full-RELA-preserved-once')
                for edge in v['new_to_old_control_edges']:
                    n=next(n for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=edge['sourcePC']<a['originalVA']+a['bytes']);off=edge['sourcePC']-alloc[n]['originalVA'];raw=elf.bysection[n]['data'][off:off+edge['source_width']];encoded=direct(edge['sourcePC'],len(raw),int.from_bytes(raw,'little'));need(raw.hex()==edge['raw_hex'] and encoded is not None and encoded[0]in(17,45) and encoded[1]==edge['targetPC'],'Required-new-to-old-real-encoded-control-target')
            for edge in plan['fixed_layout_fallthrough_contracts']:
                source,target=edge['sourcePC'],edge['target'];ns=next(n for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=source<a['originalVA']+a['bytes']);nt=next(n for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=target<a['originalVA']+a['bytes']);ss=witness.bysection[ns];st=witness.bysection[nt]
                need(ns!=nt and ss['address']+ss['size']==st['address']==target and source+edge['source_bytes']==target and ss['data'][-edge['source_bytes']:].hex()==edge['source_raw_hex'],'Actual-numeric-witness-physical-adjacency-not-arbitrary-placement')
            need(elf.und()==set(remaining) and len(remaining)==len(set(remaining.values()))==65,'Exact145-named-UND145-distinct-VAs')
            for n,v in remaining.items():s=witness.symbol(n);need((s['index'],s['value'])==(SHN_ABS,v),'Witness-only-numeric-UND-bindings-not-body-providers')
            log=self.read(folder/'strict-final-link.log');errors=re.findall(rb'^.*error: (.+)$',log,re.M)
            need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(remaining) and all(e.startswith(b'undefined symbol: ') for e in errors),'Strict-exact65-missing-fatal-no-ELF')
            cmds=[c for c in meta['commands'] if any(str(a).endswith('strict-incomplete.elf') for a in c['argv'])];need(len(cmds)==1 and cmds[0]['exit']!=0 and cmds[0]['log_sha256']==sha(log),'Actual-strict-command-log-receipt')
            chosen=sorted(providers)[0];bad=self.elf(folder/'COUNTERCASE-ABS-provider.o');s=elf.symbol(chosen);changed=bytearray(elf.raw);struct.pack_into('<H',changed,s['record_offset']+14,SHN_ABS);need(bad.raw==changed and providers[chosen]['elf_type']==0,'Composite-actual-ABS-NOTYPE-view-mutation')
            rejected=False
            try:self.providers(bad,providers,alloc)
            except ValueError:rejected=True
            need(rejected,'Composite-ABS-provider-countercase-rejected')
            badview=self.elf(meta['existing_code_view_ABS_countercase']['path']);s=elf.symbol(next(iter(views)));changed=bytearray(elf.raw);struct.pack_into('<H',changed,s['record_offset']+14,SHN_ABS);need(badview.raw==changed and sha(badview.raw)==meta['existing_code_view_ABS_countercase']['sha256'],'Actual-existing-code-view-ABS-mutation')
            rejected=False
            try:self.code_views(badview,views,alloc,before[mode])
            except ValueError:rejected=True
            need(rejected,'Existing-code-view-ABS-countercase-rejected')
            for neg in meta['relative32_actual_countercases']:
                wrong=self.elf(neg['path']);need(sha(wrong.raw)==neg['sha256'],'Composite-relative-countercase-actual-hash');names={s['name'] for s in wrong.sections if s['flags']&2 and s['size']};matching=[]
                for item in spec['modules']:
                    mp=self.json(self.project/item['plan'])
                    if mp.get('relative32_expressions') and {s['name'] for s in mp['sections']}==names:matching.append(mp)
                need(len(matching)==1,'Actual-negative-storage-identifies-one-declared-module');mp=matching[0];ma={s['name']:dict(s,flags=6 if s['kind']=='code' else 2) for s in mp['sections']};me=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in mp['relocations']);rejected=False
                try:self.allocations(wrong,ma);need(self.canonical(wrong,ma,addresses)==me,'Actual-negative-exact-RELA-multiset');self.relative(wrong,ma,addresses)
                except ValueError:rejected=True
                need(rejected,'Composite-relative-countercases-rejected')
            algebra=self.relative(elf,alloc,addresses);refs=self.references(elf,alloc,addresses,added);snapshot=self.control_snapshot(elf,alloc,addresses,before[mode]);domain=self.domains(snapshot,elf,alloc,addresses,proof)
            current_roles=[]
            for n,v in sorted(remaining.items()):
                rs=[r for r in elf.relocations if r['symbol']['name']==n];types=sorted({r['type'] for r in rs});need(rs,'Every-named-UND-actually-referenced');s=elf.symbol(n);current_roles.append(dict(name=n,originalVA=v,ELF_type=s['type'],ELF_size=s['size'],direct_control_reference=bool(set(types)&{16,17,44,45}),materialized_reference=23 in types,relocation_types=types,sites=[dict(section=r['section'],offset=r['offset'],type=r['type']) for r in rs]))
            rolecount=Counter('ROM' if r['name']=='__tsl9v4160_rom_entry' else 'mixed' if r['direct_control_reference'] and r['materialized_reference'] else 'direct_only' if r['direct_control_reference'] else 'materialized_only' for r in current_roles)
            need(rolecount==Counter({'direct_only':2,'materialized_only':62,'ROM':1}),'Actual-current-UND-roles-not-name-prefixes');mixed={r['name'] for r in current_roles if r['direct_control_reference'] and r['materialized_reference']};need(mixed==set() and all(elf.symbol(n)['type']==elf.symbol(n)['size']==0 for n in mixed),'No-current-mixed-UND-identities')
            new_ind=[x for x in refs['all_indirect_transfers'] if x['new_section'] and x['kind']!='return-via-ra'];need({x['pc'] for x in new_ind}-{0x1808e}=={x['originalPC'] for x in proof['remaining_indirect_transfer_sites']},'Two-new-indirect-obligations-plus-one-finite-dispatch')
            if reference is None:reference=refs;roles=current_roles;domain_result=domain
            else:need(refs==reference and current_roles==roles and domain==domain_result,'C-CPP-reference-role-domain-equality')
            globals_=[s for s in elf.symbols if s['binding'] and s['index'] not in(0,SHN_ABS) and elf.sections[s['index']]['flags']&2];locals_=[s for s in elf.symbols if not s['binding'] and s['index'] not in(0,SHN_ABS) and elf.sections[s['index']]['flags']&2]
            modes[mode]=dict(integrated_sha256=sha(elf.raw),witness_sha256=sha(witness.raw),prior_actual_sha256=sha(before[mode].raw),prior_preservation=identity,old_semantic_relocations=identity['old_semantic_relocations'],new_semantic_relocations=identity['new_semantic_relocations'],total_semantic_relocations=identity['total_semantic_relocations'],allocated_global_symbol_views=len(globals_),allocated_local_symbol_views=len(locals_),allocated_named_local_symbol_views=sum(bool(s['name']) for s in locals_),allocated_unnamed_SECTION_views=sum(not s['name'] and s['type']==3 for s in locals_),providers=actual_providers,existing_code_views=codeviews,RAM_views=ram,relative32_algebra=algebra,strict_no_ELF=True,strict_log_sha256=sha(log),strict_error_records=len(errors),ABS_countercase_selected_symbol=chosen,ABS_countercase_role='NOTYPE address view; standalone captured FUNC separately mutated',ABS_countercase_rejected=True,old_code_view_ABS_rejected=True,current_domain_and_incoming_evidence=domain)
        need({k:v for k,v in modes['c'].items() if k!='strict_log_sha256'}=={k:v for k,v in modes['cpp'].items() if k!='strict_log_sha256'},'C-CPP-bytes-and-semantic-metadata-equal-independent-command-logs-pinned')
        ic=Counter(x['kind'] for x in reference['all_indirect_transfers']);need(ic==Counter({'indirect-call':178,'non-return-indirect-jump':56,'return-via-ra':436}),'Actual-current-indirect-counts')
        counts=dict(code_bytes=sum(s['bytes'] for s in alloc.values() if s['kind']=='code'),RO_bytes=sum(s['bytes'] for s in alloc.values() if s['kind'] not in ('code','RAM')),allocation_sections=len(alloc),file_backed_sections=len(intervals),allocated_file_bytes=sum(x['end']-x['start'] for x in intervals),relocations=modes['c']['total_semantic_relocations'],indirect_call_sites=ic['indirect-call'],indirect_tail_sites=ic['non-return-indirect-jump'],return_via_ra_sites=ic['return-via-ra'],known_local_computed_dispatch_sites=len(self.known_sites),source_table_bounded_dispatch_sites=len(self.consumer_map),relative32_expression_count=len(self.expressions),relative32_RELA_count=sum(r['type_number'] in (35,39) for m in spec['modules'] for r in self.json(self.project/m['plan'])['relocations']),RAM_views=27,RAM_NOBITS_bytes=35160,composite_module_providers=len(providers),additional_existing_code_views=len(views),allocated_global_symbol_views=modes['c']['allocated_global_symbol_views'],allocated_local_symbol_views=modes['c']['allocated_local_symbol_views'],allocated_named_local_symbol_views=modes['c']['allocated_named_local_symbol_views'],allocated_unnamed_SECTION_views=modes['c']['allocated_unnamed_SECTION_views'])
        need(all(counts[k]==v for k,v in spec['expected_counts'].items()),'Actual-composite-counts-equal-declared-final-stage')
        standalone=self.negatives(plan)
        documents=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/DIRECT-FRONTIER.md']+['apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/'+n for n in ['README.md','REPLAY-NOTES.md','NEXT-WORK.md','native/README.md','triage/README.md','materialized-review/README.md','DOCUMENT-CORRECTIONS.md']]
        erratum='apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/DOCUMENT-CORRECTIONS.md';producer_doc='apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/README.md'
        need(sha(self.read(self.workspace/producer_doc))=='ca78795ee06fdb07ea0b77b8a1320837dbdc019699f966d1d9ba47fac566d1a5','Sealed-producer-document-preserved-with-external-erratum')
        corrections=[dict(source_document=producer_doc,source_document_sha256=sha(self.read(self.workspace/producer_doc)),reported_phrase='既有15個有限表／528 expressions',correct_classification='Baseline15 finite domains:13 relative table consumers plus2 self-PC domains;528 expressions',prior_relative_table_consumers=self.retained['report']['counts']['source_table_bounded_dispatch_sites'],prior_known_finite_domains=self.retained['report']['counts']['known_local_computed_dispatch_sites'],current_relative_table_consumers=counts['source_table_bounded_dispatch_sites'],current_known_finite_domains=counts['known_local_computed_dispatch_sites'],erratum_document=erratum,erratum_sha256=sha(self.read(self.workspace/erratum)),source_or_artifact_failure=False,producer_seal_changed=False)]
        doc_hashes={n:sha(self.read(self.workspace/n)) for n in documents}
        return dict(schema='ID2966-independent-direct-frontier-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=sha(self.read(path)),prior_receipt=str(self.retained['receipt']),prior_receipt_sha256=BASELINE_RECEIPT_SHA,firmware_sha256=FW_SHA,counts=counts,modes=modes,coverage=coverage,conditional_copy_source_evidence=self.copy_source_evidence,prior_report_corrections=self.retained['report']['prior_report_corrections'],metadata_scope_note='Older post-table-code report erratum retained unchanged. This stage actual old/new/total Counter values are5765/491/6256. Local identities include empty-name SECTION views, with named/unnamed counts separately stated.',undefined_frontier_delta=dict(resolved_prior_names=sorted(set(prior['modes']['c']['undefined_symbols'])-set(remaining)),new_unresolved_names=sorted(set(remaining)-set(prior['modes']['c']['undefined_symbols']))),new_reference_ledger=reference,undefined_role_ledger=roles,GP_RAM_address_only_ledger=gp,RAM_carrier_addend_references=nonzero,standalone_negative_artifacts=standalone,original_interval_ledger=intervals,table_native_RO_and_target_closure_provided=True,known_local_computed_dispatch_scope='16 finite native domains: 14 relative table consumers and2 prior8520 self-PC domains; current-known direct and534 relative computed incoming edges separately checked. Unknown indirect targets/entries, ROM/IRQ ABI, original complete function extents and physical/OTA acceptance remain unproved.',reviewed_document_hashes=doc_hashes,documented_corrections=corrections,source_and_artifact_inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['88 entry helpers are physical-fragment FUNC views, not original complete functions or C ABI.','296B conditional copy sources require normal entry, actual caller-SP expression and D>=32/no32wrap; no physical stack/ABI or original whole object claim.','24B relative table has a fresh-byte unsigned guard;1AB58 base and1AAE8 missing extent remain UND.','65 named UND obligations and other runtime/physical gates remain. No runnable/flashable rebuilt BIN.'],producer_executed=False,compiler_or_linker_executed=False,target_execution=False,emulation=False,network=False,D_mutated=False,target_ready=False,native_bin=False)

    def coverage(self,plan,proof,before):
        self.copy_source_evidence=self.preliminary_source_proofs()
        need(proof['passed'] and proof['source']['sha256']==FW_SHA and proof['baseline_receipt_sha256']==BASELINE_RECEIPT_SHA,'Native-CFG-source-and-baseline-pins')
        for x in proof['evidence_pins']:need(sha(self.read(x['path']))==x['sha256'],'Every-native-CFG-evidence-pin')
        def core(i):return(i['bytes'],i['raw_hex'],i['flow'],tuple(i['successors']))
        need({i['va']:core(i) for i in proof['instructions']}=={pc:core(i) for pc,i in self.preliminary_rows.items()} and len(proof['instructions'])==1120,'Native-CFG-exact-prechecked-visited-instruction-union')
        primary=[];cases=[];graphs=[]
        for g in proof['graphs']:
            need(all(i['va'] in self.preliminary_rows and core(i)==core(self.preliminary_rows[i['va']]) for i in g['instructions']),'Every-native-graph-row-original-and-prechecked')
            if 'symbol'in g:
                primary.append(g['entry']);d=next(d for d in plan['defined_symbols'] if d['elf_type']==2 and d['originalVA']==g['entry']);a=next(a for a in plan['sections'] if a['name']==d['section'])
                need(d['size']==a['originalVA']+a['bytes']-g['entry'] and d['bounded_reachable_bytes']==g['reachable_bytes'] and not g['full_original_function_extent_proved'],'Entry-FUNC-only-actual-physical-fragment-extent')
            else:cases.append(g['entry'])
            graphs.append(dict(entry=g['entry'],instructions=len(g['instructions']),primary='symbol'in g,whole_original_function_or_ABI_proved=False))
        need(len(primary)==88 and len(cases)==4 and len(set(primary))==88,'All84-roots4-followups4-finite-case-graphs')
        requested={x['name']:x['originalVA'] for x in proof['requested_entry_symbols']};need(self.preliminary_roots<=set(requested) and {requested[n] for n in set(requested)-self.preliminary_roots}==set(plan['appended_followup_roots'])=={0x10022,0xf47e,0xf9a4,0x1805a},'All84-actual-roots-plus-four-explicit-necessary-followups')
        physical={};starts=set();owner={};sections=[s for s in plan['sections'] if s['kind']=='code']
        for s in sections:
            a,b=s['originalVA'],s['originalVA']+s['bytes'];raw=self.raw[a-BASE:b-BASE];need(sha(raw)==s['sha256'],'Each-native-physical-code-slice-source-hash');off=0
            while off<len(raw):
                pc=a+off;width=4 if int.from_bytes(raw[off:off+2],'little')&3==3 else 2;need(off+width<=len(raw),'Physical-code-only-whole-instructions');starts.add(pc);owner[pc]=s['name'];off+=width
            for k,x in enumerate(raw):need(a+k not in physical,'Each-new-byte-only-once');physical[a+k]=x
        need(physical==self.preliminary_bytes and starts==set(self.preliminary_rows) and len(physical)==plan['code_bytes']==3312 and len(sections)==88,'Only3312-visited-code-bytes88-sections-no-holes-filled')
        falls=[]
        for pc,i in self.preliminary_rows.items():
            nxt=pc+i['bytes']
            if i['flow'] in('linear','conditional_branch','direct_call','indirect_call') and nxt in owner and owner[pc]!=owner[nxt]:falls.append((pc,nxt))
        need(not falls and not plan['fixed_layout_fallthrough_contracts'],'No-new-cross-physical-section-operand-free-fallthrough')
        ro={s['originalVA']:s['bytes'] for s in plan['sections'] if s['kind']!='code'}
        need(ro=={0x19ca8:96,0x19d08:94,0x19d68:106,0x1ab04:24},'Only-three-conditional-copy-windows-and-one-finite-table-no19D66-gap-or1AB58')
        need(not proof['overlaps_with_baseline'] and proof['old_reused_bytes']==0,'No-old453-storage-duplicated')
        coalesced=next(s for s in sections if s['originalVA']==0x1805a);need(coalesced['bytes']==150 and set(range(0x1805a,0x180f0))<=set(physical),'1805A150B-coalesces-only-visited94plus56')
        reuse=[]
        for v in plan['required_existing_code_storage']:
            s=before.bysection[v['section']];p=before.symbol(v['real_provider']);rs=[r for r in before.relocations if r['section']==v['section']]
            need(s['size']==v['bytes']==140 and sha(s['data'])==v['sha256'] and len(rs)==v['existing_RELA_count']==17 and(p['index'],p['type'],p['size'],p['value'])==(s['index'],2,140,0),'Old13D48-true140B17RELA-FUNC-reuse-contract')
            reuse.append(dict(section=v['section'],originalVA=v['originalVA'],bytes=s['size'],RELA_records=len(rs),provider=p['name']))
        self.copy_source_evidence['status']='frozen_source_proofs_and_actual_native_shape_verified';self.copy_source_evidence['triage']['final_native_plan_still_required']=False;self.copy_source_evidence['actual_native_shape_verified']=True
        return dict(entry_FUNC_count=len(primary),finite_case_graphs=len(cases),new_code_fragments=len(sections),new_instructions=len(starts),new_code_bytes=len(physical),old_code_bytes_reallocated=0,required_old_storage=reuse,fixed_layout_fallthroughs=[],coalesced_1805A_bytes=coalesced['bytes'],graph_summaries=graphs,full_original_functions_or_ABI_proved=False)

    def domains(self,snapshot,elf,alloc,addresses,proof):
        result=self.retained_domains(snapshot,elf,alloc,addresses,proof);rows=snapshot['rows'];computed=[dict(sourcePC=self.consumer_map[e['base_originalVA']],target=e['original_target'],edge_kind='admitted_finite_relative32_control') for e in self.expressions]
        hp,lp=0x1805e,0x18062;hi=int.from_bytes(rows[hp],'little');lo=int.from_bytes(rows[lp],'little')
        need(hi&127==0x17 and(hi>>7)&31==14 and lo&0x707f==0x4003 and(lo>>15)&31==(lo>>7)&31==14 and(hp+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff==0x2000c926,'1808E-current-unsigned-byte-source-address-not-runtime-value')
        scope=self.workspace/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review';need(sha(self.read(scope/'dispatch-proof.json'))=='ec482c9abc31d95e23c250e54219355cf31d48bd711f3b98c31dfa532a371635','New-six-word-dispatch-proof-pin')
        dp=self.json(scope/'dispatch-proof.json');t=dp['tables'][0];need(t['base']==0x1ab04 and t['site']==0x1808e and t['guard_domain']==[0,5] and len(t['entries'])==6,'Fresh-byte-unsigned-guard-six-entry-domain')
        for pc,raw in t['extra'].items():need(rows[int(pc)].hex()==raw,'New-dispatch-extra-no-clobber-original-operands')
        copy=scope/'copy-source-proof.json';need(sha(self.read(copy))=='239bc1096bd43554712a6e09d7bb79d47ddd3a07ae5847ebc70fd1b02cc1477c','Three-conditional-copy-source-proof-pin');cp=self.json(copy)
        copy_incoming=[]
        for c in cp['proofs']:
            a=min(c['highPC'],c['N_PC'],c['destPC']);b=c['callPC']+4
            if c['base']==0x19ca8:a=0x1299e
            hits=[dict(e,source_inside=a<=e['sourcePC']<b) for e in snapshot['direct_edges']+computed if a<=e['target']<b]
            need(all(e['source_inside'] or e['target']==a for e in hits),'Current-known-entry-cannot-bypass-copy-caller-source-N-destination-setup')
            copy_incoming.append(dict(source_carrier=c['base'],caller_setup=[a,b],allowed_external_entry=a,current_known_incoming=hits,unsafe_known_incoming=[]))
        helper=cp['helper'];a,b=helper['originalVA'],helper['originalVA']+helper['bytes'];helper_hits=[dict(e,source_inside=a<=e['sourcePC']<b) for e in snapshot['direct_edges']+computed if a<=e['target']<b]
        need(all(e['source_inside'] or e['target']==a for e in helper_hits),'Current-known-entry-does-not-bypass-copy-helper-normal-entry-precondition')
        need('__tsl9v4160_address_1ab58'in elf.und() and '__tsl9v4160_address_1aae8'in elf.und(),'1AB58-base-and1AAE8-lifetime-obligations-remain-real-UND')
        result.update(conditional_copy_source_current_known_incoming=copy_incoming,conditional_copy_helper_current_known_incoming=helper_hits,conditional_copy_model_premises=['Normal helper entry and actual caller-SP expression','D>=32 and D+N<=UINT32_MAX; source+N no32wrap','No physical stack/RAM/ABI or arbitrary indirect-entry assertion'],conditional_copy_carriers_original_full_objects_proved=False)
        return result

    def scan_incoming(self,snapshot,expressions,consumer_by_table,protected_regions):
        """Caller must separately prove each supplied region/index/guard contract.
        Captured current direct edges and admitted finite table controls are used;
        arbitrary indirect entries/global aliases are never claimed absent.
        """
        rows=snapshot['rows'];computed=[]
        for e in expressions:
            need(e['base_originalVA'] in consumer_by_table,'Pinned-known-finite-consumer-for-each-relative-expression')
            pc=consumer_by_table[e['base_originalVA']];need(pc in rows and e['original_target'] in rows,'Actual-current-computed-source-and-target-instruction-boundaries')
            jump=indirect(pc,len(rows[pc]),int.from_bytes(rows[pc],'little'));need(jump and jump['kind']=='non-return-indirect-jump','Actual-finite-consumer-JR')
            computed.append(dict(sourcePC=pc,target=e['original_target'],table_word_PC=e['originalPC'],table_base=e['base_originalVA'],edge_kind='admitted_finite_relative32_control'))
        regions=[]
        for r in protected_regions:
            start,end=r['start'],r['end_exclusive'];allowed=set(r['allowed_entry_targets']);need(start in rows and start<end and all(pc in rows for pc in allowed),'Admitted-region-boundaries-and-entry-targets')
            hits=[dict(e,source_inside_same_region=start<=e['sourcePC']<end,allowed_normal_entry_or_terminal_epilogue=e['target'] in allowed) for e in snapshot['direct_edges']+computed if start<=e['target']<end]
            unsafe=[e for e in hits if not e['source_inside_same_region'] and not e['allowed_normal_entry_or_terminal_epilogue']]
            regions.append(dict(kind=r['kind'],start=start,end_exclusive=end,allowed_entry_targets=sorted(allowed),incoming_edges=hits,unsafe_known_edges=unsafe))
        return dict(current_instruction_count=len(rows),current_direct_site_count=len(snapshot['direct_edges']),known_computed_expression_records=len(computed),retained_fixed_internal_branches_without_RELA=snapshot['fixed_internal_branches'],regions=regions,arbitrary_indirect_entry_or_global_alias_proved=False,current_stage_review_complete=False)

def main():
    parser=argparse.ArgumentParser(description='Independent host-only ELF/raw-field audit; never invokes producer/compiler/target/network.');parser.add_argument('--workspace',type=Path,default=WORKSPACE)
    group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--check-baseline',action='store_true');group.add_argument('--write',action='store_true');group.add_argument('--check','--replay',dest='check',action='store_true');args=parser.parse_args()
    need(args.workspace.is_absolute() and args.workspace.is_dir(),'Explicit-existing-workspace-required')
    review=Review(args.workspace.resolve())
    if args.check_baseline:print(json.dumps(review.baseline_contract(),sort_keys=True));return
    if args.write:need(not(HERE/'final-audit.json').exists(),'Refuse-write-after-seal')
    result=review.run();encoded=(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf-8')
    if args.write:
        (HERE/'review.json').write_bytes(encoded);print(json.dumps(dict(passed=True,review_sha256=sha(encoded),counts=result['counts'],sealed=False)));return
    need((HERE/'review.json').read_bytes()==encoded,'Read-only-byte-exact-replay')
    seal_path=HERE/'final-audit.json';sealed=False
    if seal_path.exists():
        seal=json.loads(seal_path.read_bytes());need(seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(encoded),'Final-seal-state-and-review-digest')
        for member in seal['members']:
            raw=(HERE/member['path']).read_bytes();need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'Final-three-seal-members-readback')
        sealed=True
    print(json.dumps(dict(passed=True,readonly_byte_exact=True,review_sha256=sha(encoded),sealed=sealed,counts=result['counts']),sort_keys=True))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print(json.dumps(dict(status='independent_review_failed',error_class=type(error).__name__,code=str(error),integration_passed=None)));raise SystemExit(1)
