"""Bounded current-image ingress inventory; decoding is not admission as code."""
from pathlib import Path
from collections import Counter
import hashlib, importlib.util, json, runpy, subprocess, sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent; W=HERE.parents[2]; PROJECT=W/'experiments/tsl9-v4160-startup'
SHA=lambda b:hashlib.sha256(b).hexdigest()
BASE=PROJECT/'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json'
BASE_SHA='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
RANGES=[(0x81ca,0x81de),(0x85c8,0x8614),(0x8b90,0x8c82),(0x10c34,0x10c7a),(0x10ce0,0x10d60),(0x11266,0x11356),(0x114e2,0x119c8),(0x18630,0x18638)]

def main():
    assert SHA(BASE.read_bytes())==BASE_SHA; base=json.loads(BASE.read_text());alloc=base['allocations'];assert len(alloc)==638
    fw=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';raw=fw.read_bytes();assert SHA(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    parser=runpy.run_path(str(PROJECT/'verify.py'));ELF=parser['ELF'];dep=runpy.run_path(str(PROJECT/'verify-dependencies.py'))
    obj=ELF(Path(base['modes']['c']['integrated_object']));assert SHA(obj.raw)==base['modes']['c']['integrated_sha256']and len(obj.relocations)==8083
    witness=ELF(BASE.parent/'c/ADDRESS-WITNESS-ONLY.elf');und={n:witness.symbol[n]['value']for n in base['modes']['c']['undefined_symbols']};assert len(und)==31
    path=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';sp=importlib.util.spec_from_file_location('residual_flow',path);flow=importlib.util.module_from_spec(sp);sp.loader.exec_module(flow);flow.B=raw
    coverage_path=W/'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/remaining-image-coverage.json';coverage=json.loads(coverage_path.read_text());assert coverage['source_receipt_sha256']==BASE_SHA
    gaps=[]
    for lo,hi in RANGES:
        old=next(g for g in coverage['gaps']if g['start']==lo and g['end_exclusive']==hi);assert old['sha256']==SHA(raw[lo-0x8000:hi-0x8000])
        assert not any(max(lo,a['originalVA'])<min(hi,a['originalVA']+a['bytes'])for a in alloc.values())
        gaps.append(dict(originalVA=lo,end_exclusive=hi,bytes=hi-lo,sha256=old['sha256']))
    def selected(va):return next((g['originalVA']for g in gaps if g['originalVA']<=va<g['end_exclusive']),None)
    def owner(va):return[dict(section=n,**a)for n,a in alloc.items()if a['originalVA']<=va<a['originalVA']+a['bytes']]
    def normalized(r):
        s=obj.symbols[r['symbol_index']]
        if s['index']==0:return (und[s['name']]if s['name']else 0)+r['addend']
        assert s['index']!=0xfff1,'No ABS provider in current partial object'
        return alloc[obj.sections[s['index']]['name']]['originalVA']+s['value']+r['addend']
    current_nodes={};linear=[]
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            width,kind,edges,call=flow.flow(pc);assert pc+width<=end
            current_nodes[pc]=dict(bytes=width,flow=kind,section=name)
            for target in edges:
                if target==pc+width and kind!='direct_jump':linear.append(dict(sourcePC=pc,target=target,kind='linear_or_possible_return_continuation',gap=selected(target)))
            pc+=width
    ledger=[];all_direct=0;groups={}
    for r in obj.relocations:
        pc=alloc[r['section']]['originalVA']+r['offset'];target=normalized(r)
        if r['type']in(16,17,44,45):
            all_direct+=1;width=current_nodes[pc]['bytes'];bits=int.from_bytes(raw[pc-0x8000:pc-0x8000+width],'little');assert dep['direct_target'](pc,width,bits)==(r['type'],target)
            category='actual_encoded_direct_control'
        elif r['type']==23:category='actual_HI_address_materialization'
        elif r['type']==1:
            assert int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little')==target
            category='actual_R32_pointer_word'
        else:category=None
        if category:ledger.append(dict(sourcePC=pc,target=target,type=r['type'],symbol=r['target'],addend=r['addend'],category=category,gap=selected(target),source_section=r['section']))
        if r['type']in(35,39):groups.setdefault((r['section'],r['offset']),[]).append(r)
    for (sec,off),rows in groups.items():
        aa=[r for r in rows if r['type']==35];bb=[r for r in rows if r['type']==39];assert len(aa)==len(bb)==1
        target=normalized(aa[0]);baseva=normalized(bb[0]);pc=alloc[sec]['originalVA']+off
        assert(target-baseva)&0xffffffff==int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little')
        ledger.append(dict(sourcePC=pc,target=target,base_originalVA=baseva,category='actual_ADD_SUB_relative_target',gap=selected(target),source_section=sec))
    assert len(groups)==539
    for pc,targets,kind in [(0x8556,range(0x855a,0x8598,4),'proved_self_PC_finite'),(0x85b6,range(0x855a,0x8594,4),'proved_self_PC_finite')]:
        for target in targets:ledger.append(dict(sourcePC=pc,target=target,category=kind,gap=selected(target)))
    for i in range(7):
        va=0x1a58c+4*i;target=(0x1a58c+int.from_bytes(raw[va-0x8000:va-0x8000+4],'little'))&0xffffffff
        ledger.append(dict(sourcePC=0x126e6,word_originalVA=va,target=target,category='proved_existing_original_VA_fixed_table',gap=selected(target)))
    pointer_patterns=[];raw_direct_patterns=[]
    for pc in range(0x8000,0x8000+len(raw)-3):
        bits=int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little');gap=selected(bits)
        if gap is not None:pointer_patterns.append(dict(word_originalVA=pc,value=bits,gap=gap,storage=owner(pc),pointer_use_proved=False))
        if pc&1:continue
        width=4 if bits&3==3 else 2;v=bits if width==4 else bits&65535;direct=dep['direct_target'](pc,width,v)
        if direct and selected(direct[1])is not None:raw_direct_patterns.append(dict(sourcePC=pc,type=direct[0],target=direct[1],gap=selected(direct[1]),actual_current_instruction_boundary=pc in current_nodes,source_storage=owner(pc),code_or_reachability_proved=pc in current_nodes))
    contexts=[]
    for g in gaps:
        args=[str(flow.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000','-c',f"pDj {g['bytes']} @ {g['originalVA']}",'-c','q',str(fw)]
        run=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',timeout=45);assert run.returncode==0;rows=json.loads(run.stdout)
        decodes=[]
        for n in rows:
            assert n['bytes']==raw[n['addr']-0x8000:n['addr']-0x8000+n['size']].hex()
            decodes.append(dict(PC=n['addr'],bytes=n['size'],raw_hex=n['bytes'],disassembly=n['opcode']))
        g['current_proved_incoming_references']=[r for r in ledger+linear if r.get('gap')==g['originalVA']]
        g['original_u32_pointer_bit_patterns']=[r for r in pointer_patterns if r['gap']==g['originalVA']]
        g['aligned_raw_direct_bit_patterns']=[r for r in raw_direct_patterns if r['gap']==g['originalVA']]
        g['conditional_linear_decode']=decodes;g['decode_does_not_prove_entry_boundary_or_necessity']=True
        contexts.append(dict(originalVA=g['originalVA'],rows=len(rows),unsupported_mnemonics=[n['PC']for n in decodes if'invalid'in n['disassembly']]))
    result=dict(schema='ID2966-current638-residual-code-gap-ingress-v1',passed=True,source=dict(path=str(fw),sha256=SHA(raw),bytes=len(raw),model_base=0x8000),baseline_receipt=dict(path=str(BASE),sha256=BASE_SHA,actual_object_sha256=SHA(obj.raw),actual_relocations=len(obj.relocations),allocations=len(alloc),undefined_symbols=len(und)),coverage_pin=dict(path=str(coverage_path),sha256=SHA(coverage_path.read_bytes())),current_code_instruction_starts=len(current_nodes),current_actual_direct_relocations=all_direct,current_HI_relocations=sum(r['type']==23 for r in obj.relocations),current_R32_relocations=sum(r['type']==1 for r in obj.relocations),current_relative32_targets=len(groups),self_dispatch_targets=31,existing_raw_fixed_table_targets=7,gaps=gaps,conditional_r2_contexts=contexts,absolute_u32_word_scan_stride=1,raw_instruction_candidate_scan_stride=2,raw_pointer_patterns_are_not_consumer_or_ABI_proof=True,arbitrary_indirect_targets_closed=False,no_native_provider_generated=True,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False)
    encoded=json.dumps(result,indent=2)+'\n'
    if '--check'in sys.argv:assert(HERE/'ingress-inventory.json').read_text()==encoded
    else:(HERE/'ingress-inventory.json').write_text(encoded)
    print(json.dumps(dict(passed=True,actual_code_instructions=len(current_nodes),actual_relocations=len(obj.relocations),gaps=[dict(start=hex(g['originalVA']),bytes=g['bytes'],proved_incoming=len(g['current_proved_incoming_references']),pointer_patterns=[hex(r['word_originalVA'])for r in g['original_u32_pointer_bit_patterns']])for g in gaps])))

if __name__=='__main__':main()
