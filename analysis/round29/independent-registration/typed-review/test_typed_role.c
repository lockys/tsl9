#define main independent_parameters_baseline_main
#include "../test_parameters.c"
#undef main
#include "ble_role.h"
static br_machine role_machine;static br_backend role_backend;
static uint8_t scratch[84],scratch_known[84],dependency[8],dependency_known[8];
static const br_role_binding *retained;
static unsigned starts,generic_calls,lifecycle_calls;static da_flow start_flow;static uint32_t partial_site;
static da_flow role_write(void *p,uint32_t a,uint32_t v,unsigned n,uint32_t known,uint32_t site){
 unsigned i;CHECK(p==&f);++f.writes;if(a<BASE||n>4||a-BASE>65536u-n)return DA_HALT;
 if(site==partial_site){f.ram[a-BASE]=0xee;f.mask[a-BASE]=255;return DA_HALT;}
 for(i=0;i<n;i++){f.ram[a-BASE+i]=(uint8_t)(v>>(8*i));f.mask[a-BASE+i]=(uint8_t)(known>>(8*i));}return DA_RETURNED;
}
static da_flow generic_transport(void *p,const bt_request *r,bt_result *out){
 CHECK(p==&f);++generic_calls;CHECK(r->target!=420);out->scalar.value=17;out->scalar.known=0x0f;out->memory_effects=0;
 CHECK(r->target==424&&r->argument_count==6&&r->arguments[0].value==7&&r->arguments[5].value==3);return DA_RETURNED;
}
static da_flow start_role(void *p,const bt_request *r,const br_role_binding *b,bt_result *out){
 CHECK(p==&f);++starts;CHECK(r->target==420&&r->callsite==0x8a34&&r->argument_count==3);
 CHECK(r->arguments[0].value==0xfedc1234&&r->arguments[0].known==FULL&&r->arguments[1].value==0&&r->arguments[1].known==FULL);
 CHECK(r->arguments[2].value==0&&r->arguments[2].known==0);
 CHECK(b==&role_machine.binding&&b->context==&role_machine&&b->original_table_va==0x19a78);
 CHECK(b->callbacks&&b->callbacks->state_changed&&b->callbacks->parameters_changed&&b->callbacks->reserved==0);
 retained=b;out->scalar.value=0xdeadbeef;out->scalar.known=0x00ff00ff;out->memory_effects=0;return start_flow;
}
static da_flow lifecycle(void *p,const bl_request *r,da_scalar *out){
 CHECK(p==&f);++lifecycle_calls;out->value=out->known=0;
 if(r->target==88)return invoke(p,r,out);
 if(r->target==80){CHECK(r->argument_count==2&&r->arguments[0].value==3&&r->arguments[1].value==4);poke(GP+156,4,1);poke(GP+158,9,2);return DA_RETURNED;}
 if(r->target==216){
  CHECK(r->argument_count==3&&r->arguments[0].value==9&&r->arguments[1].value==0&&r->arguments[1].known==0&&r->arguments[2].value==4);
  CHECK(r->half==&f.mtu&&r->half_known==&f.mtu_known&&*r->half==247&&*r->half_known==65535&&r->byte==0);
  poke(GP+162,11,2);return DA_RETURNED;
 }
 if(r->target==372){
  CHECK(r->argument_count==3&&r->arguments[0].value==773&&r->arguments[1].value==1&&r->arguments[2].value==0&&r->arguments[2].known==0);
  CHECK(r->byte==&f.adv&&r->byte_known==&f.adv_known&&*r->byte==0&&*r->byte_known==255&&r->half==0);return DA_RETURNED;
 }
 CHECK(0);return DA_HALT;
}
static void fresh_role(void){
 rp_storage a,b;bl_storage s;fresh();memset(&role_backend,0,sizeof(role_backend));
 role_backend.runtime.core.context=&f;role_backend.runtime.core.read=read_ram;role_backend.runtime.core.write=role_write;
 role_backend.runtime.transport_invoke=generic_transport;role_backend.lifecycle_invoke=lifecycle;role_backend.role_start=start_role;
 a.data=scratch;a.known=scratch_known;a.length=84;b.data=dependency;b.known=dependency_known;b.length=8;
 s.advertise=&f.adv;s.advertise_known=&f.adv_known;s.mtu=&f.mtu;s.mtu_known=&f.mtu_known;
 br_init(&role_machine,&role_backend,a,b,s);retained=0;starts=generic_calls=lifecycle_calls=0;start_flow=DA_RETURNED;partial_site=0;
 CHECK(role_machine.runtime.io==&role_machine.runtime_backend&&role_machine.lifecycle.io==&role_machine.lifecycle_backend);
}
static int capture_binding(void){
 da_scalar out;CHECK(br_events(&role_machine,0xfedc1234,0xabcd0008,&out)==DA_RETURNED);
 CHECK(out.value==0xabcd0000&&out.known==FULL&&starts==1&&generic_calls==0&&f.reads==0);
 if(!retained){CHECK(0);return 0;}return 1;
}
static void retained_typed_callbacks(void){
 da_scalar out;group("role startup passes a typed persistent context descriptor and no numeric executable callback");fresh_role();
 if(!capture_binding())return;
 CHECK(retained->callbacks==role_machine.binding.callbacks&&retained->context==&role_machine);
 CHECK(retained->callbacks->parameters_changed(retained->context,7,12,65536,200,&out)==DA_RETURNED);
 CHECK(f.calls==1&&f.callsite==0x87bc&&out.value==0x89abcdef&&out.known==0x00ff00ff&&generic_calls==0);
 CHECK(retained->callbacks->state_changed(retained->context,0,0,&out)==DA_RETURNED);CHECK(f.calls==1&&f.writes==0);
 fresh_role();CHECK(br_events(&role_machine,3,4,&out)==DA_RETURNED);CHECK(generic_calls==1&&starts==0&&out.value==0);
}
static void typed_state_live_values(void){
 uint8_t data[12]={0},known[12];bt_source source;da_scalar out;group("typed state callback uses real U16 and U8 provider objects with shared live SRAM");fresh_role();
 if(!capture_binding())return;
 poke(GP+158,65534,2);poke(GP+162,65534,2);data[2]=5;data[10]=7;memset(known,255,sizeof(known));
 source.kind=BT_BORROWED;source.address=0;source.data=data;source.known=known;source.available=12;
 CHECK(retained->callbacks->state_changed(retained->context,4,&source,&out)==DA_RETURNED);
 CHECK(lifecycle_calls==3&&generic_calls==0&&f.writes==1&&f.adv==0&&f.adv_known==255&&f.mtu==247&&f.mtu_known==65535);
 CHECK(f.ram[GP+158-BASE]==9&&f.ram[GP+162-BASE]==11);
}
static void no_fallback_and_sticky(void){
 da_scalar out;unsigned before;group("role startup HALT missing provider and callback TRANSFER have no generic fallback");fresh_role();start_flow=DA_HALT;
 CHECK(br_events(&role_machine,0xfedc1234,8,&out)==DA_HALT);CHECK(role_machine.boundary_va==0x8a34&&role_machine.boundary_address==420&&generic_calls==0&&starts==1&&out.known==0);
 fresh_role();role_backend.role_start=0;CHECK(br_events(&role_machine,3,8,&out)==DA_HALT);CHECK(role_machine.boundary_va==0x8a34&&generic_calls==0&&starts==0);
 fresh_role();if(!capture_binding())return;f.provider_flow=DA_TRANSFER;
 CHECK(retained->callbacks->parameters_changed(retained->context,7,25,0,200,&out)==DA_TRANSFER);
 CHECK(role_machine.boundary_va==0x87bc&&role_machine.boundary_address==88&&role_machine.lifecycle.flow==DA_TRANSFER);
 before=f.calls+f.reads+generic_calls+starts+lifecycle_calls;
 CHECK(retained->callbacks->state_changed(retained->context,0,0,&out)==DA_TRANSFER);
 CHECK(br_events(&role_machine,3,8,&out)==DA_TRANSFER);CHECK(before==f.calls+f.reads+generic_calls+starts+lifecycle_calls);
}
static void partial_state_prefix(void){
 uint8_t data[12]={0},known[12];bt_source source;da_scalar out;group("state callback HALT keeps partial transport store before post or MTU request");fresh_role();
 if(!capture_binding())return;
 poke(GP+158,65534,2);data[2]=5;data[10]=7;memset(known,255,sizeof(known));source.kind=BT_BORROWED;source.address=0;source.data=data;source.known=known;source.available=12;partial_site=0x8a9e;
 CHECK(retained->callbacks->state_changed(retained->context,4,&source,&out)==DA_HALT);
 CHECK(role_machine.boundary_va==0x8a9e&&role_machine.boundary_address==GP+158&&f.ram[GP+158-BASE]==0xee);
 CHECK(lifecycle_calls==0&&generic_calls==0&&f.writes==1);
}
int main(void){retained_typed_callbacks();typed_state_live_values();no_fallback_and_sticky();partial_state_prefix();printf("INDEPENDENT_TYPED_ROLE_RESULT groups=%u checks=%u failures=%u original_executed=no hardware=no physical_rom_abi=no\n",groups,checks,failures);return failures?1:0;}
