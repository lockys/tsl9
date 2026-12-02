#!/usr/bin/env python3
"""Offline selected-link observation; output is not a firmware image."""
import hashlib, json, os, struct, subprocess, sys, tempfile, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LD = CLANG.with_name('ld.lld.exe')
PINS = {
 ROOT/'experiments/v4160-105c4-six-section-published-split/probe.py':'371c12741271bd1998bfb7ef65c5088951e8e938f657790b8f74427459cd7d1a',
 ROOT/'experiments/v4160-105c4-split-build-turn/check.py':'15d8247b40bef79a0c526fdcfdd559ef5f5e89c06999ad9992878c5a20b84428',
 ROOT/'experiments/v4160-105c4-addrsig-remap-next/probe.py':'2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529',
 ROOT/'experiments/v4160-105c4-formal-leaf-addrsig-matrix-next/matrix.py':'8b5dad6b23c3c4b8f3f173f66ba2b2427eaf9eb92fcddef7daea2308d5897a9d',
 ROOT/'experiments/v4160-105c4-owner-delta-diagnostic-next/result.json':'efa28553bdca2a5726d765a502840884751e71d1b0912b1c84371039290500df',
 ROOT/'experiments/v4160-105c4-owner-delta-diagnostic-next/split.c':'50543e7dc6cbcc91ecc726e3207fe43da2fc1fd777012866d0c662dddff51eeb',
 ROOT/'experiments/v4160-105c4-formal-transform-proof/leaf.c':'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead',
 ROOT/'src/native/receive/feature_state_records.c':'19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
 ROOT/'src/native/receive/feature_callback.c':'6de8a0bd3b39b9f9d5fd420fd924ed742b30658c015b1d2644260bca14a695f5',
 ROOT/'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py':'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
 ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 CLANG:'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
 LD:'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
NAME='tsl9_feature_state_records_provider_105c4'
def need(v, message):
    if not v: raise ValueError(message)
def sha(b): return hashlib.sha256(b).hexdigest()
def module(path, data):
    m=types.ModuleType(path.stem); m.__file__=str(path); exec(compile(data,str(path),'exec'),m.__dict__); return m
def run():
    d=Path(tempfile.mkdtemp(prefix='run-',dir=HERE)); report={'status':'INCOMPLETE_FAIL_CLOSED','selected_checks_passed':False,'commands':[], 'inputs':{}, 'cases':{}}
    try:
        probe_bytes=Path(__file__).read_bytes()
        report['probe_sha256']=sha(probe_bytes)
        raw={}
        for p,h in PINS.items():
            need(p.is_file(),'missing dependency: '+str(p)); b=p.read_bytes(); need(sha(b)==h,'pin mismatch: '+str(p)); raw[p]=b
        report['inputs']={str(p):sha(b) for p,b in raw.items()}
        find=lambda suffix: next(p for p in raw if str(p).replace('\\','/').endswith(suffix))
        link=module(find('six-section-published-split/probe.py'),raw[find('six-section-published-split/probe.py')])
        parser=module(find('addrsig-remap-next/probe.py'),raw[find('addrsig-remap-next/probe.py')])
        matrix=module(find('formal-leaf-addrsig-matrix-next/matrix.py'),raw[find('formal-leaf-addrsig-matrix-next/matrix.py')])
        elf=module(find('compiler-review/elf32.py'),raw[find('compiler-review/elf32.py')])
        link.SECTIONS=list(link.SECTIONS)+[('neighbor',0x105d0,6,'.text.tsl9_feature_state_records_provider_105d0'), ('neighbor_branch',0x105e8,4,'.text.tsl9_feature_state_records_block_105e8'), ('neighbor_return',0x105e4,4,'.text.tsl9_feature_state_records_block_105e4')]
        flags=matrix.profiles(raw[find('owner-delta-diagnostic-next/result.json')])['c']
        report['flags_provenance']='historical pinned owner-delta C receipt; not verified against formal manifest'
        helper=module(find('split-build-turn/check.py'),raw[find('split-build-turn/check.py')])
        owner=raw[find('receive/feature_state_records.c')]
        projected=helper.transform(owner,owner)
        old=b'extern "C"\n#endif\nextern uint32_t'; new=b'extern "C"\n#else\nextern\n#endif\nuint32_t'
        need(projected.count(old)==1,'linkage adjustment not unique')
        projected=projected.replace(old,new,1)
        need(projected==raw[find('owner-delta-diagnostic-next/split.c')],'split exact derivation mismatch')
        report['split_derivation']={'transformation':'pinned helper plus unique diagnostic linkage adjustment','sha256':sha(projected)}
        leaf=raw[find('formal-transform-proof/leaf.c')]; variants=matrix.variants(leaf)
        sources={'original':raw[find('receive/feature_state_records.c')], 'split':raw[find('owner-delta-diagnostic-next/split.c')], 'callback':raw[find('receive/feature_callback.c')], 'used':variants['used'], 'no_used':leaf, 'wrong':variants['mutant'].replace(b'uint32_t tsl9_feature',b'__attribute__((used)) uint32_t tsl9_feature',1)}
        image=raw[find('ID-2966-V4.1.60-decoded.bin')]; need(len(image)==76800,'reference length')
        env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}; env.update(TEMP=str(d),TMP=str(d),TMPDIR=str(d))
        def command(args, tag):
            p=subprocess.run([str(x) for x in args],cwd=d,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
            report['commands'].append({'tag':tag,'argv':[str(x) for x in args], 'exit':p.returncode,'stdout':p.stdout.decode('utf8','replace'),'stderr':p.stderr.decode('utf8','replace')})
            return p
        parsed={}
        for name,source in sources.items():
            src=d/(name+'.c'); obj=d/(name+'.o'); dep=d/(name+'.d'); src.write_bytes(source)
            p=command([CLANG,*flags,'-MD','-MF',dep,'-MT','unit.o','-c',src,'-o',obj],'compile-'+name)
            need(p.returncode==0 and obj.is_file() and dep.is_file(),'compile failed: '+name)
            need(src.read_bytes()==source,'source changed: '+name)
            o=parser.inspect(obj.read_bytes()); parsed[name]=o; sig=o['addrsig']; need(sig['link']==o['symtab_index'],'addrsig sh_link '+name)
            entries=[o['symbols'][e['index']] for e in sig['entries']]
            report['cases'][name]={'source_sha256':sha(source),'object_sha256':sha(obj.read_bytes()),'depfile_sha256':sha(dep.read_bytes()),'addrsig_link':sig['link'],'symtab_index':o['symtab_index'],'addrsig':entries}
        def has_target(name): return [s['name'] for s in report['cases'][name]['addrsig']].count(NAME)
        need(has_target('original')==1 and has_target('split')==0 and has_target('used')==1 and has_target('no_used')==0,'used/no-used addrsig control')
        def names(*units): return sorted(s['name'] for unit in units for s in report['cases'][unit]['addrsig'])
        need(names('original')==names('split','used'), 'input addrsig identity mismatch')
        need(names('original')!=names('split','no_used'), 'no-used addrsig control accepted')
        report['input_addrsig_identity']={'comparison':'original names versus split plus used names, multiplicities preserved, each resolved using its own sh_link', 'count':len(names('original'))}
        # This scope is deliberately limited to selected input sections, including the leaf.
        owners={row[3]:row[2] for row in link.SECTIONS}
        expected=list(link.EXPECTED_RELOCATIONS)+[
            (link.SECTIONS[6][3],4,44,'tsl9_feature_state_records_block_105e8',0),
            (link.SECTIONS[7][3],2,45,'tsl9_feature_state_records_block_105e4',0)]
        widths={17:4,23:4,24:4,44:2,45:2}
        # Whitelist the section encodings understood for these compiler objects;
        # unknown sh_type is rejected regardless of sh_info (whose meaning varies).
        allowed_types={0,1,2,3,4,8,9,0x70000003,0x6fff4c03}
        def inventory(units):
            found=[]
            for unit in units:
                o=parsed[unit]
                for sec in o['sections']:
                    need(sec['type'] in allowed_types,'unsupported section type')
                for relsec in o['relocations']:
                    sec=o['sections'][relsec['target']]; name=sec['name']
                    if name not in owners: continue
                    for r in relsec['entries']:
                        need(relsec['type']==4 and r['type'] in widths,'unknown selected relocation')
                        need(r['offset']+widths[r['type']]<=sec['size'],'selected relocation bounds')
                        sym=o['symbols'][r['symbol_index']]
                        found.append((name,r['offset'],r['type'],sym['name'],r['addend']))
            for name in owners:
                intervals=sorted((r[1],r[1]+widths[r[2]]) for r in found if r[0]==name)
                need(all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:])), 'overlapping selected relocations')
            need(sorted(found)==sorted(expected),'selected relocation inventory mismatch')
            return sorted(found)
        report['selected_input_relocations']={case:inventory(units) for case,units in [('original',['original','callback']),('split',['split','callback','used'])]}
        report['input_section_headers']={unit:[{k:s[k] for k in ('index','name','type','link','info')} for s in parsed[unit]['sections']] for unit in ('original','split','callback','used')}
        report['allowed_section_types']=sorted(allowed_types)
        layout=d/'layout.ld'; layout.write_text(link.linker_script(False),encoding='ascii')
        common=[LD,'--no-undefined','--no-relax','--gc-sections','--fatal-warnings','-T',layout,'-e','tsl9_feature_external_10944']
        for case,objs in [('original',['original','callback']),('split',['split','callback','used']),('no_used',['split','callback','no_used']),('wrong',['split','callback','wrong']),('missing',['split','callback'])]:
            output=d/(case+'.elf'); p=command([*common,*[d/(x+'.o') for x in objs],'-o',output],'link-'+case)
            if case=='missing':
                need(p.returncode!=0 and b'undefined symbol' in p.stderr and NAME.encode() in p.stderr,'missing leaf not rejected'); continue
            need(p.returncode==0 and output.is_file(),'link failed: '+case)
            if case=='wrong':
                try: link.selected(elf.ELF(output),image)
                except ValueError as e: need(str(e)=='BIN mismatch target','wrong leaf rejected unexpectedly: '+str(e))
                else: raise ValueError('wrong leaf accepted')
            else:
                report['cases'][case]['linked_elf_sha256']=sha(output.read_bytes())
                report['cases'][case]['sections']=link.selected(elf.ELF(output),image)
        # Real ELF mutations: each section's extent and each selected symbol address.
        for case in ('original','split'):
            path=d/(case+'.elf'); final=elf.ELF(path); shoff=struct.unpack_from('<I',final.raw,32)[0]
            symtab=next(s for s in final.sections if s['type']==2)
            for label,addr,size,input_name in link.SECTIONS:
                sec=next(s for s in final.sections if s['name']=='.out_'+label)
                bad=bytearray(final.raw); struct.pack_into('<I',bad,shoff+sec['index']*40+20,size-1)
                p=d/('negative-bounds-'+case+'-'+label+'.elf'); p.write_bytes(bad)
                mutated=elf.ELF(p)
                changed=mutated.sections[sec['index']]
                need(changed['name']==sec['name'] and changed['size']==size-1 and len(mutated.data(changed))==size-1,'size fixture parseability '+label)
                try: link.selected(mutated,image)
                except ValueError as e: need(str(e)=='section layout '+label,'size negative rejection: '+str(e))
                else: raise ValueError('bounds mutation accepted '+label)
                name=input_name.removeprefix('.text.'); entries=final.symbol_tables[symtab['index']]
                idx=next(i for i,s in enumerate(entries) if s['name']==name)
                bad=bytearray(final.raw); struct.pack_into('<I',bad,symtab['offset']+16*idx+4,addr+2)
                p=d/('negative-symbol-'+case+'-'+label+'.elf'); p.write_bytes(bad)
                try: link.selected(elf.ELF(p),image)
                except ValueError as e: need(str(e)=='selected symbol '+label,'symbol negative rejection')
                else: raise ValueError('symbol mutation accepted '+label)
        # Retarget one actual RELA section in each owning object where available.
        # The used leaf has no RELA section and cannot supply this mutation.
        negatives=[]
        skipped=[]
        for case,units in [('original',['original','callback']),('split',['split','callback','used'])]:
          for label,addr,size,name in link.SECTIONS:
            unit=next(u for u in units if any(s['name']==name for s in parsed[u]['sections']))
            obj=parsed[unit]; target=next(s for s in obj['sections'] if s['name']==name)
            candidates=[r for r in obj['relocations'] if r['type']==4 and len(r['entries'])==1 and
                        r['entries'][0]['type'] in widths and
                        r['entries'][0]['offset']+widths[r['entries'][0]['type']]<=size]
            if not candidates:
                need(case=='split' and unit=='used' and not obj['relocations'],'unexpected missing RELA fixture '+case+' '+label)
                skipped.append({'case':case,'unit':unit,'section':label,'reason':'object has no relocation sections'})
                continue
            candidate=candidates[0]
            sec=obj['sections'][candidate['section']]; blob=bytearray((d/(unit+'.o')).read_bytes())
            shoff=struct.unpack_from('<I',blob,32)[0]
            struct.pack_into('<I',blob,shoff+40*sec['index']+28,target['index'])
            info=struct.unpack_from('<I',blob,sec['offset']+4)[0]
            struct.pack_into('<I',blob,sec['offset']+4,(info & ~255)|255)
            p=d/('negative-relocation-'+case+'-'+label+'.o'); p.write_bytes(blob)
            mutated=parser.inspect(p.read_bytes()); parsed[unit]=mutated
            try:
                fixture=[r for r in mutated['relocations'] if r['section']==sec['index']]
                need(len(fixture)==1 and fixture[0]['type']==4 and fixture[0]['target']==target['index'] and
                     len(fixture[0]['entries'])==1 and fixture[0]['entries'][0]['type']==255 and
                     fixture[0]['entries'][0]['offset']==candidate['entries'][0]['offset'] and
                     mutated['sections'][fixture[0]['target']]['name']==name,
                     'relocation mutation fixture '+case+' '+label)
                try: inventory(units)
                except ValueError as e: need(str(e)=='unknown selected relocation','relocation negative rejection')
                else: raise ValueError('relocation mutation accepted '+label)
            finally: parsed[unit]=obj
            negatives.append({'case':case,'unit':unit,'section':label})
        # Change an actual RELA section's sh_type, not an r_info relocation type.
        obj=parsed['original']; rel=next(r for r in obj['relocations'] if r['type']==4)
        sec=obj['sections'][rel['section']]; blob=bytearray((d/'original.o').read_bytes())
        shoff=struct.unpack_from('<I',blob,32)[0]
        struct.pack_into('<I',blob,shoff+40*sec['index']+4,0x60000042)
        p=d/'negative-section-type.o'; p.write_bytes(blob)
        parsed['original']=parser.inspect(p.read_bytes())
        need(parsed['original']['sections'][sec['index']]['type']==0x60000042,'section type fixture')
        try:
            try: inventory(['original','callback'])
            except ValueError as e: need(str(e)=='unsupported section type','section type negative rejection')
            else: raise ValueError('unknown section type accepted')
        finally: parsed['original']=obj
        # SYMTAB sh_info is a symbol index, not a relocation target.
        blob=bytearray((d/'original.o').read_bytes()); target=next(s for s in obj['sections'] if s['name']==link.SECTIONS[0][3])
        struct.pack_into('<I',blob,shoff+40*obj['symtab_index']+28,target['index'])
        p=d/'control-symtab-info.o'; p.write_bytes(blob); parsed['original']=parser.inspect(p.read_bytes())
        try:
            need(parsed['original']['sections'][obj['symtab_index']]['info']==target['index'],'symtab info fixture')
            inventory(['original','callback'])
        finally: parsed['original']=obj
        report['mutation_negatives']={'bounds_and_symbol':'nine sections in each linked ELF; size fixture parsed and exact layout rejection','relocation_unknown_type':negatives,'unknown_section_type':'actual RELA sh_type mutated; rejected by allowlist','symtab_info_control':'selected index accepted as symbol-table sh_info'}
        report['relocation_mutations_skipped']=skipped
        report['limitations']=['used leaf has no relocation section for an in-object retarget mutation']
        for p,b in raw.items(): need(p.is_file() and p.read_bytes()==b,'dependency changed: '+str(p))
        need(Path(__file__).read_bytes()==probe_bytes,'probe changed during run')
        report['selected_checks_passed']=True
        report['controls']=['missing leaf undefined','wrong leaf reference mismatch','no used lacks provider addrsig']
    except Exception as e:
        report['error']=type(e).__name__+': '+str(e)
    (d/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'run':str(d),'selected_checks_passed':report['selected_checks_passed'],'error':report.get('error')}))
    return 0 if report['selected_checks_passed'] else 1
if __name__=='__main__': sys.exit(run())
