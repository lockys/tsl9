#!/usr/bin/env python3
"""Static, offline codegen observation; never execute generated code."""
import hashlib, json, os, struct, subprocess, sys, tempfile, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HELPER = ROOT / 'experiments/v4160-opaque-145a0-pure-c-codegen/probe.py'
HELPER_SHA = 'cf305bcf39e153d55e77e69264ea87472a18fb981108719d1514f2cd55691090'
# Local regression pin, not an independent source of semantic truth.
SOURCE_SHA = '261360764801f4817066dafff82c9b29b560f37dc47cec202fd53b36b06fae41'
def sha(data): return hashlib.sha256(data).hexdigest()
def need(condition, message):
    if not condition: raise ValueError(message)
def helper():
    data = HELPER.read_bytes()
    need(sha(data) == HELPER_SHA, 'helper identity')
    module = types.ModuleType('prior'); module.__file__ = str(HELPER)
    exec(compile(data, str(HELPER), 'exec'), module.__dict__)
    return module

def mapped_text(data, old):
    text = old.section(data, 2)
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    need(h[9] == 32 and h[10] > 0 and h[5] + h[9]*h[10] <= len(data), 'program header bounds')
    sections = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
    names = sections[h[13]]; strings = data[names[4]:names[4]+names[5]]
    sec = next(s for s in sections if strings[s[0]:].split(b'\0',1)[0] == b'.text')
    matches = []
    for i in range(h[10]):
        p = struct.unpack_from('<8I', data, h[5]+i*32)
        typ, off, va, pa, filesz, memsz, flags, align = p
        if typ == 1 and flags & 1 and off <= sec[4] and sec[4]+sec[5] <= off+filesz and va <= sec[3] and sec[3]+sec[5] <= va+memsz and sec[3]-va == sec[4]-off and off+filesz <= len(data):
            matches.append({'index':i,'file_offset':hex(off),'vaddr':hex(va),'filesz':filesz,'memsz':memsz,'flags':flags})
    need(len(matches)==1, 'unique executable PT_LOAD mapping')
    return text, {'section_file_offset':hex(sec[4]),'section_vaddr':hex(sec[3]),'size':sec[5],'segment':matches[0]}

def pinned_source():
    source = (HERE/'model.c').read_bytes()
    need(sha(source) == SOURCE_SHA, 'model.c source pin mismatch')
    return source

def main():
    source = pinned_source()
    old = helper(); original = old.BIN.read_bytes(); ref, ledger = old.reference(original)
    needle = b'frame[39 + i]'; need(source.count(needle)==1, 'mutation anchor')
    mutant = source.replace(needle,b'frame[40 + i]')
    tools = [old.TOOLS/'clang.exe', old.TOOLS/'ld.lld.exe']
    hashes = {str(t):sha(t.read_bytes()) for t in tools}
    out = Path(tempfile.mkdtemp(prefix='opaque-pure-c-turn10-'))
    layout = out/'layout.ld'; layout.write_text('ENTRY(pack_frame)\nSECTIONS { .text 0x10000 : { *(.text .text.*) } }\n')
    env = {k:v for k,v in os.environ.items() if k.upper() not in {'CL','_CL_','LINK','_LINK_','GCC_EXEC_PREFIX','COMPILER_PATH','LIBRARY_PATH','CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','DEPENDENCIES_OUTPUT','SUNPRO_DEPENDENCIES','CCC_OVERRIDE_OPTIONS','TMP','TEMP','TMPDIR'}}
    env.update(TMP=str(out),TEMP=str(out),TMPDIR=str(out))
    commands=[]; cases=[]
    def run(args):
        args=list(map(str,args)); p=subprocess.run(args,cwd=out,env=env,capture_output=True,text=True,timeout=90)
        commands.append({'argv':args,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
        need(p.returncode==0,'compiler/linker failed: '+repr(args)+' '+p.stderr)
    for lang,std in [('c','c11'),('c++','c++17')]:
        outputs={}
        for label,data in [('baseline',source),('mutant',mutant)]:
            stem=std.replace('+','p')+'-'+label; src=out/(stem+'.c'); obj=out/(stem+'.o'); elf=out/(stem+'.elf')
            src.write_bytes(data)
            run([tools[0],'--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-pedantic-errors','-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-fno-pic','-O2','-c',src,'-o',obj])
            run([tools[1],'-T',layout,'-e','pack_frame','-o',elf,obj])
            raw=elf.read_bytes(); text,mapping=mapped_text(raw,old)
            need(src.read_bytes()==data,'source changed during build')
            outputs[label]=text
            (out/(stem+'.text.bin')).write_bytes(text)
            cases.append({'language':std,'source':label,'source_sha256':sha(data),'elf':str(elf),'elf_sha256':sha(raw),'linked_text_hex':text.hex(),'mapping':mapping,'comparison':old.difference(ref,text)})
            if label=='baseline':
                # Flip an actual byte in an on-disk ELF copy, reparse, and compare.
                changed=bytearray(raw); offset=int(mapping['section_file_offset'],16); changed[offset] ^= 1
                path=out/(stem+'-byte-mutant.elf'); path.write_bytes(changed)
                mutated,mapping2=mapped_text(path.read_bytes(),old)
                need(mapping2==mapping and mutated[0]==(text[0]^1) and mutated[1:]==text[1:], 'ELF mutation not observed')
                cases[-1]['elf_byte_mutation']={'file':str(path),'file_offset':hex(offset),'before':text[0],'after':mutated[0],'vs_baseline':old.difference(text,mutated),'vs_reference':old.difference(ref,mutated)}
        need(outputs['baseline']!=outputs['mutant'],'source mutation produced identical linked bytes')
    need(pinned_source()==source, 'model.c changed')
    need(old.BIN.read_bytes()==original,'input changed')
    need(sha(HELPER.read_bytes())==HELPER_SHA,'helper changed')
    for tool in tools: need(sha(tool.read_bytes())==hashes[str(tool)],'tool changed')
    report={'bounded_checks_passed':True,'passed':False,'reason':'non-original ABI and no independent semantic oracle or whole-firmware proof', 'temporary_directory':str(out),'reference':{'sha256':sha(original),'range':'[0x145a0,0x145e2)','text_hex':ref.hex(),'ledger':ledger},'source_sha256':sha(source),'tool_sha256':hashes,'commands':commands,'cases':cases}
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':
    try: report=main()
    except Exception as exc: report={'bounded_checks_passed':False,'passed':False,'error':str(exc)}
    print(json.dumps(report,indent=2)); sys.exit(1)
