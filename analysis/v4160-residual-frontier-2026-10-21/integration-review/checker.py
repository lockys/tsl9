"""Independent host-only ELF preservation review; never launches native tools."""
import argparse, collections, hashlib, json, runpy, struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
ROOT = W / 'experiments/tsl9-v4160-startup'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
digest = lambda b: hashlib.sha256(b).hexdigest()
read = lambda p: json.loads(Path(p).read_bytes())
enc = lambda v: (json.dumps(v, ensure_ascii=False, indent=2) + '\n').encode('utf-8')

def need(test, message):
    if not test: raise AssertionError(message)

class ELF:
    """Read the actual SYMTAB selected by each RELA's sh_link, including st_other."""
    def __init__(self, path):
        self.path = Path(path); self.raw = self.path.read_bytes(); b = self.raw
        need(b[:6] == b'\x7fELF\x01\x01', 'ELF32 LE')
        self.kind, machine = struct.unpack_from('<HH', b, 16)
        need(machine == 243, 'RISC-V machine')
        self.shoff = struct.unpack_from('<I', b, 32)[0]
        size, count, strings = struct.unpack_from('<HHH', b, 46)
        need(size == 40 and self.shoff + count * size <= len(b), 'Complete section headers')
        headers = [struct.unpack_from('<10I', b, self.shoff + i * size) for i in range(count)]
        def string(data, at):
            need(at < len(data), 'String offset in range')
            return data[at:data.index(0, at)].decode('ascii')
        names = b[headers[strings][4]:headers[strings][4] + headers[strings][5]]
        self.sections = []
        for i, h in enumerate(headers):
            if h[1] != 8: need(h[4] + h[5] <= len(b), 'Complete section payload')
            self.sections.append(dict(index=i, name=string(names,h[0]), name_offset=h[0], type=h[1],
                flags=h[2], address=h[3], offset=h[4], size=h[5], link=h[6], info=h[7],
                alignment=h[8], entsize=h[9], data=b'' if h[1] == 8 else b[h[4]:h[4]+h[5]]))
        self.byname = {s['name']:s for s in self.sections}
        self.symbols = []; self.symtables = {}
        for table in self.sections:
            if table['type'] != 2: continue
            need(table['entsize'] == 16 and table['size'] % 16 == 0, 'Raw SYMTAB width')
            strings = self.sections[table['link']]['data']; rows = []
            for at in range(0, table['size'], 16):
                n,v,z,info,other,owner = struct.unpack_from('<IIIBBH', table['data'], at)
                section = self.sections[owner]['name'] if 0 < owner < 0xff00 else str(owner)
                rows.append(dict(name=string(strings,n),value=v,size=z,info=info,other=other,
                    owner=owner,section=section,bind=info>>4,type=info&15,
                    file_offset=table['offset']+at, index=at//16))
            self.symtables[table['index']] = rows; self.symbols.extend(rows)
        self.symbol = {s['name']:s for s in self.symbols if s['name']}
        self.relas = []
        for table in self.sections:
            if table['type'] != 4: continue
            need(table['entsize'] == 12 and table['size'] % 12 == 0, 'Raw RELA width')
            symbols = self.symtables[table['link']]
            for at in range(0, table['size'], 12):
                off,info,addend = struct.unpack_from('<IIi',table['data'],at)
                need(info>>8 < len(symbols), 'Actual linked SYMTAB index')
                self.relas.append(dict(section=self.sections[table['info']]['name'], offset=off,
                    type=info&255,symbol=symbols[info>>8],addend=addend,file_offset=table['offset']+at))
    def und(self): return {s['name'] for s in self.symbols if s['name'] and s['owner'] == 0}
    def allocations(self):
        rows = [s for s in self.sections if s['flags'] & 2 and s['size']]
        need(len(rows) == len({s['name'] for s in rows}), 'No duplicate allocated section names')
        return {s['name']:s for s in rows}

def role(s): return tuple(s[k] for k in ('name','section','value','size','info','other'))
def symbol_counter(e): return collections.Counter(role(s) for s in e.symbols)
def raw_relas(e, resolve=None):
    out=collections.Counter()
    for r in e.relas:
        s=r['symbol']
        if resolve is not None and s['owner']==0 and s['bind'] in (1,2) and s['name'] in resolve.symbol:
            candidate=resolve.symbol[s['name']]
            if candidate['owner']!=0: s=candidate
        out[(r['section'],r['offset'],r['type'],role(s),r['addend'])]+=1
    return out
def numeric(s, allocations, und):
    if s['owner']==0: return und.get(s['name'],0)
    if s['owner']==0xfff1: return s['value']
    return allocations[s['section']]['originalVA']+s['value']
def semantics(e, allocations, und):
    return collections.Counter((r['section'],r['offset'],r['type'],
        (numeric(r['symbol'],allocations,und)+r['addend'])&0xffffffff) for r in e.relas)
def section_fields(s):
    return tuple(s[k] for k in ('type','flags','address','size','alignment','entsize','data'))

def coverage_from_actual_LOADs(e,allocations,source):
    begin=0x8000;end=begin+len(source); selected=set()
    for item in allocations.values():
        if item['kind']=='RAM':continue
        a=item['originalVA'];b=a+item['bytes']
        need(begin<=a<=b<=end,'Allocation has an original source interval')
        interval=set(range(a,b));need(not selected&interval,'No source storage overlap');selected|=interval
    phoff=struct.unpack_from('<I',e.raw,28)[0];entsize,count=struct.unpack_from('<HH',e.raw,42)
    need(entsize==32 and phoff+count*32<=len(e.raw),'Complete actual ELF32 program headers')
    loads={}
    for i in range(count):
        typ,off,va,_,filesz,memsz,flags,align=struct.unpack_from('<8I',e.raw,phoff+i*32)
        if typ!=1:continue
        need(filesz<=memsz and off+filesz<=len(e.raw),'Actual LOAD file/memory bounds')
        for address in range(max(begin,va),min(end,va+filesz)):
            byte=e.raw[off+address-va]
            need(address not in loads or loads[address]==byte,'No conflicting file-backed LOAD values')
            loads[address]=byte
    gaps=[];pc=begin
    while pc<end:
        if pc in selected:pc+=1;continue
        start=pc
        while pc<end and pc not in selected:pc+=1
        backed=sum(a in loads for a in range(start,pc))
        gaps.append(dict(originalVA=start,end_exclusive=pc,bytes=pc-start,
            source_sha256=digest(source[start-begin:pc-begin]),file_backed_LOAD_bytes=backed,
            LOAD_mismatch_bytes=sum(a in loads and loads[a]!=source[a-begin]for a in range(start,pc)),
            uncovered_bytes=pc-start-backed))
    return dict(source_coverage_bytes=len(selected),unrepresented_bytes=len(source)-len(selected),
        file_backed_LOAD_padding_bytes=sum(x['file_backed_LOAD_bytes']for x in gaps),
        LOAD_padding_mismatch_bytes=sum(x['LOAD_mismatch_bytes']for x in gaps),
        uncovered_bytes=sum(x['uncovered_bytes']for x in gaps),gaps=gaps)

def expected_symbols(before, unit, plan):
    result=symbol_counter(before); globals_old={s['name'] for s in before.symbols if s['name'] and s['bind'] in (1,2)}
    additions=collections.Counter()
    for s in unit.symbols:
        if s['name'] in globals_old or role(s)==('', '0',0,0,0,0): continue
        t=role(s)
        if s['section']=='.riscv.attributes':
            need(t[2:]==(0,0,0,0),'Exact nonallocated attributes mapping normalization')
            t=(t[0],str(0xfff1),*t[2:])
        additions[t]+=1
    for s in plan['sections']:
        key=('',s['name'],0,0,3,0)
        need(additions[key] in (0,1),'At most one new SECTION symbol')
        additions[key]=1
    return result+additions

def audit_object(after,before,unit,plan,allocations,und):
    need(after.kind==before.kind==unit.kind==1,'Actual ET_REL integration')
    need(set(after.allocations())==set(allocations),'Exact storage union')
    for name in before.allocations():
        need(section_fields(after.byname[name])==section_fields(before.byname[name]),'Inherited raw allocation '+name)
    for s in plan['sections']:
        sec=after.byname[s['name']]
        need((sec['type'],sec['flags'],sec['size'],sec['alignment'])==(1,6,s['bytes'],2),'New actual code-only section')
        need(digest(sec['data'])==s['pre_relocation_sha256'],'Exact new relocation template')
    need(symbol_counter(after)==expected_symbols(before,unit,plan),'Exact raw symbol-role Counter')
    need(raw_relas(after)==raw_relas(before)+raw_relas(unit,before),'Exact raw S-role/signed-A RELA Counter')
    need(semantics(after,allocations,und)==semantics(before,allocations,und)+semantics(unit,allocations,und),'Complete semantic RELA Counter')
    need(after.und()==before.und() and len(after.und())==23,'All23 true UND retained')

def fixtures(folder,after,before,unit,plan,allocations,und,parent,context):
    folder.mkdir(exist_ok=True); tests=[]
    # Independent witness: replace an inherited direct S with null-symbol + numeric A.
    direct=next(r for r in after.relas if r['type']==17 and r['section'] in before.byname and r['symbol']['owner'] not in(0,0xfff1))
    target=(numeric(direct['symbol'],allocations,und)+direct['addend'])&0xffffffff
    need(target<0x80000000,'Countercase signed addend fits')
    duplicate=next(s for s in after.sections if s['name']=='.riscv.attributes')
    need(not any(s['owner']==duplicate['index'] for s in after.symbols),'Repurposed nonallocated attributes section has no symbols')
    destination=next(s for s in after.sections if s['flags']==6 and s['size'] and s['index']>duplicate['index'])
    cases=[]
    v=bytearray(after.raw);struct.pack_into('<Ii',v,direct['file_offset']+4,direct['type'],target)
    cases.append(('equivalent_numeric_target_null_symbol',bytes(v)))
    v=bytearray(after.raw);h=after.shoff+duplicate['index']*40
    struct.pack_into('<II',v,h,destination['name_offset'],1);struct.pack_into('<I',v,h+8,6)
    struct.pack_into('<II',v,h+16,destination['offset'],2);struct.pack_into('<I',v,h+32,2)
    cases.append(('duplicate_named_extra_allocation',bytes(v)))
    local=next(s for s in after.symbols if s['name'].startswith('.L') and s['bind']==0 and 0<s['owner']<0xff00)
    v=bytearray(after.raw);v[local['file_offset']+12]=(v[local['file_offset']+12]&15)|16
    struct.pack_into('<H',v,local['file_offset']+14,0xfff1)
    cases.append(('unplanned_global_ABS_local_promotion',bytes(v)))
    first=plan['sections'][0];v=bytearray(after.raw);v[after.byname[first['name']]['offset']]^=4
    cases.append(('new_RET_register_bits_changed',bytes(v)))
    oldcode=next(s for s in before.allocations().values() if s['flags']==6 and s['size']>4)
    v=bytearray(after.raw);v[after.byname[oldcode['name']]['offset']+1]^=8
    cases.append(('inherited_code_bit_changed',bytes(v)))
    for tag,data in cases:
        p=folder/(tag+'.elf-countercase');p.write_bytes(data);candidate=ELF(p)
        try:audit_object(candidate,before,unit,plan,allocations,und)
        except AssertionError as e: reason=str(e)
        else:raise AssertionError('Independent checker accepted '+tag)
        try:parent['integrated_gate'](parent['ELF'](p),**context)
        except AssertionError as e:parent_reason=str(e)
        else:raise AssertionError('Current parent gate accepted '+tag)
        row=dict(case=tag,path=str(p.relative_to(HERE)),bytes=len(data),sha256=sha(p),
            independent_rejected=True,reason=reason,parent_gate_rejected=True,parent_reason=parent_reason)
        if tag in ('equivalent_numeric_target_null_symbol','duplicate_named_extra_allocation'):
            # Explicitly reconstructed initial predicate sequence, omitting only
            # the two later repairs. This is not a preserved source preimage.
            old_candidate=parent['ELF'](p)
            parent['OLD']['gate'](old_candidate,plan,allowed_definitions=context['definitions'])
            need({s['name']for s in old_candidate.sections if s['flags']&2 and s['size']}==set(allocations),'Initial name-set allocation comparator')
            parent['inherited_gate'](context['before'],old_candidate,context['prior']['allocations'])
            parent['raw_role_gate'](context['before'],context['unit'],old_candidate,plan)
            need(parent['OLD']['relocation_semantics'](old_candidate,allocations,und)==context['semantics'],'Initial semantic comparator')
            need(parent['BASE']['und'](old_candidate)==parent['BASE']['und'](context['before']),'Initial UND comparator')
            parent['OLD']['fixed_table_check'](old_candidate,context['oldplan'],allocations,context['raw'])
            row['reconstructed_initial_integrated_predicates_accepted']=True
            row['not_a_whole_producer_bypass_claim']=True
        if tag=='equivalent_numeric_target_null_symbol':
            need(semantics(candidate,allocations,und)==semantics(after,allocations,und),'Reproduces S+A ambiguity')
            need(symbol_counter(candidate)==symbol_counter(after),'Countercase keeps every symbol role')
            need(all(section_fields(candidate.byname[n])==section_fields(after.byname[n]) for n in after.allocations()),'Countercase keeps every allocated byte')
            row.update(semantic_counter_equal=True,raw_symbol_counter_equal=True,allocated_bytes_equal=True,
                raw_rela_counter_equal=False,owner=direct['section'],offset=direct['offset'],numeric_target=target,
                initial_comparator='Reconstructed unguarded S+A-only comparator; no historical source snapshot claimed')
        if tag=='duplicate_named_extra_allocation':
            need({s['name'] for s in candidate.sections if s['flags']&2 and s['size']}==set(allocations),'Reproduces set-only allocation ambiguity')
            need(symbol_counter(candidate)==symbol_counter(after) and raw_relas(candidate)==raw_relas(after),'No symbol/RELA mutation in duplicate case')
            row.update(unique_name_set_equal=True,extra_allocation_records=1,raw_symbols_and_RELA_equal=True)
        tests.append(row)
    return tests

def main(receipt_path):
    need(not(HERE/'final-audit.json').exists(),'Sealed review is immutable')
    receipt_path=Path(receipt_path).resolve();r=read(receipt_path)
    need(r['passed'] and r['schema']=='ID2966-residual-entry-native-extension-v1','Actual final native receipt')
    parent=runpy.run_path(str(ROOT/'verify-residual-entry-extension.py'),run_name='read_definitions_only')
    baseline_path=Path(r['baseline_receipt']);prior=read(baseline_path)
    need(sha(baseline_path)==r['baseline_receipt_sha256'],'Exact actual656 receipt')
    plan_path=ROOT/'evidence/residual-entry-plan.json';plan=read(plan_path)
    oldplan_path=ROOT/'evidence/reachable-code-plan.json';oldplan=read(oldplan_path)
    guards={}
    def guard(p):
        p=Path(p).resolve();guards[str(p)]=dict(bytes=p.stat().st_size,sha256=sha(p));return p
    for p in [receipt_path,baseline_path,plan_path,oldplan_path,Path(__file__)]:guard(p)
    for name,h in r['source_files'].items():need(sha(guard(ROOT/name))==h,'Actual current source guard')
    for tool in ('clang.exe','ld.lld.exe'):guard(parent['BIN']/tool)
    firmware=next(p for p in [W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',W/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'] if p.is_file())
    need(sha(guard(firmware))==r['firmware_sha256']==parent['FIRMWARE_SHA'],'Hash-pinned original; values never printed')
    raw=firmware.read_bytes();allocations=r['allocations'];modes={}
    need(len(allocations)==660 and len(prior['allocations'])==656,'Actual allocation counts')
    need(len(plan['sections'])==4 and sum(s['bytes']for s in plan['sections'])==120 and len(plan['relocations'])==13,'Four120B/13RELA plan')
    need(len(plan['instructions'])==42 and sum(i['bytes']for i in plan['instructions'])==120,'All42 original instruction widths')
    for i in plan['instructions']:
        need(bytes.fromhex(i['raw_hex'])==raw[i['va']-0x8000:i['va']-0x8000+i['bytes']],'Actual admitted instruction bytes')
    for proof in plan['proofs']:
        sealpath=guard(HERE.parent/proof['scope']/proof['seal']);seal=read(sealpath)
        need(sha(sealpath)==proof['sha256'] and seal['passed'],'Actual completed independent source proof')
        for member in seal['members']:
            p=(sealpath.parent/member['path']).resolve()
            need(p.is_relative_to(HERE.parent.resolve()),'Proof stays in declared local proof root')
            need(guard(p).stat().st_size==member['bytes'] and sha(p)==member['sha256'],'Every source proof member')
    producer=HERE.parent/'native-producer';producer_seal=read(guard(producer/'final-audit.json'))
    need(producer_seal['passed'] and producer_seal['sealed'],'Completed standalone producer seal')
    for member in producer_seal['members']:
        p=(producer/member['path']).resolve();need(p.is_relative_to(producer.resolve()),'Bound standalone native member')
        need(guard(p).stat().st_size==member['bytes'] and sha(p)==member['sha256'],'Exact standalone producer member')
    standalone_path=guard(producer_seal['receipt']);standalone=read(standalone_path)
    need(sha(standalone_path)==producer_seal['receipt_sha256'] and standalone['passed'],'Exact completed standalone receipt')
    for mode in ('c','cpp'):
        row=r['modes'][mode];before=ELF(guard(prior['modes'][mode]['integrated_object']))
        after=ELF(guard(row['integrated_object']));folder=after.path.parent
        unit=ELF(guard(folder/'residual-entry.o'));bw=ELF(guard(before.path.parent/'ADDRESS-WITNESS-ONLY.elf'));witness=ELF(guard(folder/'ADDRESS-WITNESS-ONLY.elf'))
        need(sha(before.path)==prior['modes'][mode]['integrated_sha256']==parent['OLD_OBJECT_SHA'],'Pinned baseline actual object')
        need(sha(after.path)==row['integrated_sha256'] and sha(witness.path)==row['numeric_witness_sha256'],'Current actual objects bound to receipt')
        need(sha(unit.path)==standalone['modes'][mode]['object_sha256'],'Actual integrated unit equals independently sealed standalone producer')
        und={n:bw.symbol[n]['value']for n in before.und()}
        # A standalone reference may name a genuine already-defined baseline
        # object. Its numerical origin is not a newly unresolved provider.
        for name,entry in plan['expected_undefined_symbols'].items():
            if name in before.symbol and before.symbol[name]['owner']!=0:
                value=numeric(before.symbol[name],allocations,und)
                need(value==entry['originalVA'],'Existing definition agrees with planned origin')
            if name in und:need(und[name]==entry['originalVA'],'No canonical UND address change')
            und[name]=entry['originalVA']
        audit_object(after,before,unit,plan,allocations,und)
        planned=collections.Counter((x['section'],x['offset'],x['type_number'],
            (x['target_originalVA']+x['addend'])&0xffffffff)for x in plan['relocations'])
        need(semantics(unit,allocations,und)==planned,'All13 unit references match original plan independently')
        need(collections.Counter((x['section'],x['offset'],x['type'],x['symbol']['name'],x['addend'])for x in unit.relas)==
            collections.Counter((x['section'],x['offset'],x['type_number'],x['target'],x['addend'])for x in plan['relocations']),
            'Unit raw symbol names and signed addends match source ledger')
        need(len(before.relas)==8267 and len(unit.relas)==13 and len(after.relas)==8280,'Actual RELA counts')
        need(len(unit.allocations())==4 and unit.und()=={'__tsl9v4160_ram'},'Unit only existing RAM reference')
        defs=[s for s in unit.symbols if s['name']and s['bind']in(1,2)and s['owner']!=0]
        need(len(defs)==4 and all((s['type'],s['size'],s['bind'],s['other'],s['value'])==(0,0,1,0,0)for s in defs),'Four default GLOBAL NOTYPE0 own anchors')
        need(all(s['bind']==0 or (s['name'] and s['bind']==1 and
            (s in defs or (s['name']=='__tsl9v4160_ram' and s['owner']==0 and s['type']==0 and s['size']==0 and s['other']==0)))
            for s in unit.symbols),'No unnamed/global weak/ABS or hidden provider in unit')
        for name,s in allocations.items():
            sec=witness.byname[name];need((sec['address'],sec['size'])==(s['originalVA'],s['bytes']),'Actual original placement')
            if s['kind']!='RAM':
                start=s['originalVA']-0x8000
                need(sec['data']==raw[start:start+s['bytes']],'Actual admitted source final bytes')
            if name in prior['allocations']:need(sec['data']==bw.byname[name]['data'],'All inherited final bytes retained')
        table_rows=[]
        for t in oldplan['existing_original_VA_fixed_tables']:
            sec=witness.byname[t['section']];off=t['section_offset'];need(t['bytes']==68 and len(t['entries'])==17,'One17-ordinal fixed table')
            words=struct.unpack_from('<17I',sec['data'],off)
            need(list(words)==[x['original_u32']for x in t['entries']],'Every original fixed table word')
            need(not any(x['section']==t['section']and off<=x['offset']<off+68 for x in after.relas),'No symbolic fixed table rewrite')
            table_rows.append(dict(section=t['section'],originalVA=t['originalVA'],bytes=68,ordinals=17,sha256=digest(sec['data'][off:off+68])))
        old_p=parent['ELF'](before.path);unit_p=parent['ELF'](unit.path)
        definitions={s['name']for s in before.symbols if s['name']and s['owner']!=0 and s['bind']in(1,2)}|{s['name']for s in plan['defined_symbols']}
        context=dict(before=old_p,unit=unit_p,plan=plan,oldplan=oldplan,allocations=allocations,addresses=und,
            semantics=parent['OLD']['relocation_semantics'](old_p,allocations,und)+parent['OLD']['relocation_semantics'](unit_p,allocations,und),definitions=definitions,raw=raw,prior=prior)
        parent['integrated_gate'](parent['ELF'](after.path),**context)
        negatives=fixtures(HERE/'countercases',after,before,unit,plan,allocations,und,parent,context)if mode=='c'else[]
        for case in row['actual_countercases']:
            p=guard(case['path']);need(sha(p)==case['sha256'] and case['rejected'],'Actual parent countercase file')
            try:audit_object(ELF(p),before,unit,plan,allocations,und)
            except (AssertionError,KeyError):pass
            else:raise AssertionError('Independent checker accepted parent countercase '+case['case'])
        strict=folder/'strict-final-link.log';guard(strict)
        for name in ('compile-residual-entry.log','integrate-residual-entry.log','numeric-address-witness.log'):
            guard(folder/name)
        missing=set(__import__('re').findall(r'undefined symbol: (\w+)',strict.read_text(errors='replace')))
        need(missing==before.und() and not(folder/'strict-incomplete.elf').exists(),'Actual strict log rejects23 only; no output')
        cover=coverage_from_actual_LOADs(witness,allocations,raw)
        need(cover==row['coverage'] and cover['source_coverage_bytes']==76420 and cover['unrepresented_bytes']==380,'Programheader accounting readback')
        modes[mode]=dict(passed=True,baseline_sections=656,new_code_sections=4,new_code_bytes=120,new_RO_bytes=0,
            raw_symbol_records=len(after.symbols),old_raw_symbol_records=len(before.symbols),
            old_RELA=8267,new_RELA=13,all_RELA=8280,remaining_true_UND=sorted(after.und()),
            unit_sha256=sha(unit.path),integrated_sha256=sha(after.path),numeric_witness_sha256=sha(witness.path),
            fixed_tables=table_rows,actual_parent_countercases_rejected=len(row['actual_countercases']),independent_countercases=negatives,
            all_inherited_allocations_and_source_final_bytes_equal=True,all_raw_symbol_roles_and_raw_RELA_equal=True,
            coverage=cover,strict_link_rejected=True)
    need(modes['c']['integrated_sha256']==modes['cpp']['integrated_sha256'] and modes['c']['numeric_witness_sha256']==modes['cpp']['numeric_witness_sha256'],'Freshly read C/C++ identity')
    for p,v in guards.items():need(Path(p).stat().st_size==v['bytes'] and sha(p)==v['sha256'],'Final input readback '+p)
    result=dict(schema='independent-residual-native-integration-review-v1',passed=True,sealed=False,findings=[],blocking_findings=[],
        target_ready=False,finalnative_receipt=str(receipt_path),finalnative_receipt_sha256=sha(receipt_path),native_receipt_sha256=sha(receipt_path),
        reviewer_scope='Actual local C/C++ ET_REL/ELF inspection, no compiler/linker/native producer run by reviewer',
        checker_development=[dict(initial_failure='Complete semantic RELA Counter',artifact_mismatch=False,
            cause='Reviewer initially supplied only23 canonical UND numeric origins, omitting unit-only __tsl9v4160_ram which is genuinely defined by the baseline',
            correction='Derive the already-defined RAM origin from the actual baseline symbol and require equality to the plan; no artifact or parent source changed'),
            dict(initial_failure='Repurposed .comment has no symbols',artifact_mismatch=False,
            cause='Reviewer attempted to use .comment for the duplicate-section fixture, but actual ELF retains mapping symbols there',
            correction='Use the actual symbol-free nonallocated .riscv.attributes section for this synthetic malformed fixture; all original symbols and RELA remain equal')],
        resolved_findings=['S+A-only comparator loses raw S-role/signed-A identity; current raw Counter rejects actual equivalent mutation',
            'Set-only allocation names collapse duplicate storage; current unique-record gate rejects actual duplicate-section mutation'],
        limitations=['NOTYPE0 labels do not prove original C ABI or resident callback consumption',
            'Numeric-address ELF uses23 unresolved addresses and is not resident implementation or flashable firmware',
            'Coverage is a source-byte account, not function completion; unrepresented380 bytes remain',
            'No original/rebuilt target execution, emulation, hardware, network, destination operations, BIN or OTA verification'],
        modes=modes,inputs=guards)
    (HERE/'review.json').write_bytes(enc(result))
    print(json.dumps(dict(passed=True,receipt_sha256=result['finalnative_receipt_sha256'],modes=2,old_allocations=656,new_code_bytes=120,RELA=8280,UND=23,guards=len(guards),target_ready=False)))

def sealed_readback():
    audit=read(HERE/'final-audit.json');review=read(HERE/'review.json')
    need(audit['passed'] and audit['sealed'] and not audit['target_ready'],'Actual sealed review')
    need(audit['finalnative_receipt_sha256']==review['native_receipt_sha256'],'Exact final native receipt identity')
    for member in audit['members']:
        p=(HERE/member['path']).resolve();need(p.is_relative_to(HERE),'Member remains in own package')
        need(p.stat().st_size==member['bytes'] and sha(p)==member['sha256'],'Actual sealed member '+member['path'])
    for p,row in review['inputs'].items():
        need(Path(p).stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Actual preserved input '+p)
    need(sha(review['finalnative_receipt'])==audit['finalnative_receipt_sha256'],'Actual final receipt readback')
    print(json.dumps(dict(passed=True,readonly=True,sealed=True,members=len(audit['members']),
        input_guards=len(review['inputs']),final_audit_sha256=sha(HERE/'final-audit.json'),target_ready=False)))

if __name__=='__main__':
    ap=argparse.ArgumentParser();g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--receipt',type=Path);g.add_argument('--check',action='store_true');a=ap.parse_args()
    sealed_readback()if a.check else main(a.receipt)
