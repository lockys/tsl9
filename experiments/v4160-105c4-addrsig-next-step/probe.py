#!/usr/bin/env python3
"""Offline linker differential; never execute generated target files."""
import hashlib, json, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREV = ROOT/'experiments/v4160-105c4-addrsig-remap-next/probe.py'
PREV_HASH = '2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529'

def require(ok, msg):
    if not ok: raise ValueError(msg)

def digest(b): return hashlib.sha256(b).hexdigest()

def main():
    prior = PREV.read_bytes()
    require(digest(prior)==PREV_HASH, 'prior probe pin')
    n={'__file__':str(PREV),'__name__':'prior_probe'}
    exec(compile(prior,str(PREV),'exec'),n)
    snapshot=n['snapshot']; data=snapshot(); clang=n['CLANG']; ld=n['LD']
    readelf=ld.parent/'llvm-readelf.exe'
    require(readelf.is_file(), 'NDK llvm-readelf unavailable')
    readelf_hash=digest(readelf.read_bytes())
    require(data['owner'].count(n['BLOCK'])==1,'split definition')
    profiles=json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    report={'status':'INCOMPLETE_FAIL_CLOSED','passed':False,'prior_probe_sha256':PREV_HASH,
            'readelf_sha256':readelf_hash,'inputs':{k:digest(v) for k,v in data.items()},
            'commands':[], 'cases':{}, 'limitations':['No target execution','Formal full owner and generated full split partition only; not all firmware objects','Synthetic controls are not formal objects']}
    with tempfile.TemporaryDirectory(prefix='work-',dir=HERE) as temp:
        d=Path(temp); env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}; env.update(TEMP=temp,TMP=temp,TMPDIR=temp)
        def command(args):
            argv=[str(x) for x in args]
            p=subprocess.run(argv,cwd=d,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
            row={'argv':argv,'exit':p.returncode,'stdout':p.stdout.decode('utf-8','replace'),'stderr':p.stderr.decode('utf-8','replace')}
            report['commands'].append(row)
            return row
        def must(args):
            r=command(args); require(r['exit']==0,'command failed: '+str(r['argv'])+' '+r['stderr']); return r
        def obj(path):
            b=path.read_bytes(); parsed=n['inspect'](b); sig=parsed['addrsig']
            _,signatures=option_sections(path)
            require(len(signatures)==1,'object addrsig inventory')
            section=dict(signatures[0]); section.pop('raw')
            return {'sha256':digest(b),'size':len(b),'symtab':parsed['symtab_index'], 'addrsig_link':sig['link'],
                    'addrsig_section':section, 'entries':len(sig['entries']), 'addrsig_hex':sig['raw'],
                    'linked_names':[x['numeric_symtab_candidate']['name'] for x in sig['entries']] if sig['link']==parsed['symtab_index'] else None}
        def option_sections(path):
            blob=path.read_bytes(); h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
            require(h[0][:7]==b'\x7fELF\x01\x01\x01' and h[1:3]==(1,243) and h[11]==40 and 0<h[12] and h[13]<h[12] and h[6]+40*h[12]<=len(blob),'option output ELF')
            rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
            def content(r):
                if r[1]==8: return b''
                require(r[4]+r[5]<=len(blob),'option section bounds')
                return blob[r[4]:r[4]+r[5]]
            require(rows[h[13]][1]==3,'option section names')
            names=content(rows[h[13]]); sections=[]
            for i,r in enumerate(rows):
                end=names.find(b'\0',r[0]); require(r[0]<len(names) and end>=0,'option section name')
                raw=content(r)
                sections.append(dict(index=i,name=names[r[0]:end].decode('utf8'),name_offset=r[0],type=r[1],flags=r[2],address=r[3],offset=r[4],size=r[5],link=r[6],info=r[7],align=r[8],entsize=r[9],sha256=digest(raw)))
            signatures=[dict(sections[i],raw=content(r).hex()) for i,r in enumerate(rows) if r[1]==0x6fff4c03]
            return sections,signatures
        def final(path, names):
            b=path.read_bytes(); syms=n['final_symbols'](b)
            h=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
            require(h[9]==32 and h[5]+h[9]*h[10]<=len(b),'program header bounds')
            ph=[struct.unpack_from('<8I',b,h[5]+h[9]*i) for i in range(h[10])]
            require(all(p[1]+p[4]<=len(b) for p in ph),'program segment bounds')
            return {'sha256':digest(b),'size':len(b),'load_segments':sum(p[0]==1 for p in ph),
                    'undefined_named_symbols':[s['name'] for s in syms if s['shndx']==0 and s['name']],
                    'symbols':{name:[s for s in syms if s['name']==name] for name in names}}
        report['clang_version']=must([clang,'--version'])['stdout'].splitlines()[0]
        report['lld_version']=must([ld,'--version'])['stdout'].strip()
        report['lld_help']=must([ld,'--help'])['stdout']
        report['readelf_version']=must([readelf,'--version'])['stdout'].splitlines()[0]
        report['readelf_help']=must([readelf,'--help'])['stdout']
        # Both formal profiles and the entire owner or its generated partition, not a leaf-only replacement.
        for lang in ('c','cpp'):
            folder=d/lang; folder.mkdir()
            inputs={'original':data['owner'],'split':data['owner'].replace(n['BLOCK'],b'',1),'leaf':data['leaf']}
            for label,source in inputs.items():
                sub=folder/label; sub.mkdir(); src=sub/('leaf.c' if label=='leaf' else 'feature_state_records.c'); src.write_bytes(source)
                extra=['-Dleaf='+n['NAME'],'-nostdinc'] if label=='leaf' else []
                must([clang,*profiles[lang],*extra,'-c',src,'-o',folder/(label+'.o')])
                require(src.read_bytes()==source,'source snapshot changed')
            objects={key:obj(folder/(key+'.o')) for key in inputs}
            for key in inputs: require(objects[key]['addrsig_link']==objects[key]['symtab'],'bad input sh_link')
            ref=data['bin'][0x105c4-0x8000:0x105d0-0x8000]
            for key in inputs: n['check_target'](n['inspect']((folder/(key+'.o')).read_bytes()),key,ref)
            variants={'one_original':['original'],'one_split':['split'],'one_leaf':['leaf'], 'split_leaf':['split','leaf'],'leaf_split':['leaf','split']}
            for label,parts in variants.items():
                out=folder/(label+'.o'); must([ld,'-r','-o',out,*[folder/(p+'.o') for p in parts]])
                objects[label]=obj(out)
            must([readelf,'--section-headers',folder/'split_leaf.o'])
            for key in ('original','split','leaf','split_leaf'):
                command([readelf,'--addrsig',folder/(key+'.o')])
            options={}
            for label,opt in [('discard_none','--discard-none'),('emit_relocs','--emit-relocs'),('unique','--unique')]:
                out=folder/('option_'+label+'.o')
                row=command([ld,'-r',opt,'-o',out,folder/'split.o',folder/'leaf.o'])
                options[label]={'exit':row['exit'],'stderr':row['stderr']}
                if row['exit']==0:
                    options[label]['sections'],options[label]['signatures']=option_sections(out)
                    options[label]['sha256']=digest(out.read_bytes())
                    command([readelf,'--section-headers',out])
            conflict=command([ld,'-r','--icf=safe','-o',folder/'conflict.o',folder/'split.o',folder/'leaf.o'])
            require(conflict['exit']!=0 and '-r and --icf may not be used together' in conflict['stderr'],'unexpected -r safe result')
            finals={}
            for label,parts in {'original':['original'],'direct':['split','leaf'],'staged':['split_leaf']}.items():
                for mode in ('none','safe'):
                    for unresolved in ('strict','ignored'):
                        name=label+'_'+mode+'_'+unresolved; out=folder/(name+'.elf')
                        opts=[] if unresolved=='strict' else ['--unresolved-symbols=ignore-all']
                        row=command([ld,'--no-relax',*opts,'--icf='+mode,'--print-icf-sections','-e',n['NAME'],'-o',out,*[folder/(p+'.o') for p in parts]])
                        finals[name]={'exit':row['exit'],'stdout':row['stdout'],'stderr':row['stderr']}
                        if row['exit']==0: finals[name]['elf']=final(out,[n['NAME']])
            report['cases'][lang]={'objects':objects,'option_trials':options,'finals':finals}
        # Genuine independently compiled controls: unaddressed equal, address-taken equal,
        # and unequal-body negative. No ELF bytes/sections are patched or stripped.
        synth=d/'synthetic'; synth.mkdir(); tests={}
        for case,addresses,gvalue in [('equal_unaddressed',False,7),('equal_addressed',True,7),('different_unaddressed',False,8)]:
            sub=synth/case; sub.mkdir()
            for name,value in [('f',7),('g',gvalue)]:
                source='int '+name+'(void) { return '+str(value)+'; }\n'
                if addresses: source+='int (*p'+name+')(void) = '+name+';\n'
                src=sub/(name+'.c'); src.write_text(source,encoding='ascii')
                must([clang,'--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-O2','-ffreestanding','-ffunction-sections','-fdata-sections','-c',src,'-o',sub/(name+'.o')])
            direct=[sub/'f.o',sub/'g.o']; merged=sub/'merged.o'
            must([ld,'-r','-o',merged,*direct])
            for path in [*direct,merged]: command([readelf,'--addrsig',path])
            items={'inputs':[obj(x) for x in direct], 'merged':obj(merged), 'finals':{}}
            for stage,parts in [('direct',direct),('staged',[merged])]:
                for mode in ('none','safe','all'):
                    out=sub/(stage+'_'+mode+'.elf')
                    row=must([ld,'--no-relax','--icf='+mode,'--print-icf-sections','-e','f','-o',out,*parts])
                    result=final(out,['f','g'])
                    require(result['load_segments']>0 and not result['undefined_named_symbols'],'control final ELF incomplete')
                    if (stage,mode) in (('direct','safe'),('staged','safe'),('direct','all')):
                        must([readelf,'--file-header','--program-headers','--symbols',out])
                    fs=result['symbols']['f']; gs=result['symbols']['g']
                    require(len(fs)==len(gs)==1,'control symbol inventory')
                    result.update({'same_address':fs[0]['value']==gs[0]['value'],'stdout':row['stdout'],'stderr':row['stderr']})
                    items['finals'][stage+'_'+mode]=result
            tests[case]=items
        report['synthetic']=tests
        require(not tests['equal_unaddressed']['finals']['direct_none']['same_address'],'none negative')
        require(tests['equal_unaddressed']['finals']['direct_safe']['same_address'],'safe ICF positive')
        require(not tests['equal_addressed']['finals']['direct_safe']['same_address'],'address-sensitive control')
        require(tests['equal_addressed']['finals']['direct_all']['same_address'],'all ICF positive')
        require(not tests['different_unaddressed']['finals']['direct_all']['same_address'],'different-code negative')
        require(not tests['equal_unaddressed']['finals']['staged_safe']['same_address'] and 'conservatively ignores SHT_LLVM_ADDRSIG' in tests['equal_unaddressed']['finals']['staged_safe']['stderr'],'staged safe ICF observation')
        require(all(report['cases'][lang]['objects']['split_leaf']['addrsig_link']==0 for lang in ('c','cpp')),'original symptom did not reproduce')
        require(snapshot()==data,'input or tool changed')
        require(digest(PREV.read_bytes())==PREV_HASH and digest(readelf.read_bytes())==readelf_hash,'prior or readelf changed')
        if len(sys.argv)>1:
            require(len(sys.argv)==3 and sys.argv[1]=='--artifacts', 'usage: --artifacts EMPTY_DIRECTORY')
            dest=Path(sys.argv[2]).resolve()
            require(dest.is_dir() and dest.parent==HERE and not any(dest.iterdir()), 'artifact directory must be empty and directly inside experiment')
            for source in d.rglob('*'):
                if source.is_file() and source.suffix in ('.o','.elf'):
                    target=dest/source.relative_to(d); target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(source,target)
    report['observation_complete']=True
    return report

if __name__=='__main__':
    try: result=main()
    except Exception as exc: result={'status':'INCOMPLETE_FAIL_CLOSED','passed':False,'observation_complete':False,'error':type(exc).__name__+': '+str(exc)}
    print(json.dumps(result,indent=2)); sys.exit(1)
