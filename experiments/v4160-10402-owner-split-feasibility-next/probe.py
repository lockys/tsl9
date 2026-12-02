#!/usr/bin/env python3
"""Offline diagnostic only. No target execution; always fail closed overall."""
import hashlib, importlib.util, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREV = ROOT/'experiments/v4160-10402-formal-source-candidate'
TOOL = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
REF = ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
def sha(b): return hashlib.sha256(b).hexdigest()
def require(x, message):
    if not x: raise ValueError(message)
def module(path):
    s = importlib.util.spec_from_file_location('past', path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def main():
    result = {'passed': False, 'checks_passed': False, 'python_optimize': sys.flags.optimize, 'cases': [], 'inputs': {}, 'tools': {}}
    try:
        for name, pin in [('proposal.py','5cb304624d78c79093bd89656dbd162cf133de602dee11c019ce8f0dd7a06f75'),('elf-probe.py','3f4019ca0b63f552de76dabca4ec6b5cf7a2c00d288acfe18eeaae8d96d6c2b0')]:
            require(sha((HERE/'snapshot'/name).read_bytes()) == pin, 'helper pin '+name)
            result['inputs'][name] = pin
        old = module(HERE/'snapshot/proposal.py'); elf = module(HERE/'snapshot/elf-probe.py')
        inputs = {}
        for name, pin in old.PINS.items():
            p = HERE/'snapshot'/name; data = p.read_bytes()
            require((PREV/'snapshot'/name).read_bytes() == data, 'prior snapshot mismatch '+name)
            require(sha(data) == pin, 'snapshot mismatch '+name)
            if name.startswith('src/'):
                require((ROOT/name).read_bytes() == data, 'actual input mismatch '+name)
            inputs[name] = data; result['inputs'][name] = sha(data)
        reference = (HERE/'snapshot/reference.bin').read_bytes(); require(REF.read_bytes() == reference, 'actual reference mismatch'); old.reference(reference); result['inputs']['reference'] = sha(reference)
        owner = inputs['src/native/receive/state_leaf_reads.c']; off = old.locate(owner)
        split = owner[:off] + old.NEW + owner[off+len(old.OLD):]
        result['owner_split_sha256'] = sha(split)
        anchor = b'.Lrecord_field_transitions_edge_10470:\\n.option push\\n.option norvc\\njal ra,.Lrecord_field_transitions_edge_10470\\n.option pop\\n.reloc .-4,R_RISCV_JAL,tsl9_state_leaf_entry_10402\\n'
        require(inputs['src/native/receive/record_field_transitions.c'].count(anchor) == 1, 'caller source anchor')
        tools = {n: TOOL/(n+'.exe') for n in ('clang','ld.lld','llvm-readelf')}
        for n,p in tools.items():
            b=p.read_bytes(); result['tools'][n] = {'path':str(p), 'sha256':sha(b), 'version':subprocess.check_output([str(p),'--version'], text=True).splitlines()[0]}
        require(result['tools']['clang']['sha256'] == '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'clang pin')
        require(result['tools']['ld.lld']['sha256'] == 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', 'linker pin')
        require(result['tools']['llvm-readelf']['sha256'] == '5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39', 'readelf pin')
        result['formal_profile'] = '-mno-relax; not modified'
        result['diagnostic_profile'] = 'compile default relax; ld.lld --relax --relax-gp --gc-sections'
        with tempfile.TemporaryDirectory(prefix='split-', dir=HERE) as tmp:
            d=Path(tmp); (d/'owner.c').write_bytes(split); (d/'original.c').write_bytes(owner); (d/'leaf.c').write_bytes(inputs['leaf.c'])
            def run(args, success=True):
                p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
                require((p.returncode == 0) == success, 'command failed expectation: '+repr(list(map(str,args)))+'\n'+p.stdout+p.stderr)
                return p.stdout+p.stderr
            for lang,std in [('c','c11'),('c++','c++17')]:
                opts=['--target=riscv32-unknown-elf','-x',lang,'-std='+std,'-march=rv32imac_zicsr','-mabi=ilp32','-ffreestanding','-fno-stack-protector','-Oz','-fno-pic','-ffunction-sections','-fdata-sections']
                for src in ('owner','original','leaf'):
                    run([tools['clang'],*opts,'-c',d/(src+'.c'),'-o',d/(src+'.o')])
                owner_syms=run([tools['llvm-readelf'],'-sW',d/'owner.o'])
                leaf_syms=run([tools['llvm-readelf'],'-sW',d/'leaf.o'])
                require('tsl9_state_leaf_entry_10402' not in owner_syms, 'split owner unexpectedly defines or refers to leaf')
                require('tsl9_state_leaf_entry_10402' in leaf_syms and 'tsl9_witness_10402' in leaf_syms, 'candidate symbols missing')
                for name,gp,witness,dup,success in [('normal',0x20004000,0x20004050,False,True),('wrong_witness',0x20004000,0x20004052,False,True),('wrong_gp',0x20004002,0x20004050,False,True),('missing',0x20004000,None,False,False),('duplicate',0x20004000,0x20004050,True,False)]:
                    layout='__global_pointer$ = 0x%x;\n'%gp + (('tsl9_witness_10402 = 0x%x;\n'%witness) if witness is not None else '') + 'SECTIONS { .leaf 0x10402 : { *(.text.tsl9_state_leaf_entry_10402) } }\n'
                    (d/'layout.ld').write_text(layout)
                    cmd=[tools['ld.lld'],'--relax','--relax-gp','--gc-sections','--entry=tsl9_state_leaf_entry_10402','-T',d/'layout.ld','-o',d/'out.elf',d/('original.o' if dup else 'owner.o'),d/'leaf.o']
                    output=run(cmd,success)
                    case={'language':std,'case':name,'link_success':success,'command':list(map(str,cmd))}
                    if success:
                        idx,payload=elf.section((d/'out.elf').read_bytes()); syms=elf.symbols(run([tools['llvm-readelf'],'-sW',d/'out.elf']))
                        require(syms.get('tsl9_state_leaf_entry_10402') == [(0x10402,len(payload),'FUNC','GLOBAL','DEFAULT',str(idx))], 'linked leaf identity')
                        require(syms.get('__global_pointer$') == [(gp,0,'NOTYPE','GLOBAL','DEFAULT','ABS')], 'gp symbol')
                        require(syms.get('tsl9_witness_10402') == [(witness,0,'NOTYPE','LOCAL','HIDDEN','ABS')], 'witness symbol')
                        case['bytes']=payload.hex(); case['matches_reference']=payload == reference[0x10402-0x8000:0x10408-0x8000]
                        require(case['matches_reference'] == (name == 'normal'), 'byte comparison '+name)
                    else:
                        require(('undefined hidden symbol: tsl9_witness_10402' if name == 'missing' else 'duplicate symbol: tsl9_state_leaf_entry_10402') in output, 'unexpected negative diagnostic '+output)
                        case['diagnostic']=output
                    result['cases'].append(case)
        for name,data in inputs.items():
            require((HERE/'snapshot'/name).read_bytes()==data and (PREV/'snapshot'/name).read_bytes()==data, 'snapshot changed')
            if name.startswith('src/'): require((ROOT/name).read_bytes()==data, 'actual input changed')
        require(REF.read_bytes()==reference, 'reference changed')
        result['caller'] = '10470 belongs to record_field_transitions.c, not split owner; no caller linked; reference JAL and source anchor checked only'
        result['checks_passed']=True
    except (OSError, ValueError, subprocess.SubprocessError) as e: result['error']=str(e)
    print(json.dumps(result,indent=2)); return 1
if __name__ == '__main__': sys.exit(main())
