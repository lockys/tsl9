"""Raw alignment/copy-loop interval certificate. No RV32 execution or instruction stepper."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BUILD=W/'experiments/tsl9-v4160-startup/build/table-extension-fbd62902b4e24698974e11070d800cfb'
DEC=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
def main():
    image=FW.read_bytes();assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    receiptpath=BUILD/'verification.json';assert SHA(receiptpath.read_bytes())=='6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25'
    receipt=json.loads(receiptpath.read_text());b=lambda pc,n:image[pc-0x8000:pc-0x8000+n]
    # Complete helper allocated bytes are pinned independently of this arithmetic proof.
    helper=receipt['allocations']['.text.tsl9v4160.direct_successors_19bf0'];assert helper['originalVA']==0x19BF0 and helper['bytes']==182
    assert SHA(b(0x19BF0,182))==helper['sha256']=='7ad28bf9e3e203cdaf62539ed4dad2cb81ffe938f457ae43203a5868877836bb'
    expected={0x19BF0:'b3c7a500',0x19BF4:'8d8b',0x19BF6:'3307c500',0x19BFA:'81e7',0x19BFC:'8d47',0x19BFE:'63eec700',0x19C02:'aa87',0x19C04:'6370e50a',0x19C08:'83c60500',0x19C0C:'8507',0x19C0E:'8505',0x19C10:'a38fd7fe',0x19C14:'e3eae7fe',0x19C18:'8280',0x19C1A:'93763500',0x19C1E:'aa87',0x19C20:'91ca',0x19C22:'83c60500',0x19C26:'8507',0x19C28:'8505',0x19C2A:'a38fd7fe',0x19C2E:'93f63700',0x19C32:'fdb7',0x19C34:'9376c7ff',0x19C38:'138606fe',0x19C3C:'63f0c706',0x19C60:'93854502',0x19C68:'03a8c5ff',0x19C88:'93874702',0x19C8C:'23ae07ff',0x19C90:'75b7',0x19C92:'9041',0x19C94:'9107',0x19C96:'9105',0x19C98:'23aec7fe',0x19C9C:'e3ebd7fe',0x19CA0:'e3e4e7f6',0x19CA4:'8280'}
    unroll=[(0x19C40,0,7),(0x19C44,4,5),(0x19C48,8,31),(0x19C4C,12,30),(0x19C50,16,29),(0x19C54,20,28),(0x19C58,24,6),(0x19C5C,28,17)]
    stores=[(0x19C64,0,7),(0x19C6C,4,5),(0x19C70,8,31),(0x19C74,12,30),(0x19C78,16,29),(0x19C7C,20,28),(0x19C80,24,6),(0x19C84,28,17)]
    def operands(im):
        ww=lambda pc:int.from_bytes(im[pc-0x8000:pc-0x8000+4],'little')
        for pc,hx in expected.items():assert im[pc-0x8000:pc-0x8000+len(hx)//2].hex()==hx
        for pc,offset,rd in unroll:
            z=ww(pc);assert z&0x707f==0x2003 and z>>7&31==rd and z>>15&31==11 and SX(z>>20,12)==offset
        for pc,offset,rs in stores:
            z=ww(pc);assert z&0x707f==0x2023 and z>>15&31==15 and z>>20&31==rs and SX((z>>25)<<5|(z>>7&31),12)==offset
        # The ninth word is read at old source+32 after advancing source by36.
        z=ww(0x19C68);assert z&0x707f==0x2003 and z>>7&31==16 and z>>15&31==11 and SX(z>>20,12)==-4
        # Unsigned guard p >= aligned_end-32 exits unroll. Otherwise 4-aligned difference >=36.
        z=ww(0x19C3C);assert z&127==0x63 and z>>12&7==7 and z>>15&31==15 and z>>20&31==12
    operands(image)
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(DEC.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(DEC),'exec'),ns)
    # Exact helper CFG, no hidden direct/indirect calls or unknown transfers.
    pending=[0x19BF0];nodes={}
    while pending:
        pc=pending.pop()
        if pc in nodes:continue
        assert 0x19BF0<=pc<0x19CA6
        n,kind,edges,call=ns['flow'](pc);assert kind not in('unsupported_or_invalid','indirect_call','indirect_tail')and call is None
        nodes[pc]=dict(va=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=kind,successors=edges);pending.extend(edges)
    assert sum(x['bytes']for x in nodes.values())==182
    caller_specs=[dict(base=0x19CA8,N=96,highPC=0x129A4,N_PC=0x129A0,destPC=0x129AC,callPC=0x129B0,dest='current sp after caller subtracts112',dest_raw='0a85'),dict(base=0x19D08,N=94,highPC=0x12AEE,N_PC=0x12AF6,destPC=0x12AFA,callPC=0x12AFC,dest='current sp+4',dest_raw='4800'),dict(base=0x19D68,N=106,highPC=0x12B0C,N_PC=0x12B14,destPC=0x12B18,callPC=0x12B1A,dest='current sp+4',dest_raw='4800')]
    allproof=[]
    for s in caller_specs:
        pc=s['highPC'];hi,lo=struct.unpack('<II',b(pc,8));assert hi&127==0x17 and hi>>7&31==11 and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==11
        assert(pc+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff==s['base']
        x=int.from_bytes(b(s['N_PC'],4),'little');assert x&0x707f==0x13 and x>>7&31==12 and x>>15&31==0 and SX(x>>20,12)==s['N']
        assert b(s['destPC'],2).hex()==s['dest_raw']
        z=int.from_bytes(b(s['callPC'],4),'little');assert z&127==0x6f and z>>7&31==1
        imm=SX((z>>31)<<20|(z>>12&255)<<12|(z>>20&1)<<11|(z>>21&1023)<<1,21);assert(s['callPC']+imm)&0xffffffff==0x19BF0
        n=s['N'];arithmetic=[]
        # Closed-form interval partitions for all alignment classes, not execution of original instructions.
        for dstmod in range(4):
            for srcmod in range(4):
                if dstmod!=srcmod or n<=3:
                    intervals=[dict(start_offset=0,end_offset_exclusive=n,read_width=1,reason='byte-only loop')];prefix=groups=remaining_words=tail=None
                else:
                    prefix=(-dstmod)&3;assert 0<=prefix<=3<n
                    words,tail=divmod(n-prefix,4);groups,remaining_words=divmod(words,9)
                    middle_end=prefix+36*groups;word_end=middle_end+4*remaining_words
                    assert word_end==n-tail and 0<=remaining_words<=8 and 0<=tail<=3
                    intervals=[]
                    if prefix:intervals.append(dict(start_offset=0,end_offset_exclusive=prefix,read_width=1,reason='prefix to align destination and equally-aligned source'))
                    for group in range(groups):
                        start=prefix+36*group
                        assert n-tail-start>=36
                        for offset in range(0,36,4):intervals.append(dict(start_offset=start+offset,end_offset_exclusive=start+offset+4,read_width=4,reason='nine-word36B unroll'))
                    for i in range(remaining_words):intervals.append(dict(start_offset=middle_end+4*i,end_offset_exclusive=middle_end+4*i+4,read_width=4,reason='remaining aligned words'))
                    if tail:intervals.append(dict(start_offset=word_end,end_offset_exclusive=n,read_width=1,reason='byte tail'))
                cursor=0
                for interval in intervals:assert interval['start_offset']==cursor and cursor<interval['end_offset_exclusive']<=n;cursor=interval['end_offset_exclusive']
                assert cursor==n
                arithmetic.append(dict(destination_mod4=dstmod,source_mod4=srcmod,prefix_bytes=prefix,unroll_groups=groups,remaining_words=remaining_words,tail_bytes=tail,source_read_intervals=intervals,exact_source_byte_union=[0,n]))
        overlap=[dict(section=name,**a)for name,a in receipt['allocations'].items()if s['base']<a['originalVA']+a['bytes']and a['originalVA']<s['base']+n];assert not overlap
        data=b(s['base'],n);assert len(data)==n
        allproof.append(dict(**s,originalVA=s['base'],end_exclusive=s['base']+n,bytes=n,raw_hex=data.hex(),sha256=SHA(data),source_aligned_mod4=s['base']&3,actual_source_alignment_cases=[a for a in arithmetic if a['source_mod4']==s['base']&3],all_alignment_interval_certificate=arithmetic,overlap_actual453=overlap,conditional_source_read_extent=[s['base'],s['base']+n],destination_conditions=['D is the actual a0 from caller SP expression; no arbitrary ABI value substituted','32 <= D and D+N <= UINT32_MAX, so end and aligned_end-32 do not wrap or underflow','Normal helper entry and original bytes; no concurrent code/register corruption'],physical_destination_validity_or_callee_ABI_proved=False,whole_original_object_extent_proved=False))
    negative=[]
    for pc in(0x19C3C,0x19C60,0x19C68):
        im=bytearray(image);im[pc-0x8000]^=0x20
        try:operands(im)
        except AssertionError:negative.append(dict(PC=pc,mutation='guard/advance/ninth-word operand changed',rejected=True))
        else:raise AssertionError('unsafe interval operand mutation accepted')
    wins=[(0x19BF0,0x19CA6),(0x1299E,0x129B4),(0x12AEE,0x12B00),(0x12B0C,0x12B1E)]
    cmd=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in wins)+'; q',str(FW)]
    result=subprocess.run(cmd,capture_output=True,check=True);text=result.stdout.decode();p=0;jd=json.JSONDecoder();parts=[]
    while p<len(text):
        while p<len(text)and text[p].isspace():p+=1
        if p==len(text):break
        rows,p=jd.raw_decode(text,p);parts.append(rows)
    assert len(parts)==len(wins);contexts=[]
    for (a,z),rows in zip(wins,parts):
        pc=a
        for row in rows:
            width=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==width and row['bytes']==b(pc,width).hex()and 'invalid'not in row['disasm'];pc+=width
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    out=dict(schema='ID2966-19BF0-conditional-source-interval-review-v1',passed=True,source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(receiptpath),sha256=SHA(receiptpath.read_bytes())),helper=dict(section='.text.tsl9v4160.direct_successors_19bf0',originalVA=0x19BF0,bytes=182,sha256=helper['sha256'],CFG=[nodes[p]for p in sorted(nodes)],no_external_calls=True),proofs=allproof,source_carrier_bytes=sum(x['bytes']for x in allproof),raw_operand_checks=[dict(PC=p,raw_hex=hx)for p,hx in expected.items()],negative=negative,raw_r2_contexts=contexts,r2=dict(path=str(R2),sha256=SHA(R2.read_bytes()),command=cmd),decoder=dict(path=str(DEC),sha256=SHA(DEC.read_bytes())),script_sha256=SHA(Path(__file__).read_bytes()),target_execution=False,emulation=False,CPU_stepper=False,network=False,native_generated=False)
    (OUT/'copy-source-proof.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,sources=len(allproof),conditional_read_bytes=out['source_carrier_bytes'],helper_bytes=182,no_external_calls=True)))
if __name__=='__main__':main()
