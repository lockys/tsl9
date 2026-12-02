"""Independent host-only review of retained ID2966 extension artifacts.

No imports from producer/verifiers, compiler, subprocess, target execution,
emulation, network or original-data extraction. Run only after a successful
receipt is explicitly handed off. Writes metadata solely beside this checker.
"""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import re
import struct

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
FW_SHA = "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
FW_REL = "exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
BASE = 0x8000
SHN_ABS = 0xFFF1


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

    def review_extension(self,path,receipt,prior_path,prior_receipt):
        spec_path,spec=self.spec_for(receipt)
        allocations=receipt['allocations'];new=receipt['new_providers']
        plans=[];unknown={};expected_new=Counter();new_sections={};module_ledger=[];section_module={}
        for module in spec['modules']:
            pp=self.project/module['plan'];plan=self.json(pp)
            need(sha(self.read(pp))==module['plan_sha256'] and plan['source_firmware_sha256']==FW_SHA,"Reviewed-module-plan-pin")
            for key,digest_key in (('source','source_sha256'),('header','header_sha256'),('cfg_evidence','cfg_sha256')):
                need(sha(self.read(self.project/module[key]))==module[digest_key],'Explicit-module-source-header-CFG-pin')
            cfg=self.json(self.project/module['cfg_evidence'])
            need(plan['CFG_review_sha256']==module['cfg_sha256'],'Plan-to-independent-CFG-pin')
            if 'graphs' in cfg:
                cfg_ranges=[(g['captured_extent']['original_va'],g['captured_extent']['bytes'],g['captured_extent']['sha256']) for g in cfg['graphs']]
                need(all(g['unvisited_bytes_within_extent']==0 and g['reachable_bytes']==g['captured_extent']['bytes'] for g in cfg['graphs']),'Core-finite-CFG-byte-coverage')
            else:
                need(cfg.get('source_sha256')==FW_SHA and all(g['local_CFG_bounded_without_budget_cutoff'] and not g['budget_or_decode_limits'] for g in cfg['overview']),'Init-bounded-CFG-no-cutoff')
                cfg_ranges=[(r['start'],r['bytes'],r['sha256']) for g in cfg['overview'] for r in g['reachable_ranges']]
            need(Counter(cfg_ranges)==Counter((s['originalVA'],s['bytes'],s['sha256']) for s in plan['sections']),'Exact-CFG-to-physical-plan-ranges')
            module_ledger.append(dict(name=module['name'],plan=str(pp),plan_sha256=module['plan_sha256'],cfg_sha256=module['cfg_sha256'],
                                      bounded_original_ranges=len(cfg_ranges),code_bytes=sum(s['bytes'] for s in plan['sections']),relocations=len(plan['relocations']),
                                      callee_return_assumption_is_not_ABI_proof=True))
            plans.append((module,plan));new_sections.update({x['name']:x for x in plan['sections']})
            section_module.update({x['name']:module['name'] for x in plan['sections']})
            for name,row in plan['expected_undefined_symbols'].items():
                need(name not in unknown or unknown[name]['originalVA']==row['originalVA'],"Consistent-new-address-role")
                unknown[name]=row
            for r in plan['relocations']:
                expected_new[(r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])]+=1
        need(set(new)==set(spec['required_providers']),"Exact-new-provider-set")
        expected_remaining=spec['expected_undefined_symbols'];addresses=dict(expected_remaining)
        addresses.update({name:row['originalVA'] for name,row in unknown.items()})
        # Prior unresolved symbols may now resolve to genuine new providers.
        for name,row in new.items(): addresses[name]=row['originalVA']
        for mode in ('c','cpp'):
            oldmode=prior_receipt['modes'][mode]
            oldw=self.elf(prior_path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            for name in oldmode['undefined_symbols']:addresses[name]=oldw.symbol(name)['value']
        modes={};pairs=[];directs=[];resolution_ledger=[];all_calls=[];all_returns=[];all_other_jumps=[];all_mrets=[]
        for mode in ('c','cpp'):
            meta=receipt['modes'][mode];folder=path.parent/mode
            merged=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf')
            prior=self.elf(prior_receipt['modes'][mode]['integrated_object'])
            need(sha(merged.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],"Actual-extension-artifact-pin")
            need(sha(prior.raw)==prior_receipt['modes'][mode]['integrated_sha256'],"Actual-prior-artifact-pin")
            need(merged.und()==set(expected_remaining) and meta['undefined_symbols']==sorted(expected_remaining),"Exact-true-UND-frontier")
            need(len(meta['RAM_views'])==spec['expected_RAM_view_count'],'Explicit-RAM-view-count')
            intervals=self.allocations(merged,allocations)
            self.allocations(witness,allocations,True)
            provider_rows=self.providers(merged,new,allocations)
            self.providers(witness,new,allocations,True)
            ram=self.ram(merged,meta['RAM_views'],allocations)
            self.ram(witness,meta['RAM_views'],allocations,True)
            before=self.canonical(prior,allocations,addresses);after=self.canonical(merged,allocations,addresses)
            need(not(before-after),"All-prior-semantic-RELA-multiset-retained")
            need(after-before==expected_new,"Exact-new-RELA-multiset-only")
            need(sum(after.values())==meta['relocations'],"Actual-total-RELA-count")
            old_sections={s['name']:s for s in prior.sections if s['flags']&2 and s['size']}
            for name,s in old_sections.items():
                now=merged.bysection[name]
                need((s['type'],s['size'],s['flags'],s['data'])==(now['type'],now['size'],now['flags'],now['data']),"Old-allocated-storage-unchanged")
            def allocated_local_multiset(elf):
                return Counter((elf.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['binding'],s['other'])
                               for s in elf.symbols if s['name'] and s['binding']==0 and s['index'] not in (0,SHN_ABS)
                               and elf.sections[s['index']]['flags']&2)
            # Mapping/local names such as $d.0 are legitimately reused across
            # source objects. Preserve their section/offset multiset, not a
            # name dictionary; global implementation names remain unique.
            prior_locals=allocated_local_multiset(prior);current_locals=allocated_local_multiset(merged)
            need(not(prior_locals-current_locals),'Every-prior-allocated-local-view-multiset-preserved')
            old_provider_count=0
            for s in prior.symbols:
                if not s['name'] or s['binding']==0 or s['index'] in (0,SHN_ABS) or not(prior.sections[s['index']]['flags']&2):continue
                now=merged.symbol(s['name']);old_section=prior.sections[s['index']]['name']
                need(now['index']==merged.bysection[old_section]['index'] and (now['value'],now['size'],now['type'])==(s['value'],s['size'],s['type']),"Every-prior-real-provider-and-view-preserved")
                old_provider_count+=1
            strict=folder/'strict-incomplete.elf';log=self.read(folder/'strict-final-link.log')
            need(not strict.exists() and set(re.findall(rb'undefined symbol: (\w+)',log))=={n.encode() for n in expected_remaining},"Exact-strict-error-frontier-no-ELF")
            error_lines=re.findall(rb'^.*error: (.+)$',log,re.M)
            need(bool(error_lines) and all(e.startswith(b'undefined symbol: ') for e in error_lines),'Strict-failure-has-no-unrelated-error-class')
            strict_commands=[c for c in meta['commands'] if any(str(a).endswith('strict-incomplete.elf') for a in c['argv'])]
            need(len(strict_commands)==1 and strict_commands[0]['exit']!=0 and strict_commands[0]['log_sha256']==sha(log),"Actual-strict-failure-command-log")
            for name,address in expected_remaining.items():
                sym=witness.symbol(name)
                need(sym['index']==SHN_ABS and sym['value']==address,"Witness-only-numeric-UND-binding")
            bad=self.elf(folder/'COUNTERCASE-ABS-provider.o');chosen=sorted(new)[0];sym=merged.symbol(chosen)
            expected=bytearray(merged.raw);struct.pack_into('<H',expected,sym['record_offset']+14,SHN_ABS)
            need(bad.raw==expected and bad.symbol(chosen)['index']==SHN_ABS,"Actual-countercase-only-provider-SHN-mutated")
            rejected=False
            try:self.providers(bad,new,allocations)
            except ValueError:rejected=True
            need(rejected and meta['ABS_provider_countercase_rejected'],"Actual-ABS-provider-countercase-rejected")
            relby={}
            for r in merged.relocations:relby.setdefault((r['section'],r['offset']),[]).append(r)
            mode_pairs=[];mode_directs=[];auipc_sites=set()
            for name,row in new_sections.items():
                if row['kind']!='code':continue
                body=merged.bysection[name]['data'];offset=0
                while offset<len(body):
                    half=int.from_bytes(body[offset:offset+2],'little');width=4 if half&3==3 else 2
                    need(offset+width<=len(body),"No-truncated-selected-instruction")
                    word=int.from_bytes(body[offset:offset+width],'little');pc=row['originalVA']+offset
                    if width==4 and word&0x7F==0x17:
                        auipc_sites.add(pc)
                        need(any(r['type']==23 for r in relby.get((name,offset),[])),'Every-original-AUIPC-has-HI20-role')
                    target=direct(pc,width,word)
                    if target:
                        rs=relby.get((name,offset),[])
                        need(any((r['type'],self.normalize(merged,r,allocations,addresses))==target for r in rs),"Actual-original-direct-target-RELA")
                        mode_directs.append(dict(pc=pc,width=width,relocation_type=target[0],original_target=target[1]))
                    offset+=width
                for r in merged.relocations:
                    if r['section']!=name or r['type'] not in (24,25):continue
                    highpc=self.normalize(merged,r,allocations,addresses);highoff=highpc-row['originalVA']
                    need(0<=highoff<=len(body)-4,"PCREL-low-anchor-in-same-real-section")
                    highs=[h for h in relby.get((name,highoff),[]) if h['type']==23]
                    need(len(highs)==1,"One-actual-PCREL-HI20-pair")
                    high=highs[0];hw=int.from_bytes(body[highoff:highoff+4],'little');lw=int.from_bytes(body[r['offset']:r['offset']+4],'little')
                    need(hw&0x7F==0x17 and ((hw>>7)&31)==((lw>>15)&31),"Original-AUIPC-register-pair")
                    lo=signed(lw>>20,12) if r['type']==24 else signed(((lw>>25)<<5)|((lw>>7)&31),12)
                    original=(highpc+signed(hw&0xFFFFF000,32)+lo)&0xFFFFFFFF
                    expected_target=self.normalize(merged,high,allocations,addresses)&0xFFFFFFFF
                    need(original==expected_target,"Original-PCREL-raw-bits-target")
                    hs=high['symbol'];role=unknown.get(hs['name'],{}).get('role','local-or-existing-provider/address')
                    mode_pairs.append(dict(highPC=highpc,lowPC=row['originalVA']+r['offset'],raw_high=f'{hw:08x}',raw_low=f'{lw:08x}',original_target=original,target_symbol=hs['name'],role=role,
                                           target_class='UND numeric role only' if hs['index']==0 else 'real allocated symbol/view',runtime_pointer_value_or_callability_proved=False))
            need({p['highPC'] for p in mode_pairs}==auipc_sites,'Every-selected-AUIPC-pair-covered')
            calls=[];returns=[];other_jumps=[];mrets=[]
            for name,row in allocations.items():
                if row['kind']!='code':continue
                body=merged.bysection[name]['data'];offset=0
                while offset<len(body):
                    half=int.from_bytes(body[offset:offset+2],'little');width=4 if half&3==3 else 2
                    need(offset+width<=len(body),'All-code-instruction-boundary')
                    word=int.from_bytes(body[offset:offset+width],'little');pc=row['originalVA']+offset
                    transfer=indirect(pc,width,word)
                    if transfer:
                        transfer.update(section=name,origin=section_module.get(name,'baseline'),runtime_target_value_body_ABI_unknown=True)
                        if transfer['kind']=='indirect-call':calls.append(transfer)
                        elif transfer['kind']=='return-via-ra':returns.append(transfer)
                        else:other_jumps.append(transfer)
                    if width==4 and word==0x30200073:mrets.append(pc)
                    offset+=width
            need(not other_jumps,'No-unclassified-non-RET-indirect-jump-in-captured-code')
            current_roles=[]
            for name,row in sorted(unknown.items()):
                symbol=merged.symbol(name)
                if symbol['index']==0:
                    need(name in expected_remaining,'Every-unresolved-materialized-role-retained')
                    resolution='true UND; no provider'
                else:
                    need(symbol['index']!=SHN_ABS,'No-ABS-shortcut-for-resolved-address-role')
                    if name in meta['RAM_views']:
                        need(symbol['type']==0 and symbol['size']==0,'RAM-carrier-address-only-role')
                        resolution='existing NOBITS RAM address view; no initial value/type/access-extent proof'
                    elif symbol['type']==2:
                        resolution='real section-backed FUNC; body bytes only, ABI/behavior unproved'
                    else:resolution='real allocated symbol/address view; no runtime-value proof'
                current_roles.append(dict(name=name,**row,resolution=resolution,symbol_type=symbol['type'],symbol_section_index=symbol['index'],materialized_address_is_not_runtime_value=True))
            if mode=='c':pairs=mode_pairs;directs=mode_directs
            else:need(mode_pairs==pairs and mode_directs==directs,"C-CPP-static-reference-ledger-equal")
            if mode=='c':resolution_ledger=current_roles;all_calls=calls;all_returns=returns;all_other_jumps=other_jumps;all_mrets=mrets
            else:need((current_roles,calls,returns,other_jumps,mrets)==(resolution_ledger,all_calls,all_returns,all_other_jumps,all_mrets),'C-CPP-address-and-indirect-role-ledgers-equal')
            defined_abs=[dict(name=s['name'],value=s['value'],size=s['size'],type=s['type']) for s in merged.symbols if s['name'] and s['index']==SHN_ABS]
            literal_addresses={'__tsl9v4160_sp_address':0x20010000,'__tsl9v4160_ram0_address':0x20000000,
                               '__tsl9v4160_ram4_address':0x20000004,'__tsl9v4160_ram8_address':0x20000008}
            actual_abs_globals={s['name']:s for s in merged.symbols if s['name'] and s['binding'] and s['index']==SHN_ABS}
            need(set(actual_abs_globals)==set(literal_addresses),'Only-four-baseline-ABS-address-literals')
            for name,value in literal_addresses.items():
                sym=merged.symbol(name);old=prior.symbol(name)
                need((sym['type'],sym['size'],sym['value'])==(0,0,value)
                     and (old['index'],old['type'],old['size'],old['value'])==(SHN_ABS,0,0,value),'Baseline-literal-address-unchanged-not-provider')
            duplicates=sum(count-1 for count in Counter((r['section'],r['offset']) for r in prior.relocations).values())
            modes[mode]=dict(integrated_sha256=sha(merged.raw),witness_sha256=sha(witness.raw),countercase_sha256=sha(bad.raw),
                relocations=len(merged.relocations),old_relocations=len(prior.relocations),new_relocations=sum(expected_new.values()),
                prior_same_site_extra_relocations=duplicates,semantic_relocation_multiset_preserved=True,
                old_allocated_sections_preserved=len(old_sections),old_global_provider_views_preserved=old_provider_count,
                old_local_allocated_symbol_views_preserved=sum(prior_locals.values()),old_local_view_identity='section/name/offset/size/type/binding/other multiset',
                allocation_sections=len(allocations),new_providers=provider_rows,RAM_views=ram,strict_no_ELF=True,
                strict_log_sha256=sha(log),strict_error_records=len(error_lines),actual_ABS_countercase_rejected=True,
                ABS_countercase_chosen_provider=chosen,defined_ABS_symbols=defined_abs,
                unchanged_ABS_literal_addresses=literal_addresses,ABS_literals_are_not_storage_value_or_function_providers=True)
        need(modes['c']['integrated_sha256']==modes['cpp']['integrated_sha256'] and modes['c']['witness_sha256']==modes['cpp']['witness_sha256'],"Actual-C-CPP-byte-equality")
        counts=dict(code_bytes=sum(r['bytes'] for r in allocations.values() if r['kind']=='code'),RO_bytes=sum(r['bytes'] for r in allocations.values() if r['kind'] not in ('code','RAM')),allocation_sections=len(allocations),relocations=modes['c']['relocations'],
                    file_backed_sections=len(intervals),allocated_file_bytes=sum(x['end']-x['start'] for x in intervals),RAM_NOBITS_bytes=35160)
        need(all(counts[k]==v for k,v in spec['expected_counts'].items()),"Independent-exact-stage-counts")
        frontier=[]
        for name in sorted(expected_remaining):
            role=unknown.get(name,{}).get('role','retained prior UND')
            category=('resident_ROM_entry' if name=='__tsl9v4160_rom_entry' else 'materialized_code_entry' if role.startswith('materialized_code_entry')
                      else 'opaque_materialized_Flash_address' if role.startswith('materialized_address') else 'direct_code_target' if role.startswith('unimplemented_direct') else None)
            need(category is not None,'Every-frontier-role-explicitly-classified')
            frontier.append(dict(name=name,originalVA=expected_remaining[name],role=role,category=category))
        frontier_counts=Counter(x['category'] for x in frontier)
        need(len({x['originalVA'] for x in frontier})==len(frontier),'Every-current-frontier-numeric-address-distinct')
        need(frontier_counts==Counter(direct_code_target=68,materialized_code_entry=2,opaque_materialized_Flash_address=8,resident_ROM_entry=1),'Exact-reviewed-79-role-frontier')
        need(Counter(x['origin'] for x in all_calls)==Counter(baseline=6,**{'core-flow':4,'initialization':38}),'Exact-48-captured-indirect-callsite-roles')
        return dict(receipt=str(path),receipt_sha256=sha(self.read(path)),spec=str(spec_path),extension_name=receipt['extension_name'],counts=counts,
                    modes=modes,undefined_symbols=frontier,undefined_role_counts=dict(frontier_counts),undefined_addresses_all_distinct=True,
                    new_address_role_ledger=resolution_ledger,module_CFG_evidence=module_ledger,
                    original_interval_ledger=intervals,new_PC_relative_pairs=pairs,new_direct_control_transfers=directs,
                    all_captured_indirect_calls=all_calls,all_captured_ra_returns=all_returns,all_captured_non_return_indirect_jumps=all_other_jumps,
                    all_captured_mret_sites=all_mrets,
                    target_ready=False,all_runtime_pointer_targets_proved=False,IRQ_ABI_proved=False,ROM_executable_provider_proved=False)

    def run(self,receipt):
        self.read(Path(__file__).resolve())
        self.chain(receipt)
        results=[]
        for index,(path,row) in enumerate(self.stages):
            if row['schema']!='ID2966-native-extension-v1':continue
            need(index>0,"Extension-has-retained-baseline")
            results.append(self.review_extension(path,row,*self.stages[index-1]))
        need(results,"Successful-native-extension-required")
        documents=[]
        for rel in ['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/CORE-FLOW.md',
                    'apk-analysis/tsl9-v4160-core-flow-2026-10-20/README.md','apk-analysis/tsl9-v4160-core-flow-2026-10-20/REPLAY-NOTES.md']:
            path=self.workspace/rel;data=self.read(path)
            documents.append(dict(path=rel,bytes=len(data),sha256=sha(data)))
        return dict(schema='ID2966-independent-core-init-integration-review-v1',passed=True,blocking_findings=[],firmware_sha256=FW_SHA,
                    receipt=str(Path(receipt).resolve()),receipt_sha256=sha(self.read(receipt)),
                    stages=results,reviewed_document_hashes={x['path']:x['sha256'] for x in documents},reviewed_frozen_documents=documents,
                    source_and_artifact_inputs=sorted(self.inputs.values(),key=lambda x:x['path']),
                    limits=['Finite static native-storage and relocation review only; numeric witness is not firmware.',
                            'Exact UND list is a local integration frontier, not complete application/ROM/IRQ closure.',
                            'RAM address views establish no runtime contents, typed fields, lifetime or physical RAM identity.',
                            'Indirect pointer values, ROM body/ABI/callability, reset/IRQ contracts, hardware and OTA remain unproved.'],
                    producer_executed=False,compiler_or_linker_executed=False,target_execution=False,emulation=False,network=False,D_mutated=False,target_ready=False,native_bin=False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--receipt',type=Path,required=True)
    parser.add_argument('--workspace',type=Path,default=WORKSPACE)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args();need(args.workspace.is_absolute() and args.workspace.is_dir(),'Explicit-existing-workspace')
    need(not args.write or not(HERE/'final-audit.json').exists(),'Sealed-review-is-read-only')
    report=Review(args.workspace.resolve()).run(args.receipt)
    data=(json.dumps(report,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
    target=HERE/'review.json'
    if args.write:target.write_bytes(data)
    else:need(target.read_bytes()==data,'Read-only-review-byte-exact-replay')
    if (HERE/'final-audit.json').exists():
        seal=json.loads((HERE/'final-audit.json').read_bytes())
        need(seal['passed'] and seal['sealed'] and not seal['target_ready'],'Independent-seal-state')
        need({p.name for p in HERE.iterdir() if p.is_file()}=={m['path'] for m in seal['members']}|{'final-audit.json'},'Independent-seal-member-set')
        for member in seal['members']:
            body=(HERE/member['path']).read_bytes()
            need(len(body)==member['bytes'] and sha(body)==member['sha256'],'Independent-seal-member-hash')
    print(json.dumps(dict(passed=True,review_sha256=sha(data),stages=[dict(name=s['extension_name'],**s['counts'],remaining_undefined=len(s['undefined_symbols'])) for s in report['stages']],target_ready=False,native_bin=False)))


if __name__=='__main__':
    try:main()
    except Exception as error:
        print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error) if type(error) is ValueError else 'host-metadata-review-failed')))
        raise SystemExit(1)
