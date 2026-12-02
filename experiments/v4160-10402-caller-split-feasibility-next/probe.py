#!/usr/bin/env python3
"""Offline bounded actual-source caller experiment; never runs target code."""
import hashlib, importlib.util, json, re, struct, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREV = ROOT/'experiments/v4160-10402-owner-split-feasibility-next/snapshot'
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
REF = ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
def sha(b): return hashlib.sha256(b).hexdigest()
def need(v, msg):
    if not v: raise ValueError(msg)
def section(data, name):
    need(data[:7] == b'\x7fELF\x01\x01\x01' and len(data)>=52, 'ELF header')
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',data)
    need(h[1:3]==(2,243) and h[11]==40 and h[6]+h[12]*40<=len(data) and h[13]<h[12], 'ELF tables')
    ss=[struct.unpack_from('<10I',data,h[6]+i*40) for i in range(h[12])]; st=ss[h[13]]
    need(st[4]+st[5]<=len(data), 'ELF names')
    names=data[st[4]:st[4]+st[5]]
    found=[s for s in ss if s[0]<len(names) and names[s[0]:].split(b'\0',1)[0]==name.encode()]
    need(len(found)==1, 'missing or duplicate section '+name)
    s=found[0]; need(s[1]==1 and s[2]&6==6 and s[4]+s[5]<=len(data), 'section bounds '+name)
    return s[3],data[s[4]:s[4]+s[5]]
def leaf_matches_reference(address, data, ref):
    return address==0x10402 and data==ref[0x8402:0x8408]
def check_negative(case, text):
    expect={'duplicate':'duplicate symbol: tsl9_state_leaf_entry_10402','missing_witness':'undefined hidden symbol: tsl9_witness_10402','original_layout_conflict':'section .leaf file range overlaps with .retained'}[case]
    need(expect in text,'negative diagnostic '+text)
    if case=='missing_witness': need('overlaps with .retained' not in text,'missing witness overlap '+text)
def jal(b, pc):
    need(len(b)==4, 'JAL length'); w=int.from_bytes(b,'little'); need(w&127==0x6f and (w>>7)&31==1, 'JAL opcode or rd')
    imm=((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
    return pc+(imm-(1<<21) if imm&(1<<20) else imm)
def main():
    out={'passed':False,'checks_passed':False,'python_optimize':sys.flags.optimize,'cases':[],'inputs':{},'tools':{}}
    try:
        helper=PREV/'proposal.py'; need(sha(helper.read_bytes())=='5cb304624d78c79093bd89656dbd162cf133de602dee11c019ce8f0dd7a06f75','proposal pin')
        spec=importlib.util.spec_from_file_location('proposal',helper); old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
        data={}
        for name,pin in old.PINS.items():
            b=(PREV/name).read_bytes(); need(sha(b)==pin,'snapshot pin '+name)
            if name.startswith('src/'): need((ROOT/name).read_bytes()==b,'formal mismatch '+name)
            data[name]=b; out['inputs'][name]=pin
        ref=REF.read_bytes(); old.reference(ref); out['inputs']['reference']=sha(ref)
        owner=data['src/native/receive/state_leaf_reads.c']; i=old.locate(owner); split=owner[:i]+old.NEW+owner[i+len(old.OLD):]
        out['split_owner_sha256']=sha(split)
        caller=data['src/native/receive/record_field_transitions.c']
        anchor=b'.Lrecord_field_transitions_edge_10470:\\n.option push\\n.option norvc\\njal ra,.Lrecord_field_transitions_edge_10470\\n.option pop\\n.reloc .-4,R_RISCV_JAL,tsl9_state_leaf_entry_10402\\n'
        need(caller.count(anchor)==1,'caller anchor')
        manifest=json.loads(data['src/source-build-manifest.json']); profiles=manifest['code_profiles']; units=manifest['native_units']
        for n in ('state_leaf_reads.c','record_field_transitions.c'):
            matches=[u for u in units if u['curated_unit'].endswith('/'+n)]; need(len(matches)==1 and matches[0]['profile']=='queue-consumer-a0-a5','unit profile '+n)
        tools={n:TOOL/(n+'.exe') for n in ('clang','ld.lld','llvm-readelf')}
        pins={'clang':'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6','ld.lld':'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f','llvm-readelf':'5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39'}
        for n,p in tools.items():
            digest=sha(p.read_bytes()); need(digest==pins[n], 'tool pin '+n)
            out['tools'][n]={'path':str(p),'sha256':digest,'version':subprocess.check_output([str(p),'--version'],text=True).splitlines()[0]}
        with tempfile.TemporaryDirectory(prefix='work-',dir=HERE) as tmp:
            d=Path(tmp)
            for name,b in [('original',owner),('owner',split),('caller',caller),('leaf',data['leaf.c'])]: (d/(name+'.c')).write_bytes(b)
            def run(args,ok=True):
                p=subprocess.run(list(map(str,args)),capture_output=True,text=True); text=p.stdout+p.stderr
                need((p.returncode==0)==ok,'command expectation '+repr(list(map(str,args)))+'\n'+text)
                return text
            for lang in ('c','cpp'):
                formal=profiles['queue-consumer-a0-a5'][lang]; need(formal.count('-mno-relax')==1,'formal relax flag')
                for mode in ('formal','diagnostic-relax'):
                    flags=formal if mode=='formal' else [f for f in formal if f!='-mno-relax']
                    for name in ('original','owner','caller','leaf'):
                        run([tools['clang'],*flags,'-c',d/(name+'.c'),'-o',d/(name+'.o')])
                    rel=run([tools['llvm-readelf'],'-rW',d/'caller.o'])
                    m=re.search(r"Relocation section '\.rela\.text\.tsl9_record_field_transitions_block_10470'.*?(?=\nRelocation section |\Z)",rel,re.S)
                    need(m and re.search(r'00000000\s+\S+\s+R_RISCV_JAL\s+\S+\s+tsl9_state_leaf_entry_10402\s+\+\s+0',m.group()),'caller relocation')
                    for case in ('unsplit','split','wrong_target','missing_witness','duplicate') + (('original_layout_conflict',) if mode=='formal' else ()):
                        # Layout is a bounded diagnostic selection, not the absent full image layout.
                        addr=0x10404 if case=='wrong_target' else 0x10402
                        witness='' if case=='missing_witness' else 'tsl9_witness_10402 = 0x20004050;\n'
                        retained_addr=0x10480 if (mode=='formal' and case!='original_layout_conflict') or case in ('wrong_target','missing_witness') else 0x10408
                        retained=' .retained 0x%x : { KEEP(*(.text.tsl9_state_leaf_entry_10408)) }\n'%retained_addr
                        caller_layout=' .caller 0x10470 : { KEEP(*(.text.tsl9_record_field_transitions_block_10470)) }\n'
                        script='__global_pointer$ = 0x20004000;\n'+witness+'SECTIONS {\n .leaf 0x%x : { *(.text.tsl9_state_leaf_entry_10402) }\n'%addr+(retained+caller_layout if retained_addr<0x10470 else caller_layout+retained)+' /DISCARD/ : { *(.comment) }\n}\n'
                        (d/'layout.ld').write_text(script)
                        objs=['caller','original'] if case=='unsplit' else (['caller','original','leaf'] if case=='duplicate' else ['caller','owner','leaf'])
                        cmd=[tools['ld.lld'],'--relax','--relax-gp','--gc-sections','--entry=tsl9_record_field_transitions_block_10470','-T',d/'layout.ld','-o',d/'out.elf',*[d/(o+'.o') for o in objs]]
                        success=case not in ('duplicate','missing_witness','original_layout_conflict'); text=run(cmd,success)
                        item={'language':lang,'mode':mode,'case':case,'link_success':success,'command':list(map(str,cmd))}
                        if success:
                            raw=(d/'out.elf').read_bytes(); ca,cb=section(raw,'.caller'); la,lb=section(raw,'.leaf'); ra,rb=section(raw,'.retained')
                            need(ca==0x10470 and la==addr and ra==retained_addr,'section addresses'); target=jal(cb,ca); need(target==addr,'JAL target'); item['retained_address']=hex(ra)
                            item.update(caller=cb.hex(),target=hex(target),leaf=lb.hex(),retained=rb.hex(),caller_matches_reference=cb==ref[0x8470:0x8474],leaf_matches_reference=leaf_matches_reference(la,lb,ref))
                        else:
                            check_negative(case,text); item['diagnostic']=text
                        out['cases'].append(item)
                    cases={x['case']:x for x in out['cases'] if x['language']==lang and x['mode']==mode}
                    need(cases['unsplit']['caller_matches_reference'] and cases['split']['caller_matches_reference'],'caller bytes')
                    need(cases['unsplit']['leaf_matches_reference'],'original leaf bytes')
                    need(cases['unsplit']['retained']==cases['split']['retained'],'retained owner differs')
                    need(not cases['wrong_target']['caller_matches_reference'] and not cases['wrong_target']['leaf_matches_reference'],'wrong target not detected')
                    need(cases['split']['leaf_matches_reference']==(mode=='diagnostic-relax'),'formal relaxation distinction')
        for name,b in data.items():
            need((PREV/name).read_bytes()==b,'snapshot changed')
            if name.startswith('src/'): need((ROOT/name).read_bytes()==b,'source changed')
        need(REF.read_bytes()==ref,'reference changed'); out['checks_passed']=True
    except (OSError,ValueError,subprocess.SubprocessError,KeyError,struct.error) as e: out['error']=str(e)
    print(json.dumps(out,indent=2)); return 1
if __name__=='__main__': sys.exit(main())
