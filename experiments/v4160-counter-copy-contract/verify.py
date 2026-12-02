"""Compile reference copy/counter composition and compare continuous original ISA."""
import argparse,ctypes,hashlib,json,os,struct,subprocess,sys,tempfile
from pathlib import Path
from oracle import Counter,need
from audit import derive
from profiles import ROOT,COPY_PC,load
HERE=Path(__file__).resolve().parent
IMAGE=ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
IMAGE_SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TOOLS_SHA={'clang':'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
    'ld.lld':'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
RAM=bytes((i*37+11)&255 for i in range(65536));C=0x200040b0;CONTROL=0x4002420c
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def case(**kw):
    c=dict(cached=1,current=1,flag=0,field=2050,mode=0,index=0,stack='separate',source='separate',copy_byte=255,gate=1,s0=1,s1=1)
    c.update(kw);return c
def corpus():
    for cached in (0,1,255):
        for current in (0,1,255):
            for flag in (0,1):
                for field in (1960,1961,2050,2139,2140):
                    for mode in (0,1,2,3,255):
                        for index in (0,1,2,3,4,91,92,255):yield case(cached=cached,current=current,flag=flag,field=field,mode=mode,index=index)
    for stack in ('separate','before','after','counter8','counter4','counter0','control','getter_current','getter_mode'):
        for source in ('separate','same','before','after','counter','control','null'):
            for index in (0,3):
                for byte in (0,255):
                    for mode in (0,1,2):yield case(stack=stack,source=source,index=index,copy_byte=byte,mode=mode)
    for gate in (0,1):
        for s0 in (0,1):
            for s1 in (0,1):
                for index in (0,255):
                    for stack in ('separate','counter0'):yield case(gate=gate,s0=s0,s1=s1,index=index,stack=stack)
def fixture(c,image,profile):
    ram=bytearray(RAM);flash=bytearray(image[0x1ab48-0x8000:0x1ab50-0x8000]);low=bytearray(profile['raw'][:512]);control=bytearray((i*13+7)&255 for i in range(32))
    regions=[(0x20000000,ram),(0x1ab48,flash),(0x40000,low),(0x40024200,control)]
    def put(a,w,v):
        for base,data in regions:
            i=a-base
            if 0<=i and i+w<=len(data):data[i:i+w]=(v&((1<<(8*w))-1)).to_bytes(w,'little');return
        raise ValueError('unmapped fixture write')
    ram[COPY_PC-0x20000000:COPY_PC-0x20000000+58]=profile['body'];put(CONTROL,4,0x12345678)
    sp={'separate':0x2000d000,'before':C-16,'after':C,'counter8':C-12,'counter4':C-8,
        'counter0':C-4,'control':CONTROL-4,'getter_current':0x2000bee0,'getter_mode':0x2000bed0}[c['stack']]
    d=sp+4;source={'separate':0x20008000,'same':d,'before':d-1,'after':d+1,'counter':C,'control':CONTROL,'null':0}[c['source']]
    put(sp+8,4,0xe00000a5|((c['field']>>8)<<8)|((c['field']&255)<<16))
    packet=bytearray([0x31,0x42,c['current'],c['flag'],0x99,c['field']>>8,c['field']&255,0x88,0x77,0x66,0x55,0x44])
    for address in (C,0x2000beea,0x2000bed5):
        if d<=address<d+12:packet[address-d]=c['copy_byte']
    if source:
        for i,v in enumerate(packet):put(source+i,1,v)
    # These are the actual pre-copy state bytes, even if source/stack aliases them.
    for a,v in ((C,c['index']),(0x200040aa,c['cached']),(0x200040af,c['flag']),
        (0x2000416c,c['gate']),(0x2000beea,c['current']),(0x2000bed5,c['mode'])):put(a,1,v)
    r=[(i*0x1020304+0x112233)&0xffffffff for i in range(32)]
    r[0]=0;r[2]=sp;r[3]=0x20004000;r[8]=c['s0'];r[9]=c['s1'];r[19]=source
    return [(a,bytes(b)) for a,b in regions],r
def build(tools,folder,text,mode,opt,name):
    unit=folder/(name+'.c');unit.write_text(text+'\n'+(HERE/'wrapper.c').read_text().replace('#include "model.c"',''),encoding='utf-8')
    obj,dll=folder/(name+'.obj'),folder/(name+'.dll')
    args=[tools['clang'],'--target=x86_64-pc-windows-msvc','-ffreestanding','-fno-builtin','-fno-stack-protector',opt,'-Wall','-Wextra','-Werror','-x','c' if mode=='c' else 'c++','-std=c11' if mode=='c' else '-std=c++17','-c',unit,'-o',obj]
    if mode=='cpp':args+=['-fno-exceptions','-fno-rtti']
    for command in (args,[tools['ld.lld'],'-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj]):
        p=subprocess.run([str(x) for x in command],capture_output=True,text=True,timeout=30)
        need(p.returncode==0,'build: '+p.stderr[:1000])
    return dll
def unpack(trace):return [struct.unpack_from('<4I',trace,j) for j in range(0,len(trace),16)]
def copy_counter_observation(initial,trace):
    value=initial;copied=False
    for kind,a,w,v in unpack(trace):
        if kind==5:return value
        if kind==2 and a<=C<a+w:value=(v>>(8*(C-a)))&255
        if kind==3 and a==COPY_PC:copied=True
    need(not copied,'copy return checkpoint missing');return None
def exercise(dll,image,profiles,cases,mutant=False):
    import _ctypes
    bytep=ctypes.POINTER(ctypes.c_ubyte);wordp=ctypes.POINTER(ctypes.c_uint32)
    lib=ctypes.CDLL(str(dll));fn=lib.copy_counter_run
    fn.argtypes=[bytep,bytep,bytep,bytep,wordp,wordp,ctypes.c_uint32,wordp];fn.restype=None
    events=(ctypes.c_uint32*2048)();result={}
    try:
        for label,profile in profiles.items():
            engine=Counter(image,profile['body']);outcomes={};aligned=changed=returned=0
            for i,c in enumerate(cases):
                regions,r=fixture(c,image,profile);memory,expected,trace,pc,calls,window=engine.run(regions,r)
                buffers=[(ctypes.c_ubyte*len(data)).from_buffer_copy(data) for _,data in regions]
                regs=(ctypes.c_uint32*32)(*r);out=(ctypes.c_uint32*5)()
                fn(*buffers,regs,events,512,out);need(out[3]==0,'valid fixture diagnostic '+str(c))
                state=all(bytes(b)==bytes(data) for b,(_,data) in zip(buffers,memory)) and list(regs)==expected and out[0]==pc and out[1]==calls and out[4]==window
                trace_equal=ctypes.string_at(ctypes.addressof(events),out[2]*16)==trace
                if mutant:
                    if not state:return dict(reference=label,case=i,fixture=c,state_mismatch=True,trace_equal=trace_equal)
                    continue
                need(state and trace_equal,'copy/counter differential '+label+' '+str(c))
                need(not any(kind==2 and a<COPY_PC+58 and COPY_PC<a+w for kind,a,w,v in unpack(trace)),'fixed code must not be written')
                after=copy_counter_observation(c['index'],trace)
                if after is not None:
                    returned+=1;changed+=after!=c['index']
                    if r[2]%16==0:aligned+=1;need(after==c['index'],'aligned SP preserves counter through copy')
                key=hex(pc)+':window'+str(window);outcomes[key]=outcomes.get(key,0)+1
            result[label]=dict(cases=len(cases),outcomes=outcomes,copy_returns=returned,aligned_copy_returns_preserving_counter=aligned,
                copy_returns_changing_counter=changed,all_32_registers_four_regions_trace_equal=True)
        need(not mutant,'mutant has no state witness');return result
    finally:del fn;_ctypes.FreeLibrary(lib._handle)
def worker(tool_dir):
    need(os.name=='nt' and ctypes.sizeof(ctypes.c_void_p)==8,'Windows x64')
    tools={n:tool_dir/(n+'.exe') for n in TOOLS_SHA}
    for n,p in tools.items():need(sha(p)==TOOLS_SHA[n],'tool identity '+n)
    need(IMAGE.stat().st_size==76800 and sha(IMAGE)==IMAGE_SHA,'APP identity')
    image=IMAGE.read_bytes();references=load();cases=list(corpus());model=(HERE/'model.c').read_text()
    inputs={n:sha(HERE/n) for n in ('model.c','wrapper.c','oracle.py','verify.py','audit.py','profiles.py')}
    snapshot=model.replace('if(r[10] && r[11]) {','if(r[10] && r[11]) {\n        uint32_t bytes[12];for(uint32_t j=0;j<12;j++) bytes[j]=load(m,r[11]+j,1);').replace('r[16]=load(m,r[13],1);','r[16]=bytes[r[15]];')
    preserve=model.replace('    getter(m,r,0x8440','    uint32_t old_counter=load(m,r[3]+176,1);\n    getter(m,r,0x8440').replace('    reference_copy(m,r);','    reference_copy(m,r);store(m,r[3]+176,1,old_counter);')
    mutants={'destination_missing_plus_four':model.replace('r[10]=r[2]+4','r[10]=r[2]'),
        'copy_length_eleven':model.replace('r[12]=12','r[12]=11'),'source_snapshotted':snapshot,
        'control_not_restored':model.replace('store(m,r[15]+524,4,r[14])','store(m,r[15]+524,4,0)'),
        'invented_counter_preservation':preserve}
    profiles={}
    with tempfile.TemporaryDirectory(prefix='tsl9-copy-counter-host-') as d:
        folder=Path(d)
        for mode in ('c','cpp'):
            for opt in ('-O0','-O2'):
                name=mode+opt.replace('-','_');profiles[name]=exercise(build(tools,folder,model,mode,opt,name),image,references,cases)
        rejected={name:exercise(build(tools,folder,text,'c','-O2',name),image,references,cases,True) for name,text in mutants.items()}
    for n,h in inputs.items():need(sha(HERE/n)==h,'source unchanged')
    engine=Counter(image,references['v131']['body'])
    return dict(passed=True,cases_per_reference_per_profile=len(cases),profiles=profiles,compiled_mutants_rejected=rejected,
        decoded_contract=derive(image),reference_mappings={k:v['receipt'] for k,v in references.items()},
        decoder_bytes=sum(n for _,n in engine.code.values()),decoder_instructions=len(engine.code),original_image_sha256=IMAGE_SHA,
        inputs_sha256=inputs,tools_sha256=TOOLS_SHA,actual_host_C_executed=True,reference_copy_and_APP_instructions_interpreted=True,
        scripted_provider_returns=False,unselected_table_values_modeled=0,full_normal_entry_or_installed_copy_proved=False,hardware_executed=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tool-dir',type=Path,required=True);p.add_argument('--worker',action='store_true');a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.tool_dir)))
    else:
        r=subprocess.run([sys.executable]+(['-O'] if sys.flags.optimize else [])+['-B',str(Path(__file__).resolve()),'--worker','--tool-dir',str(a.tool_dir.resolve())],capture_output=True,text=True,timeout=120)
        need(r.returncode==0,'bounded worker: '+r.stderr[-2200:]);print(r.stdout.strip())
