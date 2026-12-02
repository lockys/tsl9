#!/usr/bin/env python3
"""Repair two real compiler-call clobbers; compare actual old/new native inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import uuid
sys.dont_write_bytecode=True
MODEL='experiments/tsl9-nv-write-call-contract'
OLDMODEL='experiments/tsl9-nv-write-callback'
OLD='apk-analysis/tsl9-v4160-nv-write-2026-10-22/implementation/probe.py'
FLASH='experiments/tsl9-v4160-flash-entry-order/src'
QUARTER='tsl9_flash_quarter_9c0a'
REPAIRS={'tsl9_flash_unlock_18e98','tsl9_flash_erase_18ec4'}
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def locate(root,name):
    p=root/name
    if p.is_file():return p
    if name.startswith('apk-analysis/tsl9-'):return root/('analysis/'+name[len('apk-analysis/tsl9-'):])
    return p
def shared(root):return runpy.run_path(str(locate(root,OLD)))
def facts():return json.loads((Path(__file__).resolve().parent/'baseline-facts.json').read_bytes())
def normalize_IR(ir):
    ids=set(re.findall(r'!srcloc !(\d+)',ir));lines=[]
    for line in ir.splitlines():
        if line.startswith('; ModuleID =') or line.startswith('source_filename =') or any(re.match(r'!'+n+r'\s*=',line) for n in ids):continue
        lines.append(re.sub(r', !srcloc !\d+','',line))
    return '\n'.join(lines).strip()+'\n'
def restore_two_constraints(ir):
    out=[];count=0
    for line in ir.splitlines():
        if any('asm sideeffect "jal ra, '+n+'"' in line for n in REPAIRS):
            need(line.count(',~{x11}')==1,'Exactly one added A1 clobber per repaired call');line=line.replace(',~{x11}','');count+=1
        out.append(line)
    need(count==2,'Two precise constraint overlays');return '\n'.join(out)+'\n'
def recipes(root,folder,mode,tools):
    flags=shared(root)['prior'](root)['flags'](mode);source=root/MODEL/'src/call_contract.c'
    return [('compiler-resource-dir',[tools['clang'],'-print-resource-dir']),('native-object',[tools['clang'],*flags,'-c','-MD','-MF',folder/'native.d','-MT','native.o',source,'-o',folder/'native.o']),('native-IR',[tools['clang'],*flags,'-S','-emit-llvm',source,'-o',folder/'native.ll']),('complete-static-disassembly',[tools['llvm-objdump'],'--mattr=+m,+a,+c,+zicsr,+zifencei','-d','-r',folder/'native.o']),('baseline-static-disassembly',[tools['llvm-objdump'],'--mattr=+m,+a,+c,+zicsr,+zifencei','-d','-r',folder/'baseline/native.o'])]
def pins(root,tools,resource=None):
    s=shared(root);paths=[Path(__file__).resolve(),Path(sys.executable).resolve(),Path(__file__).resolve().parent/'baseline-facts.json',root/MODEL/'src/call_contract.c',locate(root,OLD),s['prior'](root)['parser'](root),locate(root,s['CLASSIFIER']),locate(root,s['CLASSIFIER_IMPORT']),*[root/OLDMODEL/'src'/n for n in ('nv_write_callback.c','nv_write_callback.h')],*[root/FLASH/n for n in ('flash_native.c','flash_native.h','native_io.h')],*tools.values()]
    if resource:paths.append(resource)
    return {str(p):H(p) for p in paths}
def object_read(root,obj,log):
    s=shared(root);E=runpy.run_path(str(s['prior'](root)['parser'](root)))['ELF'];e=E(obj);need(e.kind==1 and e.flags==1,'Actual RV32/RVC ET_REL');alloc=[x for x in e.sections if x['flags']&2 and x['size']];funcs=[f for f in e.symbols if f['info']&15==2 and f['size']];need({f['name'] for f in funcs if f['info']>>4==1}==s['GLOBALS'],'All eight genuine definitions');need(all(x['type']==1 and x['flags']==6 for x in alloc),'Only genuine code allocated')
    c=runpy.run_path(str(locate(root,s['CLASSIFIER'])));coverage={x['name']:0 for x in alloc};rows={x['name']:[] for x in alloc};current=None
    for line in log.read_text().splitlines():
        m=re.match(r'Disassembly of section (.+):',line)
        if m:current=m[1];continue
        m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*([^\s]+)\s*(.*)',line)
        if not m:continue
        at=int(m[1],16);raw=bytes.fromhex(m[2]);need(current in coverage and at==coverage[current] and len(raw) in (2,4) and raw==e.data(e.byname[current])[at:at+len(raw)] and m[3] not in ('<unknown>','.word','.2byte'),'Complete actual contiguous LLVM bytes');coverage[current]+=len(raw);rd,kind,known=c['decode16' if len(raw)==2 else 'decode32'](int.from_bytes(raw,'little'));need(known,'Finite integer destination classifier');rows[current].append(dict(offset=at,raw=raw.hex(),rd=rd,kind=kind,LLVM_mnemonic=m[3],LLVM_operands=m[4]))
    need(all(coverage[x['name']]==x['size'] for x in alloc),'No omitted code');out=[]
    for f in funcs:
        sec=e.sections[f['index']]['name'];rr=rows[sec];out.append(dict(name=f['name'],bytes=f['size'],instructions=len(rr),code_sha256=hashlib.sha256(e.function_bytes(f)).hexdigest(),own_written_GPRs=sorted({x['rd'] for x in rr if x['rd'] not in (None,0)}),stack_adjustments=[x for x in rr if x['LLVM_mnemonic']=='addi' and x['LLVM_operands'].startswith('sp, sp,')],raw_rows=rr))
    return dict(functions=out,allocated_bytes=sum(x['size'] for x in alloc),instructions=sum(len(v) for v in rows.values()),UND=sorted({x['name'] for x in e.symbols if x['index']==0 and x['name']}),RELA=len(e.relocations),relocations=e.relocations,global_ABS=[x['name'] for x in e.symbols if x['index']==0xfff1 and x['info']>>4])
def coverage(ir,objects):
    index={f['name']:f for f in objects['functions']};out=[]
    for name,constraints in re.findall(r'asm sideeffect "jal ra, ([A-Za-z0-9_]+)", "([^"]+)"',ir):
        tokens=constraints.split(',');outputs={int(n) for t in tokens if t.startswith(('=','+')) for n in re.findall(r'\{x(\d+)\}',t)};clobbers={int(n) for t in tokens if t.startswith('~') for n in re.findall(r'\{x(\d+)\}',t)};inputs={int(n) for t in tokens if not t.startswith(('=','+','~')) for n in re.findall(r'\{x(\d+)\}',t)};written=set(index[name]['own_written_GPRs']);missing=written-outputs-clobbers;input_only=inputs-outputs-clobbers
        out.append(dict(callee=name,actual_callee_own_written_GPRs=sorted(written),outputs=sorted(outputs),inputs=sorted(inputs),clobbers=sorted(clobbers),missing_actual_writes=sorted(missing),input_only_written=sorted(input_only&written),RA_link_clobber=1 in clobbers,memory_clobber='~{memory}' in tokens,covered=not missing and not(input_only&written) and 1 in clobbers and '~{memory}' in tokens,actual_constraints=constraints))
    need(len(out)==5,'All five real quarter calls reviewed');return out
def inspect(root,folder,r):
    s=shared(root);old=s['prior'](root);tools={n:Path(p) for n,p in r['tools'].items()};need(all(H(p)==old['TOOLS'][n] for n,p in tools.items()),'Pinned LLVM');need([(x['label'],x['argv']) for x in r['commands']]==[(n,[str(v) for v in a]) for n,a in recipes(root,folder,r['mode'],tools)],'Exact original compiler flags plus overlay source')
    for x in r['commands']:need(x['exit']==0 and H(folder/x['log'])==x['log_sha256'] and x['TMP']==x['TEMP']==str(folder/'compiler-temp'),'Actual logs and temporary ownership')
    resource=Path((folder/'compiler-resource-dir.log').read_text().strip())/'include/stdint.h';need(H(resource)==old['RESOURCE'],'Pinned resource');need(r['source_pins']==pins(root,tools,resource),'Stable source/tool/decoder closure')
    text=(folder/'native.d').read_text().replace('\\\n',' ');lhs,_,rhs=text.partition(':');deps={Path(re.sub(r'\\(.)',r'\1',p)).resolve() for p in re.findall(r'(?:\\.|[^\s])+',rhs)};need(lhs=='native.o' and deps=={root/MODEL/'src/call_contract.c',*[root/OLDMODEL/'src'/n for n in ('nv_write_callback.c','nv_write_callback.h')],*[root/FLASH/n for n in ('flash_native.c','flash_native.h','native_io.h')],resource},'Complete MD closure including guarded IO and both unchanged C bodies')
    baseline=facts()['modes'][r['mode']];need(H(folder/'baseline/native.o')==baseline['actual_object_sha256'],'Exact actual prior native object');base_ir=(folder/'baseline/native.ll').read_text();need(hashlib.sha256(normalize_IR(base_ir).encode()).hexdigest()==baseline['normalized_IR_sha256'],'Actual prior IR with only source-location normalization')
    before=object_read(root,folder/'baseline/native.o',folder/'baseline-static-disassembly.log');need([{k:f[k] for k in ('name','bytes','instructions','code_sha256','own_written_GPRs')} for f in before['functions']]==baseline['functions'] and before['relocations']==baseline['relocations'],'Actual old snapshot equals retained finite facts');after=object_read(root,folder/'native.o',folder/'complete-static-disassembly.log');ir=(folder/'native.ll').read_text();old_cov=coverage(base_ir,before);new_cov=coverage(ir,after);need(all(x['covered'] for x in new_cov),'Every actual helper write covered by new outputs/clobbers, RA and memory')
    bi={f['name']:f for f in before['functions']};compare=[]
    for f in after['functions']:
        _,a=s['body'](ir,f['name']);_,b=s['body'](base_ir,f['name']);compare.append(dict(name=f['name'],bytes_before=bi[f['name']]['bytes'],bytes_after=f['bytes'],raw_code_equal=f['code_sha256']==bi[f['name']]['code_sha256'],writes_equal=f['own_written_GPRs']==bi[f['name']]['own_written_GPRs'],IR_body_equal_after_source_locations=normalize_IR(a)==normalize_IR(b)))
    return dict(**after,baseline_actual_object_sha256=H(folder/'baseline/native.o'),baseline_actual_IR_sha256=H(folder/'baseline/native.ll'),baseline_relocations=before['relocations'],relocations_equal=before['relocations']==after['relocations'],per_function_comparison=compare,baseline_quarter_call_contract=old_cov,new_quarter_call_contract=new_cov,compiler_call_contract_repaired=True,normalized_IR_equal_except_two_added_A1_clobbers=normalize_IR(restore_two_constraints(ir))==normalize_IR(base_ir),actual_MD_inputs=[dict(path=str(p),sha256=H(p)) for p in sorted(deps)],unused_genuine_global_functions=['tsl9_flash_status_18e90','tsl9_flash_quarter_9c0a'],full_original_register_ABI_proved=False,installed_provider_proved=False,placement_proved=False,HOST_tests_run=False,native_execution=False,ISA_emulation=False,linked=False,BIN_exported=False)
def replay(root,receipt):
    receipt=receipt.resolve();folder=receipt.parent;r=json.loads(receipt.read_bytes());need(r['artifacts']=={p.relative_to(folder).as_posix():dict(bytes=p.stat().st_size,sha256=H(p)) for p in folder.rglob('*') if p.is_file() and p!=receipt},'Complete self-contained current archive');checked=inspect(root,folder,r);need(checked==r['checks'],'Exact local-baseline and current native replay');return dict(passed=True,receipt=str(receipt),sha256=H(receipt),mode=r['mode'],actual_artifacts_read=True,**checked)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project-root',required=True,type=Path);p.add_argument('--tool-dir',type=Path);p.add_argument('--build-root',type=Path);p.add_argument('--baseline-c-folder',type=Path);p.add_argument('--baseline-cpp-folder',type=Path);p.add_argument('--replay',type=Path);a=p.parse_args();root=a.project_root.resolve()
    if a.replay:need(all(v is None for v in (a.tool_dir,a.build_root,a.baseline_c_folder,a.baseline_cpp_folder)),'Read-only replay rejects generation/baseline options');print(json.dumps(replay(root,a.replay)));return
    need(a.tool_dir is not None,'Explicit pinned local LLVM');old=shared(root)['prior'](root);tools={n:next(q.resolve() for q in (a.tool_dir/(n+'.exe'),a.tool_dir/n) if q.is_file()) for n in old['TOOLS']};need(all(H(q)==old['TOOLS'][n] for n,q in tools.items()),'Pinned LLVM');owner=root/MODEL/'build';base=a.build_root.resolve() if a.build_root else owner/('contract-'+uuid.uuid4().hex);need(base.is_relative_to(owner) and base!=owner and not base.exists(),'Create-only owned build');base.mkdir(parents=True);out=[]
    for mode,binput in (('c',a.baseline_c_folder),('cpp',a.baseline_cpp_folder)):
        folder=base/mode;folder.mkdir();tmp=folder/'compiler-temp';tmp.mkdir();bdir=folder/'baseline';bdir.mkdir();origin=binput.resolve() if binput else root/OLDMODEL/'build/native-v1'/mode
        for name in ('native.o','native.ll'):(bdir/name).write_bytes((origin/name).read_bytes())
        need(H(bdir/'native.o')==facts()['modes'][mode]['actual_object_sha256'],'Exact genuine baseline object before new compile');need(hashlib.sha256(normalize_IR((bdir/'native.ll').read_text()).encode()).hexdigest()==facts()['modes'][mode]['normalized_IR_sha256'],'Actual genuine baseline IR before new compile');before=pins(root,tools);resource=None;commands=[];env=dict(os.environ,TMP=str(tmp),TEMP=str(tmp))
        for label,argv in recipes(root,folder,mode,tools):
            x=subprocess.run([str(v) for v in argv],cwd=folder,env=env,capture_output=True,timeout=120);log=folder/(label+'.log');log.write_bytes(x.stdout+x.stderr);commands.append(dict(label=label,argv=[str(v) for v in argv],exit=x.returncode,log=log.name,log_sha256=H(log),TMP=str(tmp),TEMP=str(tmp)));need(x.returncode==0,'Actual compiler/static-tool failure '+str(log))
            if resource is None:resource=Path(x.stdout.decode().strip())/'include/stdint.h';need(H(resource)==old['RESOURCE'],'Pinned resource before compile');before[str(resource)]=H(resource)
        need(before==pins(root,tools,resource),'Before/after source/tool/resource stability');r=dict(schema='TSL9-real-NV-call-contract-v1',mode=mode,tools={n:str(v) for n,v in tools.items()},source_pins=before,commands=commands,baseline_origin_note='Explicit actual object+IR input copied into local baseline; origin/old receipt not required for replay');r['checks']=inspect(root,folder,r);r['artifacts']={p.relative_to(folder).as_posix():dict(bytes=p.stat().st_size,sha256=H(p)) for p in folder.rglob('*') if p.is_file()};receipt=folder/'verification.json';receipt.write_bytes((json.dumps(r,indent=2)+'\n').encode());checked=replay(root,receipt);out.append(dict(mode=mode,receipt=str(receipt),sha256=H(receipt),bytes=checked['allocated_bytes'],instructions=checked['instructions'],RELA=checked['RELA'],compiler_call_contract_repaired=checked['compiler_call_contract_repaired'],all_function_code_equal=all(x['raw_code_equal'] for x in checked['per_function_comparison']),IR_equal_except_two_A1=checked['normalized_IR_equal_except_two_added_A1_clobbers']))
    print(json.dumps(dict(passed=True,results=out,native_execution=False)))
if __name__=='__main__':main()
