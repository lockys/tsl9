#define main independent_consumer_baseline_main
#include "../test_independent_consumer.c"
#undef main
#include "runtime_ble.h"
static rtb_machine runtime_machine;static rtb_backend runtime_backend;
static uint8_t report_scratch[RP_SCRATCH_BYTES],report_known[RP_SCRATCH_BYTES],report_dependency[RP_DEPENDENCY_BYTES],report_dependency_known[RP_DEPENDENCY_BYTES];
static unsigned report_calls,external_native,clock_calls;
static da_flow rtb_core_call(void *p,da_kind kind,uint32_t target,uint32_t site,const da_scalar *args,unsigned count_args,da_scalar *out){
 CHECK(p==&f);(void)site;(void)args;out->value=out->known=0;
 if(kind==DA_NATIVE){++external_native;return DA_HALT;}
 CHECK(kind==DA_ROM&&target==124&&count_args==0);++clock_calls;out->value=1600;out->known=FULL;return DA_RETURNED;
}
static da_flow rtb_report_call(void *p,const rp_request *r,rp_result *out){
 uint32_t i;CHECK(p==&f);++report_calls;out->scalar.value=0xdeadbeef;out->scalar.known=FULL;out->memory_effects=0;
 CHECK(r->target==72||r->target==76);CHECK(r->buffer&&r->buffer_known&&r->buffer_length<=84);
 CHECK(r->arguments[0].known==0&&r->arguments[0].value==0);
 for(i=0;i<r->buffer_length;i++){
  r->buffer[i]=r->callsite==0x9db4?(uint8_t)(0x20+i):0;r->buffer_known[i]=255;
 }
 out->memory_effects=1;return DA_RETURNED;
}
static da_flow rtb_transport_call(void *p,const bt_request *r,bt_result *out){
 if(r->callsite==0x8d32&&(f.mutate&M_QUERY))f.expected_task=99;
 return invoke(p,r,out);
}
static void fresh_runtime(void){
 rp_storage scratch,dependency;fresh();memset(&runtime_backend,0,sizeof(runtime_backend));
 runtime_backend.core.context=&f;runtime_backend.core.read=read_ram;runtime_backend.core.write=write_ram;runtime_backend.core.call=rtb_core_call;
 runtime_backend.report_invoke=rtb_report_call;runtime_backend.transport_invoke=rtb_transport_call;
 poke(0x2000c792,7,2);poke(0x2000c794,0,1);poke(0x2000c795,0,1);poke(0x2000c796,65534,2);poke(GP+344,0,4);
 scratch.data=report_scratch;scratch.known=report_known;scratch.length=RP_SCRATCH_BYTES;
 dependency.data=report_dependency;dependency.known=report_dependency_known;dependency.length=RP_DEPENDENCY_BYTES;
 rtb_init(&runtime_machine,&runtime_backend,scratch,dependency);report_calls=external_native=clock_calls=0;
 CHECK(runtime_machine.logic.io==&runtime_machine.logic_backend);CHECK(runtime_machine.transport.io==&runtime_machine.transport_backend);
 CHECK(runtime_machine.logic_backend.core.context==&runtime_machine&&runtime_machine.transport_backend.context==&runtime_machine);
}
static void actual_chain_and_buffer_lifetime(void){
 da_scalar out;group("DA RP and BT share one native-address model and consume real report buffers synchronously");fresh_runtime();f.mutate=M_QUERY;
 CHECK(rtb_run_pair(&runtime_machine,0x13b5c,0,0,&out)==DA_RETURNED);
 CHECK(out.value==0&&out.known==0&&external_native==0&&clock_calls==1&&report_calls==7);
 CHECK(peek(GP+344,4)==1000&&peek(queue()+2,2)==82&&peek(queue()+4,2)==0&&runtime_machine.transport.commits==1);
 CHECK(f.log[f.calls-1].target==80&&f.log[f.calls-1].args[0]==99&&f.log[f.calls-1].args[1]==1);
 CHECK(peek(queue()+6,1)==0x55&&peek(queue()+7,1)==0x7f&&peek(queue()+8,1)==0xa0&&peek(queue()+10,1)==76);
 CHECK(peek(queue()+12,1)==0x20&&peek(queue()+13,1)==0x21);
 memset(report_scratch,0xaa,sizeof(report_scratch));memset(report_known,0,sizeof(report_known));
 CHECK(peek(queue()+12,1)==0x20&&f.mask[queue()+12-BASE]==255);
 f.mutate=0;poke(GP+158,7,2);f.calls=0;
 CHECK(rtb_events(&runtime_machine,99,1,&out)==DA_RETURNED);CHECK(peek(descriptor()+2,2)==20&&out.value==0);
 CHECK(rtb_events(&runtime_machine,99,2,&out)==DA_RETURNED);
 CHECK(peek(queue()+4,2)==20&&peek(0x2000d000,1)==0x55&&peek(0x2000d002,1)==0xa0&&peek(0x2000d006,1)==0x20);
 CHECK(count(212)==1&&count(300)==0);
}
static void deepest_builder_failure(void){
 da_scalar out;group("builder HALT stays deeper than RP and DR and keeps exact SRAM prefix");fresh_runtime();f.stop_site=0x8e06;
 CHECK(rtb_run_pair(&runtime_machine,0x13b5c,0,0,&out)==DA_HALT);
 CHECK(runtime_machine.boundary_va==0x8e06&&runtime_machine.boundary_address==queue()+11&&runtime_machine.needed_mask==0);
 CHECK(runtime_machine.logic.packet.boundary_va==0x133bc&&runtime_machine.logic.packet.boundary_address==0x8cfa);
 CHECK(peek(GP+344,4)==1000&&peek(queue()+6,1)==0x55&&peek(queue()+11,1)==0xee&&peek(queue()+2,2)==12&&peek(queue()+4,2)==2);
 CHECK(runtime_machine.transport.commits==0&&count(80)==0&&external_native==0&&out.known==0);
 fresh_runtime();runtime_backend.transport_invoke=0;
 CHECK(rtb_run_pair(&runtime_machine,0x13b5c,0,0,&out)==DA_HALT);
 CHECK(runtime_machine.boundary_va==0x8d32&&runtime_machine.boundary_address==316&&external_native==0&&peek(GP+344,4)==1000);
}
static void sticky_transport_transfer(void){
 da_scalar out;unsigned observed;group("consumer partial copy TRANSFER makes the complete binder sticky");fresh_runtime();
 CHECK(rtb_run_pair(&runtime_machine,0x13b5c,0,0,&out)==DA_RETURNED);
 CHECK(rtb_events(&runtime_machine,3,1,&out)==DA_RETURNED);f.stop_site=0x896a;f.stop_flow=DA_TRANSFER;
 CHECK(rtb_events(&runtime_machine,3,2,&out)==DA_TRANSFER);
 CHECK(runtime_machine.boundary_va==0x896a&&runtime_machine.boundary_address==76&&runtime_machine.transport.flow==DA_TRANSFER);
 CHECK(peek(descriptor()+4,4)==0x2000d000&&peek(0x2000d000,1)==0x55&&count(212)==0&&count(300)==0);
 observed=f.reads+f.writes+f.calls+report_calls+clock_calls;
 CHECK(rtb_run_pair(&runtime_machine,0x17024,0,0,&out)==DA_TRANSFER);
 CHECK(rtb_events(&runtime_machine,3,1,&out)==DA_TRANSFER);
 CHECK(observed==f.reads+f.writes+f.calls+report_calls+clock_calls);
}
int main(void){
 actual_chain_and_buffer_lifetime();deepest_builder_failure();sticky_transport_transfer();
 printf("INDEPENDENT_RUNTIME_BINDER_RESULT groups=%u checks=%u failures=%u original_executed=no hardware=no over_air=no\n",groups,checks,failures);return failures?1:0;
}
