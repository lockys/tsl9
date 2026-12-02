#!/usr/bin/env python3
"""Offline observation only. Never claims integration acceptance; always fails closed."""
import hashlib, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {
 'src/source-manifest.json':'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
 'src/native/receive/input_state_decoders.c':'6371472d2f45e2a9635b3f216321b87424b2aaba3ab12e161de550789f43699d',
 'experiments/tsl9-input-state-decoders/src/input_state_decoders.v1.c':'6371472d2f45e2a9635b3f216321b87424b2aaba3ab12e161de550789f43699d',
 'experiments/tsl9-input-state-decoders/spec-v1.json':'4172e60c6249212eac4f14aad94253a28537e5af89f0ccc072a2878e21ebee32',
 'experiments/v4160-81ee-caller-link/candidate.c':'e4316f094430edd9183ba185ea0cc5a521358d31baadfefe0e1e7daca638d237',
 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py':'2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15',
 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
TOOLPINS = {'clang.exe':'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6','ld.lld.exe':'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
CALL = 'tsl9_input_state_decoders_block_a132'
TARGET = 'tsl9_control_gates_provider_81ee'
DATA = 'tsl9_81ee_byte'
SEC = '.text.' + CALL
RESOURCE = TOOLS.parent/'lib/clang/18/include'
STDINT_SHA = '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'

def tool_env():
 # Allowlist, rather than attempting to enumerate all compiler overrides.
 return {k:os.environ[k] for k in ('PATH','SystemRoot','WINDIR') if k in os.environ}

def need(x, msg):
 if not x: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def load(path, expected):
 b = path.read_bytes(); need(sha(b) == expected, 'pin mismatch: ' + str(path)); return b
def run(args, success=True, cwd=ROOT, env=None):
 p = subprocess.run([str(x) for x in args], cwd=cwd, env=tool_env() if env is None else env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
 need((p.returncode == 0) == success, 'unexpected exit: %r\n%s' % (args,p.stderr.decode('utf8','replace')))
 return p
def missing_provider(p):
 error=p.stderr.decode('utf8','replace')
 need(p.returncode==1 and 'ld.lld: error: undefined symbol: '+TARGET in error.splitlines(),'missing provider exit/diagnostic')
 return error

def git_env():
 # Historical regression helper only; main does not invoke Git.
 # Allow only executable lookup and Windows process necessities; never inherit Git overrides.
 env={k:os.environ[k] for k in ('PATH','SystemRoot','WINDIR') if k in os.environ}
 env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0')
 return env
def git_blob(repo, commit, path):
 env=git_env()
 # Do not discover an unrelated repository above the requested root.
 env['GIT_CEILING_DIRECTORIES']=str(repo.resolve().parent)
 return run(['git','--no-replace-objects','--no-lazy-fetch','--no-optional-locks',
             'show',commit+':'+path], cwd=repo, env=env).stdout
def sym(e,n):
 a=[x for x in e.symbols if x['name']==n]; need(len(a)==1,'symbol count: '+n); return a[0]
def common(e,typ):
 need(e.header[0]==typ and e.header[3]==0 and e.header[6]==1,'type/entry/flags')
 need(not any(s['type'] in (9,11,19) for s in e.sections),'unsupported section')
 t=[s for s in e.sections if s['type']==2]; need(len(t)==1,'symtab count')
 need(t[0]['link']<len(e.sections) and e.sections[t[0]['link']]['type']==3 and e.raw[t[0]['offset']:t[0]['offset']+16]==bytes(16),'symtab zero/link')

def caller(e, gc=False):
 common(e,1); need(not e.program_headers,'caller phdr')
 s=e.section(SEC); need((s['type'],s['flags'],s['address'],s['size'],s['align'])==(1,6,0,4,2),'caller section')
 need(e.data(s)==bytes.fromhex('ef000000'),'caller instruction')
 f=sym(e,CALL); need((f['value'],f['size'],f['info'],f['other'],f['section'])==(0,4,0x12,0,s['index']),'caller symbol')
 t=sym(e,TARGET); need((t['value'],t['size'],t['info'],t['other'],t['section'])==(0,0,0x10,0,0),'target symbol')
 r=[x for x in e.relocations if x['section']==s['index']]
 need(len(r)==1 and tuple(r[0][k] for k in ('offset','type','symbol','addend'))==(0,17,t['index'],0),'JAL relocation')
 rs=[x for x in e.sections if x['type']==4 and x['info']==s['index']]
 need(len(rs)==1 and rs[0]['size']==12 and rs[0]['entsize']==12,'caller rela section')
 if gc:
  need({x['name'] for x in e.sections if x['flags']&2}=={SEC},'extra gc alloc')
  need(len(e.relocations)==1 and len([x for x in e.sections if x['type']==4])==1,'extra gc reloc')
  need([x['name'] for x in e.symbols if x['index'] and x['section']==0]==[TARGET],'gc undefined')
 return s,r[0]

def leaf(e):
 common(e,1); need(not e.program_headers,'leaf phdr')
 s=e.section('.leaf'); need((s['type'],s['flags'],s['address'],s['size'],s['align'])==(1,6,0,10,2),'leaf shape')
 need(e.data(s)==bytes.fromhex('17050000034505008280'),'leaf bytes')
 f=sym(e,TARGET); need((f['value'],f['size'],f['info'],f['other'],f['section'])==(0,10,0x12,0,s['index']),'leaf symbol')
 d=sym(e,DATA); need((d['value'],d['size'],d['info'],d['other'],d['section'])==(0,0,0x10,0,0),'leaf data')
 need(len(e.relocations)==2 and len([x for x in e.sections if x['type']==4])==1,'leaf relocation count')
 hi,lo=e.relocations
 need(tuple(hi[k] for k in ('section','offset','type','symbol','addend'))==(s['index'],0,23,d['index'],0),'hi20')
 need(tuple(lo[k] for k in ('section','offset','type','addend'))==(s['index'],4,24,0),'lo12')
 a=e.symbols[lo['symbol']]; need((a['value'],a['size'],a['info'],a['other'],a['section'])==(0,0,0,0,s['index']),'LO anchor')
 need(all(x['index']==0 or x['section']!=0 or x['index']==d['index'] for x in e.symbols),'leaf extra undefined')
 need({x['name'] for x in e.sections if x['flags']&2}=={'.text','.leaf'} and e.section('.text')['size']==0,'leaf extra alloc')
 return s,hi,lo

def jaltarget(b,pc):
 i=int.from_bytes(b,'little'); need(i&0x7f==0x6f and ((i>>7)&31)==1,'JAL opcode/rd')
 imm=((i>>31)<<20)|(((i>>12)&255)<<12)|(((i>>20)&1)<<11)|(((i>>21)&1023)<<1)
 if imm&(1<<20): imm-=1<<21
 return (pc+imm)&0xffffffff

def final(e,refs):
 common(e,2); need(not any(p[0]==1 for p in e.program_headers),'PT_LOAD')
 need(not e.relocations and not any(s['type']==4 for s in e.sections),'remaining reloc')
 need(not any(s['index'] and s['section']==0 for s in e.symbols),'undefined')
 need({s['name'] for s in e.sections if s['flags']&2}=={'.caller','.leaf'},'extra alloc')
 for name,addr,func in [('.caller',0xa132,CALL),('.leaf',0x81ee,TARGET)]:
  s=e.section(name); b=refs[name]; need((s['type'],s['flags'],s['address'],s['size'])==(1,6,addr,len(b)),'final section '+name)
  need(e.data(s)==b,'reference bytes '+name)
  f=sym(e,func); need((f['value'],f['size'],f['info'],f['other'],f['section'])==(addr,len(b),0x12,0,s['index']),'final symbol '+name)
 d=sym(e,DATA); need((d['value'],d['size'],d['info'],d['other'],d['section'])==(0x2000bed5,0,0x10,0,0xfff1),'data ABS')
 need({s['name'] for s in e.symbols if s['info']>>4 in (1,2)}=={DATA,CALL,TARGET},'extra global symbols')
 need(jaltarget(e.data('.caller'),0xa132)==0x81ee,'JAL target')

def main():
 inputs={p:load(ROOT/p,h) for p,h in PINS.items()}
 for n,h in TOOLPINS.items(): load(TOOLS/n,h)
 load(RESOURCE/'stdint.h',STDINT_SHA)
 manifest=json.loads(inputs['src/source-manifest.json']); spec=json.loads(inputs['experiments/tsl9-input-state-decoders/spec-v1.json'])
 rows=[x for x in manifest['files'] if x.get('destination')=='src/native/receive/input_state_decoders.c']
 need(len(rows)==1 and rows[0]['origin']=='experiments/tsl9-input-state-decoders/src/input_state_decoders.v1.c' and rows[0]['replacements']==[] and rows[0]['origin_sha256']==rows[0]['sha256']==spec['source_sha256']==PINS[rows[0]['origin']],'origin chain')
 need(inputs[rows[0]['origin']]==inputs[rows[0]['destination']], 'origin equality')
 need(spec['profile']=='queue-consumer-a0-a5' and spec['source']==rows[0]['origin'] and spec['reader']=='experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py' and spec['reader_sha256']==PINS[spec['reader']] and spec['firmware_sha256']==PINS[spec['firmware']], 'spec bindings')
 edge=[x for x in spec['controls'] if x['owner']==CALL and x['target']==TARGET]
 need(len(edge)==1 and tuple(edge[0][k] for k in ('offset','PC','size','type','target_PC'))==(0,0xa132,4,17,0x81ee),'spec edge')
 regions=[x for x in spec['regions'] if x['name']==CALL]; need(len(regions)==1 and (regions[0]['start'],regions[0]['end'])==(0xa132,0xa136),'spec region')
 ns={'__name__':'reader'}; exec(compile(inputs['experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'],'pinned-reader','exec'),ns); ELF=ns['ELF']
 b=inputs['firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin']; need(len(b)==76800,'BIN size')
 refs={'.caller':b[0xa132-0x8000:0xa136-0x8000],'.leaf':b[0x81ee-0x8000:0x81f8-0x8000]}
 need(sha(refs['.caller'])==regions[0]['original_sha256'] and refs['.leaf']==bytes.fromhex('17450020034575ce8280') and jaltarget(refs['.caller'],0xa132)==0x81ee,'BIN reference')
 report={'status':'INCOMPLETE_FAIL_CLOSED','git_membership':'not checked','pins':PINS,'tools':TOOLPINS,'tool_versions':{n:run([TOOLS/n,'--version']).stdout.decode('utf8','replace') for n in TOOLPINS},'origin':rows[0], 'reference':{k:v.hex() for k,v in refs.items()},'modes':{},'limitations':['unselected caller unit not proved','llvm_addrsig and complete metadata projection not proved','private ABI, runtime data owner and reachability not proved','tool dependencies, OS and concurrent file replacement not pinned' ]}
 with tempfile.TemporaryDirectory(prefix='work-',dir=HERE) as d:
  d=Path(d); source=d/'caller.c'; source.write_bytes(inputs[rows[0]['destination']]); candidate=d/'candidate.c'; candidate.write_bytes(inputs['experiments/v4160-81ee-caller-link/candidate.c'])
  for lang,key in [('c11','c'),('c++17','cpp')]:
   tag=key; full=d/(tag+'full.o'); gc=d/(tag+'gc.o'); obj=d/(tag+'leaf.o'); out=d/(tag+'.elf'); script=d/(tag+'.ld')
   cmds=[[TOOLS/'clang.exe',*spec['flags'][key],'-c',source,'-o',full],[TOOLS/'ld.lld.exe','-r','--no-relax','--gc-sections','-u',CALL,full,'-o',gc],[TOOLS/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mcmodel=medany','-mno-relax','-fno-pic','-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Oz','-Wall','-Wextra','-Werror','-Dtsl9_81ee='+TARGET,'-x','c' if key=='c' else 'c++','-std='+lang,'-c',candidate,'-o',obj]]
   # Restrict header lookup and capture the actual preprocessing trace for each
   # source using the same options and clean environment as compilation.
   for c in (cmds[0],cmds[2]): c[1:1]=['-resource-dir',RESOURCE.parent,'-nostdinc','-isystem',RESOURCE]
   traces=[]
   for c,expected in ((cmds[0],[RESOURCE/'stdint.h']),(cmds[2],[])):
    pp=c[:-4]+['-E','-H',c[-3]]
    p=run(pp); trace=p.stderr.decode('utf8','replace').splitlines()
    need(len(trace)==len(expected) and all(line.startswith('. ') and Path(line[2:])==path for line,path in zip(trace,expected)), 'unexpected clang -H headers: '+repr(trace))
    markers=re.findall(r'^#\s+\d+\s+"([^"]+)"',p.stdout.decode('utf8','replace'),re.M)
    actual=[Path(x) for x in markers if not x.startswith('<')]
    need(set(actual)=={Path(c[-3]),*expected}, 'unexpected clang -E files: '+repr(markers))
    for x in expected: load(x,STDINT_SHA)
    def normalized(x): return x.replace(str(d).replace('\\','\\\\'),'<temp>').replace(str(d),'<temp>')
    traces.append({'command':[normalized(str(x)) for x in pp],
                   'header_trace':[normalized(x) for x in trace],
                   'line_markers':[normalized(x) for x in markers],
                   'preprocessed_sha256':sha(normalized(p.stdout.decode('utf8','replace')).encode('utf8'))})
   for c in cmds: run(c)
   fe,ge,le=ELF(full.read_bytes()),ELF(gc.read_bytes()),ELF(obj.read_bytes()); fs,fr=caller(fe); gs,gr=caller(ge,True); leaf(le)
   need(fe.data(fs)==ge.data(gs),'gc section bytes')
   need(sorted((s['name'],s['value'],s['size'],s['info'],s['other']) for s in fe.symbols if s['section']==fs['index'] and s['info']!=3)==sorted((s['name'],s['value'],s['size'],s['info'],s['other']) for s in ge.symbols if s['section']==gs['index'] and s['info']!=3),'selected symbols')
   def layout(leafaddr,data): return 'PHDRS { none PT_NULL; }\n%s = 0x%x;\nSECTIONS { .leaf 0x%x : { *(.leaf) } :none .caller 0xa132 : { *(%s) } :none /DISCARD/ : { *(.text) } }\n'%(DATA,data,leafaddr,SEC)
   # In the wrong-target case the candidate remains at its original 0x81ee;
   # the caller resolves instead to an artificial ABS symbol at 0x81f0.
   alt=d/(tag+'alternate.o'); altcmd=[str(x) for x in cmds[2]]; altcmd[altcmd.index('-Dtsl9_81ee='+TARGET)]='-Dtsl9_81ee=alternate_81ee'; altcmd[-1]=str(alt); run(altcmd)
   cases={}; positive=None
   for name,data in [('positive',0x2000bed5),('wrong_target',0x2000bed5),('wrong_data',0x2000ced5)]:
    layout_text=layout(0x81ee,data)
    if name=='wrong_target': layout_text=TARGET+' = 0x81f0;\n'+layout_text
    script.write_text(layout_text,encoding='ascii'); cmd=[TOOLS/'ld.lld.exe','--no-relax','-T',script,'-o',out,gc,alt if name=='wrong_target' else obj]; run(cmd); e=ELF(out.read_bytes())
    if name=='positive': final(e,refs); positive=e
    else:
     if name=='wrong_target': need(jaltarget(e.data('.caller'),0xa132)==0x81f0 and e.data('.leaf')==refs['.leaf'],'wrong-target behavior')
     if name=='wrong_data': need(e.data('.caller')==refs['.caller'] and e.data('.leaf')!=refs['.leaf'],'wrong-data behavior')
     try: final(e,refs)
     except ValueError: pass
     else: raise ValueError('negative accepted: '+name)
    cases[name]={'caller':e.data('.caller').hex(),'leaf':e.data('.leaf').hex(),'sha256':sha(e.raw),'script':layout_text,'link':[str(x).replace(str(d),'<temp>') for x in cmd]}
   script.write_text(layout(0x81ee,0x2000bed5),encoding='ascii'); missing_cmd=[TOOLS/'ld.lld.exe','--no-relax','-T',script,'-o',out,gc]; p=run(missing_cmd,False); missing_error=missing_provider(p)
   # Mutate actual bytes, reparse, and run the same gates (not parsed dictionaries).
   mutations=[]
   rel=next(s for s in ge.sections if s['type']==4); raw=bytearray(ge.raw); struct.pack_into('<i',raw,rel['offset']+8,2); mutations.append(('caller-rela-addend',bytes(raw),lambda e:caller(e,True)))
   raw=bytearray(ge.raw); raw[gs['offset']] ^= 0x80; mutations.append(('caller-rd',bytes(raw),lambda e:caller(e,True)))
   raw=bytearray(ge.raw); struct.pack_into('<I',raw,rel['offset'],2); mutations.append(('caller-rela-offset',bytes(raw),lambda e:caller(e,True)))
   raw=bytearray(ge.raw); struct.pack_into('<I',raw,rel['offset']+4,(sym(ge,TARGET)['index']<<8)|16); mutations.append(('caller-rela-type',bytes(raw),lambda e:caller(e,True)))
   lrel=next(s for s in le.sections if s['type']==4); raw=bytearray(le.raw); struct.pack_into('<I',raw,lrel['offset']+12+4, (sym(le,DATA)['index']<<8)|24); mutations.append(('leaf-anchor',bytes(raw),leaf))
   raw=bytearray(le.raw); struct.pack_into('<I',raw,lrel['offset']+4,(sym(le,DATA)['index']<<8)|17); mutations.append(('leaf-hi-type',bytes(raw),leaf))
   raw=bytearray(positive.raw); phoff=struct.unpack_from('<I',raw,28)[0]; need(phoff!=0,'missing program header'); struct.pack_into('<I',raw,phoff,1); mutations.append(('final-PT_LOAD',bytes(raw),lambda e:final(e,refs)))
   raw=bytearray(positive.raw); s=positive.section('.caller'); raw[s['offset']]^=0x80; mutations.append(('final-caller-rd',bytes(raw),lambda e:final(e,refs)))
   raw=bytearray(positive.raw); s=positive.section('.leaf'); raw[s['offset']]^=0x10; mutations.append(('final-leaf-byte',bytes(raw),lambda e:final(e,refs)))
   raw=bytearray(positive.raw); shoff=struct.unpack_from('<I',raw,32)[0]; comment=positive.section('.comment'); struct.pack_into('<I',raw,shoff+40*comment['index']+8,2); mutations.append(('final-extra-alloc',bytes(raw),lambda e:final(e,refs)))
   raw=bytearray(positive.raw); table=next(s for s in positive.sections if s['type']==2); struct.pack_into('<H',raw,table['offset']+16*sym(positive,TARGET)['index']+14,0); mutations.append(('final-undefined',bytes(raw),lambda e:final(e,refs)))
   raw=bytearray(positive.raw); struct.pack_into('<I',raw,shoff+40*comment['index']+4,4); mutations.append(('final-extra-rela',bytes(raw),lambda e:final(e,refs)))
   for n,raw,check in mutations:
    try: check(ELF(raw))
    except (ValueError,IndexError,struct.error): pass
    else: raise ValueError('raw mutation accepted: '+n)
   report['modes'][lang]={'commands':[[str(x).replace(str(d),'<temp>') for x in c] for c in cmds+[altcmd]], 'full_sha256':sha(fe.raw),'gc_sha256':sha(ge.raw),'leaf_sha256':sha(le.raw),'gc_sections':[s['name'] for s in ge.sections], 'gc_addrsig':next(({'size':s['size'],'link':s['link'],'bytes':ge.data(s).hex()} for s in ge.sections if s['name']=='.llvm_addrsig'),None),'relocation':gr,'cases':cases,'preprocessing':traces,'missing_provider_rejected':True,'missing_provider_exit_code':p.returncode,'missing_provider_command':[str(x).replace(str(d),'<temp>') for x in missing_cmd],'missing_provider_stderr':missing_error.replace(str(d),'<temp>'),'raw_mutations_rejected':[x[0] for x in mutations]}
 print(json.dumps(report,indent=2)); print('INCOMPLETE_FAIL_CLOSED: observation only; acceptance not established',file=sys.stderr); return 1
if __name__=='__main__':
 try: sys.exit(main())
 except Exception as e: print('FAILED: '+str(e),file=sys.stderr); sys.exit(1)
