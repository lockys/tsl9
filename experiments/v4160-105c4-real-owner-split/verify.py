#!/usr/bin/env python3
"""Offline, fail-closed partial-link observation; never execute target objects."""
import hashlib, json, os, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG, LD = TOOLS/'clang.exe', TOOLS/'ld.lld.exe'
HEADER = TOOLS.parent/'lib/clang/18/include/stdint.h'
SYMBOL = 'tsl9_feature_state_records_provider_105c4'
TARGET = '.text.' + SYMBOL
PINS = {
 'src/native/receive/feature_state_records.c':'19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c':'19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
 'experiments/tsl9-feature-state-records/spec-v1.json':'4e04e3fdb4bf8f0d6bae85eb8f7f21071b800ea72719d9e45fa62083827aa893',
 'experiments/tsl9-feature-state-records/build/native-v1/measurement.json':'60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26',
 'experiments/v4160-new-leaf-turn/leaf.c':'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff',
 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
BLOCK = b'''REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}'''

def need(x, msg):
    if not x: raise ValueError(msg)
def sha(x): return hashlib.sha256(x).hexdigest()
def run(argv, cwd, env):
    p = subprocess.run([str(x) for x in argv], cwd=cwd, env=env, capture_output=True, timeout=120)
    need(p.returncode == 0, 'command failed ' + repr(argv) + ': ' + p.stderr.decode(errors='replace'))
    return {'argv':[str(x) for x in argv], 'stderr':p.stderr.decode(errors='replace')}

def parse(b):
    def unpack(fmt, off):
        need(0 <= off <= len(b)-struct.calcsize(fmt), 'ELF bounds')
        return struct.unpack_from(fmt,b,off)
    h=unpack('<16sHHIIIIIHHHHHH',0)
    need(h[0][:7]==b'\x7fELF\x01\x01\x01' and h[1:4]==(1,243,1) and h[7]==1 and h[8]==52 and h[10]==0 and h[11]==40 and 0<h[13]<h[12], 'ELF identity')
    need(h[6]+40*h[12]<=len(b), 'section table bounds')
    hs=[unpack('<10I',h[6]+40*i) for i in range(h[12])]
    def data(s):
        need(s[4]+s[5]<=len(b),'section bounds')
        return b[s[4]:s[4]+s[5]]
    def string(tab,n):
        need(n<len(tab),'string bounds'); end=tab.find(b'\0',n); need(end>=0,'string terminator')
        return tab[n:end].decode('utf8')
    names=data(hs[h[13]]); sn=[string(names,s[0]) for s in hs]
    need(len(set(sn))==len(sn),'duplicate section name')
    for s in hs:
        if s[1]!=8: data(s)
        need(s[1] not in (9,11,19), 'unsupported section type')
    tabs=[i for i,s in enumerate(hs) if s[1]==2]; need(len(tabs)==1,'symtab count')
    ti=tabs[0]; t=hs[ti]; need(t[9]==16 and t[5]%16==0 and 0<t[6]<len(hs) and hs[t[6]][1]==3 and t[7]<=t[5]//16,'symtab metadata')
    st=data(hs[t[6]]); syms=[]
    for i in range(t[5]//16):
        n,v,z,info,other,ix=unpack('<IIIBBH',t[4]+16*i)
        need(ix<len(hs) or ix in (0xfff1,0xfff2),'symbol section')
        need((info>>4==0)==(i<t[7]),'symbol local boundary')
        syms.append({'index':i,'name':string(st,n),'value':v,'size':z,'info':info,'other':other,'section_index':ix,'section':sn[ix] if ix<len(hs) and ix else ('UND' if ix==0 else hex(ix))})
    rel=[]
    for i,s in enumerate(hs):
        if s[1]!=4: continue
        need(s[6]==ti and 0<s[7]<len(hs) and s[9]==12 and s[5]%12==0,'RELA metadata')
        for off in range(s[4],s[4]+s[5],12):
            pos,info,add=unpack('<IIi',off); ix=info>>8
            need(ix<len(syms) and pos<hs[s[7]][5], 'RELA index/site')
            rel.append({'relsec':sn[i],'owner':sn[s[7]],'offset':pos,'type':info&255,'addend':add,'symbol_index':ix,'symbol':syms[ix]})
    sections=[]
    for i,s in enumerate(hs):
        sections.append({'index':i,'name':sn[i],'type':s[1],'flags':s[2],'address':s[3],'size':s[5],'link':s[6],'info':s[7],'align':s[8],'entsize':s[9],'hex':None if s[1]==8 else data(s).hex()})
    sig=[]
    for i,s in enumerate(hs):
        if sn[i]=='.llvm_addrsig' or s[1]==0x6fff4c03:
            need(sn[i]=='.llvm_addrsig' and s[1]==0x6fff4c03 and s[2]==0x80000000 and s[6] in (0,ti) and s[7]==0,'addrsig metadata')
            raw=data(s); entries=[]; p=0
            while p<len(raw):
                start=p; n=0
                for j in range(5):
                    need(p<len(raw),'truncated addrsig'); x=raw[p]; p+=1
                    need(j!=4 or x<=15,'addrsig overflow'); n|=(x&127)<<(7*j)
                    if not x&128: break
                else: raise ValueError('addrsig overlong')
                need(n<len(syms),'addrsig symbol index')
                entries.append({'encoding':raw[start:p].hex(),'index':n,'symbol':syms[n], 'resolution':'sh_link' if s[6]==ti else 'provisional only: sh_link=0'})
            sig.append({'section':sections[i], 'entries':entries})
    need(len(sig)<=1,'duplicate addrsig')
    return {'sha256':sha(b),'header':{'flags':h[7],'symtab_index':ti},'sections':sections,'symbols':syms,'relocations':rel,'addrsig':sig}

def semantic_symbol(s):
    return {k:s[k] for k in ('name','value','size','info','other','section')}
def facts(e):
    # Selection is explicit: all allocated sections and their symbols, plus every RELA.
    selected=[s for s in e['sections'] if s['flags']&2]
    unselected=[s for s in e['sections'] if not s['flags']&2]
    sec=[{k:s[k] for k in ('name','type','flags','address','size','link','info','align','entsize','hex')} for s in selected]
    names={s['name'] for s in selected}
    symbols=[semantic_symbol(s) for s in e['symbols'] if s['section'] in names or s['section']=='UND']
    rel=[{**{k:r[k] for k in ('relsec','owner','offset','type','addend')},'symbol':semantic_symbol(r['symbol'])} for r in e['relocations']]
    return {'selected_sections':sec,'selected_symbols':symbols,'ordered_all_rela':rel,'unselected_sections':unselected}
def delta(a,b):
    # Preserve list order and duplicate entries, emit exact differing ranges.
    import difflib
    x=[json.dumps(v,sort_keys=True) for v in a]; y=[json.dumps(v,sort_keys=True) for v in b]
    return [{'operation':op,'original_range':[i,j],'combined_range':[k,l], 'original':[json.loads(v) for v in x[i:j]],'combined':[json.loads(v) for v in y[k:l]]} for op,i,j,k,l in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes() if op!='equal']

def profile_comparison(profile, receipt, owner, candidate):
    need(isinstance(profile,list) and all(isinstance(x,str) for x in profile),'invalid manifest profile')
    comparisons={'receipt':receipt, 'owner':owner, 'candidate':candidate}
    result={'manifest_flags':profile}
    for name, flags in comparisons.items():
        result[name+'_flags' if name=='receipt' else name+'_actual_flags']=flags
        result[name+'_exact_match']=profile==flags
        result['manifest_vs_'+name+'_delta']=delta(profile,flags)
    result['blocker']=None if all(result[name+'_exact_match'] for name in comparisons) else 'flags differ from manifest; no profile equivalence established'
    return result

def main():
    report={'passed':False,'complete':False,'modes':{},'python_optimize':sys.flags.optimize}
    try:
        inputs={k:(ROOT/k).read_bytes() for k in PINS}
        for k,v in inputs.items(): need(sha(v)==PINS[k], 'input pin: '+k)
        leaf=inputs['experiments/v4160-new-leaf-turn/leaf.c']
        header=HEADER.read_bytes(); need(sha(header)=='7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34','header pin')
        toolpins={CLANG:'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',LD:'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
        for p,h in toolpins.items(): need(sha(p.read_bytes())==h,'tool pin '+str(p))
        manifest_bytes=(ROOT/'src/source-manifest.json').read_bytes(); build_bytes=(ROOT/'src/source-build-manifest.json').read_bytes()
        manifest=json.loads(manifest_bytes); build=json.loads(build_bytes)
        srcpath='src/native/receive/feature_state_records.c'
        def unique(xs): need(len(xs)==1,'manifest uniqueness'); return xs[0]
        f=unique([x for x in manifest['files'] if x.get('destination')==srcpath]); need(f['sha256']==PINS[srcpath] and f['origin']=='experiments/tsl9-feature-state-records/src/feature_state_records.v1.c' and not f['replacements'],'manifest origin')
        u=unique([x for x in manifest['native_units'] if x.get('name')=='feature-state-records']); bu=unique([x for x in build['native_units'] if x.get('name')=='feature-state-records'])
        need(u['profile']==bu['profile']=='queue-consumer-a0-a5' and u['curated_unit']==bu['curated_unit']==srcpath,'manifest owner/profile')
        spec=json.loads(inputs['experiments/tsl9-feature-state-records/spec-v1.json'])
        def locate(x):
            if isinstance(x,dict):
                if x.get('name')==SYMBOL and x.get('start')==0x105c4 and x.get('end')==0x105d0: yield x
                for v in x.values(): yield from locate(v)
            elif isinstance(x,list):
                for v in x: yield from locate(v)
        sr=unique(list(locate(spec))); need(sr['bytes']==12,'spec target')
        ref=inputs[next(k for k in PINS if k.endswith('.bin'))]; need(len(ref)==76800,'BIN size'); ref=ref[0x105c4-0x8000:0x105d0-0x8000]
        need(sha(ref)==sr['original_sha256'] and ref.hex()=='034535007115133515008280','reference bytes')
        source=inputs[srcpath]; need(source.count(BLOCK)==1,'exact owner block'); split=source.replace(BLOCK,b'extern void '+SYMBOL.encode()+b'(void);')
        # Do not touch the candidate file; bind its existing leaf to the real owner name.
        candidate=b'#define leaf '+SYMBOL.encode()+b'\n'+leaf
        receipt=json.loads(inputs['experiments/tsl9-feature-state-records/build/native-v1/measurement.json'])
        report['inputs']={k:sha(v) for k,v in inputs.items()}; report['inputs'].update({'leaf':sha(leaf),'header':sha(header),'source_manifest':sha(manifest_bytes),'build_manifest':sha(build_bytes)})
        report['reference_hex']=ref.hex(); report['spec_target']=sr
        with tempfile.TemporaryDirectory(prefix='owner-',dir=HERE) as tmp:
            d=Path(tmp); inc=d/'inc'; inc.mkdir(); (inc/'stdint.h').write_bytes(header)
            for name,content in [('original.c',source),('split.c',split),('leaf.c',candidate)]: (d/name).write_bytes(content)
            (d/'sections.ld').write_text('SECTIONS { '+TARGET+' : { *leaf.o(.leaf) } }\n',encoding='ascii')
            env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}; env.update(TEMP=str(d),TMP=str(d),TMPDIR=str(d))
            for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
                m=report['modes'][mode]={'commands':[]}; out=d/mode; out.mkdir()
                argv=receipt['modes'][mode]['commands'][0]['argv']; need(argv[-9]=='-MD' and argv[-4]=='-c' and argv[-2]=='-o','receipt argv')
                flags=argv[1:-9]; need('-std='+std in flags and '-x' in flags and '-Oz' in flags,'profile flags'); m['original_profile']=flags
                lf=['--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-pic','-Oz']
                profile=build['code_profiles'][bu['profile']][mode]
                owner_flags=flags+['-nostdinc','-isystem',str(inc)]
                m['profile_comparison']=profile_comparison(profile,flags,owner_flags,lf)
                for form in ('original','split'):
                    cmd=[CLANG,*owner_flags,'-c',d/(form+'.c'),'-o',out/(form+'.o')]; m['commands'].append(run(cmd,d,env))
                for form in ('leaf','negative'):
                    cmd=[CLANG,*lf,*(['-DNEGATIVE'] if form=='negative' else []),'-c',d/'leaf.c','-o',out/(form+'.o')]; m['commands'].append(run(cmd,d,env))
                for form,cmd in [('original-linked',[LD,'-r','--no-relax','-o',out/'original-linked.o',out/'original.o']),('combined',[LD,'-r','--no-relax','-T',d/'sections.ld','-o',out/'combined.o',out/'split.o',out/'leaf.o'])]: m['commands'].append(run(cmd,d,env))
                objs={n:parse((out/(n+'.o')).read_bytes()) for n in ('original','split','leaf','negative','original-linked','combined')}
                def raw(e,name):
                    s=unique([s for s in e['sections'] if s['name']==name]); return bytes.fromhex(s['hex'])
                m['leaf_original_hex']=raw(objs['original'],TARGET).hex(); m['leaf_candidate_hex']=raw(objs['leaf'],'.leaf').hex(); m['leaf_negative_hex']=raw(objs['negative'],'.leaf').hex()
                need(bytes.fromhex(m['leaf_original_hex'])==ref and bytes.fromhex(m['leaf_candidate_hex'])==ref,'pinned leaf bytes')
                need(bytes.fromhex(m['leaf_negative_hex'])!=ref,'real ELF negative accepted')
                a,b=map(facts,(objs['original-linked'],objs['combined']))
                need(raw(objs['original-linked'],TARGET)==ref and raw(objs['combined'],TARGET)==ref,'linked target bytes')
                m['differences']={k:delta(a[k],b[k]) for k in ('selected_sections','selected_symbols','ordered_all_rela','unselected_sections')}
                m['selected_sections_by_name_diff']=delta(sorted(a['selected_sections'],key=lambda x:x['name']),sorted(b['selected_sections'],key=lambda x:x['name']))
                m['unselected_sections']={'original':a['unselected_sections'],'combined':b['unselected_sections']}
                m['objects']=objs
                m['incoming_target']={n:[r for r in e['relocations'] if r['symbol']['name']==SYMBOL] for n,e in objs.items()}
                for n in ('original','original-linked','combined'):
                    target=unique([s for s in objs[n]['symbols'] if s['name']==SYMBOL])
                    need((target['section'],target['value'],target['size'],target['info'],target['other'])==(TARGET,0,12,18,0),n+' target symbol metadata')
                    refs=m['incoming_target'][n]
                    need([(r['owner'],r['offset'],r['type'],r['addend']) for r in refs]==[('.text.tsl9_feature_external_10944',8,23,0),('.text.tsl9_feature_state_records_block_10bde',6,23,0)],n+' incoming target RELA')
                # Compare source symtab identities to the output index interpretation. Output sh_link=0
                # remains provisional and cannot establish LLD remapping semantics.
                def sigfacts(e):
                    return [semantic_symbol(x['symbol']) for sig in e['addrsig'] for x in sig['entries']]
                m['addrsig_remap_audit']={
                    'original_input_vs_output_provisional':delta(sigfacts(objs['original']),sigfacts(objs['original-linked'])),
                    'split_plus_leaf_vs_combined_provisional':delta(sigfacts(objs['split'])+sigfacts(objs['leaf']),sigfacts(objs['combined'])),
                    'note':'output sh_link=0: output names are provisional, not a valid semantic remap'}
                m['addrsig_closed']=False
                # Mutate bytes in the actual linked ELF, then reparse through the same reader.
                raw_combined=(out/'combined.o').read_bytes(); eh=struct.unpack_from('<16sHHIIIIIHHHHHH',raw_combined)
                section=unique([s for s in objs['combined']['sections'] if s['name']==TARGET])
                sh=struct.unpack_from('<10I',raw_combined,eh[6]+40*section['index'])
                bad=bytearray(raw_combined); bad[sh[4]]^=1
                need(bool(delta(b['selected_sections'],facts(parse(bytes(bad)))['selected_sections'])),'raw section negative accepted')
                # Mutate actual section-header fields, reparse, and compare selected facts.
                for field,offset in (('link',24),('info',28)):
                    bad=bytearray(raw_combined)
                    new_value=section[field]^1
                    struct.pack_into('<I',bad,eh[6]+40*section['index']+offset,new_value)
                    parsed=parse(bytes(bad))
                    mutated=unique([s for s in parsed['sections'] if s['name']==TARGET])
                    need(mutated[field]==new_value,'reader missed selected sh_'+field)
                    need(bool(delta(b['selected_sections'],facts(parsed)['selected_sections'])),'raw selected sh_'+field+' negative accepted')
                table=objs['combined']['header']['symtab_index']; tsh=struct.unpack_from('<10I',raw_combined,eh[6]+40*table)
                target=unique([s for s in objs['combined']['symbols'] if s['name']==SYMBOL])
                bad=bytearray(raw_combined); bad[tsh[4]+target['index']*16+13]=4
                need(bool(delta(b['selected_symbols'],facts(parse(bytes(bad)))['selected_symbols'])),'raw target metadata negative accepted')
                relsec=next(s for s in objs['combined']['sections'] if s['type']==4 and s['size']>=12)
                rsh=struct.unpack_from('<10I',raw_combined,eh[6]+40*relsec['index'])
                bad=bytearray(raw_combined); bad[rsh[4]+8]^=1
                need(bool(delta(b['ordered_all_rela'],facts(parse(bytes(bad)))['ordered_all_rela'])),'raw RELA addend negative accepted')
                ordered=next(s for s in objs['combined']['sections'] if s['type']==4 and s['size']>=24)
                osh=struct.unpack_from('<10I',raw_combined,eh[6]+40*ordered['index']); pos=osh[4]
                bad=bytearray(raw_combined); bad[pos:pos+24]=raw_combined[pos+12:pos+24]+raw_combined[pos:pos+12]
                need(bool(delta(b['ordered_all_rela'],facts(parse(bytes(bad)))['ordered_all_rela'])),'raw RELA order negative accepted')
                sig=unique(objs['combined']['addrsig']); ssh=struct.unpack_from('<10I',raw_combined,eh[6]+40*sig['section']['index'])
                bad=bytearray(raw_combined); bad[ssh[4]+ssh[5]-1]=0x80
                try: parse(bytes(bad))
                except ValueError as e: need(str(e)=='truncated addrsig','wrong addrsig negative rejection: '+str(e))
                else: raise ValueError('truncated addrsig negative accepted')
                m['raw_elf_negatives']=['selected bytes','selected sh_link','selected sh_info','target other','RELA addend','RELA order','truncated addrsig']
            for p,h in toolpins.items(): need(sha(p.read_bytes())==h,'tool changed')
            for name,content in [('original.c',source),('split.c',split),('leaf.c',candidate),('inc/stdint.h',header)]: need((d/name).read_bytes()==content,'snapshot changed '+name)
        for k,v in inputs.items(): need((ROOT/k).read_bytes()==v,'input changed '+k)
        need((ROOT/'src/source-manifest.json').read_bytes()==manifest_bytes and (ROOT/'src/source-build-manifest.json').read_bytes()==build_bytes and (ROOT/'experiments/v4160-new-leaf-turn/leaf.c').read_bytes()==leaf and HEADER.read_bytes()==header,'input changed')
        report['complete']=True
        report['blockers']=[mode+': '+m['profile_comparison']['blocker'] for mode,m in report['modes'].items() if m['profile_comparison']['blocker']]
        report['reason']='unselected sections and addrsig remap not proved; comparison and ABI are not approved'
    except Exception as e:
        report['error']=str(e)
    print(json.dumps(report,indent=2,sort_keys=True))
    return 1

if __name__=='__main__': sys.exit(main())
