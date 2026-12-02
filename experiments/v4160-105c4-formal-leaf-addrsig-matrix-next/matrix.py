#!/usr/bin/env python3
"""Compile only host-side; generated RISC-V ET_REL objects are never executed."""
import hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LEAF = ROOT / 'experiments/v4160-105c4-formal-transform-proof/leaf.c'
HISTORY = ROOT / 'experiments/v4160-105c4-owner-delta-diagnostic-next/result.json'
PARSER = ROOT / 'experiments/v4160-105c4-addrsig-remap-next/probe.py'
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
PINS = {LEAF:'f017d1ac69286547a4dd2e723788a2be870e0b4f181b8c5a38a133681c5efead', HISTORY:'efa28553bdca2a5726d765a502840884751e71d1b0912b1c84371039290500df', PARSER:'2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529', CLANG:'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'}
NAME = 'tsl9_feature_state_records_provider_105c4'

def require(ok, message):
    if not ok: raise ValueError(message)

def sha(b): return hashlib.sha256(b).hexdigest()
def pinned(path):
    b = path.read_bytes(); require(sha(b) == PINS[path], 'pin mismatch'); return b

def variants(b):
    require(b.count(b'uint32_t tsl9_feature') == 1 and b.count(b'p[3] == 4') == 1, 'source shape')
    pointer = b'\n__attribute__((used)) uint32_t (*taken_pointer)(const volatile uint8_t *) = '
    return {'exact':b, 'used':b.replace(b'uint32_t tsl9_feature', b'__attribute__((used)) uint32_t tsl9_feature', 1),
            'pointer':b + pointer + NAME.encode() + b';\n',
            'pointer_nonused':b + pointer.replace(b'__attribute__((used)) ',b'') + NAME.encode() + b';\n',
            'wrong':b + b'\n#ifdef __cplusplus\nextern "C"\n#endif\nuint32_t other_leaf(const volatile uint8_t *);\n' + pointer + b'other_leaf;\n',
            'mutant':b.replace(b'p[3] == 4', b'p[3] == 5', 1)}

def profiles(data):
    rows = json.loads(data)['commands']
    out = {}
    for lang in ('c','cpp'):
        matches = [r for r in rows if r['tag'] == lang+'-leaf-compile']
        require(len(matches)==1 and matches[0]['exit']==0, 'historical command')
        a = matches[0]['argv']; require(a.count('-MD')==1 and '-c' in a, 'historical flags')
        flags = a[1:a.index('-MD')]
        require(flags.count('-x')==1 and flags[flags.index('-x')+1]==('c' if lang=='c' else 'c++'), 'language')
        require(('-std=c11' if lang=='c' else '-std=c++17') in flags and not any(x.startswith('-D') for x in flags), 'profile')
        out[lang]=flags
    return out

def summarize(obj):
    sig=obj['addrsig']; require(sig['link']==obj['symtab_index'], 'unlinked addrsig')
    symbols=obj['symbols']; matches=[s for s in symbols if s['name']==NAME]
    require(len(matches)==1, 'provider inventory'); s=matches[0]
    require(s['type']==2 and 0<s['shndx']<len(obj['sections']), 'provider definition')
    sec=obj['sections'][s['shndx']]; raw=bytes.fromhex(sec['raw'])
    require(s['value']+s['size']<=len(raw), 'provider bounds')
    return {'sha256':obj['sha256'], 'addrsig_link':sig['link'], 'symtab_index':obj['symtab_index'],
      'addrsig_section':obj['sections'][sig['section']], 'addrsig_hex':sig['raw'], 'addrsig_entries':[{'index':e['index'], 'symbol':symbols[e['index']]} for e in sig['entries']],
      'code_hex':raw[s['value']:s['value']+s['size']].hex(), 'provider':s, 'provider_section':sec,
      'symbols':symbols, 'allocated_sections':[x for x in obj['sections'] if x['flags']&2],
      'relocations':[dict(section=obj['sections'][r['section']], type=r['type'], link=r['link'], target=r['target'], entries=[dict(e, symbol=symbols[e['symbol_index']]) for e in r['entries']]) for r in obj['relocations']]}

def check(rows):
    for label,row in rows.items():
        s=row['provider']; sec=row['provider_section']
        require((s['name'],s['bind'],s['type'],s['other'],s['value'],s['size'],s['shndx'])==(NAME,1,2,0,0,12,sec['index']), 'provider metadata')
        expected_code='034535006d15133515008280' if label=='mutant' else '034535007115133515008280'
        require(tuple(sec[k] for k in ('name','type','flags','address','size','link','info','align','entsize','raw'))==('.text.'+NAME,1,6,0,12,0,0,2,0,expected_code), 'provider section metadata')
        sig=row['addrsig_section']
        require(tuple(sig[k] for k in ('name','type','flags','address','size','link','info','align','entsize','raw'))==('.llvm_addrsig',0x6fff4c03,0x80000000,0,len(bytes.fromhex(row['addrsig_hex'])),row['symtab_index'],0,1,0,row['addrsig_hex']), 'addrsig section metadata')
        require(row['addrsig_link']==row['symtab_index'], 'unlinked addrsig')
        raw=bytes.fromhex(sec['raw'])
        require(s['value']+s['size']<=len(raw) and row['code_hex']==raw[s['value']:s['value']+s['size']].hex(), 'provider code slice')
    base=rows['exact']; require(base['code_hex']=='034535007115133515008280','reference discrepancy')
    for label in ('used','pointer','pointer_nonused','wrong'): require(rows[label]['code_hex']==base['code_hex'], 'positive code discrepancy')
    require(rows['mutant']['code_hex']!=base['code_hex'], 'mutant discrepancy')
    expected={'exact':[], 'used':[NAME], 'pointer':[NAME,'taken_pointer'], 'pointer_nonused':[NAME], 'wrong':['other_leaf','taken_pointer'], 'mutant':[]}
    for label,names in expected.items():
        require([e['symbol']['name'] for e in rows[label]['addrsig_entries']]==names, 'addrsig discrepancy')
    for label,target in [('pointer',NAME),('pointer_nonused',NAME),('wrong','other_leaf')]:
        row=rows[label]; secs=[s for s in row['allocated_sections'] if s['name']=='.sdata']
        require(len(secs)==1, 'pointer section inventory'); sec=secs[0]
        require(tuple(sec[k] for k in ('type','flags','address','size','link','info','align','entsize','raw'))==(1,3,0,4,0,0,4,0,'00000000'), 'pointer section metadata')
        pointers=[s for s in row['symbols'] if s['name']=='taken_pointer']
        require(len(pointers)==1 and tuple(pointers[0][k] for k in ('value','size','bind','type','other','shndx'))==(0,4,1,1,0,sec['index']), 'pointer symbol')
        rels=row['relocations']; require(len(rels)==1, 'relocation inventory'); r=rels[0]; rs=r['section']
        require((r['type'],r['link'],r['target'])==(4,row['symtab_index'],sec['index']), 'relocation linkage')
        require(tuple(rs[k] for k in ('name','type','flags','size','link','info','align','entsize'))==('.rela.sdata',4,64,12,row['symtab_index'],sec['index'],4,12), 'relocation section metadata')
        require(len(r['entries'])==1, 'relocation entries'); e=r['entries'][0]
        require((e['offset'],e['type'],e.get('addend'),e['symbol_index'],e['symbol']['index'],e['symbol']['name'])==(0,1,0,e['symbol']['index'],e['symbol']['index'],target), 'pointer relocation discrepancy')
        require(e['symbol'] in row['symbols'] and (e['symbol']==row['provider'] if target==NAME else e['symbol']['shndx']==0), 'relocation target identity')
    for label in ('exact','used','mutant'): require(not rows[label]['relocations'], 'baseline relocation discrepancy')
    require(rows['pointer']['allocated_sections']==rows['pointer_nonused']['allocated_sections'] and rows['pointer']['relocations']==rows['pointer_nonused']['relocations'], 'used vs non-used emission discrepancy')

def run():
    inputs={p:pinned(p) for p in PINS}; ns={'__name__':'matrix_parser','__file__':str(PARSER)}
    exec(compile(inputs[PARSER],'<pinned parser>','exec'),ns)
    sources=variants(inputs[LEAF]); flags=profiles(inputs[HISTORY]); folder=Path(tempfile.mkdtemp(prefix='run-',dir=HERE))
    env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}; env.update(TEMP=str(folder),TMP=str(folder),TMPDIR=str(folder))
    script=Path(__file__).read_bytes()
    report={'status':'INCOMPLETE_FAIL_CLOSED','matrix_sha256':sha(script),'source_sha256':{k:sha(v) for k,v in sources.items()}, 'input_pins':{p.name:sha(b) for p,b in inputs.items()}, 'cases':{}, 'environment':'OS, Python, compiler dependencies and resource headers unpinned; sanitized environment; no sandbox'}
    for lang in ('c','cpp'):
        rows={}
        for label,source in sources.items():
            d=folder/lang/label; d.mkdir(parents=True); src=d/'leaf.c'; obj=d/'input.o'; dep=d/'input.d'; src.write_bytes(source)
            argv=[str(CLANG),*flags[lang],'-MD','-MF',str(dep),'-MT','unit.o','-c',str(src),'-o',str(obj)]
            sanitized=['<clang>' if x==str(CLANG) else x.replace(str(folder),'<run>') for x in argv]
            result=subprocess.run(argv,cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
            require(result.returncode==0, 'compile failed'); require(src.read_bytes()==source, 'source changed')
            row=summarize(ns['inspect'](obj.read_bytes())); row['argv']=sanitized; row['source_sha256']=sha(source); row['depfile_sha256']=sha(dep.read_bytes()); rows[label]=row
        check(rows); report['cases'][lang]=rows
    for p,b in inputs.items(): require(pinned(p)==b, 'input changed')
    require(Path(__file__).read_bytes()==script, 'matrix script changed')
    report['status']='OBSERVATION_COMPLETE_ET_REL_ONLY'
    (folder/'receipt.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    return folder.name

if __name__=='__main__':
    try: print(json.dumps({'run':run()}))
    except Exception as e:
        print(json.dumps({'status':'INCOMPLETE_FAIL_CLOSED','error_type':type(e).__name__, 'reason':str(e) if isinstance(e,ValueError) else 'redacted'})); sys.exit(1)
