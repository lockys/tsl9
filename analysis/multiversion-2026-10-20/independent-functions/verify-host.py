"""Compile/test ONLY the new portable predicate on Windows x64; no firmware VM."""
from pathlib import Path
import ctypes,hashlib,json,struct,subprocess
ROOT=Path(__file__).parent
TOOLS=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
CC=TOOLS/'clang.exe';LD=TOOLS/'ld.lld.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(x,msg):
    if not x:raise AssertionError(msg)
def run(argv,folder,log):
    p=subprocess.run([str(x) for x in argv],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30,check=False)
    (folder/log).write_bytes(p.stdout);check(p.returncode==0,'host tool failed; inspect '+log)
    return dict(argv=[str(x) for x in argv],exit=p.returncode,log_sha256=sha(folder/log))
cases=[
 ('index0_state0',0,0,[0,255,255],1),('index1_state1',0,1,[255,1,255],1),('index2_state2',0,2,[255,255,2],1),
 ('threshold3',0,0,[3,0,0],0),('unsigned_state255',0,0,[255,0,0],0),('other_low_bits',7,0,[2,0,0],1),
 ('other_high_bit',16,0,[2,0,0],1),('all_nonmask_bits',247,0,[2,0,0],1),('maskbit_blocks',8,0,[0,0,0],0),
 ('maskbit_null_guard',8,0,None,0),('all_bits_null_guard',255,2,None,0),('first_invalid_index',0,3,None,0),
 ('index_uintmax',0,0xffffffff,None,0),('index_high_signedbit',0,0x80000000,None,0)]
report=dict(schema='portable-predicate-host-C-and-CXX-tests-v1',target='Windows x64 host DLL from new pure source, no firmware execution/emulation',sources={str(p):sha(p) for p in (ROOT/'observed_predicate.c',ROOT/'observed_predicate.h',ROOT/'verify-host.py')},tools={str(p):sha(p) for p in (CC,LD)},modes={})
for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
    folder=ROOT/('host-'+mode);folder.mkdir(exist_ok=False);obj=folder/'predicate.obj';dll=folder/'predicate.dll'
    commands=[]
    commands.append(run([CC,'--target=x86_64-pc-windows-msvc','-ffreestanding','-fno-stack-protector','-fno-builtin','-O2','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'observed_predicate.c','-o',obj],folder,'compile.log'))
    commands.append(run([LD,'-flavor','link','/dll','/noentry','/nodefaultlib','/machine:x64','/export:tsl9_observed_predicate','/out:'+str(dll),obj],folder,'link.log'))
    raw=dll.read_bytes();pe=struct.unpack_from('<I',raw,0x3c)[0];check(struct.unpack_from('<H',raw,pe+4)[0]==0x8664,'host x64 only')
    lib=ctypes.CDLL(str(dll));f=lib.tsl9_observed_predicate;f.argtypes=[ctypes.c_uint8,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint8)];f.restype=ctypes.c_uint32
    results=[]
    for name,cfg,index,values,expected in cases:
        array=None if values is None else (ctypes.c_uint8*3)(*values);got=f(cfg,index,array)
        check(got==expected,name);results.append(dict(case=name,expected=expected,actual=got))
    full=0
    for index in range(3):
        for value in range(256):
            values=[255,255,255];values[index]=value;array=(ctypes.c_uint8*3)(*values)
            check(f(0,index,array)==(1 if value in (0,1,2) else 0),'exhaustive unsigned byte threshold');full+=1
    report['modes'][mode]=dict(passed=True,commands=commands,DLL_sha256=sha(dll),named_boundary_cases=results,unsigned_state_value_cases=full,total_cases=len(cases)+full)
report.update(passed=True,network=False,firmware_executed=False,target_emulated=False,hardware=False,D_modified=False)
out=ROOT/'host-tests.json';check(not out.exists(),'new host receipt only');out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(passed=True,cases_per_language=len(cases)+768,modes=['c11','c++17'],receipt=str(out))))
