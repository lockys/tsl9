#!/usr/bin/env python3
"""Offline ELF observations. Never execute generated RISC-V artifacts."""
import hashlib, json, os, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG, LD = TOOLS/'clang.exe', TOOLS/'ld.lld.exe'
PINS = {
 'manifest': ('src/source-build-manifest.json','466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
 'leaf': ('experiments/v4160-new-leaf-turn/leaf.c','e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
 'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin','0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
 'owner': ('src/native/receive/feature_state_records.c','19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3')}
TOOL_PINS = {CLANG:'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', LD:'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
NAME = 'tsl9_feature_state_records_provider_105c4'
BLOCK = b'''REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}
'''

def need(v, msg):
    if not v: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def snapshot():
    data={k:(ROOT/p).read_bytes() for k,(p,_) in PINS.items()}
    for k,(_,h) in PINS.items(): need(sha(data[k])==h,k+' pin')
    for p,h in TOOL_PINS.items(): need(sha(p.read_bytes())==h,p.name+' pin')
    return data

def uleb(raw):
    out=[]; p=0
    while p<len(raw):
        start=p; value=0
        for i in range(5):
            need(p<len(raw),'ULEB truncated')
            b=raw[p]; p+=1
            need(i!=4 or b<=15,'ULEB32 overflow')
            value |= (b&127)<<(7*i)
            if b<128: break
        else: raise ValueError('ULEB32 overflow')
        out.append({'offset':start,'bytes':raw[start:p].hex(),'index':value})
    return out

def inspect(data):
    def unpack(fmt, off):
        need(0<=off<=len(data)-struct.calcsize(fmt),'ELF bounds')
        return struct.unpack_from(fmt,data,off)
    h=unpack('<16sHHIIIIIHHHHHH',0)
    need(h[0]==b'\x7fELF\x01\x01\x01'+bytes(9) and h[1:4]==(1,243,1),'ELF identity')
    need(h[4]==0 and h[5]==0 and h[7]==1 and h[8]==52 and h[10]==0 and h[11]==40 and h[12]>0 and h[13]<h[12],'ELF header')
    need(h[6]+40*h[12]<=len(data),'section table bounds')
    rows=[unpack('<10I',h[6]+40*i) for i in range(h[12])]
    def content(r):
        if r[1]==8: return b''
        need(r[4]+r[5]<=len(data),'section bounds')
        return data[r[4]:r[4]+r[5]]
    def text(b,n):
        need(n<len(b),'string offset'); end=b.find(b'\0',n); need(end>=0,'string termination')
        return b[n:end].decode('utf8')
    need(rows[h[13]][1]==3,'section names')
    names=content(rows[h[13]])
    secs=[dict(index=i,name=text(names,r[0]),type=r[1],flags=r[2],address=r[3],offset=r[4],size=r[5],link=r[6],info=r[7],align=r[8],entsize=r[9],raw=content(r).hex()) for i,r in enumerate(rows)]
    tables={}
    for i,r in enumerate(rows):
        if r[1]!=2: continue
        need(r[6]<len(rows) and rows[r[6]][1]==3 and r[9]==16 and r[5]%16==0,'symtab metadata')
        strings=content(rows[r[6]]); tab=[]
        for n in range(r[5]//16):
            no,val,size,info,other,idx=unpack('<IIIBBH',r[4]+16*n)
            need(idx<len(rows) or idx in (0xfff1,0xfff2),'unsupported symbol section')
            section=secs[idx]['name'] if idx<len(rows) else {0xfff1:'SHN_ABS',0xfff2:'SHN_COMMON'}[idx]
            tab.append(dict(index=n,name=text(strings,no),value=val,size=size,bind=info>>4,type=info&15,other=other,shndx=idx,section=section))
        tables[i]=tab
    need(len(tables)==1,'symtab inventory')
    relocations=[]
    for i,r in enumerate(rows):
        if r[1] not in (4,9): continue
        size=12 if r[1]==4 else 8
        need(r[6] in tables,'relocation sh_link')
        need(0<r[7]<len(rows),'relocation sh_info')
        need(r[9]==size and r[5]%size==0,'relocation entry size')
        need(r[4]+r[5]<=len(data),'relocation extent')
        entries=[]
        for n in range(r[5]//size):
            fields=unpack('<IIi' if r[1]==4 else '<II',r[4]+n*size)
            offset,info=fields[:2]; symbol=info>>8
            need(symbol<len(tables[r[6]]),'relocation symbol index')
            need(offset<rows[r[7]][5],'relocation target offset')
            entry={'offset':offset,'symbol_index':symbol,'type':info&255}
            if r[1]==4: entry['addend']=fields[2]
            entries.append(entry)
        relocations.append({'section':i,'type':r[1],'link':r[6],'target':r[7],'entries':entries})
    signatures=[s for s in secs if s['type']==0x6fff4c03 or s['name']=='.llvm_addrsig']
    need(len(signatures)==1 and signatures[0]['type']==0x6fff4c03 and signatures[0]['name']=='.llvm_addrsig','addrsig inventory')
    sig=signatures[0]; entries=uleb(bytes.fromhex(sig['raw']))
    # sh_link=0 output is not interpreted as a linked symtab. Numerical lookup is explicitly hypothetical.
    table_index=next(iter(tables)); table=tables[table_index]
    need(sig['link'] in (0,table_index),'addrsig sh_link')
    for entry in entries:
        index=entry['index']; need(index<len(table),'addrsig index out of bounds')
        entry['numeric_symtab_candidate']=table[index]
        entry['resolution']='linked' if sig['link']==table_index else 'unlinked_numeric_lookup_only'
    return {'sha256':sha(data),'size':len(data),'sections':secs,'symtab_index':table_index,'symbols':table,'relocations':relocations,'addrsig':dict(section=sig['index'],link=sig['link'],raw=sig['raw'],entries=entries)}

def check_target(obj, kind, ref):
    matches=[s for s in obj['symbols'] if s['name']==NAME]
    need(len(matches)==1,'target symbol inventory')
    s=matches[0]
    if kind=='split':
        need((s['value'],s['size'],s['bind'],s['type'],s['other'],s['shndx'])==(0,0,1,0,0,0),'split target undefined metadata')
        return
    need(kind in ('original','leaf'),'target kind')
    need((s['value'],s['size'],s['bind'],s['type'],s['other'])==(0,len(ref),1,2,0),'target symbol metadata')
    need(0<s['shndx']<len(obj['sections']) and s['shndx']<0xff00,'target defined section')
    sec=obj['sections'][s['shndx']]
    expected='.text.'+NAME if kind=='original' else '.leaf'
    need((sec['name'],sec['type'],sec['flags'])==(expected,1,6),'target section metadata')
    need(bytes.fromhex(sec['raw'])==ref,'target bytes')
    need(not any(r['target']==s['shndx'] and r['entries'] for r in obj['relocations']),'target section has relocations')

def strict_same(a,b):
    need(len(a)==len(b),'length mismatch')
    need(a==b,'raw bytes differ')

def final_symbols(data):
    need(len(data)>=52,'final bounds')
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',data)
    need(h[0]==b'\x7fELF\x01\x01\x01'+bytes(9) and h[1:4]==(2,243,1) and h[11]==40 and h[6]+40*h[12]<=len(data),'final identity')
    rows=[struct.unpack_from('<10I',data,h[6]+40*i) for i in range(h[12])]
    tabs=[r for r in rows if r[1]==2]; need(len(tabs)==1,'final symtab')
    r=tabs[0]; need(r[6]<len(rows) and rows[r[6]][1]==3 and r[9]==16 and r[5]%16==0,'final symtab metadata')
    st=rows[r[6]]; need(st[4]+st[5]<=len(data) and r[4]+r[5]<=len(data),'final table bounds'); strings=data[st[4]:st[4]+st[5]]
    symbols=[]
    for i in range(r[5]//16):
        no,val,size,info,other,idx=struct.unpack_from('<IIIBBH',data,r[4]+i*16)
        need(no<len(strings),'final string offset'); end=strings.find(b'\0',no); need(end>=0,'final string')
        symbols.append(dict(index=i,name=strings[no:end].decode('utf8'),value=val,size=size,info=info,other=other,shndx=idx))
    return symbols

def command(argv,d,env,success=True):
    p=subprocess.run([str(x) for x in argv],cwd=d,env=env,capture_output=True,timeout=90)
    if success: need(p.returncode==0,'command failed: '+p.stderr.decode('utf8','replace'))
    return {'argv':[str(x) for x in argv], 'exit':p.returncode, 'stdout':p.stdout.decode('utf8','replace'), 'stderr':p.stderr.decode('utf8','replace')}

def run():
    data=snapshot(); need(len(data['bin'])==76800,'bin size')
    ref=data['bin'][0x105c4-0x8000:0x105d0-0x8000]; need(ref.hex()=='034535007115133515008280','bin window')
    need(data['owner'].count(BLOCK)==1,'split definition identity')
    split=data['owner'].replace(BLOCK,b'',1)
    profiles=json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    need(set(profiles)=={'c','cpp'} and all(isinstance(profiles[k],list) and all(isinstance(s,str) for s in profiles[k]) for k in profiles),'profile')
    report={'status':'INCOMPLETE_FAIL_CLOSED','passed':False,'checks_passed':False,'pins':{k:sha(v) for k,v in data.items()},'tool_pins':{p.name:h for p,h in TOOL_PINS.items()},'split_sha256':sha(split),'profiles':profiles,'reference':ref.hex(),'cases':{}}
    with tempfile.TemporaryDirectory(prefix='work-',dir=HERE) as t:
        d=Path(t); env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}; env.update(TEMP=t,TMP=t,TMPDIR=t)
        report['lld_help_command']=command([LD,'--help'],d,env)
        report['lld_help']=report['lld_help_command']['stdout']
        for language in ('c','cpp'):
            folder=d/language; folder.mkdir(); raw={}; parsed={}; commands={}
            for name,source in [('original',data['owner']),('split',split),('leaf',data['leaf'])]:
                sub=folder/name; sub.mkdir(); src=sub/('leaf.c' if name=='leaf' else 'feature_state_records.c'); src.write_bytes(source)
                obj=folder/(name+'.o'); extra=['-Dleaf='+NAME,'-nostdinc'] if name=='leaf' else []
                commands[name]=command([CLANG,*profiles[language],*extra,'-c',src,'-o',obj],d,env)
                need(src.read_bytes()==source,'source snapshot changed')
                raw[name]=obj.read_bytes(); parsed[name]=inspect(raw[name]); need(parsed[name]['addrsig']['link']==parsed[name]['symtab_index'],'input sh_link')
            for variant,opts in [('combined',[]),('keep_unique',['--keep-unique='+NAME]),('icf_safe',['--icf=safe']),('icf_all',['--icf=all'])]:
                out=folder/(variant+'.o')
                cmd=command([LD,'-r',*opts,'-o',out,folder/'split.o',folder/'leaf.o'],d,env,success=False)
                commands[variant]=cmd
                if cmd['exit']==0:
                    raw[variant]=out.read_bytes(); parsed[variant]=inspect(raw[variant]); need(parsed[variant]['addrsig']['link']==0,'expected observed output sh_link=0')
                else: need(variant in ('icf_safe','icf_all'),'unexpected -r failure')
            for name in ('original','split','leaf'):
                check_target(parsed[name],name,ref)
            # Preserve actual ELF headers, tables and all other bytes. Change each actual entry byte,
            # one at a time; compare whole equal-length files, not synthetic summaries.
            controls={}
            for name in ('original','split','leaf','combined','keep_unique'):
                e=parsed[name]; sig=e['addrsig']; sec=e['sections'][sig['section']]; tests=[]
                strict_same(raw[name],raw[name])
                for entry in sig['entries']:
                    bad=None
                    for mask in (1,2,4,8,16,32,64):
                        candidate=bytearray(raw[name]); candidate[sec['offset']+entry['offset']]^=mask
                        try: altered=inspect(candidate)
                        except ValueError: continue
                        ae=altered['addrsig']['entries']
                        if len(ae)==len(sig['entries']) and [x['offset'] for x in ae]==[x['offset'] for x in sig['entries']] and altered['addrsig']['link']==sig['link']:
                            bad=candidate; break
                    need(bad is not None and len(bad)==len(raw[name]),'valid equal-length mutation unavailable')
                    try: strict_same(raw[name],bad)
                    except ValueError as exc: need(str(exc)=='raw bytes differ','wrong control rejection')
                    else: raise ValueError('entry mutation accepted')
                    tests.append(entry['offset'])
                controls[name]=tests
            need(parsed['combined']['addrsig']['raw']==parsed['split']['addrsig']['raw']+parsed['leaf']['addrsig']['raw'],'unexpected combined raw')
            positional=[]
            a=parsed['original']['addrsig']['entries']; b=parsed['combined']['addrsig']['entries']
            for i in range(max(len(a),len(b))):
                left=a[i] if i<len(a) else None; right=b[i] if i<len(b) else None
                positional.append({'position':i,'original':left,'combined_numeric_only':right,'same_numeric_index':left is not None and right is not None and left['index']==right['index'],'same_numeric_name':left is not None and right is not None and left['numeric_symtab_candidate']['name']==right['numeric_symtab_candidate']['name']})
            # For each input signature entry, record all output symbols with the same name;
            # anonymous and repeated names remain ambiguous, never silently joined.
            mappings={}
            outsyms=parsed['combined']['symbols']
            for name in ('original','split','leaf'):
                mappings[name]=[{'input_index':e['index'],'input_symbol':e['numeric_symtab_candidate'],
                    'output_name_matches':[s for s in outsyms if s['name']==e['numeric_symtab_candidate']['name']]} for e in parsed[name]['addrsig']['entries']]
            concatenated=[]
            out_entries=parsed['combined']['addrsig']['entries']; pos=0
            for name in ('split','leaf'):
                for e,m in zip(parsed[name]['addrsig']['entries'],mappings[name]):
                    out=out_entries[pos]; matches=m['output_name_matches']
                    concatenated.append({'position':pos,'input_object':name,'input_entry':e,'output_entry_numeric_only':out,
                        'output_name_matches':matches,'numeric_index_equals_unique_named_output':len(matches)==1 and out['index']==matches[0]['index']})
                    pos+=1
            need(pos==len(out_entries),'combined entry traversal')
            # Final links are static ICF probes, deliberately allow unresolved references;
            # they are not firmware images or runtime demonstrations.
            final={}; final_raw={}
            for source in ('original','combined','keep_unique'):
                for icf in ('none','safe','all'):
                    for keep in (False,True):
                        label=source+'_'+icf+('_final_keep' if keep else '')
                        out=folder/(label+'.elf'); opts=['--keep-unique='+NAME] if keep else []
                        final[label]=command([LD,'--no-relax','--unresolved-symbols=ignore-all','--icf='+icf,'--print-icf-sections',*opts,'-e',NAME,'-o',out,folder/(source+'.o')],d,env,success=False)
                        if final[label]['exit']==0:
                            blob=out.read_bytes(); final_raw[label]=blob; final[label]['sha256']=sha(blob); final[label]['symbols']=final_symbols(blob)
            # Compare every successful pair by complete bytes; failed links have no comparable artifact.
            comparisons=[]
            labels=list(final)
            for i,left in enumerate(labels):
                for right in labels[i+1:]:
                    comparisons.append({'left':left,'right':right,'equal':final_raw[left]==final_raw[right] if left in final_raw and right in final_raw else None})
            report['cases'][language]={'commands':commands,'objects':parsed,'positional_comparison':positional,'mappings':mappings,'concatenated_entry_comparison':concatenated,'negative_offsets':controls,'final':final,'final_comparisons':comparisons}
        need(snapshot()==data,'input changed')
    report['observation_complete']=True
    report['checks_passed']=all(row['exit']==0 for case in report['cases'].values() for row in case['final'].values()) and all(case['commands'][mode]['exit']==0 for case in report['cases'].values() for mode in ('combined','keep_unique','icf_safe','icf_all'))
    return report

def main():
    try: r=run()
    except Exception as e: r={'status':'INCOMPLETE_FAIL_CLOSED','passed':False,'checks_passed':False,'error':type(e).__name__+': '+str(e)}
    print(json.dumps(r,indent=2)); return 1
if __name__=='__main__': sys.exit(main())
