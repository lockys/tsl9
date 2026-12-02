"""UNSEALED direct-followup baseline/preservation contract.
No current-stage verdict exists before final admitted inputs and artifacts.
Only stdlib host ELF/raw-control parsing and finite integer arithmetic.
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
BASELINE_RECEIPT="experiments/tsl9-v4160-startup/build/table-extension-7698075fa486487aae0a3d0803f3e3e5/verification.json"
BASELINE_RECEIPT_SHA="55ce65555d340f7d82b766c4ee2bc962f909fe7f26416b36d788faef5169d546"
BASELINE_REVIEW_SHA="2a5516799c388d083975a360c6faad29bea00e22e2091ba826f5fac6491ec723"
BASELINE_SEAL_SHA="30062a702b9a30e5a3fd7c64617b0d11340182e9077d23471897ae76f8b69642"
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

    def baseline_contract(self):
        folder=self.workspace/'apk-analysis/tsl9-v4160-direct-successors-2026-10-20/integration-review'
        need(sha(self.read(folder/'final-audit.json'))==BASELINE_SEAL_SHA,'Authoritative-retained-independent-seal')
        seal=self.json(folder/'final-audit.json');need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Retained-seal-state')
        for member in seal['members']:
            raw=self.read(folder/member['path']);need(len(raw)==member['bytes'] and sha(raw)==member['sha256'],'All-three-prior-seal-members')
        need(sha(self.read(folder/'review.json'))==BASELINE_REVIEW_SHA,'Authoritative-retained-review');report=self.json(folder/'review.json')
        need(report['passed'] and not report['blocking_findings'],'Prior-review-completed')
        path=self.workspace/BASELINE_RECEIPT;need(sha(self.read(path))==BASELINE_RECEIPT_SHA,'Authoritative-actual-baseline-receipt');self.chain(path);row=self.json(path);_,spec=self.spec_for(row)
        self.expressions=[]
        for module in spec['modules']:self.expressions.extend(self.json(self.project/module['plan']).get('relative32_expressions',[]))
        need(len(self.expressions)==row['relative32_expression_count']==275,'Preserved275-expression-identities')
        allocations=row['allocations'];addresses=dict(spec['expected_undefined_symbols']);addresses.update({n:s['originalVA'] for n,s in row['new_providers'].items()});addresses.update({n:s['originalVA'] for n,s in row['existing_code_views'].items()})
        modes={};objects={}
        for mode in ('c','cpp'):
            meta=row['modes'][mode];elf=self.elf(meta['integrated_object']);witness=self.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            need(sha(elf.raw)==meta['integrated_sha256']==report['modes'][mode]['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Actual-C-CPP-baseline-artifact-hashes')
            intervals=self.allocations(elf,allocations);self.allocations(witness,allocations,True);self.providers(elf,row['new_providers'],allocations);self.providers(witness,row['new_providers'],allocations,True);self.relative(elf,allocations,addresses)
            self.ram(elf,meta['RAM_views'],allocations);self.ram(witness,meta['RAM_views'],allocations,True)
            need(len(allocations)==392 and len(intervals)==391 and len(elf.relocations)==4636 and len(meta['RAM_views'])==27 and len(row['new_providers'])==365 and elf.und()==set(spec['expected_undefined_symbols']),'Retained-actual-storage-provider-and-frontier-counts')
            view=elf.symbol('__tsl9v4160_existing_code_12b7a');owner=elf.bysection['.text.tsl9v4160.direct_expansion_12b7a']
            need((view['index'],view['value'],view['size'],view['type'],view['binding'])==(owner['index'],0,0,0,1) and len(owner['data'])==8 and sha(owner['data'])=='a90ad0c41ec1115be04ef06ecfa20ff05dc3492f06406c44f7f7d9f3fde8abed','Actual-old12B7A-real-section-view')
            globals_=Counter((s['name'],elf.sections[s['index']]['name'],s['value'],s['size'],s['type'],s['other'],s['binding']) for s in elf.symbols if s['name'] and s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2)
            locals_=Counter((elf.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['other']) for s in elf.symbols if not s['binding'] and s['index'] not in (0,SHN_ABS) and elf.sections[s['index']]['flags']&2)
            snapshot=self.control_snapshot(elf,allocations,addresses,elf);ind=Counter(x['kind'] for x in snapshot['indirect_transfers']);roles=Counter()
            for name in elf.und():
                types={r['type'] for r in elf.relocations if r['symbol']['name']==name};d=bool(types&{16,17,44,45});mat=23 in types
                roles['ROM' if name=='__tsl9v4160_rom_entry' else 'mixed' if d and mat else 'direct_only' if d else 'materialized_only']+=1
            need(ind==Counter({'indirect-call':174,'non-return-indirect-jump':51,'return-via-ra':315}) and roles==Counter({'direct_only':47,'materialized_only':66,'mixed':2,'ROM':1}),'Actual-baseline-transfer-and-reference-use-classification')
            need((report['modes'][mode]['old_semantic_relocations'],report['modes'][mode]['new_semantic_relocations'],report['modes'][mode]['total_semantic_relocations'])==(3174,1462,4636),'Last-report-Counter-fields-have-correct-current-scope')
            modes[mode]=dict(integrated_sha256=sha(elf.raw),witness_sha256=sha(witness.raw),global_symbol_views=sum(globals_.values()),local_symbol_views=sum(locals_.values()),semantic_RELA_records=sum(self.canonical(elf,allocations,addresses).values()),relative32_expressions=len(self.expressions),allocated_sections=len(allocations),file_backed_sections=len(intervals),RAM_views=len(meta['RAM_views']),indirect_counts=dict(ind),undefined_role_counts=dict(roles),known_finite_domains_from_retained_proof=report['counts']['known_local_computed_dispatch_sites'])
            objects[mode]=elf
        need(modes['c']==modes['cpp'],'Baseline-C-CPP-bytes-and-metadata-identical')
        self.retained=dict(receipt=path,row=row,spec=spec,report=report,objects=objects,allocations=allocations,addresses=addresses,relative_expressions=list(self.expressions))
        return dict(status='preparation_only_awaiting_final_new_inputs',baseline_integrity_confirmed=True,integration_passed=None,sealed=False,receipt=str(path),receipt_sha256=BASELINE_RECEIPT_SHA,prior_review_sha256=BASELINE_REVIEW_SHA,prior_seal_sha256=BASELINE_SEAL_SHA,modes=modes,earlier_erratum_scope='Retain prior_report_corrections for post-table-code metadata only; current baseline is actual4636, last stage actual3174+1462',target_ready=False,native_bin=False)

    def preserve_candidate(self,mode,candidate,allocations,addresses,declared_new_counter):
        need(hasattr(self,'retained') and mode in ('c','cpp'),'Verified-actual-baseline-required');base=self.retained;before=base['objects'][mode]
        need(all(allocations[n]==v for n,v in base['allocations'].items()),'Every-old392-allocation-plan-row-preserved');identity=self.preserve_prior(before,candidate)
        old=self.canonical(before,allocations,addresses);now=self.canonical(candidate,allocations,addresses)
        need(sum(old.values())==4636 and not(old-now) and now-old==declared_new_counter,'All-old4636-RELA-Counter-plus-exact-declared-difference')
        self.ram(candidate,base['row']['modes'][mode]['RAM_views'],allocations)
        for e in base['relative_expressions']:need(struct.unpack_from('<I',candidate.bysection[e['section']]['data'],e['offset'])[0]==0,'All275-old-relative-initial-words-stay-zero')
        snapshot=self.control_snapshot(candidate,allocations,addresses,before)
        return dict(old_allocations_preserved=len(base['allocations']),old_semantic_relocations=sum(old.values()),new_semantic_relocations=sum(declared_new_counter.values()),total_semantic_relocations=sum(now.values()),global_local_preservation=identity,retained_fixed_reset_internal_branches=snapshot['fixed_internal_branches'],current_stage_review_complete=False)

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

    def coverage(self,plan,proof,before):
        need(proof['passed'] and proof['source']['sha256']==FW_SHA and proof['model_base']==BASE and proof['baseline_receipt_sha256']==BASELINE_RECEIPT_SHA,'CFG-pinned-source-baseline')
        for pin in proof['evidence_pins']:need(sha(self.read(pin['path']))==pin['sha256'],'All-CFG-dependency-evidence-pins')
        canonical={};owner={};graph_bytes={};summaries=[];primary=[];case_entries=[]
        for g in proof['graphs']:
            rows={i['va']:i for i in g['instructions']};need(len(rows)==len(g['instructions']) and not g.get('limits',[]),'Finite-unique-graph-rows')
            edges={};calls=[];bs=set()
            for pc,i in rows.items():
                raw=bytes.fromhex(i['raw_hex']);width=4 if int.from_bytes(raw[:2],'little')&3==3 else 2;word=int.from_bytes(raw,'little');nxt=pc+width
                need(width==i['bytes']==len(raw) and raw==self.raw[pc-BASE:pc-BASE+width],'Every-graph-instruction-original-width-and-bytes')
                j=indirect(pc,width,word);d=direct(pc,width,word)
                if j:flow={'indirect-call':'indirect_call','return-via-ra':'return','non-return-indirect-jump':'indirect_tail'}[j['kind']];succ=[nxt] if flow=='indirect_call' else []
                elif d:
                    conditional=d[0] in (16,44);call=(d[0]==17 and (word>>7)&31!=0) or (d[0]==45 and word&0xe003==0x2001)
                    flow='conditional_branch' if conditional else 'direct_call' if call else 'direct_jump';succ=[d[1],nxt] if conditional else [nxt] if call else [d[1]]
                    if call:calls.append((pc,d[1],nxt))
                else:flow='linear';succ=[nxt]
                need((i['flow'],i['successors'])==(flow,succ),'Raw-graph-control-and-successor-identity');edges[pc]=set(succ)
                row=(raw,flow,tuple(succ));need(pc not in canonical or canonical[pc]==row,'Shared-instruction-identity');canonical[pc]=row
                for k,b in enumerate(raw):
                    need(pc+k not in owner or owner[pc+k]==pc,'No-overlapping-instruction-starts');owner[pc+k]=pc
                    need(pc+k not in graph_bytes or graph_bytes[pc+k]==b,'Shared-physical-byte-identity');graph_bytes[pc+k]=b;bs.add(pc+k)
            seen=set();todo=[g['entry']]
            while todo:
                pc=todo.pop()
                if pc in seen or pc not in rows:continue
                seen.add(pc);todo.extend(edges[pc]-seen)
            need(seen==set(rows),'Every-graph-row-reachable-under-local-call-return-premise')
            outside={(pc,t) for pc,ts in edges.items() for t in ts if t not in rows}
            if 'symbol' in g:
                primary.append(g['entry']);need(len(bs)==g['reachable_bytes'] and {t for _,t in outside}==set(g['outside_local_domain_targets']),'Primary-reachable-size-and-outgoing-targets')
                selected=set()
                for rg in g['reachable_ranges']:
                    a,b=rg['start'],rg['end_exclusive'];need(b-a==rg['bytes'] and sha(self.raw[a-BASE:b-BASE])==rg['sha256'],'Reachable-range-source-hash');selected.update(range(a,b))
                need(selected==bs and g['span']['bytes']-len(bs)==g['hole_bytes'],'Holes-remain-unallocated')
                need(not g.get('full_original_function_extent_proved',False) and not any(g.get(k) for k in ('unclosed_linear_boundary','unsupported_sites','instruction_overlap_sites','r2_mismatch_sites')),'No-whole-function-or-hidden-decode-claim')
                sym=next(x for x in plan['defined_symbols'] if x['elf_type']==2 and x['originalVA']==g['entry']);sec=next(s for s in plan['sections'] if s['name']==sym['section'])
                need(sym['size']==sec['originalVA']+sec['bytes']-g['entry'] and sym['bounded_reachable_bytes']==len(bs),'FUNC-only-entry-to-physical-fragment-end')
            else:
                case_entries.append(g['entry'])
                if rows:need(outside=={(e['sourcePC'],e['target']) for e in g['outgoing']},'All-case-outgoing-edges-accounted')
                else:need(any(x['target']==g['entry'] for x in g['outgoing']),'Empty-case-is-already-real-known-entry')
            need(Counter(calls)==Counter((x['site'],x['target'],x['return_address']) for x in g['calls'] if 'target' in x),'Exact-graph-direct-call-continuations')
            summaries.append(dict(entry=g['entry'],primary='symbol' in g,instructions=len(rows),reachable_bytes=len(bs),outgoing=sorted(outside),hole_bytes=g.get('hole_bytes'),full_function_or_ABI_proved=False))
        newrows={i['va']:(bytes.fromhex(i['raw_hex']),i['flow'],tuple(i['successors'])) for i in proof['instructions']};oldrows={i['va']:(bytes.fromhex(i['raw_hex']),i['flow'],tuple(i['successors'])) for i in proof['old_reused_instructions']}
        need(not(set(newrows)&set(oldrows)) and canonical==dict(newrows,**{})|oldrows,'Graph-union-exact-new-plus-explicit-old-reuse')
        need(len(primary)==53 and len(case_entries)==174 and len(newrows)==2702 and len(oldrows)==35,'53-entry-plus174-cases-and35-retained-instructions')
        oldbytes={};old_ledger=[]
        for v in plan['required_existing_code_storage']:
            sec=before.bysection[v['section']];sym=before.symbol(v['real_provider']);rel=[x for x in before.relocations if x['section']==v['section']]
            need(v['baseline_receipt_sha256']==BASELINE_RECEIPT_SHA and sha(before.raw)==v['baseline_actual_object_sha256'],'Required-old-storage-authoritative-carrier')
            need(len(sec['data'])==v['bytes']==112 and sha(sec['data'])==v['sha256'] and len(rel)==v['existing_RELA_count']==26,'Required-old112B-and26RELA')
            need((sym['index'],sym['type'],sym['size'],sym['value'])==(sec['index'],2,112,0),'Required-old-body-true-FUNC-provider')
            oldbytes.update({v['originalVA']+k:b for k,b in enumerate(sec['data'])});old_ledger.append(dict(section=v['section'],originalVA=v['originalVA'],bytes=112,sha256=sha(sec['data']),RELA_records=len(rel),provider=sym['name']))
        need(set(oldbytes)=={pc+k for pc,(raw,_,_) in oldrows.items() for k in range(len(raw))},'Only112-old-reused-bytes-not-new-capture')
        allocated={};starts=set();code=[x for x in plan['sections'] if x['kind']=='code'];section_at={}
        for sec in code:
            raw=self.raw[sec['originalVA']-BASE:sec['originalVA']-BASE+sec['bytes']];need(sha(raw)==sec['sha256'],'New-physical-code-source-hash');off=0
            while off<len(raw):
                pc=sec['originalVA']+off;w=4 if int.from_bytes(raw[off:off+2],'little')&3==3 else 2;need(off+w<=len(raw),'Whole-physical-instruction');starts.add(pc);section_at[pc]=sec['name'];off+=w
            for k,b in enumerate(raw):need(sec['originalVA']+k not in allocated,'Each-new-physical-byte-once');allocated[sec['originalVA']+k]=b
        need(starts==set(newrows) and allocated=={pc:b for pc,b in graph_bytes.items() if pc not in oldbytes} and len(allocated)==plan['code_bytes']==7212,'Exact7212B-new-code-union-excludes-old112-and-holes')
        actual_fall=[]
        for pc,(raw,flow,succ) in newrows.items():
            nxt=pc+len(raw)
            if flow in ('linear','conditional_branch','direct_call','indirect_call') and nxt in starts and section_at[pc]!=section_at[nxt]:actual_fall.append((pc,nxt))
        need(set(actual_fall)=={(x['sourcePC'],x['target']) for x in plan['fixed_layout_fallthrough_contracts']}=={(0x1578a,0x1578c)},'Only-one-new-fixed-original-adjacency-fallthrough')
        need(direct(0xad46,2,int.from_bytes(newrows[0xad46][0],'little'))==(45,0xadb8) and newrows[0xad46][0].hex()=='8da8','AD46-true-CJ-not-old-storage-fallthrough')
        need(direct(0xadd2,2,int.from_bytes(newrows[0xadd2][0],'little'))==(45,0xad48) and newrows[0xadd2][0].hex()=='9dbf','ADD2-true-CJ-to-old-real-provider')
        oldroots={x['symbol']['name'] for x in before.relocations if x['symbol']['index']==0 and x['type'] in (16,17,44,45)}-{'__tsl9v4160_rom_entry'}
        requested={x['name']:x['originalVA'] for x in proof['requested_entry_symbols']}
        need(len(oldroots)==49 and oldroots<=set(requested) and {requested[n] for n in set(requested)-oldroots}==set(plan['appended_followup_roots'])=={0xd810,0x954e,0x95bc,0xfe08},'All49-actual-direct-identities-plus4-explicit-followup-bodies')
        return dict(entry_FUNC_count=len(primary),finite_case_graphs=len(case_entries),new_code_fragments=len(code),new_instructions=len(newrows),old_reused_instructions=len(oldrows),new_code_bytes=len(allocated),reused_old_bytes=len(oldbytes),required_old_storage=old_ledger,fixed_layout_fallthroughs=plan['fixed_layout_fallthrough_contracts'],graph_summaries=summaries,full_original_functions_or_ABI_proved=False)

    def negatives(self,plan):
        base=self.workspace/'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/native';path=base/'build/01d15821c2d6452c836791c55dd30dea/verification.json'
        need(sha(self.read(path))=='d82dbd01bfc88d3c9ba586bf826a5c727c3daeeadf00b18d362c6d7391138bc4','Final-native-receipt-pin');row=self.json(path)
        need(row['passed'] and row['source_firmware_sha256']==FW_SHA and self.json(base/'plan.json')==plan,'Native-and-composite-plan-exact')
        for n,d in row['source_files'].items():need(sha(self.read(base/n))==d,'Native-source-pin')
        for n,d in row['tools'].items():self.pin_file(n,d)
        alloc={s['name']:dict(s,flags=6 if s['kind']=='code' else 2) for s in plan['sections']};defs={s['name']:s for s in plan['defined_symbols']}
        addresses={n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()};addresses.update({n:s['originalVA'] for n,s in defs.items()})
        expected=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        def gate(elf):
            self.allocations(elf,alloc);self.providers(elf,defs,alloc)
            need(elf.und()==set(plan['expected_undefined_symbols']),'No-ABS-masquerade-for-standalone-dependency')
            need(len(elf.und())==len({r['originalVA'] for r in plan['expected_undefined_symbols'].values()})==148,'Canonical148-UND-identities-and-distinct-VAs')
            for name in ['__tsl9v4160_address_edf2','__tsl9v4160_address_1552a','__tsl9v4160_existing_code_fd6a']:
                sym=elf.symbol(name);need((sym['index'],sym['type'],sym['size'])==(0,0,0),'Mixed-UND-retains-NOTYPE0-no-ABI-promotion')
            need(self.canonical(elf,alloc,addresses)==expected,'Exact-standalone-semantic-RELA-Counter')
            self.relative(elf,alloc,addresses)
        modes={}
        for mode in ('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;good=self.elf(meta['object']);witness=self.elf(meta['numeric_witness'])
            need(sha(good.raw)==meta['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Native-actual-hashes');gate(good);self.allocations(witness,alloc,True)
            need(len(meta['negative_fixture_records'])==27,'Exactly27-actual-native-negative-artifacts');fixtures=[]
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
            log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Native-strict-exact-declared148-UND-no-ELF')
            modes[mode]=dict(object_sha256=sha(good.raw),witness_sha256=sha(witness.raw),fixtures=fixtures,strict_no_ELF=True)
        need(modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],'Native-C-CPP-byte-equal')
        return dict(receipt=str(path),receipt_sha256=sha(self.read(path)),modes=modes,producer_executed=False)

    def domains(self,snapshot,elf,alloc,addresses,proof):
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
        need(len(tables)==13 and len(groups[0x1a6f4])==253,'All13-retained-plus-new-relative-domains')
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
        return dict(actual_current_instruction_count=len(rows),actual_known_direct_sites=len(snapshot['direct_edges']),known_computed_records=len(computed),retained_fixed_internal_branches=snapshot['fixed_internal_branches'],finite_relative_tables=tables,known_finite_native_domains=15,current_known_incoming_regions=ingress['regions'],retained8520_current_known_incoming=self_pc_incoming,literal_read_windows=literal,current_literal_known_incoming=literal_incoming,case_control_provider_ledger=ledger,case_raw_continuation_edges=continuations,case_control_counts=dict(sites=len(ledger),distinct_targets=len(classes),target_provider_classes=dict(Counter('|'.join(sorted(v)) for v in classes.values()))),arbitrary_indirect_entry_or_global_alias_proved=False)

    def run(self):
        canonical_checker=self.workspace/'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/integration-review/inspect.py'
        need(sha(self.read(canonical_checker))==sha(Path(__file__).resolve().read_bytes()),'Running-reviewer-copy-identical-to-workspace-pinned-checker')
        baseline=self.baseline_contract();prior=self.retained['row'];before=self.retained['objects']
        path=self.project/'build/table-extension-fbd62902b4e24698974e11070d800cfb/verification.json'
        need(sha(self.read(path))=='6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25','Final-actual-ROOT-receipt-pin');self.chain(path);row=self.json(path);_,self.spec=self.spec_for(row);spec=self.spec
        need(spec['modules'][:-1]==self.retained['spec']['modules'] and spec['modules'][-1]['name']=='direct-followup','All-prior9-modules-unchanged-only-explicit-followup-added')
        need(sha(self.read(self.project/'verify-table-extension.py'))=='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd','Generic-table-verifier-remains-frozen')
        for module in spec['modules']:
            for k,d in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:need(sha(self.read(self.project/module[k]))==module[d],'All-module-source-header-plan-CFG-pins')
        module=spec['modules'][-1];plan=self.json(self.project/module['plan']);proof=self.json(self.project/module['cfg_evidence']);self.plan=plan
        need([module[x] for x in ('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==['fc8de120811215b7b49ac08929a161a25ca88cc439c42af75996a9a212d8694a','1e3deb7ff5abb4cd2bf131e6799b44a07fb690d413eb6ab05c3697db49909ed8','74cf15616a523d3ef85779afe49456440ba46e974bb47ca1cb745cd32c21694f','270c1bd8703f2d21bde076d7fdf95eecc017bd17fa4bed30d1c051b448eabec4'],'Final-four-explicit-input-pins')
        need(plan['source_firmware_sha256']==FW_SHA and plan['CFG_review_sha256']==module['cfg_sha256'],'Plan-source-and-proof-identity')
        self.expressions=[]
        for m in spec['modules']:self.expressions.extend(self.json(self.project/m['plan']).get('relative32_expressions',[]))
        need(len(self.expressions)==row['relative32_expression_count']==528 and len(plan['relative32_expressions'])==253,'All275-old-plus253-new-relative-expressions')
        need(self.expressions[:-253]==self.retained['relative_expressions'],'Every-old-relative-expression-identity-preserved')
        alloc=row['allocations'];defs={s['name']:s for s in plan['defined_symbols']};added={s['name']:s for s in plan['sections']};providers=row['new_providers'];views=row['existing_code_views']
        need(set(alloc)-set(prior['allocations'])==set(added) and all(alloc[n]==v for n,v in prior['allocations'].items()),'Exactly61-new-storage-sections-no-old-replacement')
        need(all(providers[n]==v for n,v in prior['new_providers'].items()) and set(providers)-set(prior['new_providers'])==set(defs),'All365-old-providers-and69-new-views')
        need(len(defs)==69 and Counter(s['elf_type'] for s in defs.values())==Counter({2:53,1:5,0:11}) and len(providers)==434,'Actual69-defined-role-counts')
        need(all(views[n]==v for n,v in prior['existing_code_views'].items()) and set(views)-set(prior['existing_code_views'])=={'__tsl9v4160_existing_code_fd6a'},'Only-one-new-real-old-code-view')
        remaining=spec['expected_undefined_symbols'];addresses=dict(remaining);addresses.update({n:s['originalVA'] for n,s in providers.items()});addresses.update({n:s['originalVA'] for n,s in views.items()});addresses.update({n:s['originalVA'] for n,s in plan['expected_undefined_symbols'].items()})
        addresses.update(self.retained['spec']['expected_undefined_symbols'])
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in plan['relocations'])
        need(sum(delta.values())==1129 and Counter(r['type_number'] for r in plan['relocations'])==Counter({17:317,16:48,44:70,45:38,23:75,24:45,25:30,35:253,39:253}),'All1129-new-semantic-records-by-type')
        nonzero=[r for r in plan['relocations'] if r['addend']]
        need(all(r['target']=='__tsl9v4160_ram' and r['type_number']==23 and 0<=r['addend']<35160 for r in nonzero),'Nonzero-addends-only-true-existing-RAM-carrier-addresses')
        coverage=self.coverage(plan,proof,before['c']);self.consumer_map={0x1a680:0x12b56,0x1a6b8:0x14d50,0x1a6d4:0x15362,0x19e08:0xc158,0x19e50:0xc1bc,0x19e7c:0xc2a4,0x1a0dc:0xdbfe,0x1a13c:0xe244,0x1a150:0xe27e,0x1a1c8:0xe826,0x1a314:0xe974,0x1a33c:0xea6c,0x1a6f4:0x1564e};self.known_sites=set(self.consumer_map.values())|{0x8556,0x85b6}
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
            identity=self.preserve_candidate(mode,elf,alloc,addresses,delta);intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);actual_providers=self.providers(elf,providers,alloc);self.providers(witness,providers,alloc,True)
            for n in defs:need(elf.symbol(n)['binding']==1 and elf.symbol(n)['other']==0,'New-defined-symbol-global-default-visibility')
            codeviews=self.code_views(elf,views,alloc,before[mode]);self.code_views(witness,views,alloc,before[mode],True)
            ram=self.ram(elf,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True);need(meta['RAM_views']==prior['modes'][mode]['RAM_views'] and len(ram)==27,'All27-RAM-views-unchanged')
            for v in plan['required_existing_code_storage']:
                sec=elf.bysection[v['section']];old=before[mode].bysection[v['section']];need(sec['data']==old['data'] and len([r for r in elf.relocations if r['section']==v['section']])==26 and v['section'] not in added,'Old112B26RELA-preserved-once-not-reemitted')
                for edge in v['new_to_old_control_edges']:
                    n=next(n for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=edge['sourcePC']<a['originalVA']+a['bytes']);off=edge['sourcePC']-alloc[n]['originalVA'];raw=elf.bysection[n]['data'][off:off+edge['source_width']];need(raw.hex()==edge['raw_hex'] and direct(edge['sourcePC'],len(raw),int.from_bytes(raw,'little'))==(45,edge['targetPC']),'Required-new-to-old-raw-CJ-actual-encoded-target')
            for edge in plan['fixed_layout_fallthrough_contracts']:
                source,target=edge['sourcePC'],edge['target'];ns=next(n for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=source<a['originalVA']+a['bytes']);nt=next(n for n,a in alloc.items() if a['kind']=='code' and a['originalVA']<=target<a['originalVA']+a['bytes']);ss=witness.bysection[ns];st=witness.bysection[nt]
                need(ns!=nt and ss['address']+ss['size']==st['address']==target and source+edge['source_bytes']==target and ss['data'][-edge['source_bytes']:].hex()==edge['source_raw_hex'],'Actual-numeric-witness-physical-adjacency-not-arbitrary-placement')
            need(elf.und()==set(remaining) and len(remaining)==len(set(remaining.values()))==145,'Exact145-named-UND145-distinct-VAs')
            for n,v in remaining.items():s=witness.symbol(n);need((s['index'],s['value'])==(SHN_ABS,v),'Witness-only-numeric-UND-bindings-not-body-providers')
            log=self.read(folder/'strict-final-link.log');errors=re.findall(rb'^.*error: (.+)$',log,re.M)
            need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(remaining) and all(e.startswith(b'undefined symbol: ') for e in errors),'Strict-exact145-missing-fatal-no-ELF')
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
            need(rolecount==Counter({'direct_only':82,'materialized_only':60,'mixed':2,'ROM':1}),'Actual-current-UND-roles-not-name-prefixes');mixed={r['name'] for r in current_roles if r['direct_control_reference'] and r['materialized_reference']};need(mixed=={'__tsl9v4160_address_edf2','__tsl9v4160_address_1552a'} and all(elf.symbol(n)['type']==elf.symbol(n)['size']==0 for n in mixed),'Two-canonical-NOTYPE-mixed-UND-identities')
            new_ind=[x for x in refs['all_indirect_transfers'] if x['new_section'] and x['kind']!='return-via-ra'];need({x['pc'] for x in new_ind}-{0x1564e}=={x['originalPC'] for x in proof['remaining_indirect_transfer_sites']},'Five-new-indirect-obligations-plus-one-finite-dispatch')
            if reference is None:reference=refs;roles=current_roles;domain_result=domain
            else:need(refs==reference and current_roles==roles and domain==domain_result,'C-CPP-reference-role-domain-equality')
            globals_=[s for s in elf.symbols if s['binding'] and s['index'] not in(0,SHN_ABS) and elf.sections[s['index']]['flags']&2];locals_=[s for s in elf.symbols if not s['binding'] and s['index'] not in(0,SHN_ABS) and elf.sections[s['index']]['flags']&2]
            modes[mode]=dict(integrated_sha256=sha(elf.raw),witness_sha256=sha(witness.raw),prior_actual_sha256=sha(before[mode].raw),prior_preservation=identity,old_semantic_relocations=identity['old_semantic_relocations'],new_semantic_relocations=identity['new_semantic_relocations'],total_semantic_relocations=identity['total_semantic_relocations'],allocated_global_symbol_views=len(globals_),allocated_local_symbol_views=len(locals_),allocated_named_local_symbol_views=sum(bool(s['name']) for s in locals_),allocated_unnamed_SECTION_views=sum(not s['name'] and s['type']==3 for s in locals_),providers=actual_providers,existing_code_views=codeviews,RAM_views=ram,relative32_algebra=algebra,strict_no_ELF=True,strict_log_sha256=sha(log),strict_error_records=len(errors),ABS_countercase_selected_symbol=chosen,ABS_countercase_role='NOTYPE address view; standalone captured FUNC separately mutated',ABS_countercase_rejected=True,old_code_view_ABS_rejected=True,current_domain_and_incoming_evidence=domain)
        need({k:v for k,v in modes['c'].items() if k!='strict_log_sha256'}=={k:v for k,v in modes['cpp'].items() if k!='strict_log_sha256'},'C-CPP-bytes-and-semantic-metadata-equal-independent-command-logs-pinned')
        ic=Counter(x['kind'] for x in reference['all_indirect_transfers']);need(ic==Counter({'indirect-call':177,'non-return-indirect-jump':54,'return-via-ra':368}),'Actual-current-indirect-counts')
        counts=dict(code_bytes=sum(s['bytes'] for s in alloc.values() if s['kind']=='code'),RO_bytes=sum(s['bytes'] for s in alloc.values() if s['kind'] not in ('code','RAM')),allocation_sections=len(alloc),file_backed_sections=len(intervals),allocated_file_bytes=sum(x['end']-x['start'] for x in intervals),relocations=modes['c']['total_semantic_relocations'],indirect_call_sites=ic['indirect-call'],indirect_tail_sites=ic['non-return-indirect-jump'],return_via_ra_sites=ic['return-via-ra'],known_local_computed_dispatch_sites=len(self.known_sites),source_table_bounded_dispatch_sites=len(self.consumer_map),relative32_expression_count=len(self.expressions),relative32_RELA_count=sum(r['type_number'] in (35,39) for m in spec['modules'] for r in self.json(self.project/m['plan'])['relocations']),RAM_views=27,RAM_NOBITS_bytes=35160,composite_module_providers=len(providers),additional_existing_code_views=len(views),allocated_global_symbol_views=modes['c']['allocated_global_symbol_views'],allocated_local_symbol_views=modes['c']['allocated_local_symbol_views'],allocated_named_local_symbol_views=modes['c']['allocated_named_local_symbol_views'],allocated_unnamed_SECTION_views=modes['c']['allocated_unnamed_SECTION_views'])
        need(all(counts[k]==v for k,v in spec['expected_counts'].items()),'Actual-composite-counts-equal-declared-final-stage')
        standalone=self.negatives(plan)
        documents=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/DIRECT-FOLLOWUP.md']+['apk-analysis/tsl9-v4160-direct-followup-2026-10-20/'+n for n in ['README.md','REPLAY-NOTES.md','NEXT-WORK.md','native/README.md','triage/README.md','materialized-review/README.md']]
        doc_hashes={n:sha(self.read(self.workspace/n)) for n in documents}
        return dict(schema='ID2966-independent-direct-followup-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=sha(self.read(path)),prior_receipt=str(self.retained['receipt']),prior_receipt_sha256=BASELINE_RECEIPT_SHA,firmware_sha256=FW_SHA,counts=counts,modes=modes,coverage=coverage,prior_report_corrections=self.retained['report']['prior_report_corrections'],metadata_scope_note='Older post-table-code report erratum retained unchanged. This stage actual old/new/total Counter values are4636/1129/5765. Local identities include empty-name SECTION views, with named/unnamed counts separately stated.',undefined_frontier_delta=dict(resolved_prior_names=sorted(set(prior['modes']['c']['undefined_symbols'])-set(remaining)),new_unresolved_names=sorted(set(remaining)-set(prior['modes']['c']['undefined_symbols']))),new_reference_ledger=reference,undefined_role_ledger=roles,GP_RAM_address_only_ledger=gp,RAM_carrier_addend_references=nonzero,standalone_negative_artifacts=standalone,original_interval_ledger=intervals,table_native_RO_and_target_closure_provided=True,known_local_computed_dispatch_scope='15 finite native domains: 13 relative table consumers and2 prior8520 self-PC domains; current-known direct and528 relative computed incoming edges separately checked. Unknown indirect targets/entries, ROM/IRQ ABI, original complete function extents and physical/OTA acceptance remain unproved.',reviewed_document_hashes=doc_hashes,source_and_artifact_inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['53 entry helpers are physical-fragment FUNC views, not original complete functions or C ABI.','56B literals and1012B relative table describe proved local read domains, not original full object extents.','Case proof snapshot42provided/54missing is historical; actual current96targets are45provided/51UND.','145 named UND obligations and other runtime/physical gates remain. No runnable/flashable rebuilt BIN.'],producer_executed=False,compiler_or_linker_executed=False,target_execution=False,emulation=False,network=False,D_mutated=False,target_ready=False,native_bin=False)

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
