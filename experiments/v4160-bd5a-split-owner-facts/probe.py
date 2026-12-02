#!/usr/bin/env python3
"""Offline owner-facts observation; never asserts split equivalence."""
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
SRC = 'src/native/receive/record_actions.c'
SPEC = 'experiments/tsl9-record-actions/spec-v1.json'
READER = 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {SRC:'89be0dc62de941911259ae0e87263235fe170bca5b32afcc6a63a5049e7c935b', SPEC:'1a1750bbffe6cfe9ddd544e914d4416d3cdee902ba15d408a37440df41ed7c44', READER:'2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15', 'src/source-manifest.json':'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479', 'src/source-build-manifest.json':'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739', BIN:'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'experiments/v4160-bd5a-symbolic-c/candidate.c':'bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7'}
PINS.update({'src/native/receive/action_dispatch.c':'9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23', 'experiments/tsl9-action-dispatch/spec-v1.json':'e97c0eaee6942f05c03f235abfb92873e4492f66ac1aa0182e5c98b6b67eb9e0'})
ORIGINS={SRC:'experiments/tsl9-record-actions/src/record_actions.v1.c', 'src/native/receive/action_dispatch.c':'experiments/tsl9-action-dispatch/src/action_dispatch.v1.c'}
PINS.update({origin:PINS[curated] for curated,origin in ORIGINS.items()})
CLANG_SHA='047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
NAME='tsl9_record_dispatch_provider_bd5a'
CARRIER='src/native/receive/action_dispatch.c'
SITES=(('15e5e',18,0x15e70,'6f50bfee'),('15e74',12,0x15e80,'6f50bfed'),('15e84',12,0x15e90,'6f50bfec'))
BLOCK=b'''REGION void tsl9_record_dispatch_provider_bd5a(void)
{
    REGS;
    PORT(".option push\\n.option norvc\\nauipc a5, 0x20000\\n.option pop\\n");
    *(volatile uint8_t *)(uintptr_t)(a5 + UINT32_C(0x000001b9)) = (uint8_t)a0; LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}'''
CLEAR={'CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','OBJCPLUS_INCLUDE_PATH','COMPILER_PATH','LIBRARY_PATH','GCC_EXEC_PREFIX','SDKROOT','INCLUDE','CCC_OVERRIDE_OPTIONS','CLANG_CONFIG_FILE_SYSTEM_DIR','CLANG_CONFIG_FILE_USER_DIR','DEPENDENCIES_OUTPUT','SUNPRO_DEPENDENCIES'}

def need(ok, msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def pinned(p, h):
    b=p.read_bytes(); need(sha(b)==h,'hash mismatch: '+str(p)); return b

def inputs():
    d={p:pinned(ROOT/p,h) for p,h in PINS.items()}
    spec=json.loads(d[SPEC]); m=json.loads(d['src/source-manifest.json']); b=json.loads(d['src/source-build-manifest.json'])
    a=[x for x in m['files'] if x.get('destination')==SRC]; f=[x for x in b['files'] if x.get('destination')==SRC]; u=[x for x in b['native_units'] if x.get('curated_unit')==SRC]
    need(len(a)==len(f)==len(u)==1,'manifest uniqueness')
    mu=[x for x in m['native_units'] if x.get('curated_unit')==SRC]
    need(len(mu)==1 and a[0]['origin']==ORIGINS[SRC]==mu[0]['origin_unit'] and d[ORIGINS[SRC]]==d[SRC] and a[0]['sha256']==a[0]['origin_sha256']==f[0]['sha256']==sha(d[ORIGINS[SRC]])==sha(d[SRC]) and a[0]['replacements']==[],'manifest identity')
    need(spec['source']=='experiments/tsl9-record-actions/src/record_actions.v1.c' and spec['source_sha256']==sha(d[SRC]) and spec['reader']==READER and spec['reader_sha256']==sha(d[READER]),'spec identity')
    need(u[0]['profile']==spec['profile'] and b['code_profiles'][spec['profile']]==spec['flags'],'profile mismatch')
    carrier='src/native/receive/action_dispatch.c'; cs=json.loads(d['experiments/tsl9-action-dispatch/spec-v1.json'])
    ca=[x for x in m['files'] if x.get('destination')==carrier]; cf=[x for x in b['files'] if x.get('destination')==carrier]; cu=[x for x in b['native_units'] if x.get('curated_unit')==carrier]
    cmu=[x for x in m['native_units'] if x.get('curated_unit')==carrier]
    need(len(ca)==len(cf)==len(cu)==len(cmu)==1 and ca[0]['origin']==ORIGINS[carrier]==cmu[0]['origin_unit']==cs['source'] and d[ORIGINS[carrier]]==d[carrier] and ca[0]['sha256']==ca[0]['origin_sha256']==cf[0]['sha256']==sha(d[ORIGINS[carrier]])==sha(d[carrier])==cs['source_sha256'] and ca[0]['replacements']==[],'carrier manifest identity')
    need(cu[0]['profile']==cs['profile'] and b['code_profiles'][cs['profile']]==cs['flags'] and cs['flags']==spec['flags'],'carrier profile')
    need(spec['firmware_sha256']==sha(d[BIN]) and len(d[BIN])==76800 and d[BIN][0x3d5a:0x3d64].hex()=='97070020a38ca71a8280','BIN identity/window')
    need(d[SRC].count(BLOCK)==1 and sum(r['name']==NAME for r in spec['regions'])==1,'leaf uniqueness')
    pinned(TOOL,CLANG_SHA); header=TOOL.parent.parent/'lib/clang/18/include/stdint.h'; pinned(header,spec['stdint_sha256'])
    ns={'__name__':'pinned_reader'}; exec(compile(d[READER],READER,'exec'),ns)
    return d,spec,ns['ELF'],header

def jal(raw, pc):
    need(len(raw)==4,'JAL word length')
    word=int.from_bytes(raw,'little'); opcode=word&127; rd=(word>>7)&31
    need(opcode==0x6f and rd==0,'expected JAL rd=x0')
    imm=((word>>31)<<20)|(((word>>12)&255)<<12)|(((word>>20)&1)<<11)|(((word>>21)&1023)<<1)
    if imm&(1<<20): imm-=1<<21
    return {'raw':raw.hex(),'word':word,'opcode':opcode,'rd':rd,'target_pc':pc+imm}

def incoming_evidence(d):
    source=d[CARRIER]; binary=d[BIN]; facts=[]
    for suffix,offset,pc,expected in SITES:
        name='tsl9_record_dispatch_block_'+suffix
        pattern=rb'REGION void '+name.encode()+rb'\(void\)\s*\{(.*?)\n\s*\}'
        bodies=re.findall(pattern,source,re.S); need(len(bodies)==1,'carrier source function uniqueness')
        line=(r'PORT(".Lrecord_dispatch_edge_%x:\n.option push\n.option norvc\njal zero,.Lrecord_dispatch_edge_%x\n.option pop\n.reloc .-4,R_RISCV_JAL,%s\n");' % (pc,pc,NAME)).encode()
        need(bodies[0].count(line)==1 and source.count(line)==1,'carrier source JAL constraint')
        bin_offset=pc-0x8000; raw=binary[bin_offset:bin_offset+4]; decoded=jal(raw,pc)
        need(raw.hex()==expected and decoded['target_pc']==0xbd5a,'BIN incoming JAL mismatch')
        section_start=bin_offset-offset; bin_section=binary[section_start:bin_offset+4]
        need(len(bin_section)==offset+4,'BIN incoming section length')
        facts.append({'section':'.text.'+name,'offset':offset,'pc':pc,'bin_offset':bin_offset,'bin_section_offset':section_start,'bin_section_bytes':bin_section.hex(),'bin_jal':decoded,'source_line':line.decode()})
    return facts

def semantic(e,s):
    i=s['section']
    owner='UND' if i==0 else 'ABS' if i==0xfff1 else e.sections[i]['name']
    return {'name':s['name'],'value':s['value'],'size':s['size'],'info':s['info'],'other':s['other'],'owner':owner}

def inventory(e):
    need(e.header[0]==1 and e.header[3]==0 and e.header[6]==1 and not e.program_headers,'ET_REL zero entry and RVC required')
    tab=[s for s in e.sections if s['type']==2]; need(len(tab)==1 and tab[0]['name']=='.symtab','symtab')
    t=tab[0]; need(t['align']==4 and t['entsize']==16 and t['link']<len(e.sections) and e.sections[t['link']]['type']==3 and t['info']<=len(e.symbols),'symtab shape')
    need(e.data(t)[:16]==bytes(16) and all((s['info']>>4==0)==(i<t['info']) for i,s in enumerate(e.symbols)),'symtab boundary/null')
    addr=[s for s in e.sections if s['name']=='.llvm_addrsig' or s['type']==0x6fff4c03]; need(len(addr)==1,'addrsig unique')
    a=addr[0]; need(a['name']=='.llvm_addrsig' and a['type']==0x6fff4c03 and a['flags']==0x80000000 and a['address']==0 and a['link']==t['index'] and a['info']==0 and a['align']==1 and a['entsize']==0,'addrsig metadata')
    raw=e.data(a); need(bool(raw),'nonempty addrsig'); entries=[]; pos=0
    while pos<len(raw):
        start=pos; v=0
        for n in range(5):
            need(pos<len(raw),'truncated addrsig'); x=raw[pos]; pos+=1
            need(n!=4 or x<=15,'addrsig overflow'); v|=(x&127)<<(7*n)
            if x<128:
                need((n==0 or x!=0) and 0<v<len(e.symbols),'invalid addrsig index')
                entries.append({'index':v,'raw':raw[start:pos].hex(),'symbol':semantic(e,e.symbols[v])}); break
        else: raise ValueError('addrsig overflow')
    excluded={0,2,3,4,0x6fff4c03}
    sections={s['name']:{'type':s['type'],'flags':s['flags'],'align':s['align'],'size':s['size'],'address':s['address'],'entsize':s['entsize'],'link':s['link'],'info':s['info'],'bytes':None if s['type']==8 else e.data(s).hex()} for s in e.sections if s['type'] not in excluded}
    rel={}
    for s in e.sections:
        if s['type']!=4: continue
        owner=e.sections[s['info']]; need(s['name']=='.rela'+owner['name'] and s['link']==t['index'],'RELA owner/link')
        rows=[]
        for r in e.relocations:
            if r['section']!=owner['index']: continue
            need(r['offset']<owner['size'],'relocation offset')
            target=e.symbols[r['symbol']]; rows.append({'offset':r['offset'],'type':r['type'],'addend':r['addend'],'symbol_index':r['symbol'],'target':semantic(e,target)})
        need(len(rows)*12==s['size'],'RELA count'); rel[s['name']]={'type':s['type'],'flags':s['flags'],'align':s['align'],'size':s['size'],'entsize':s['entsize'],'owner':owner['name'],'sh_link':s['link'],'rows':rows}
    return {'sections':sections,'rela':rel,'addrsig':{'type':a['type'],'flags':a['flags'],'address':a['address'],'align':a['align'],'size':a['size'],'sh_link':a['link'],'raw':raw.hex(),'entries':entries},'symbols':[dict(index=s['index'],**semantic(e,s)) for s in e.symbols]}

def compare(x,y):
    a=inventory(x); b=inventory(y); leaf='.text.'+NAME
    need(leaf in a['sections'] and leaf not in b['sections'],'removed leaf section')
    need(a['sections'][leaf]['bytes']=='97070020a38ca71a8280','leaf bytes mismatch')
    sa=dict(a['sections']); sb=dict(b['sections']); removed=sa.pop(leaf)
    sd={k:{'original':sa.get(k),'split':sb.get(k)} for k in sorted(sa.keys()|sb.keys()) if sa.get(k)!=sb.get(k)}
    # Raw indexes and sh_link are recorded, never silently normalized. A separate semantic projection makes index shifts interpretable.
    def proj(r):
        return {k:{'type':v['type'],'flags':v['flags'],'align':v['align'],'size':v['size'],'entsize':v['entsize'],'owner':v['owner'],'rows':[{kk:vv for kk,vv in row.items() if kk!='symbol_index'} for row in v['rows']]} for k,v in r.items()}
    ar,br=proj(a['rela']),proj(b['rela']); rd={k:{'original':ar.get(k),'split':br.get(k)} for k in sorted(ar.keys()|br.keys()) if ar.get(k)!=br.get(k)}
    raw_rela={k:{'original':a['rela'].get(k),'split':b['rela'].get(k)} for k in sorted(a['rela'].keys()|b['rela'].keys()) if a['rela'].get(k)!=b['rela'].get(k)}
    incoming=lambda q:[{'section':k,'entry':r} for k,v in q['rela'].items() for r in v['rows'] if r['target']['name']==NAME]
    return {'removed_leaf':removed,'retained_section_count':len(sa),'original_retained_sections':sa,'split_retained_sections':sb,'retained_section_diff':sd,'original_rela':a['rela'],'split_rela':b['rela'],'rela_semantic_diff':rd,'rela_raw_index_or_link_diff':raw_rela,'incoming_original':incoming(a),'incoming_split':incoming(b),'original_addrsig':a['addrsig'],'split_addrsig':b['addrsig'],'original_symbols':a['symbols'],'split_symbols':b['symbols'],'strict_equivalent':not(sd or rd or raw_rela or a['addrsig']!=b['addrsig'] or a['symbols']!=b['symbols'])}

def carrier_facts(e,evidence):
    inv=inventory(e)
    incoming=[{'rela':k,'entry':r} for k,v in inv['rela'].items() for r in v['rows'] if r['target']['name']==NAME]
    target={'name':NAME,'value':0,'size':0,'info':16,'other':0,'owner':'UND'}
    expected=[{'rela':'.rela.text.tsl9_record_dispatch_block_'+suffix,'entry':{'offset':offset,'type':17,'addend':0,'symbol_index':513,'target':target}} for suffix,offset in [('15e5e',18),('15e74',12),('15e84',12)]]
    need(incoming==expected,'carrier incoming mismatch')
    need([s for s in inv['symbols'] if s['name']==NAME]==[dict(index=513,**target)],'carrier target symbol mismatch')
    need(len(evidence)==len(incoming)==len(SITES),'incoming evidence count')
    facts=[]
    for row,source in zip(incoming,evidence):
        section=e.section(source['section']); offset=row['entry']['offset']
        need(row['rela']=='.rela'+section['name'] and offset==source['offset'] and offset+4<=section['size'],'incoming section/offset mismatch')
        section_bytes=e.data(section); raw=section_bytes[offset:offset+4]; decoded=jal(raw,source['pc'])
        need(raw==bytes.fromhex('6f000000') and decoded['target_pc']==source['pc'],'carrier JAL placeholder mismatch')
        need(section_bytes==bytes.fromhex(source['bin_section_bytes'])[:offset]+raw,'carrier section bytes mismatch')
        facts.append(dict(row,section_bytes=section_bytes.hex(),elf_jal=decoded,provenance=source))
    return facts

def candidate_facts(e):
    inv=inventory(e)
    leaf=e.section('.leaf')
    need({k:leaf[k] for k in ('type','flags','address','size','link','info','align','entsize')}=={'type':1,'flags':6,'address':0,'size':10,'link':0,'info':0,'align':2,'entsize':0} and e.data(leaf).hex()=='970700002380a7008280','candidate leaf mismatch')
    target={'name':'record_flag_bd5a','value':0,'size':0,'info':16,'other':0,'owner':'UND'}
    local={'name':'.Lpcrel_hi0','value':0,'size':0,'info':0,'other':0,'owner':'.leaf'}
    function={'name':'candidate','value':0,'size':10,'info':18,'other':0,'owner':'.leaf'}
    for symbol in (target,local,function):
        need([semantic(e,s) for s in e.symbols if s['name']==symbol['name']]==[symbol],'candidate symbol mismatch')
    rows=[{'offset':0,'type':23,'addend':0,'symbol_index':7,'target':target},{'offset':4,'type':25,'addend':0,'symbol_index':2,'target':local}]
    rs=e.section('.rela.leaf')
    need(rs['address']==0 and rs['info']==leaf['index'],'candidate RELA address/owner mismatch')
    need(list(inv['rela'])==['.rela.leaf'] and inv['rela']['.rela.leaf']=={'type':4,'flags':64,'align':4,'size':24,'entsize':12,'owner':'.leaf','sh_link':e.section('.symtab')['index'],'rows':rows},'candidate relocations mismatch')
    return {'section':leaf,'bytes':e.data(leaf).hex(),'symbols':[semantic(e,s) for s in e.symbols], 'relocations':[dict(r, target=semantic(e,e.symbols[r['symbol']])) for r in e.relocations]}

def compile_pair(work,d,spec,ELF,header):
    (work/'original.c').write_bytes(d[SRC]); (work/'split.c').write_bytes(d[SRC].replace(BLOCK,b'',1))
    env={k:v for k,v in os.environ.items() if k.upper() not in CLEAR}; env.update(TEMP=str(work),TMP=str(work),TMPDIR=str(work))
    objects={}; commands=[]
    for lang in ('c','cpp'):
        for form in ('original','split'):
            out=work/(lang+'-'+form+'.o'); cmd=[str(TOOL),'--no-default-config',*spec['flags'][lang],'-H','-c',str(work/(form+'.c')),'-o',str(out)]
            p=subprocess.run(cmd,cwd=work,env=env,capture_output=True,text=True,timeout=120)
            need(p.returncode==0,'compile failed '+repr(cmd)+' '+str(p.returncode)+' '+p.stderr)
            paths=re.findall(r'^\.+ (.+)$',p.stderr,re.M); need(len(paths)==1 and Path(paths[0]).resolve()==header.resolve(),'include trace '+p.stderr); pinned(header,spec['stdint_sha256'])
            raw=out.read_bytes(); objects[lang,form]=raw; commands.append({'argv':cmd,'include_trace':paths,'sha256':sha(raw)})
    # The actual full carrier and previously verified pure-C candidate are independently compiled, not linked.
    for key,path in [('carrier','src/native/receive/action_dispatch.c'),('candidate','experiments/v4160-bd5a-symbolic-c/candidate.c')]: (work/(key+'.c')).write_bytes(d[path])
    leafbase=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mcmodel=medany','-mno-relax','-fno-pic','-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Oz','-Wall','-Wextra','-Werror']+['-ffixed-x%d'%n for n in range(11,15)]
    for lang in ('c','cpp'):
        for form in ('carrier','candidate'):
            flags=spec['flags'][lang] if form=='carrier' else leafbase+['-x','c' if lang=='c' else 'c++','-std=c11' if lang=='c' else '-std=c++17']
            out=work/(lang+'-'+form+'.o'); cmd=[str(TOOL),'--no-default-config',*flags,'-H','-c',str(work/(form+'.c')),'-o',str(out)]
            p=subprocess.run(cmd,cwd=work,env=env,capture_output=True,text=True,timeout=120); need(p.returncode==0,'compile failed '+repr(cmd)+' '+p.stderr)
            paths=re.findall(r'^\.+ (.+)$',p.stderr,re.M)
            need((len(paths)==1 and Path(paths[0]).resolve()==header.resolve()) if form=='carrier' else not paths,'unexpected include trace '+p.stderr)
            raw=out.read_bytes(); objects[lang,form]=raw; commands.append({'argv':cmd,'include_trace':paths,'sha256':sha(raw)})
    return objects,commands

def main():
    need(len(sys.argv)==1,'no arguments')
    d,spec,ELF,header=inputs()
    evidence=incoming_evidence(d)
    with tempfile.TemporaryDirectory(prefix='work-',dir=HERE) as td:
        objs,commands=compile_pair(Path(td),d,spec,ELF,header)
        out={'status':'FAIL_CLOSED_UNPROVEN_EQUIVALENCE','python_optimize':sys.flags.optimize,'inputs':{k:sha(v) for k,v in d.items()},'clang_sha256':CLANG_SHA,'stdint_sha256':spec['stdint_sha256'],'profile':spec['profile'],'flags':spec['flags'],'split_sha256':sha(d[SRC].replace(BLOCK,b'',1)),'commands':commands,'modes':{}}
        for lang in ('c','cpp'):
            mode=compare(ELF(objs[lang,'original']),ELF(objs[lang,'split']))
            mode['actual_carrier_incoming']=carrier_facts(ELF(objs[lang,'carrier']),evidence)
            mode['pure_c_et_rel']=candidate_facts(ELF(objs[lang,'candidate']))
            out['modes'][lang]=mode
        print(json.dumps(out,indent=2),flush=True)
    raise ValueError('not proven equivalent; raw addrsig/index/link and incoming metadata differences are not ignored')
if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('FAIL: '+str(exc),file=sys.stderr); sys.exit(1)
