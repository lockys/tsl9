"""Prepare finite source-view/native integration patch after explicit admission."""
from pathlib import Path
import argparse,hashlib,json,runpy,difflib
W=Path(__file__).resolve().parents[2];R=W/'apk-analysis/tsl9-function-hardware/eightieth-round';S=R/'model-root';P=R/'prior-product';E=S/'experiments/tsl9-lookup-domain-closure'
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
parser=argparse.ArgumentParser();parser.add_argument('--index-sha',required=True);parser.add_argument('--overlap-sha',required=True);a=parser.parse_args()
for scope,digest in [('independent-ble-index-contract',a.index_sha),('independent-ble-overlap-contract',a.overlap_sha)]:
 path=R/scope/'final-audit.json';q=read(path);assert sha(path)==digest and q['passed']
 if scope=='independent-ble-overlap-contract':
  assert q['schema']=='R80-independent-BLE-overlap-final-audit-v1' and q['conditional'] and not q['physical_read_extent_proved'];rows=q['files']
 else:
  assert q['sealed'] and not q['findings'] and not q['target_ready'];rows=q['members']
 for row in rows:
  name=row.get('file',row.get('path'));p=(path.parent/name).resolve();assert p.is_relative_to(path.parent.resolve()) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
scope=(R/'SCOPE.md').read_text();assert 'Parent admission: finite1572B view; only52B new payload' in scope
old=read(P/'export-manifest.json');assert sha(P/'export-manifest.json')=='fcf3085e1653e7984abf9e895e4337bf4e5ad07abbac06ecaa03c1ce0a0c5c94' and len(old['files'])==458
for row in old['files']:assert sha(S/row['file'])==row['sha256']
root=P/'experiments/tsl9-lookup-domain-closure';U=runpy.run_path(str(root/'audit-native.py'));v=read(P/'verification-r79.json');pr=read(v['actual_destination_languages'][0]['producer']);assert sha(pr['objects']['memory']['path'])=='1a4da597a1314e35b185e807729a19a4960269e07b4386fdee64db0115cce1cc'
e=U['ELF'](pr['objects']['memory']['path']);cfg=read(root/'layout/closure.json');bases={e.names[g['output_section']]['index']:g['original_va'] for g in cfg['output_groups']};bases[e.names['.tsl9_runtime_ram']['index']]=0x20004000
start,end,viewend=0x1a2d0,0x1ab6c,0x1a8f4
hits=[g for g in cfg['output_groups'] if start<=g['original_va']<end];assert len(hits)==8 and sum(g['bytes'] for g in hits)==2152 and all(g['kind']=='readonly' for g in hits)
values={};parts=[]
for g in hits:
 s=e.names[g['output_section']];raw=U['logical_bytes'](e,bases,g['original_va'],g['bytes'])
 for i,b in enumerate(raw):assert g['original_va']+i not in values;values[g['original_va']+i]=b
 previous=next((x for x in cfg['coalesced_groups'] if x['output_section']==g['output_section']),None)
 if previous:parts+=previous['parts']
 else:
  assert len(g['members'])==1;m=g['members'][0];parts.append(dict(start=g['original_va'],end_exclusive=g['original_va']+g['bytes'],bytes=g['bytes'],input_section=m['input_section'],retained=True))
missing=[x for x in range(start,end) if x not in values];runs=[]
for pc in missing:
 if not runs or pc!=runs[-1][1]:runs.append([pc,pc+1])
 else:runs[-1][1]+=1
assert runs==[[0x1a2d0,0x1a300],[0x1a338,0x1a33c]]
carrier=P/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';assert carrier.stat().st_size==76800 and sha(carrier)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
rawgaps=[]
with carrier.open('rb') as f:
 for lo,hi in runs:
  f.seek(lo-0x8000);b=f.read(hi-lo);assert len(b)==hi-lo;rawgaps.append((lo,hi,b));values.update({lo+i:x for i,x in enumerate(b)})
  parts.append(dict(start=lo,end_exclusive=hi,bytes=hi-lo,input_section=f'.rodata.tsl9_r80_fragment_{lo:x}',retained=False))
parts.sort(key=lambda x:x['start']);assert parts[0]['start']==start and parts[-1]['end_exclusive']==end and all(x['end_exclusive']==y['start'] for x,y in zip(parts,parts[1:]))
union=bytes(values[x] for x in range(start,end));view=union[:viewend-start];assert len(union)==2204 and len(view)==1572
newgroup=dict(start=start,end_exclusive=end,bytes=end-start,input_section='.rodata.tsl9_r80_union_1a2d0',output_section='.tsl9_ro_0001a2d0',parts=parts)
oldmetrics={k:cfg[k] for k in ['selected_union_bytes','new_platform_bytes','new_physical_bytes_vs_previous_memory','retained_RO_overlap_bytes']}
cfg['schema']='R80-additive-native-ble-compare-view';cfg['scope_sha256']=sha(R/'SCOPE.md');cfg['r79_prior_metrics']=oldmetrics
cfg['selected_windows'].append(dict(start=start,end_exclusive=viewend,bytes=len(view),sha256=hashlib.sha256(view).hexdigest(),conditional_ROM_byte_compare_view=True))
cfg['views'].append(dict(name='__tsl9_ble_event_ro_1a2d0',start=start,bytes=len(view),conditional_extent=True))
cfg['coalesced_groups']=[g for g in cfg['coalesced_groups'] if g['output_section']not in {x['output_section']for x in hits}]+[newgroup]
cfg['output_groups']=sorted([g for g in cfg['output_groups'] if g not in hits]+[dict(output_section=newgroup['output_section'],original_va=start,bytes=len(union),kind='readonly',members=[dict(input_section=newgroup['input_section'],original_va=start,bytes=len(union),output_offset=0)])],key=lambda x:x['original_va'])
assert len(cfg['output_groups'])==667
cfg['selected_union_bytes']=2478;cfg['new_platform_bytes']=1170;cfg['retained_RO_overlap_bytes']=1308;cfg['new_physical_bytes_vs_previous_memory']=52
cfg['expected_platform_UND']=40;cfg['expected_memory_UND']=3;cfg['expected_RO']=4685;cfg['expected_allocated']=668
cfg['r80_compare_view']=dict(start=start,end_exclusive=viewend,bytes=1572,union_start=start,union_end_exclusive=end,union_bytes=2204,already_allocated_bytes=2152,new_physical_bytes=52,prior_RO_bytes=4633,prior_allocated=675,source_view_sha256=hashlib.sha256(view).hexdigest(),union_sha256=hashlib.sha256(union).hexdigest(),new_fragments=[dict(start=lo,end_exclusive=hi,bytes=hi-lo,sha256=hashlib.sha256(b).hexdigest())for lo,hi,b in rawgaps],independent_index_seal_sha256=a.index_sha,independent_overlap_seal_sha256=a.overlap_sha,premises=['normal ROM return','required RV32 callee-saved registers retained','candidate byte-count and no-overread model; neither physical property proved','valid pointers and stack'],physical_provider_extent_proved=False,identity_and_type='unknown',raw_values_printed=False)
changes={}
def assign(path,body):changes[path]=body
header='''#ifndef TSL9_BLE_COMPARE_VIEW_R80_H
#define TSL9_BLE_COMPARE_VIEW_R80_H
#ifdef __cplusplus
extern "C" {
#endif
/* Captured byte view; true type, ROM extent and physical ABI remain unknown. */
extern const unsigned char __tsl9_ble_event_ro_1a2d0[1572];
#ifdef __cplusplus
}
#endif
#endif
'''
assign(E/'src/target_ble_compare_view_r80.h',header)
c='''/* R80: only the 52-byte difference of a conditional 1572-byte source view.
 * The declaration spans other real inputs only after exact RO coalescing.
 * No physical ROM identity, original object extent or target execution claim.
 */
#include "target_ble_compare_view_r80.h"
__asm__(
'''
for lo,hi,b in rawgaps:
 name=f'tsl9_r80_fragment_{lo:x}';lines=[f'.section .rodata.{name},"a",@progbits','.p2align 0',f'.local {name}',f'.type {name},@object',f'{name}:']
 for offset in range(0,len(b),16):lines.append('.byte '+','.join(f'0x{x:02x}' for x in b[offset:offset+16]))
 lines.append(f'.size {name},{len(b)}')
 if lo==start:lines+=['.global __tsl9_ble_event_ro_1a2d0','.type __tsl9_ble_event_ro_1a2d0,@object',f'.set __tsl9_ble_event_ro_1a2d0,{name}','.size __tsl9_ble_event_ro_1a2d0,1572']
 for line in lines:c+=json.dumps(line+'\n')+'\n'
c+=');\n';assign(E/'src/target_ble_compare_view_r80.c',c)
assign(E/'layout/closure.json',json.dumps(cfg,indent=2)+'\n')
ld='/* R80 ET_REL exact coalescing; no final VMA/LMA or padding claim. */\nSECTIONS {\n'
for g in cfg['coalesced_groups']:
 ld+=f" {g['input_section']} 0x{g['start']:X} : {{\n"+''.join(f"  KEEP(*({p['input_section']}))\n"for p in g['parts'])+' }\n'
ld+='}\n'+''.join(f"ASSERT(SIZEOF({g['input_section']}) == {g['bytes']}, \"R80 exact coalesced size\")\n"for g in cfg['coalesced_groups']);assign(E/'layout/coalesce-ro.ld',ld)
oldld=(root/'layout/runtime-known-memory.ld').read_text().splitlines();removed={g['output_section']for g in hits};lines=[];insertions=0
for line in oldld:
 if any(line.startswith(' '+n+' ')or line.startswith('ASSERT(SIZEOF('+n+')')for n in removed):continue
 if line.startswith('/* R79 original-VA'):line='/* R80 original-VA ET_REL representation; not a verified executable image. */'
 if line.startswith(' .tsl9_runtime_ram '):
  lines.append(f" {newgroup['output_section']} 0x{start:X} : {{ KEEP(*({newgroup['input_section']})) }}");insertions+=1
 if line.startswith('ASSERT(SIZEOF(.tsl9_runtime_ram)'):
  lines.append(f"ASSERT(SIZEOF({newgroup['output_section']}) == {len(union)},\"R80 exact member size\")");insertions+=1
 lines.append(line)
assert insertions==2
assign(E/'layout/runtime-known-memory.ld','\n'.join(lines)+'\n')
ps=(E/'verify-native.ps1').read_text()
def one(text,old,new):
 assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)
ps=one(ps,"'src/target_lookup_domain_closure.c',","'src/target_ble_compare_view_r80.c','src/target_ble_compare_view_r80.h','src/target_lookup_domain_closure.c',")
ps=one(ps,"$namedBaseline=Join-Path $build", "$compare=Join-Path $build 'ble-compare-view.o'\n$namedBaseline=Join-Path $build")
ps=one(ps,"try{\n", "try{\n & $baseline.compiler @($baseline.flags) -I (Join-Path $root 'src') -c (Join-Path $root 'src/target_ble_compare_view_r80.c') -o $compare\n if($LASTEXITCODE){throw 'Finite BLE compare view C/C++ compile failed'}\n")
ps=one(ps,'$namedBaseline $lookup $callbacks $tables -o $platform','$namedBaseline $lookup $callbacks $tables $compare -o $platform')
ps=one(ps,"@('lookup',$lookup),","@('compare',$compare),@('lookup',$lookup),")
ps=one(ps,"schema='R79-native-closure-producer'","schema='R80-native-closure-producer'");assign(E/'verify-native.ps1',ps)
py=(E/'audit-native.py').read_text()
replacements=[("p['schema']=='R79-native-closure-producer'and p['mode']in ['c','cpp']and cfg['schema']=='R79-additive-native-callback-closure'","p['schema']=='R80-native-closure-producer'and p['mode']in ['c','cpp']and cfg['schema']=='R80-additive-native-ble-compare-view'"),("len(p['sources'])==15","len(p['sources'])==17"),("len(platform.allocated())==677","len(platform.allocated())==670"),("len(outmap)==675","len(outmap)==668"),("len(bindings)==8","len(bindings)==9"),("Eight early and37 late bindings","Nine early and37 late bindings"),("==4633,'Exact final readonly coverage'","==4685,'Exact final readonly coverage'"),("remaining==['__tsl9_ble_event_ro_1a2d0','__tsl9_opaque_address_19d10','__tsl9_rom_entry','__tsl9_stack_top']","remaining==['__tsl9_opaque_address_19d10','__tsl9_rom_entry','__tsl9_stack_top']"),("Keep four real external obligations fatal","Keep three real external obligations fatal"),("==41,'Platform41 real UND'","==40,'Platform40 real UND'"),("schema='R79-complete-native-static-audit'","schema='R80-complete-native-static-audit'"),("new_readonly_bytes=60,readonly_bytes=4633,allocated_sections=675","r79_descriptor_constant_bytes=60,new_readonly_bytes=52,readonly_bytes=4685,allocated_sections=668"),("remaining_UND_count=4,strict_undefined_fatal=4","remaining_UND_count=3,strict_undefined_fatal=3")]
for old,new in replacements:py=one(py,old,new)
marker=" require(sum(s['size']for s in elves['tables'].allocated())==60"
assert py.count(marker)==1
extra=""" compare=elves['compare'];require(len(compare.allocated())==2 and sum(s['size']for s in compare.allocated())==52 and not compare.rel,'Only52 exact new RO bytes, no invented references')
 for fragment in cfg['r80_compare_view']['new_fragments']:
  s=after.symbol('tsl9_r80_fragment_%x'%fragment['start']);require(s['type']==1 and s['binding']==0 and s['size']==fragment['bytes'] and outmap[s['index']]+s['value']==fragment['start'] and hashlib.sha256(logical_bytes(after,outmap,fragment['start'],fragment['bytes'])).hexdigest()==fragment['sha256'],'Exact new gap and original-address metadata')
"""
py=py.replace(marker,extra+marker)
py=one(py,"readonly_bytes=4685,allocated_sections=668,initializer_allocated_once_bytes", "readonly_bytes=4685,allocated_sections=668,conditional_BLE_view_bytes=1572,coalesced_union_bytes=2204,old_RO_reused_in_union=2152,physical_ROM_read_extent_proved=False,initializer_allocated_once_bytes")
assign(E/'audit-native.py',py)
capture=dict(schema='R80-parent-finite-ble-view-capture',passed=True,source_sha256=sha(carrier),prior_manifest_sha256=sha(P/'export-manifest.json'),scope_sha256=sha(R/'SCOPE.md'),independent_index_seal_sha256=a.index_sha,independent_overlap_seal_sha256=a.overlap_sha,selected_view=dict(start=start,end_exclusive=viewend,bytes=1572,sha256=hashlib.sha256(view).hexdigest()),coalesced_union=dict(start=start,end_exclusive=end,bytes=2204,sha256=hashlib.sha256(union).hexdigest()),prior_logical_RO_reused=2152,new_payload_bytes=52,new_fragments=cfg['r80_compare_view']['new_fragments'],identity_and_type='unknown',premises=cfg['r80_compare_view']['premises'],physical_provider_extent_proved=False,native_bin=False,target_ready=False,network=False,target_executed=False,hardware=False,emulation=False,raw_values_printed=False)
assign(R/'finite-view-capture.json',json.dumps(capture,indent=2)+'\n')
patch='*** Begin Patch\n'
for path,body in changes.items():
 if path.exists():
  diff=list(difflib.unified_diff(path.read_text().splitlines(),body.splitlines(),n=2));assert diff
  patch+='*** Update File: '+path.as_posix()+'\n'+''.join(('@@' if line.startswith('@@') else line)+'\n' for line in diff[2:])
 else:patch+='*** Add File: '+path.as_posix()+'\n'+''.join('+'+line+'\n' for line in body.splitlines())
patch+='*** End Patch\n'
print(json.dumps(dict(patch=patch,changed_or_added_files=len(changes),new_payload_bytes=52,raw_values_printed=False)))
