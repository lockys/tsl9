"""Original-bit pointer provenance only; no target instruction execution."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
P=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x


def main():
 b=P.read_bytes();assert SHA(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 u32=lambda pc:struct.unpack_from('<I',b,pc-0x8000)[0]
 u16=lambda pc:struct.unpack_from('<H',b,pc-0x8000)[0]
 rows=[]
 for luiPC,lwPC,jalrPC,expected in [(0x81b0,0x81b4,0x81ba,0x4007c),(0x12bfe,0x12c02,0x12c0c,0x4004c)]:
  lui=u32(luiPC);lw=u16(lwPC);call=u16(jalrPC)
  assert lui&127==0x37 and (lui>>7)&31==15
  assert lw&3==0 and lw>>13==2 and ((lw>>7)&7)+8==15 and ((lw>>2)&7)+8==15
  offset=((lw>>10)&7)<<3|((lw>>6)&1)<<2|((lw>>5)&1)<<6
  page=lui&0xfffff000;slot=page+offset;assert slot==expected and call==0x9782
  rows.append(dict(LUI_PC=luiPC,LUI_word=lui,C_LW_PC=lwPC,C_LW_halfword=lw,base_register='a5',numeric_page_address=page,load_unsigned_offset=offset,pointer_slot_numeric_address=slot,loaded_pointer_bytes=4,
    C_JALR_PC=jalrPC,C_JALR_halfword=call,link_register='ra',return_address=jalrPC+2,pointer_value='unknown',callback_body='unknown',callback_ABI='unknown',pointer_contents_provider_supplied=False,
    original_instruction_slice_sha256=SHA(b[luiPC-0x8000:lwPC-0x8000+2])))
 hi=u32(0x12bd2);low=u32(0x12bd6)
 assert hi&127==0x17 and (hi>>7)&31==17 and low&127==0x13 and (low>>7)&31==17 and (low>>15)&31==17
 data=(0x12bd2+SX(hi&0xfffff000,32)+SX(low>>20,12))&0xffffffff;assert data==0x2000c038
 assert u16(0x12bd0)==0x4781 and u16(0x12bda)==0x4e31 and u32(0x12bdc)==0x02000313
 mul=u32(0x12be0);assert mul&127==0x33 and mul>>25==1 and (mul>>12)&7==0 and (mul>>7)&31==14 and (mul>>15)&31==15 and (mul>>20)&31==28
 assert u16(0x12c1c)==0x0785
 cfg=json.loads((ROOT/'cfg-review.json').read_text());g=next(g for g in cfg['graphs'] if g['entry']==0x12bc8)
 branch=next(i for i in g['instructions'] if i['va']==0x12c1e);assert branch['flow']=='conditional_branch' and set(branch['successors'])=={0x12be0,0x12c22}
 gp=(0x186aa+SX(u32(0x186aa)&0xfffff000,32)+SX(u32(0x186ae)>>20,12))&0xffffffff
 assert gp==0x20004000 and u32(0x186de)==0x08018513
 bss_start=gp+128;bss_end=(0x186e2+SX(u32(0x186e2)&0xfffff000,32)+SX(u32(0x186e6)>>20,12))&0xffffffff
 assert bss_end==0x2000c958 and bss_start<=data<data+32*12<=bss_end
 startup=W/'experiments/tsl9-v4160-startup/src/startup.c'
 sealed={'src/callee_native.c':'0f3255b7c061779adb73aae274dbbc3bac60485df2afa748446e5c06879a400d','src/callee_native.h':'80217b9faf1f6677314ff0ab59a5b4afea52eb47e2202ad72a3a41cbb032c20c','plan.json':'dae3ec4f1251c4ba1c73f18b91139e9aa5b11cde4a636a6c3041ca1249ac4b5d'}
 assert all(SHA((ROOT/name).read_bytes())==digest for name,digest in sealed.items())
 result=dict(schema='ID2966-callee-two-pointer-provenances-v1',source_sha256=SHA(b),startup_source_sha256=SHA(startup.read_bytes()),ROM_pointer_calls=rows,
  sealed_native_artifacts_sha256=sealed,
  legacy_plan_field_scope=dict(field='dynamic_pointer_obligations.ROM_call_table_slot_numeric_address',retained_value=0x4007c,describes_only_callsite=0x81ba,does_not_describe_callsite=0x12c0c,
    clarification='The sealed singular field describes81BA only; it must not be applied to12C0C. This per-site sidecar supplies12C0C slot0x4004C without modifying sealed source/plan.'),
  PCREL_data=dict(highPC=0x12bd2,lowPC=0x12bd6,numeric_base=data,function_pointer_source=False,index_initial=0,index_limit_exclusive=32,stride_bytes=12,local_direct_access_view_bytes=384,local_direct_access_view_end_exclusive=data+384,
    local_field_accesses=[dict(PC=0x12be8,operation='LHU',offset=0,bytes=2),dict(PC=0x12bf6,operation='SH',offset=0,bytes=2),dict(PC=0x12bfa,operation='SB',offset=2,bytes=1),dict(PC=0x12c0e,operation='SB',offset=11,bytes=1)],
    ROM_call_a0_argument='numeric data base + 12*selected_index + 3',ROM_callee_memory_access_extent='unknown;384B bounds only caller-local direct accesses',semantic_record_type='unknown',values_at_runtime='unknown'),
  GP_relative_sites_in_this_component=cfg['gp_relative_sites'],parent_reset_model=dict(GP=gp,BSS_start=bss_start,BSS_end_exclusive=bss_end,view_within_BSS=True,
    initial_zero_inference='Conditional only: original reset zeroing completes against valid memory with the observed GP/BSS bounds, before any subsequent write. No runtime state or callback value is inferred.',physical_RAM_or_reset_execution_proved=False),
  prior_platform_dynamic_pointer_obligations_still_unknown=True,source_and_plan_modified=False,network=False,target_executed=False,hardware=False,IRQ_ABI_proved=False)
 assert not result['GP_relative_sites_in_this_component']
 (ROOT/'pointer-provenance.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(pointer_slots=[hex(r['pointer_slot_numeric_address']) for r in rows],PCREL_data_base=hex(data),bounded_local_view_bytes=384,GP_relative_sites=0,runtime_pointer_values_proved=False)))


if __name__=='__main__':main()
