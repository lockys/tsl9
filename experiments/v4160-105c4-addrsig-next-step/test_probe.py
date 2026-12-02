import copy, hashlib, json, re, struct, subprocess, sys, tempfile, unittest
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
PROBE=HERE/'probe.py'

def verify(r, check_different=True):
    if (r['status'],r['passed'],r['observation_complete'])!=('INCOMPLETE_FAIL_CLOSED',False,True): raise ValueError('status')
    for lang in ('c','cpp'):
        c=r['cases'][lang]; o=c['objects']
        for k in ('original','split','leaf'):
            if o[k]['addrsig_link']!=o[k]['symtab']: raise ValueError('input sh_link')
        if [o[k]['entries'] for k in ('original','split','leaf')]!=[112,111,1]: raise ValueError('entry counts')
        for k in ('one_original','one_split','one_leaf','split_leaf','leaf_split'):
            if o[k]['addrsig_link']!=0: raise ValueError('relocatable sh_link')
        if o['split_leaf']['addrsig_hex']!=o['split']['addrsig_hex']+o['leaf']['addrsig_hex']: raise ValueError('raw concatenation')
        if o['leaf_split']['addrsig_hex']!=o['leaf']['addrsig_hex']+o['split']['addrsig_hex']: raise ValueError('reverse concatenation')
        options=c['option_trials']
        for k in ('discard_none','emit_relocs','unique'):
            if options[k]['exit'] or any(s['link']!=0 for s in options[k]['signatures']): raise ValueError('option sh_link')
        if [len(options[k]['signatures']) for k in ('discard_none','emit_relocs','unique')]!=[1,1,2]: raise ValueError('option inventory')
        for k in ('discard_none','emit_relocs'):
            if options[k]['sha256']!=o['split_leaf']['sha256']: raise ValueError('option bytes')
        for label in ('original','direct','staged'):
            for mode in ('none','safe'):
                strict=c['finals'][label+'_'+mode+'_strict']; ignored=c['finals'][label+'_'+mode+'_ignored']
                if strict['exit']==0 or 'undefined symbol:' not in strict['stderr'] or 'elf' in strict: raise ValueError('strict link')
                if ignored['exit']!=0 or len(ignored['elf']['symbols']['tsl9_feature_state_records_provider_105c4'])!=1: raise ValueError('ignored link')
                warn='conservatively ignores SHT_LLVM_ADDRSIG' in ignored['stderr']
                if warn!=(label=='staged' and mode=='safe'): raise ValueError('formal warning')
        for mode in ('none','safe'):
            finals=c['finals']
            original=finals['original_'+mode+'_ignored']['elf']['sha256']
            direct=finals['direct_'+mode+'_ignored']['elf']['sha256']
            staged=finals['staged_'+mode+'_ignored']['elf']['sha256']
            if direct!=staged or direct==original: raise ValueError('formal final hashes')
    s=r['synthetic']
    expected={'equal_unaddressed':{'direct_none':False,'direct_safe':True,'direct_all':True,'staged_none':False,'staged_safe':False,'staged_all':True},
              'equal_addressed':{'direct_none':False,'direct_safe':False,'direct_all':True,'staged_none':False,'staged_safe':False,'staged_all':True},
              'different_unaddressed':{'direct_none':False,'direct_safe':False,'direct_all':False,'staged_none':False,'staged_safe':False,'staged_all':False}}
    for name,values in expected.items():
        c=s[name]
        if c['merged']['addrsig_link']!=0: raise ValueError('control sh_link')
        for mode,want in values.items():
            row=c['finals'][mode]
            if (check_different or (name,mode)!=('different_unaddressed','direct_all')) and row['same_address']!=want: raise ValueError('control folding')
            if not row['load_segments'] or row['undefined_named_symbols']: raise ValueError('control final ELF')
            f=row['symbols']['f']; g=row['symbols']['g']
            if len(f)!=1 or len(g)!=1 or (f[0]['value']==g[0]['value'])!=row['same_address']: raise ValueError('control symbols')
            warning='conservatively ignores SHT_LLVM_ADDRSIG' in row['stderr']
            if warning!=(mode=='staged_safe'): raise ValueError('control warning')
    if [i['linked_names'] for i in s['equal_addressed']['inputs']]!=[['f'],['g']]: raise ValueError('address-significant inputs')
    if [i['entries'] for i in s['equal_unaddressed']['inputs']]!=[0,0]: raise ValueError('empty control inputs')
    conflicts=[x for x in r['commands'] if '-r' in x['argv'] and '--icf=safe' in x['argv']]
    if len(conflicts)!=2 or any(x['exit']==0 or '-r and --icf may not be used together' not in x['stderr'] for x in conflicts): raise ValueError('conflict')
    sections=[x for x in r['commands'] if '--section-headers' in x['argv']]
    if len(sections)!=8 or any(x['exit'] or 'LLVM_ADDRSIG' not in x['stdout'] or '.symtab' not in x['stdout'] for x in sections): raise ValueError('readelf sections')
    finals=[x for x in r['commands'] if '--program-headers' in x['argv']]
    if len(finals)!=9 or any(x['exit'] or 'LOAD' not in x['stdout'] or 'EXEC' not in x['stdout'] for x in finals): raise ValueError('readelf final')
    tables=[x for x in r['commands'] if '--addrsig' in x['argv']]
    if len(tables)!=17 or any(x['exit'] for x in tables): raise ValueError('readelf addrsig')

def command_matrix(r):
    # Exact executable, flags, ordered paths, multiplicity: no omitted/extra link or readelf trial.
    tools=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
    ld=str(tools/'ld.lld.exe'); readelf=str(tools/'llvm-readelf.exe')
    compile_row=next(x for x in r['commands'] if '-c' in x['argv'])
    root=Path(compile_row['argv'][compile_row['argv'].index('-c')+1]).parents[2]
    if root.parent!=HERE or not root.name.startswith('work-'): raise ValueError('work root')
    expected=[]
    def add(tool,*args): expected.append(tuple([tool,*map(str,args)]))
    add(ld,'--version'); add(ld,'--help'); add(readelf,'--version'); add(readelf,'--help')
    name='tsl9_feature_state_records_provider_105c4'
    for lang in ('c','cpp'):
        d=root/lang
        for label,parts in {'one_original':['original'],'one_split':['split'],'one_leaf':['leaf'],'split_leaf':['split','leaf'],'leaf_split':['leaf','split']}.items():
            add(ld,'-r','-o',d/(label+'.o'),*[d/(p+'.o') for p in parts])
        add(readelf,'--section-headers',d/'split_leaf.o')
        for label in ('original','split','leaf','split_leaf'): add(readelf,'--addrsig',d/(label+'.o'))
        for label,opt in [('discard_none','--discard-none'),('emit_relocs','--emit-relocs'),('unique','--unique')]:
            out=d/('option_'+label+'.o')
            add(ld,'-r',opt,'-o',out,d/'split.o',d/'leaf.o')
            add(readelf,'--section-headers',out)
        add(ld,'-r','--icf=safe','-o',d/'conflict.o',d/'split.o',d/'leaf.o')
        for label,parts in {'original':['original'],'direct':['split','leaf'],'staged':['split_leaf']}.items():
            for mode in ('none','safe'):
                for unresolved in ('strict','ignored'):
                    opts=[] if unresolved=='strict' else ['--unresolved-symbols=ignore-all']
                    add(ld,'--no-relax',*opts,'--icf='+mode,'--print-icf-sections','-e',name,'-o',d/(label+'_'+mode+'_'+unresolved+'.elf'),*[d/(p+'.o') for p in parts])
    for case in ('equal_unaddressed','equal_addressed','different_unaddressed'):
        d=root/'synthetic'/case; direct=[d/'f.o',d/'g.o']; merged=d/'merged.o'
        add(ld,'-r','-o',merged,*direct)
        for path in [*direct,merged]: add(readelf,'--addrsig',path)
        for stage,parts in [('direct',direct),('staged',[merged])]:
            for mode in ('none','safe','all'):
                out=d/(stage+'_'+mode+'.elf')
                add(ld,'--no-relax','--icf='+mode,'--print-icf-sections','-e','f','-o',out,*parts)
                if (stage,mode) in (('direct','safe'),('staged','safe'),('direct','all')):
                    add(readelf,'--file-header','--program-headers','--symbols',out)
    actual=[tuple(x['argv']) for x in r['commands'] if x['argv'][0] in (ld,readelf)]
    if Counter(actual)!=Counter(expected): raise ValueError('link/readelf argv matrix')
    # Reject any other executable masquerading as a link/readelf invocation.
    if any(x['argv'][0] not in (ld,readelf,str(tools/'clang.exe')) for x in r['commands']): raise ValueError('unknown tool')
    return root


def elf_tables(blob):
    # Independent minimal ELF32 parser, not the probe's inspect/final_symbols.
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
    if h[0][:7]!=b'\x7fELF\x01\x01\x01' or h[2]!=243 or h[11]!=40 or h[6]+40*h[12]>len(blob): raise ValueError('ELF')
    sections=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    def content(s):
        if s[4]+s[5]>len(blob): raise ValueError('section bounds')
        return blob[s[4]:s[4]+s[5]]
    tabs=[(i,s) for i,s in enumerate(sections) if s[1]==2]
    if len(tabs)!=1: raise ValueError('symtab')
    index,tab=tabs[0]
    if tab[6]>=len(sections) or sections[tab[6]][1]!=3 or tab[9]!=16 or tab[5]%16: raise ValueError('symtab metadata')
    strings=content(sections[tab[6]]); raw=content(tab); symbols=[]
    for offset in range(0,len(raw),16):
        no,value,size,info,other,shndx=struct.unpack_from('<IIIBBH',raw,offset)
        end=strings.find(b'\0',no)
        if no>=len(strings) or end<0: raise ValueError('string')
        symbols.append((strings[no:end].decode('utf8'),value))
    return sections,index,symbols,content


def readelf_names(stdout):
    lines=stdout.splitlines()
    heads=[i for i,x in enumerate(lines) if re.fullmatch(r"Address-significant symbols section '.llvm_addrsig' contains \d+ entries:",x)]
    if len(heads)!=1: raise ValueError('readelf addrsig header')
    i=heads[0]; count=int(re.search(r'contains (\d+) entries:',lines[i]).group(1))
    if i+1>=len(lines) or lines[i+1].strip()!='Num: Name': raise ValueError('readelf columns')
    rows=lines[i+2:]
    if len(rows)!=count: raise ValueError('readelf entry count')
    names=[]
    for number,line in enumerate(rows,1):
        m=re.fullmatch(r'\s*(\d+):\s*(.*?)\s*',line)
        if not m or int(m.group(1))!=number: raise ValueError('readelf entry')
        names.append(m.group(2))
    return names


def verify_artifacts(r,root,artifacts):
    commands={tuple(x['argv'][1:]):x for x in r['commands']}
    def signature(relative,obj,readelf=True):
        blob=(artifacts/relative).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=obj['sha256'] or len(blob)!=obj['size']: raise ValueError('object bytes hash')
        sections,index,symbols,content=elf_tables(blob)
        if struct.unpack_from('<H',blob,16)[0]!=1 or index!=obj['symtab']: raise ValueError('object ELF metadata')
        sigs=[(i,s) for i,s in enumerate(sections) if s[1]==0x6fff4c03]
        if len(sigs)!=1 or sigs[0][1][6]!=obj['addrsig_link']: raise ValueError('signature section')
        sig_index,sig=sigs[0]; h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
        if h[13]>=len(sections) or sections[h[13]][1]!=3: raise ValueError('section names table')
        names_blob=content(sections[h[13]]); end=names_blob.find(b'\0',sig[0])
        if sig[0]>=len(names_blob) or end<0: raise ValueError('signature name bounds')
        raw=content(sig)
        metadata=dict(index=sig_index,name=names_blob[sig[0]:end].decode('utf8'),name_offset=sig[0],type=sig[1],flags=sig[2],address=sig[3],offset=sig[4],size=sig[5],link=sig[6],info=sig[7],align=sig[8],entsize=sig[9],sha256=hashlib.sha256(raw).hexdigest())
        if metadata['name']!='.llvm_addrsig' or metadata!=obj['addrsig_section']: raise ValueError('object addrsig metadata')
        if raw.hex()!=obj['addrsig_hex']: raise ValueError('object addrsig raw')
        names=None
        if readelf:
            row=commands[('--addrsig',str(root/relative))]
            if row['exit']: raise ValueError('readelf failure')
            names=readelf_names(row['stdout'])
        indices=[]; value=shift=0
        for b in raw:
            value|=(b&127)<<shift
            if b&128: shift+=7
            else: indices.append(value); value=shift=0
            if shift>28: raise ValueError('ULEB overflow')
        if shift or len(indices)!=obj['entries'] or (names is not None and len(indices)!=len(names)): raise ValueError('ULEB count')
        if sig[6]==index:
            if any(i>=len(symbols) for i in indices): raise ValueError('symbol index')
            actual=[symbols[i][0] for i in indices]
            if any(not n for n in names) or names!=actual or names!=obj['linked_names']: raise ValueError('readelf linked names')
        elif sig[6]!=0 or obj['linked_names'] is not None:
            raise ValueError('unlinked signature')
        # sh_link=0 is invalid, never accepted as a names list even if readelf prints names.
        return raw
    for lang in ('c','cpp'):
        objects=r['cases'][lang]['objects']; raw={}
        for label in ('original','split','leaf','one_original','one_split','one_leaf','split_leaf','leaf_split'):
            raw[label]=signature(Path(lang)/(label+'.o'),objects[label],label in ('original','split','leaf','split_leaf'))
        if raw['split_leaf']!=raw['split']+raw['leaf'] or raw['leaf_split']!=raw['leaf']+raw['split']: raise ValueError('artifact raw concatenation')
        baseline=(artifacts/lang/'split_leaf.o').read_bytes()
        for label in ('discard_none','emit_relocs','unique'):
            blob=(artifacts/lang/('option_'+label+'.o')).read_bytes()
            option=r['cases'][lang]['option_trials'][label]
            if hashlib.sha256(blob).hexdigest()!=option['sha256']: raise ValueError('option artifact hash')
            if (blob==baseline)!=(label!='unique'): raise ValueError('option artifact bytes')
            h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
            if h[0][:7]!=b'\x7fELF\x01\x01\x01' or h[1:3]!=(1,243) or h[11]!=40 or not 0<h[12] or h[13]>=h[12] or h[6]+40*h[12]>len(blob): raise ValueError('option ELF')
            rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
            def section_bytes(row):
                if row[1]==8: return b''
                if row[4]+row[5]>len(blob): raise ValueError('option bounds')
                return blob[row[4]:row[4]+row[5]]
            if rows[h[13]][1]!=3: raise ValueError('option names table')
            names=section_bytes(rows[h[13]]); sections=[]; signatures=[]
            for i,row in enumerate(rows):
                end=names.find(b'\0',row[0])
                if row[0]>=len(names) or end<0: raise ValueError('option name bounds')
                data=section_bytes(row)
                section=dict(index=i,name=names[row[0]:end].decode('utf8'),name_offset=row[0],type=row[1],flags=row[2],address=row[3],offset=row[4],size=row[5],link=row[6],info=row[7],align=row[8],entsize=row[9],sha256=hashlib.sha256(data).hexdigest())
                sections.append(section)
                if row[1]==0x6fff4c03: signatures.append(dict(section,raw=data.hex()))
            if sections!=option['sections']: raise ValueError('option section metadata')
            if signatures!=option['signatures']: raise ValueError('option addrsig metadata or raw')
            sig_raw=[bytes.fromhex(s['raw']) for s in signatures]
            if sig_raw!=([raw['split'],raw['leaf']] if label=='unique' else [raw['split_leaf']]): raise ValueError('option addrsig bytes')
    for case,control in r['synthetic'].items():
        for label,obj in zip(('f','g'),control['inputs']): signature(Path('synthetic')/case/(label+'.o'),obj)
        signature(Path('synthetic')/case/'merged.o',control['merged'])
    for lang in ('c','cpp'):
        finals=r['cases'][lang]['finals']
        for mode in ('none','safe'):
            blobs=[]
            for label in ('original','direct','staged'):
                blob=(artifacts/lang/(label+'_'+mode+'_ignored.elf')).read_bytes()
                if hashlib.sha256(blob).hexdigest()!=finals[label+'_'+mode+'_ignored']['elf']['sha256']: raise ValueError('final hash')
                blobs.append(blob)
            if blobs[1]!=blobs[2] or blobs[0]==blobs[1]: raise ValueError('final byte comparison')
    for case,control in r['synthetic'].items():
        for mode,row in control['finals'].items():
            blob=(artifacts/'synthetic'/case/(mode+'.elf')).read_bytes()
            if hashlib.sha256(blob).hexdigest()!=row['sha256']: raise ValueError('control hash')
            _,_,symbols,_=elf_tables(blob)
            for name in ('f','g'):
                values=[v for n,v in symbols if n==name]
                if values!=[row['symbols'][name][0]['value']]: raise ValueError('control artifact symbols')
            if mode in ('direct_safe','staged_safe','direct_all'):
                stdout=commands[('--file-header','--program-headers','--symbols',str(root/'synthetic'/case/(mode+'.elf')))]['stdout']
                lines=stdout.splitlines()
                headers=[i for i,line in enumerate(lines) if re.fullmatch(r"Symbol table '.symtab' contains \d+ entries:",line)]
                if len(headers)!=1: raise ValueError('readelf symtab header')
                i=headers[0]; count=int(re.search(r'contains (\d+) entries',lines[i]).group(1))
                if count!=len(symbols) or i+1>=len(lines) or not lines[i+1].strip().endswith('Ndx Name'): raise ValueError('readelf symtab count')
                entries=lines[i+2:i+2+count]
                if len(entries)!=count: raise ValueError('readelf symbols truncated')
                parsed=[]
                for number,line in enumerate(entries):
                    m=re.fullmatch(r'\s*(\d+):\s+([0-9a-fA-F]+)\s+\d+\s+\S+\s+\S+\s+\S+\s+\S+\s*(.*?)\s*',line)
                    if not m or int(m.group(1))!=number: raise ValueError('readelf symbol row')
                    parsed.append((m.group(3),int(m.group(2),16)))
                if parsed!=symbols: raise ValueError('readelf symbol names and values')

class ProbeTests(unittest.TestCase):
    def test_real_replays_and_controls(self):
        results=[]
        for flag in ('-B','-OB'):
            with tempfile.TemporaryDirectory(prefix='artifacts-',dir=HERE) as temp:
                p=subprocess.run([sys.executable,flag,str(PROBE),'--artifacts',temp],capture_output=True,text=True,timeout=240)
                self.assertEqual(p.returncode,1,p.stderr)
                r=json.loads(p.stdout); verify(r)
                root=command_matrix(r); verify_artifacts(r,root,Path(temp))
                for replacement in ('', 'wrong_name'):
                    bad=copy.deepcopy(r)
                    row=next(x for x in bad['commands'] if '--addrsig' in x['argv'] and x['argv'][-1]==str(root/'c'/'leaf.o'))
                    row['stdout']=row['stdout'].replace('tsl9_feature_state_records_provider_105c4',replacement)
                    with self.assertRaisesRegex(ValueError,'readelf linked names'): verify_artifacts(bad,root,Path(temp))
                # A forged readelf name and matching report name still disagree with the ELF symtab.
                bad=copy.deepcopy(r); obj=bad['cases']['c']['objects']['leaf']
                obj['linked_names'][0]='forged_name'
                row=next(x for x in bad['commands'] if '--addrsig' in x['argv'] and x['argv'][-1]==str(root/'c'/'leaf.o'))
                row['stdout']=row['stdout'].replace('tsl9_feature_state_records_provider_105c4','forged_name')
                verify(bad)
                with self.assertRaisesRegex(ValueError,'readelf linked names'): verify_artifacts(bad,root,Path(temp))
                for lang in ('c','cpp'):
                    for label in ('one_original','one_split','one_leaf'):
                        bad=copy.deepcopy(r); obj=bad['cases'][lang]['objects'][label]
                        obj['addrsig_section']['name']='.forged_addrsig'
                        verify(bad)
                        with self.assertRaisesRegex(ValueError,'object addrsig metadata'): verify_artifacts(bad,root,Path(temp))
                        bad=copy.deepcopy(r); obj=bad['cases'][lang]['objects'][label]
                        obj['entries']+=1
                        verify(bad)
                        with self.assertRaisesRegex(ValueError,'ULEB count'): verify_artifacts(bad,root,Path(temp))
                        bad=copy.deepcopy(r); obj=bad['cases'][lang]['objects'][label]
                        forged=b'\x00'+bytes.fromhex(obj['addrsig_hex'])
                        obj['addrsig_hex']=forged.hex(); obj['entries']+=1
                        obj['addrsig_section']['size']=len(forged)
                        obj['addrsig_section']['sha256']=hashlib.sha256(forged).hexdigest()
                        verify(bad)
                        with self.assertRaisesRegex(ValueError,'object addrsig metadata'): verify_artifacts(bad,root,Path(temp))
                # Coherent forged report fields must not replace the actual artifacts as evidence.
                bad=copy.deepcopy(r); objects=bad['cases']['c']['objects']
                objects['split']['addrsig_hex']='00'+objects['split']['addrsig_hex']
                for label,parts in (('split_leaf',('split','leaf')),('leaf_split',('leaf','split'))):
                    objects[label]['addrsig_hex']=''.join(objects[p]['addrsig_hex'] for p in parts)
                verify(bad)
                with self.assertRaisesRegex(ValueError,'object addrsig raw'): verify_artifacts(bad,root,Path(temp))
                bad=copy.deepcopy(r); objects=bad['cases']['c']['objects']; options=bad['cases']['c']['option_trials']
                objects['split_leaf']['sha256']='0'*64
                for label in ('discard_none','emit_relocs'): options[label]['sha256']='0'*64
                verify(bad)
                with self.assertRaisesRegex(ValueError,'object bytes hash'): verify_artifacts(bad,root,Path(temp))
                bad=copy.deepcopy(r); bad['cases']['c']['option_trials']['unique']['sha256']='0'*64
                verify(bad)
                with self.assertRaisesRegex(ValueError,'option artifact hash'): verify_artifacts(bad,root,Path(temp))
                bad=copy.deepcopy(r); option=bad['cases']['c']['option_trials']['unique']
                sig=option['signatures'][0]; sig['name']='.forged_addrsig'; option['sections'][sig['index']]['name']=sig['name']
                verify(bad)
                with self.assertRaisesRegex(ValueError,'option section metadata'): verify_artifacts(bad,root,Path(temp))
                bad=copy.deepcopy(r); option=bad['cases']['c']['option_trials']['unique']
                option['signatures'][0]['raw']='00'
                verify(bad)
                with self.assertRaisesRegex(ValueError,'option addrsig metadata or raw'): verify_artifacts(bad,root,Path(temp))
                bad=copy.deepcopy(r); option=bad['cases']['c']['option_trials']['unique']; sig=option['signatures'][0]
                forged=b'\x00'+bytes.fromhex(sig['raw'])[1:]; sig['raw']=forged.hex(); sig['sha256']=hashlib.sha256(forged).hexdigest()
                option['sections'][sig['index']]['sha256']=sig['sha256']
                verify(bad)
                with self.assertRaisesRegex(ValueError,'option section metadata'): verify_artifacts(bad,root,Path(temp))
                bad=copy.deepcopy(r); bad['cases']['c']['objects']['leaf_split']['sha256']='0'*64
                verify(bad)
                with self.assertRaisesRegex(ValueError,'object bytes hash'): verify_artifacts(bad,root,Path(temp))
                results.append(r)
        a,b=results
        self.assertEqual(a['inputs'],b['inputs'])
        for lang in ('c','cpp'):
            self.assertEqual(a['cases'][lang]['objects'],b['cases'][lang]['objects'])
        for case in a['synthetic']:
            for mode in a['synthetic'][case]['finals']:
                x=a['synthetic'][case]['finals'][mode]; y=b['synthetic'][case]['finals'][mode]
                self.assertEqual((x['sha256'],x['symbols'],x['same_address']),(y['sha256'],y['symbols'],y['same_address']))
        for mutate in ('status','link','raw','warning','strict','hash','argv','readelf'):
            bad=copy.deepcopy(a)
            if mutate=='status': bad['passed']=True
            elif mutate=='link': bad['cases']['c']['objects']['split_leaf']['addrsig_link']=204
            elif mutate=='raw': bad['cases']['c']['objects']['split_leaf']['addrsig_hex']=''
            elif mutate=='warning': bad['synthetic']['equal_unaddressed']['finals']['staged_safe']['stderr']=''
            elif mutate=='strict': bad['cases']['c']['finals']['direct_safe_strict']['exit']=0
            elif mutate=='hash': bad['cases']['c']['finals']['direct_safe_ignored']['elf']['sha256']='0'*64
            elif mutate=='argv': next(x for x in bad['commands'] if '--icf=all' in x['argv'])['argv'].remove('--no-relax')
            elif mutate=='readelf': next(x for x in bad['commands'] if '--addrsig' in x['argv'])['stdout']=''
            with self.assertRaises(ValueError,msg=mutate):
                if mutate=='argv': command_matrix(bad)
                elif mutate=='readelf': readelf_names(next(x for x in bad['commands'] if '--addrsig' in x['argv'])['stdout'])
                else: verify(bad)
        bad=copy.deepcopy(a)
        row=bad['synthetic']['different_unaddressed']['finals']['direct_all']
        row['same_address']=True; row['symbols']['g'][0]['value']=row['symbols']['f'][0]['value']
        with self.assertRaisesRegex(ValueError,'control folding'): verify(bad)
        verify(bad,check_different=False)  # proves the expected-folding guard rejects this coherent mutation

if __name__=='__main__': unittest.main(verbosity=2)
