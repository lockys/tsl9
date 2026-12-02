"""Emit one recovered address constant, never stack storage or a ROM provider."""
from pathlib import Path
import argparse,difflib,hashlib,json,struct
W=Path(__file__).resolve().parents[2];R=W/'apk-analysis/tsl9-function-hardware/eighty-first-round';S=R/'model-root';P=R/'prior-product';E=S/'experiments/tsl9-lookup-domain-closure'
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--reset-sha',required=True);a=ap.parse_args()
seal=R/'independent-reset-address-contract/final-audit.json';q=read(seal)
assert sha(seal)==a.reset_sha=='b8566ccb3a53e9bb3a7f225c7b17701bc3c38b88da89ac0f41f0ab36e656aa99' and q['passed'] and q['sealed'] and not q['findings'] and not q['target_ready']
for row in q['members']:
 p=(seal.parent/row.get('file',row.get('path'))).resolve();assert p.is_relative_to(seal.parent.resolve()) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
assert 'Parent admission: original initial-SP address only' in (R/'SCOPE.md').read_text()
m=read(P/'export-manifest.json');assert sha(P/'export-manifest.json')=='ef69e7741af8e4271250f1a24cb5c56b1fcf35005d8a29690deda2454a133e44' and len(m['files'])==470
for row in m['files']:assert sha(S/row['file'])==row['sha256']
source=P/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';assert sha(source)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and source.stat().st_size==76800
with source.open('rb')as f:f.seek(0x18406-0x8000);pair=f.read(8)
u,i=struct.unpack('<II',pair);upper=(u&0xfffff000);upper=upper-(1<<32)if upper&(1<<31)else upper;lo=((i>>20)^0x800)-0x800
assert u&0x7f==0x17 and(u>>7)&31==2 and i&0x707f==0x13 and(i>>7)&31==2 and(i>>15)&31==2
value=(0x18406+upper+lo)&0xffffffff;assert value==0x20010000 and upper==0x1fff8000 and lo==-1030
cfg=read(E/'layout/closure.json');cfg['schema']='R81-original-SP-address-expectation';cfg['scope_sha256']=sha(R/'SCOPE.md');cfg['r80_prior_static']=dict(manifest_sha256=sha(P/'export-manifest.json'),memory_sha256='32f5a12ed33ecae7068b816d3363dd3ff92e26f908df13b0ab326ccd40e4e96e',remaining_UND=3,physical_RO_bytes_added=52)
cfg['expected_platform_UND']=39;cfg['expected_memory_UND']=2;cfg['new_physical_bytes_vs_previous_memory']=0
cfg['stack_address_expectation']=dict(name='__tsl9_stack_top',value=value,symbol_type='NOTYPE',index='ABS',bytes=0,visibility='default',source_pair_start=0x18406,source_pair_end_exclusive=0x1840e,original_pair_sha256=hashlib.sha256(pair).hexdigest(),upper=upper,addi_immediate=lo,source_sha256=sha(source),independent_reset_seal_sha256=sha(seal),address_only=True,storage_allocated=False,physical_stack_validity_proved=False,physical_RAM_size_proved=False,ROM_provider_supplied=False)
changes={}
changes[E/'src/target_stack_address_r81.h']='''#ifndef TSL9_STACK_ADDRESS_R81_H
#define TSL9_STACK_ADDRESS_R81_H
/* Original instruction-derived address expectation; not a storage object.
 * This does not establish physical RAM/stack size, validity, IRQ or lifetime.
 */
#define TSL9_SOURCE_INITIAL_SP_ADDRESS_R81 0x20010000
#endif
'''
changes[E/'src/target_stack_address_r81.c']='''/* R81: an original address-only linker constant. No allocated target bytes.
 * No resident ROM entry or executable provider is supplied by this unit.
 */
#include "target_stack_address_r81.h"
#define TSL9_R81_STRING_IMPL(x) #x
#define TSL9_R81_STRING(x) TSL9_R81_STRING_IMPL(x)
__asm__(
".globl __tsl9_stack_top\\n"
".set __tsl9_stack_top," TSL9_R81_STRING(TSL9_SOURCE_INITIAL_SP_ADDRESS_R81) "\\n"
".size __tsl9_stack_top,0\\n"
);
'''
changes[E/'layout/closure.json']=json.dumps(cfg,indent=2)+'\n'
def one(text,old,new):
 assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)
ps=(E/'verify-native.ps1').read_text()
ps=one(ps,"'src/target_ble_compare_view_r80.c',","'src/target_stack_address_r81.c','src/target_stack_address_r81.h','src/target_ble_compare_view_r80.c',")
ps=one(ps,"$namedBaseline=Join-Path $build","$stackLiteral=Join-Path $build 'stack-address-expectation.o'\n$namedBaseline=Join-Path $build")
ps=one(ps,'try{\n',"try{\n & $baseline.compiler @($baseline.flags) -I (Join-Path $root 'src') -c (Join-Path $root 'src/target_stack_address_r81.c') -o $stackLiteral\n if($LASTEXITCODE){throw 'Original initial-SP address C/C++ compile failed'}\n")
ps=one(ps,'$namedBaseline $lookup $callbacks $tables $compare -o $platform','$namedBaseline $lookup $callbacks $tables $compare $stackLiteral -o $platform')
ps=one(ps,"@('compare',$compare),","@('stack_literal',$stackLiteral),@('compare',$compare),")
ps=one(ps,"schema='R80-native-closure-producer'","schema='R81-native-closure-producer'");changes[E/'verify-native.ps1']=ps
py=(E/'audit-native.py').read_text()
for old,new in [("p['schema']=='R80-native-closure-producer'and p['mode']in ['c','cpp']and cfg['schema']=='R80-additive-native-ble-compare-view'","p['schema']=='R81-native-closure-producer'and p['mode']in ['c','cpp']and cfg['schema']=='R81-original-SP-address-expectation'"),("len(p['sources'])==17","len(p['sources'])==19"),("remaining==['__tsl9_opaque_address_19d10','__tsl9_rom_entry','__tsl9_stack_top']","remaining==['__tsl9_opaque_address_19d10','__tsl9_rom_entry']"),("Keep three real external obligations fatal","Keep two real external obligations fatal"),("==40,'Platform40 real UND'","==39,'Platform39 real UND'"),("schema='R80-complete-native-static-audit'","schema='R81-complete-native-static-audit'"),("new_readonly_bytes=52","r80_new_readonly_bytes=52,new_readonly_bytes=0"),("remaining_UND_count=3,strict_undefined_fatal=3","remaining_UND_count=2,strict_undefined_fatal=2")]:py=one(py,old,new)
anchor=" require(norm(platform,newmap)==sorted(norm(before,oldmap,bindings)+expected_new(False))"
assert py.count(anchor)==1
insert=""" spcfg=cfg['stack_address_expectation'];sp_source=root/'../../apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';require(sha(sp_source)==spcfg['source_sha256']==cfg['source_sha256'],'Fixed original source for initial-SP derivation')
 with sp_source.open('rb')as stream:stream.seek(0x18406-0x8000);sp_pair=stream.read(8)
 require(hashlib.sha256(sp_pair).hexdigest()==spcfg['original_pair_sha256'],'Original admitted8B instruction pair')
 hi,lo=struct.unpack('<II',sp_pair);upper=hi&0xfffff000;upper=upper-(1<<32)if upper&(1<<31)else upper;imm=((lo>>20)^0x800)-0x800
 require(hi&0x7f==0x17 and(hi>>7)&31==2 and lo&0x707f==0x13 and(lo>>7)&31==2 and(lo>>15)&31==2,'Original AUIPC/ADDI uses sp with unchanged opcode/register bits')
 sp_value=(0x18406+upper+imm)&0xffffffff;require(sp_value==spcfg['value']==0x20010000 and upper==0x1fff8000 and imm==-1030,'Exact original initial-SP literal; not physical stack proof')
 unit=elves['stack_literal'];require(not unit.allocated() and not unit.rel,'Address-only unit allocates no target bytes or references')
 require([s['name']for s in unit.symbols if s['binding']==1 and s['index']]==['__tsl9_stack_top'],'No invented data/code/ROM providers')
 for current in [unit,platform,after]:
  symbol=current.symbol('__tsl9_stack_top');require(symbol['index']==65521 and symbol['value']==sp_value and symbol['size']==0 and symbol['type']==0 and symbol['binding']==1 and symbol['visibility']==0,'Exact default GLOBAL NOTYPE ABS address constant; not OBJECT or FUNC')
 def stack_expected(rows):
  expected=(0x18406,23,('U','__tsl9_stack_top',0));require(rows.count(expected)==1,'Only the actual initial-SP HI reference may change')
  return sorted((pc,ty,('A',sp_value))if(pc,ty,target)==expected else(pc,ty,target)for pc,ty,target in rows)
"""
py=py.replace(anchor,insert+anchor)
py=one(py,'sorted(norm(before,oldmap,bindings)+expected_new(False))','sorted(stack_expected(norm(before,oldmap,bindings))+expected_new(False))')
py=one(py,'sorted(norm(before,oldmap,dict(bindings,**late))+expected_new(True))','sorted(stack_expected(norm(before,oldmap,dict(bindings,**late)))+expected_new(True))')
py=one(py,'remaining_UND=remaining,remaining_UND_count=2','original_initial_SP_literal=sp_value,stack_symbol_is_address_only=True,stack_storage_allocated=False,physical_stack_validity_proved=False,original_SP_instruction_pair_verified=True,remaining_UND=remaining,remaining_UND_count=2')
changes[E/'audit-native.py']=py
evidence=dict(schema='R81-parent-original-SP-literal-integration',passed=True,scope_sha256=sha(R/'SCOPE.md'),independent_reset_seal_sha256=sha(seal),source_sha256=sha(source),source_pair=dict(start=0x18406,end_exclusive=0x1840e,bytes=8,sha256=hashlib.sha256(pair).hexdigest(),upper=upper,addi_immediate=lo,destination_register=2),recovered_value=value,allowed_transition=dict(pc=0x18406,relocation_type=23,old=['U','__tsl9_stack_top',0],new=['A',value]),LO_anchor_unchanged=True,symbol=dict(name='__tsl9_stack_top',index='ABS',type='NOTYPE',bytes=0),new_allocated_bytes=0,physical_stack_validity_proved=False,ROM_provider_supplied=False,native_bin=False,target_ready=False,network=False,target_executed=False,hardware=False,emulation=False)
changes[R/'literal-evidence.json']=json.dumps(evidence,indent=2)+'\n'
patch='*** Begin Patch\n'
for path,body in changes.items():
 if path.exists():
  diff=list(difflib.unified_diff(path.read_text().splitlines(),body.splitlines(),n=2));assert diff
  patch+='*** Update File: '+path.as_posix()+'\n'+''.join(('@@'if line.startswith('@@')else line)+'\n'for line in diff[2:])
 else:patch+='*** Add File: '+path.as_posix()+'\n'+''.join('+'+line+'\n'for line in body.splitlines())
patch+='*** End Patch\n';print(json.dumps(dict(patch=patch,files=len(changes),new_allocated_bytes=0,initial_SP_literal=value)))
