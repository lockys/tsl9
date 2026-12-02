import copy, hashlib, json, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

HERE=Path(__file__).resolve().parent
ns={'__file__':str(HERE/'probe.py'),'__name__':'probe_tests'}
exec(compile((HERE/'probe.py').read_bytes(),ns['__file__'],'exec'),ns)
NAME='tsl9_feature_state_records_provider_105c4'
LLD=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe')
COMMON=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-Oz','-mllvm','-enable-machine-outliner=never','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-relax','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-x']
FIXED=['-ffixed-x'+str(i) for i in list(range(1,10))+list(range(16,32))]
PROFILES={'c':COMMON+['c','-std=c11']+FIXED,'cpp':COMMON+['c++','-std=c++17','-fno-exceptions']+FIXED}

def independent(blob):
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
    if h[0][:7]!=b'\x7fELF\x01\x01\x01' or h[1:3]!=(1,243): raise ValueError('identity')
    rows=[struct.unpack_from('<10I',blob,h[6]+i*40) for i in range(h[12])]
    names=rows[h[13]]; names=blob[names[4]:names[4]+names[5]]
    def text(b,n): return b[n:b.index(b'\0',n)].decode()
    idx=[i for i,r in enumerate(rows) if text(names,r[0])=='.llvm_addrsig']
    if len(idx)!=1: raise ValueError('signature')
    sec=rows[idx[0]]; tables=[(i,r) for i,r in enumerate(rows) if r[1]==2]
    if len(tables)!=1: raise ValueError('symtab')
    ti,t=tables[0]; s=rows[t[6]]; strings=blob[s[4]:s[4]+s[5]]
    symbols=[]
    for i in range(t[5]//16):
        no,val,size,info,other,shndx=struct.unpack_from('<IIIBBH',blob,t[4]+16*i)
        symbols.append((text(strings,no),val,size,info,other,shndx))
    raw=blob[sec[4]:sec[4]+sec[5]]; entries=[]; i=0
    while i<len(raw):
        start=i; v=0
        for n in range(5):
            byte=raw[i]; i+=1; v+=(byte&127)<<(7*n)
            if byte<128: break
        else: raise ValueError('uleb')
        entries.append((start,raw[start:i].hex(),v))
    return h,sec,ti,symbols,raw,entries

def independent_symbols(blob):
    h,sec,ti,symbols,raw,entries=independent(blob)
    rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    names=rows[h[13]]; names=blob[names[4]:names[4]+names[5]]
    result=[]
    for i,(name,value,size,info,other,shndx) in enumerate(symbols):
        if shndx<len(rows):
            start=rows[shndx][0]; section=names[start:names.index(b'\0',start)].decode()
        else: section={0xfff1:'SHN_ABS',0xfff2:'SHN_COMMON'}[shndx]
        result.append(dict(index=i,name=name,value=value,size=size,bind=info>>4,type=info&15,other=other,shndx=shndx,section=section))
    return result

def independent_mappings(source_blob, output_blob):
    entries=independent(source_blob)[5]
    inputs=independent_symbols(source_blob); outputs=independent_symbols(output_blob)
    return [dict(input_index=index,input_symbol=inputs[index],
                 output_name_matches=[s for s in outputs if s['name']==inputs[index]['name']])
            for _,_,index in entries]

def compare_mapping(actual, expected):
    if actual!=expected: raise ValueError('mapping mismatch')

EXPECTED_OBSERVATION={
    'input_entries':112, 'unique_input_names':112, 'unique_output_matches':112,
    'indices_unequal':112, 'positional_entries':112, 'positional_numeric_same':35,
    'positional_names_same':0,
    'original_sha256':'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
    'combined_sha256':'80f97123fe3114833a37f59005207a1e5f9c1b50efb53dec5d6437d876273204',
}

def observation_summary(mappings, positional, original_hash, combined_hash):
    joined=mappings['split']+mappings['leaf']
    return {
        'input_entries':len(joined),
        'unique_input_names':len({m['input_symbol']['name'] for m in joined}),
        'unique_output_matches':sum(len(m['output_name_matches'])==1 and m['output_name_matches'][0]['name']==m['input_symbol']['name'] for m in joined),
        'indices_unequal':sum(len(m['output_name_matches'])==1 and m['input_index']!=m['output_name_matches'][0]['index'] for m in joined),
        'positional_entries':len(positional),
        'positional_numeric_same':sum(a['index']==b['index'] for a,b in positional),
        'positional_names_same':sum(a['numeric_symtab_candidate']['name']==b['numeric_symtab_candidate']['name'] for a,b in positional),
        'original_sha256':original_hash, 'combined_sha256':combined_hash,
    }

def verify_observation(summary):
    if summary!=EXPECTED_OBSERVATION: raise ValueError('observation statistics or object hash mismatch')

def independent_observation(blobs):
    mappings={source:independent_mappings(blobs[source],blobs['combined']) for source in ('split','leaf')}
    entries=[]
    for label in ('original','combined'):
        symbols=independent_symbols(blobs[label])
        entries.append([{'index':index,'numeric_symtab_candidate':symbols[index]} for _,_,index in independent(blobs[label])[5]])
    if len(entries[0])!=len(entries[1]): raise ValueError('positional entry count mismatch')
    return observation_summary(mappings,list(zip(*entries)),*(hashlib.sha256(blobs[k]).hexdigest() for k in ('original','combined')))

def reported_observation(case):
    return observation_summary(case['mappings'],[(row['original'],row['combined_numeric_only']) for row in case['positional_comparison']],case['objects']['original']['sha256'],case['objects']['combined']['sha256'])

def independent_final(blob):
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
    if h[0][:7]!=b'\x7fELF\x01\x01\x01' or h[1:3]!=(2,243): raise ValueError('final identity')
    rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    tables=[r for r in rows if r[1]==2]
    if len(tables)!=1: raise ValueError('final symtab')
    tab=tables[0]; st=rows[tab[6]]; strings=blob[st[4]:st[4]+st[5]]; result=[]
    for i in range(tab[5]//16):
        no,val,size,info,other,idx=struct.unpack_from('<IIIBBH',blob,tab[4]+16*i)
        result.append(dict(index=i,name=strings[no:strings.index(b'\0',no)].decode(),value=val,size=size,info=info,other=other,shndx=idx))
    return result

def compare_sections(blob, reported):
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
    rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    names=rows[h[13]]; names=blob[names[4]:names[4]+names[5]]
    if len(rows)!=len(reported): raise ValueError('section count')
    keys=('type','flags','address','offset','size','link','info','align','entsize')
    for i,(r,s) in enumerate(zip(rows,reported)):
        end=names.index(b'\0',r[0]); name=names[r[0]:end].decode()
        raw=b'' if r[1]==8 else blob[r[4]:r[4]+r[5]]
        if r[1]!=8 and len(raw)!=r[5]: raise ValueError('section bounds')
        if s['index']!=i or s['name']!=name or any(s[k]!=v for k,v in zip(keys,r[1:])) or s['raw']!=raw.hex():
            raise ValueError('section report mismatch')

def independent_relocations(blob):
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
    rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    result=[]
    for i,r in enumerate(rows):
        if r[1] not in (4,9): continue
        width=12 if r[1]==4 else 8
        if r[6]>=len(rows) or rows[r[6]][1]!=2: raise ValueError('relocation sh_link')
        if not 0<r[7]<len(rows): raise ValueError('relocation sh_info')
        if r[9]!=width or r[5]%width: raise ValueError('relocation entry size')
        if r[4]+r[5]>len(blob): raise ValueError('relocation extent')
        entries=[]
        for n in range(r[5]//width):
            vals=struct.unpack_from('<IIi' if r[1]==4 else '<II',blob,r[4]+n*width)
            offset,info=vals[:2]
            if info>>8>=rows[r[6]][5]//16: raise ValueError('relocation symbol index')
            if offset>=rows[r[7]][5]: raise ValueError('relocation target offset')
            item={'offset':offset,'symbol_index':info>>8,'type':info&255}
            if r[1]==4: item['addend']=vals[2]
            entries.append(item)
        result.append({'section':i,'type':r[1],'link':r[6],'target':r[7],'entries':entries})
    return result

def compare_entry_metadata(blob, obj):
    h,sec,ti,symbols,raw,entries=independent(blob)
    rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    names=rows[h[13]]; names=blob[names[4]:names[4]+names[5]]
    if obj['addrsig']['section']>=len(rows) or rows[obj['addrsig']['section']]!=sec or obj['addrsig']['link']!=sec[6]: raise ValueError('addrsig section/link')
    if len(entries)!=len(obj['addrsig']['entries']): raise ValueError('addrsig count')
    for (off,encoded,index),entry in zip(entries,obj['addrsig']['entries']):
        if index>=len(symbols): raise ValueError('addrsig index')
        name,value,size,info,other,shndx=symbols[index]
        section=(names[rows[shndx][0]:names.index(b'\0',rows[shndx][0])].decode() if shndx<len(rows) else {0xfff1:'SHN_ABS',0xfff2:'SHN_COMMON'}[shndx])
        expected=dict(index=index,name=name,value=value,size=size,bind=info>>4,type=info&15,other=other,shndx=shndx,section=section)
        resolution='linked' if sec[6]==ti else 'unlinked_numeric_lookup_only'
        if entry!={'offset':off,'bytes':encoded,'index':index,'numeric_symtab_candidate':expected,'resolution':resolution}: raise ValueError('entry metadata mismatch')

def verify_lld_matrix(report, captured, work):
    expected=[[str(LLD),'--help']]
    reported=[report['lld_help_command']['argv']]
    if report['lld_help']!=report['lld_help_command']['stdout']: raise ValueError('help report')
    for lang in ('c','cpp'):
        folder=work/lang; case=report['cases'][lang]
        for label,opts in (('combined',[]),('keep_unique',['--keep-unique='+NAME]),('icf_safe',['--icf=safe']),('icf_all',['--icf=all'])):
            expected.append(list(map(str,[LLD,'-r',*opts,'-o',folder/(label+'.o'),folder/'split.o',folder/'leaf.o'])))
            reported.append(case['commands'][label]['argv'])
        for source in ('original','combined','keep_unique'):
            for mode in ('none','safe','all'):
                for keep in (False,True):
                    label=source+'_'+mode+('_final_keep' if keep else '')
                    opts=['--keep-unique='+NAME] if keep else []
                    expected.append(list(map(str,[LLD,'--no-relax','--unresolved-symbols=ignore-all','--icf='+mode,'--print-icf-sections',*opts,'-e',NAME,'-o',folder/(label+'.elf'),folder/(source+'.o')])))
                    reported.append(case['final'][label]['argv'])
    if captured!=expected: raise ValueError('captured LLD argv matrix mismatch')
    if reported!=captured: raise ValueError('reported LLD argv mismatch')

class Tests(unittest.TestCase):
    def test_replay_and_raw_mutations(self):
        seen={}; observed={}; captured=[]; work=[]; real=subprocess.run
        def observe(argv,*args,**kw):
            cmd=list(map(str,argv))
            if Path(cmd[0])==ns['LD']:
                captured.append(cmd); work.append(Path(kw['cwd']))
            p=real(argv,*args,**kw)
            if p.returncode==0 and '-c' in cmd:
                output=Path(cmd[-1]); label=output.stem; lang=output.parent.name
                self.assertEqual(Path(cmd[0]),ns['CLANG']); extra=['-Dleaf='+NAME,'-nostdinc'] if label=='leaf' else []
                self.assertEqual(cmd[1:-4],PROFILES[lang]+extra); self.assertEqual(cmd[-4],'-c')
                src=Path(cmd[-3]).read_bytes(); data=ns['snapshot']()
                self.assertEqual(src, data['leaf'] if label=='leaf' else (data['owner'] if label=='original' else data['owner'].replace(ns['BLOCK'],b'',1)))
                seen[lang,label]=output.read_bytes()
            if '-o' in cmd and Path(cmd[0])==ns['LD']:
                out=Path(cmd[cmd.index('-o')+1]); lang=out.parent.name
                observed[lang,out.stem]=(p.returncode,p.stdout.decode('utf8','replace'),p.stderr.decode('utf8','replace'))
                if p.returncode==0: seen[lang,out.stem]=out.read_bytes()
            return p
        with mock.patch('subprocess.run',side_effect=observe): r=ns['run']()
        self.assertEqual((r['status'],r['passed'],r['checks_passed'],r['observation_complete']),('INCOMPLETE_FAIL_CLOSED',False,False,True))
        self.assertEqual(r['profiles'],PROFILES)
        self.assertTrue(work); self.assertTrue(all(x==work[0] for x in work))
        verify_lld_matrix(r,captured,work[0])
        for change in ('remove','move','wrong'):
            fake=copy.deepcopy(r); argv=fake['cases']['c']['commands']['keep_unique']['argv']
            opt='--keep-unique='+NAME
            if change=='remove': argv.remove(opt)
            elif change=='move': argv.remove(opt); argv.append(opt)
            else: argv[argv.index(opt)]='--keep-unique=wrong'
            with self.assertRaisesRegex(ValueError,'reported LLD argv mismatch'): verify_lld_matrix(fake,captured,work[0])
            forged=copy.deepcopy(captured); forged[2]=argv
            with self.assertRaisesRegex(ValueError,'captured LLD argv matrix mismatch'): verify_lld_matrix(fake,forged,work[0])
        for field in ('entry','output','flag','input_order'):
            fake=copy.deepcopy(r); argv=fake['cases']['c']['final']['original_safe_final_keep']['argv']
            if field=='entry': argv[argv.index('-e')+1]='wrong_target'
            elif field=='output': argv[argv.index('-o')+1]+='.wrong'
            elif field=='flag': argv[argv.index('--icf=safe')]='--icf=none'
            else: argv[-1],argv[-2]=argv[-2],argv[-1]
            with self.assertRaisesRegex(ValueError,'reported LLD argv mismatch'): verify_lld_matrix(fake,captured,work[0])
        for lang in ('c','cpp'):
            c=r['cases'][lang]
            for label in ('combined','keep_unique','icf_safe','icf_all'):
                cmd=c['commands'][label]
                self.assertEqual((cmd['exit'],cmd['stdout'],cmd['stderr']),observed[lang,label])
            for label in ('icf_safe','icf_all'):
                self.assertEqual(c['commands'][label]['exit'],1)
                self.assertIn('-r and --icf may not be used together',c['commands'][label]['stderr'])
            self.assertEqual(seen[lang,'combined'],seen[lang,'keep_unique'])
            for label in ('original','split','leaf','combined','keep_unique'):
                blob=seen[lang,label]; h,sec,ti,symbols,raw,entries=independent(blob); obj=c['objects'][label]
                self.assertEqual(obj['sha256'],hashlib.sha256(blob).hexdigest()); self.assertEqual(obj['symtab_index'],ti)
                compare_sections(blob,obj['sections'])
                self.assertEqual(obj['relocations'],independent_relocations(blob))
                if label in ('original','leaf'):
                    target=next(s['shndx'] for s in obj['symbols'] if s['name']==NAME)
                    self.assertFalse(any(x['target']==target and x['entries'] for x in independent_relocations(blob)))
                compare_entry_metadata(blob,obj)
                for field in ('index','name','value','size','bind','type','other','shndx','section'):
                    if obj['addrsig']['entries']:
                        bad=copy.deepcopy(obj); meta=bad['addrsig']['entries'][0]['numeric_symtab_candidate']
                        meta[field]=meta[field]+'x' if isinstance(meta[field],str) else meta[field]+1
                        with self.assertRaisesRegex(ValueError,'entry metadata mismatch'): compare_entry_metadata(blob,bad)
                if obj['addrsig']['entries']:
                    bad=copy.deepcopy(obj); bad['addrsig']['entries'][0]['resolution']='forged'
                    with self.assertRaisesRegex(ValueError,'entry metadata mismatch'): compare_entry_metadata(blob,bad)
                # Verify the independent comparison rejects both report and ELF header mutations.
                for field,delta in (('offset',1),('size',1)):
                    changed=copy.deepcopy(obj['sections']); changed[1][field]+=delta
                    with self.assertRaisesRegex(ValueError,'section report mismatch'): compare_sections(blob,changed)
                    mutated=bytearray(blob); pos=h[6]+40+({'offset':16,'size':20}[field])
                    struct.pack_into('<I',mutated,pos,struct.unpack_from('<I',mutated,pos)[0]+delta)
                    with self.assertRaises(ValueError): compare_sections(mutated,obj['sections'])
                self.assertEqual(sec[6],ti if label in ('original','split','leaf') else 0)
                self.assertEqual(obj['addrsig']['raw'],raw.hex()); self.assertEqual(len(entries),len(obj['addrsig']['entries']))
                self.assertEqual(obj['symbols'],independent_symbols(blob))
                self.assertEqual(c['negative_offsets'][label],[e[0] for e in entries])
                for (off,encoded,index),reported in zip(entries,obj['addrsig']['entries']):
                    self.assertEqual((reported['offset'],reported['bytes'],reported['index']),(off,encoded,index))
                    self.assertEqual(reported['numeric_symtab_candidate']['name'],symbols[index][0])
                    mutated=bytearray(blob); mutated[sec[4]+off]^=1
                    self.assertEqual(len(mutated),len(blob))
                    with self.assertRaisesRegex(ValueError,'^raw bytes differ$'): ns['strict_same'](blob,mutated)
                # Real sh_link mutation, all other bytes unchanged.
                mutated=bytearray(blob); struct.pack_into('<I',mutated,h[6]+40*obj['addrsig']['section']+24,0 if sec[6] else ti)
                with self.assertRaisesRegex(ValueError,'^raw bytes differ$'): ns['strict_same'](blob,mutated)
            summary=independent_observation({label:seen[lang,label] for label in ('original','split','leaf','combined')})
            verify_observation(summary)
            self.assertEqual(reported_observation(c),summary)
            # The fixed expectations must reject every wrong statistic and each wrong object hash.
            for field,value in summary.items():
                bad=copy.deepcopy(summary); bad[field]=('0'*64 if isinstance(value,str) else value+1)
                with self.assertRaisesRegex(ValueError,'^observation statistics or object hash mismatch$'): verify_observation(bad)
            # Exercise the aggregation against changed underlying mapping/positional fields too.
            for field in ('unique_input_names','unique_output_matches','indices_unequal','positional_numeric_same','positional_names_same'):
                bad=copy.deepcopy(c)
                if field=='unique_input_names':
                    maps=bad['mappings']['split']; maps[0]['input_symbol']['name']=maps[1]['input_symbol']['name']
                elif field=='unique_output_matches': bad['mappings']['split'][0]['output_name_matches']=[]
                elif field=='indices_unequal':
                    m=bad['mappings']['split'][0]; m['output_name_matches'][0]['index']=m['input_index']
                elif field=='positional_numeric_same':
                    row=next(x for x in bad['positional_comparison'] if not x['same_numeric_index']); row['combined_numeric_only']['index']=row['original']['index']
                else:
                    row=bad['positional_comparison'][0]; row['combined_numeric_only']['numeric_symtab_candidate']['name']=row['original']['numeric_symtab_candidate']['name']
                with self.assertRaisesRegex(ValueError,'^observation statistics or object hash mismatch$'): verify_observation(reported_observation(bad))
            for label in ('original','combined'):
                bad=copy.deepcopy(c); bad['objects'][label]['sha256']='0'*64
                with self.assertRaisesRegex(ValueError,'^observation statistics or object hash mismatch$'): verify_observation(reported_observation(bad))
            a=c['objects']['original']['addrsig']['entries']; b=c['objects']['combined']['addrsig']['entries']
            self.assertEqual(len(c['positional_comparison']),max(len(a),len(b)))
            for i,row in enumerate(c['positional_comparison']):
                self.assertEqual(row['original'],a[i]); self.assertEqual(row['combined_numeric_only'],b[i])
                self.assertEqual(row['same_numeric_index'],a[i]['index']==b[i]['index'])
                self.assertEqual(row['same_numeric_name'],a[i]['numeric_symtab_candidate']['name']==b[i]['numeric_symtab_candidate']['name'])
            self.assertEqual(c['objects']['combined']['addrsig']['raw'],c['objects']['split']['addrsig']['raw']+c['objects']['leaf']['addrsig']['raw'])
            self.assertEqual(set(c['mappings']),{'original','split','leaf'})
            for source in ('original','split','leaf'):
                expected=independent_mappings(seen[lang,source],seen[lang,'combined'])
                actual=c['mappings'][source]
                self.assertEqual(len(actual),len(expected))
                for m,want in zip(actual,expected):
                    compare_mapping(m,want)
                    # Exercise every scalar in every mapping, including each candidate.
                    paths=[('input_index',), *[('input_symbol',k) for k in want['input_symbol']]]
                    paths += [('output_name_matches',i,k) for i,s in enumerate(want['output_name_matches']) for k in s]
                    for path in paths:
                        bad=copy.deepcopy(m); parent=bad
                        for key in path[:-1]: parent=parent[key]
                        key=path[-1]; value=parent[key]
                        parent[key]=value+'x' if isinstance(value,str) else value+1
                        with self.assertRaisesRegex(ValueError,'^mapping mismatch$'): compare_mapping(bad,want)
                    bad=copy.deepcopy(m); bad['extra']=0
                    with self.assertRaisesRegex(ValueError,'^mapping mismatch$'): compare_mapping(bad,want)
                    bad=copy.deepcopy(m); del bad['input_index']
                    with self.assertRaisesRegex(ValueError,'^mapping mismatch$'): compare_mapping(bad,want)
                    bad=copy.deepcopy(m); bad['output_name_matches'].append(copy.deepcopy(want['input_symbol']))
                    with self.assertRaisesRegex(ValueError,'^mapping mismatch$'): compare_mapping(bad,want)
            joined=[(source,e,m) for source in ('split','leaf') for e,m in zip(c['objects'][source]['addrsig']['entries'],c['mappings'][source])]
            self.assertEqual(len(c['concatenated_entry_comparison']),len(joined))
            for i,(source,e,m) in enumerate(joined):
                row=c['concatenated_entry_comparison'][i]; out=c['objects']['combined']['addrsig']['entries'][i]
                self.assertEqual((row['position'],row['input_object'],row['input_entry'],row['output_entry_numeric_only'],row['output_name_matches']),(i,source,e,out,m['output_name_matches']))
                self.assertEqual(row['numeric_index_equals_unique_named_output'],len(m['output_name_matches'])==1 and out['index']==m['output_name_matches'][0]['index'])
            final=c['final']; labels=[]
            for source in ('original','combined','keep_unique'):
                for mode in ('none','safe','all'):
                    for keep in (False,True):
                        label=source+'_'+mode+('_final_keep' if keep else ''); labels.append(label); row=final[label]
                        self.assertEqual((row['exit'],row['stdout'],row['stderr']),observed[lang,label])
                        if mode=='all':
                            self.assertEqual(row['exit'],1)
                            self.assertIn('relocation',row['stderr']); self.assertIn('out of range',row['stderr'])
                            self.assertNotIn('sha256',row); self.assertNotIn((lang,label),seen)
                        else:
                            self.assertEqual(row['exit'],0); blob=seen[lang,label]
                            self.assertEqual(row['sha256'],hashlib.sha256(blob).hexdigest())
                            self.assertEqual(row['symbols'],independent_final(blob))
                            self.assertEqual(row['stdout'],'')
                            if mode=='safe' and source!='original': self.assertIn('conservatively ignores SHT_LLVM_ADDRSIG',row['stderr'])
                            else: self.assertEqual(row['stderr'],'')
            comparisons=c['final_comparisons']; self.assertEqual(len(comparisons),len(labels)*(len(labels)-1)//2)
            expected=[]
            for i,left in enumerate(labels):
                for right in labels[i+1:]:
                    equal=seen[lang,left]==seen[lang,right] if (lang,left) in seen and (lang,right) in seen else None
                    expected.append({'left':left,'right':right,'equal':equal})
            self.assertEqual(comparisons,expected)
            for mode in ('none','safe'):
                for keep in ('','_final_keep'):
                    self.assertNotEqual(seen[lang,'original_'+mode+keep],seen[lang,'combined_'+mode+keep])
                    self.assertEqual(seen[lang,'combined_'+mode+keep],seen[lang,'keep_unique_'+mode+keep])
                for source in ('original','combined','keep_unique'):
                    self.assertEqual(seen[lang,source+'_'+mode],seen[lang,source+'_'+mode+'_final_keep'])
            # Raw owner relocation records: exercise both ELF32 formats and each bound.
            blob=seen[lang,'original']; obj=c['objects']['original']; h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
            target=next(s['shndx'] for s in obj['symbols'] if s['name']==NAME)
            candidates=[x for x in obj['relocations'] if x['type']==4 and x['entries'] and all(e['offset']<len(bytes.fromhex(r['reference'])) for e in x['entries'])]
            self.assertTrue(candidates, 'owner must provide a genuine usable RELA section')
            rel=candidates[0]; sec=obj['sections'][rel['section']]; header=h[6]+40*rel['section']
            bad=bytearray(blob); struct.pack_into('<I',bad,header+28,target)
            parsed=ns['inspect'](bad)
            self.assertEqual(parsed['relocations'],independent_relocations(bad))
            with self.assertRaisesRegex(ValueError,'^target section has relocations$'): ns['check_target'](parsed,'original',bytes.fromhex(r['reference']))
            for where,value,reason in ((header+24,0,'relocation sh_link'),(header+28,0,'relocation sh_info'),(header+36,4,'relocation entry size'),(sec['offset'],obj['sections'][sec['info']]['size'],'relocation target offset'),(sec['offset']+4,(len(obj['symbols'])<<8)|1,'relocation symbol index')):
                bad=bytearray(blob); struct.pack_into('<I',bad,where,value)
                with self.assertRaisesRegex(ValueError,'^'+reason+'$'): ns['inspect'](bad)
                with self.assertRaisesRegex(ValueError,'^'+reason+'$'): independent_relocations(bad)
            bad=bytearray(blob); struct.pack_into('<I',bad,header+16,len(blob)+1)
            with self.assertRaisesRegex(ValueError,'section bounds'): ns['inspect'](bad)
            with self.assertRaisesRegex(ValueError,'relocation extent'): independent_relocations(bad)
            # Convert the genuine first record to REL without inventing target bytes.
            rel_blob=bytearray(blob); struct.pack_into('<I',rel_blob,header+4,9)
            struct.pack_into('<I',rel_blob,header+20,8); struct.pack_into('<I',rel_blob,header+36,8)
            rel_parsed=ns['inspect'](rel_blob)
            self.assertEqual(rel_parsed['relocations'],independent_relocations(rel_blob))
            self.assertTrue(any(x['section']==rel['section'] and x['type']==9 for x in rel_parsed['relocations']))
            bad=bytearray(rel_blob); struct.pack_into('<I',bad,header+28,target)
            with self.assertRaisesRegex(ValueError,'^target section has relocations$'): ns['check_target'](ns['inspect'](bad),'original',bytes.fromhex(r['reference']))
            bad=bytearray(rel_blob); struct.pack_into('<I',bad,header+16,len(blob)+1)
            with self.assertRaisesRegex(ValueError,'section bounds'): ns['inspect'](bad)
            with self.assertRaisesRegex(ValueError,'relocation extent'): independent_relocations(bad)
            for where,value,reason in ((header+24,0,'relocation sh_link'),(header+28,0,'relocation sh_info'),(header+36,12,'relocation entry size'),(sec['offset'],obj['sections'][sec['info']]['size'],'relocation target offset'),(sec['offset']+4,(len(obj['symbols'])<<8)|1,'relocation symbol index')):
                bad=bytearray(rel_blob); struct.pack_into('<I',bad,where,value)
                with self.assertRaisesRegex(ValueError,'^'+reason+'$'): ns['inspect'](bad)
                with self.assertRaisesRegex(ValueError,'^'+reason+'$'): independent_relocations(bad)
            # Mutate the actual symbol-table records and section flags, not parsed dicts.
            for kind in ('original','leaf','split'):
                blob=seen[lang,kind]; obj=c['objects'][kind]; sym=next(s for s in obj['symbols'] if s['name']==NAME)
                tab=obj['sections'][obj['symtab_index']]; base=tab['offset']+16*sym['index']
                for offset,mask in ((0,1),(4,1),(8,1),(12,0x10),(12,1),(13,1),(14,1)):
                    bad=bytearray(blob); bad[base+offset]^=mask
                    with self.assertRaises(ValueError, msg=(kind,offset,mask)): ns['check_target'](ns['inspect'](bad),kind,bytes.fromhex(r['reference']))
                if kind!='split':
                    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
                    for offset in (4,8): # section type, flags
                        bad=bytearray(blob); bad[h[6]+40*sym['shndx']+offset]^=1
                        with self.assertRaises(ValueError): ns['check_target'](ns['inspect'](bad),kind,bytes.fromhex(r['reference']))
        self.assertEqual(ns['snapshot'](),ns['snapshot']())
        # Each CLI invocation is a separate replay. Compare every structured ELF field,
        # symbol, entry and mapping with the independently checked fresh replay above.
        for opt in ('-B','-OB'):
            p=subprocess.run([sys.executable,opt,str(HERE/'probe.py')],capture_output=True,text=True,timeout=180)
            self.assertEqual(p.returncode,1,p.stderr); result=json.loads(p.stdout)
            self.assertIs(result['passed'],False); self.assertIs(result['checks_passed'],False)
            self.assertIs(result['observation_complete'],True)
            for lang in ('c','cpp'):
                case=result['cases'][lang]; baseline=r['cases'][lang]
                for field in ('objects','mappings','positional_comparison','concatenated_entry_comparison'):
                    self.assertEqual(case[field],baseline[field],(opt,lang,field))
                verify_observation(reported_observation(case))

    def test_real_cli_fail_closed(self):
        for opt in ('-B','-OB'):
            # A relocated real CLI cannot find pinned inputs; its exception must also fail closed.
            with tempfile.TemporaryDirectory(dir=HERE) as t:
                script=Path(t)/'probe.py'; script.write_bytes((HERE/'probe.py').read_bytes())
                p=subprocess.run([sys.executable,opt,str(script)],capture_output=True,text=True,timeout=180)
                self.assertEqual(p.returncode,1,p.stderr); result=json.loads(p.stdout)
                self.assertIs(result['passed'],False); self.assertIs(result['checks_passed'],False)
                self.assertIn('error',result)

    def test_uleb_and_fail_closed(self):
        self.assertEqual([x['index'] for x in ns['uleb'](b'\x80\x01\xff\xff\xff\xff\x0f')],[128,0xffffffff])
        for data in (b'\x80',b'\xff\xff\xff\xff\x10',b'\x80\x80\x80\x80\x80\x00'):
            with self.assertRaises(ValueError): ns['uleb'](data)
        with self.assertRaisesRegex(ValueError,'length mismatch'): ns['strict_same'](b'a',b'aa')
        with mock.patch.dict(ns['PINS'],{'owner':(ns['PINS']['owner'][0],'0'*64)}):
            with self.assertRaisesRegex(ValueError,'owner pin'): ns['snapshot']()
        with self.assertRaises(ValueError): ns['inspect'](b'\x7fELF')

if __name__=='__main__': unittest.main(verbosity=2)
