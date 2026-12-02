#include "general_helpers.h"
#include <stdio.h>
#include <string.h>
#define CFG UINT32_C(0x2000c298)
#define CFG2 UINT32_C(0x2000c500)
#define AUTH UINT32_C(0x2000c790)
#define FULL UINT32_MAX
static tf_model memory;
static gh_model helper;
static gh_backend io;
static gb_scalar result;
static uint32_t fail_site,mutation,last_cb,last_delay;
static gb_flow fail_flow;
static unsigned groups,checks,failures,calls,schedules;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line=%d %s\n",__LINE__,#x);}}while(0)
static void put(uint32_t address,uint32_t value,unsigned width){unsigned i;for(i=0;i<width;i++){memory.ram[address-TF_RAM_BASE+i]=(uint8_t)(value>>(8*i));memory.known[address-TF_RAM_BASE+i]=255;}}
static uint32_t get(uint32_t address,unsigned width){unsigned i;uint32_t value=0;for(i=0;i<width;i++)value|=(uint32_t)memory.ram[address-TF_RAM_BASE+i]<<(8*i);return value;}
static gb_flow invoke(void *context,gh_model *model,const gh_request *r,gb_scalar *out){
 int permitted=0;(void)context;(void)model;++calls;
 if(r->kind==GH_ROM&&r->target==124)permitted=r->argument_count==0;
 if(r->kind==GH_ROM&&r->target==56)permitted=r->argument_count==0;
 if(r->kind==GH_NATIVE&&r->target==0x9432)permitted=r->argument_count==1;
 if(r->kind==GH_NATIVE&&r->target==0x13160)permitted=r->argument_count==1;
 CHECK(permitted);if(!permitted)return GB_HALT;
 out->value=r->target==124?1000u:0u;out->known=FULL;
 if(r->callsite==fail_site)return fail_flow;
 if(mutation&&r->kind==GH_NATIVE&&r->target==0x9432)put(TF_GP+84,CFG2,4);
 return GB_RETURNED;
}
static gb_flow schedule(void *context,gh_model *model,uint32_t cb,uint32_t mode,uint32_t delay,uint32_t arg,gb_scalar *out){
 (void)context;(void)model;++schedules;last_cb=cb;last_delay=delay;CHECK(mode==0&&arg==0);out->value=0;out->known=0;return GB_RETURNED;
}
static void fixture(void){
 memset(&memory,0,sizeof(memory));memset(memory.known,255,sizeof(memory.known));memset(&io,0,sizeof(io));
 io.invoke=invoke;io.schedule=schedule;gh_init(&helper,&memory,&io);put(TF_GP+84,CFG,4);put(TF_GP+175,1,1);
 put(AUTH+2,65534,2);put(AUTH+6,65534,2);calls=schedules=0;fail_site=mutation=last_cb=last_delay=0;fail_flow=GB_HALT;
}
static void nested_primitive_boundary(void){
 unsigned n;++groups;
 for(n=0;n<2;n++){
  fixture();put(AUTH+2,1,2);fail_site=0x81ba;fail_flow=n?GB_TRANSFER:GB_HALT;
  CHECK(gh_dispatch_pair(&helper,0x170e2,0,4,&result)==fail_flow);
  CHECK(calls==1&&helper.last_request.kind==GH_ROM&&helper.last_request.target==124&&helper.last_request.callsite==0x81ba);
  CHECK(helper.boundary_va==0x81ba&&helper.boundary_address==0);
  CHECK(result.known==0&&schedules==0);
 }
 for(n=0;n<2;n++){
  fixture();put(AUTH+2,1,2);fail_site=0x13bd6;fail_flow=n?GB_TRANSFER:GB_HALT;
  CHECK(gh_dispatch_pair(&helper,0x170e2,0,4,&result)==fail_flow);
  CHECK(calls==2&&helper.last_request.kind==GH_NATIVE&&helper.last_request.target==0x13160&&helper.last_request.callsite==0x13bd6);
  CHECK(helper.boundary_va==0x13bd6&&helper.boundary_address==0);
  CHECK(get(TF_GP+344,4)==625&&result.known==0&&schedules==0);
 }
}
static void internal_action_and_raw_pair(void){
 ++groups;fixture();put(0x2000bfb1,2,1);put(CFG+8,9,1);
 CHECK(gh_dispatch_pair(&helper,0x170e2,FULL,UINT32_C(0x80000001),&result)==GB_RETURNED);
 CHECK(result.value==UINT32_C(0x80000000)&&result.known==FULL&&calls==0&&schedules==1);
 CHECK(last_cb==0x1049a&&last_delay==9000&&get(0x2000bfb4,1)==1);
 fixture();put(0x2000bfb1,2,1);put(CFG+8,9,1);
 CHECK(gh_dispatch(&helper,0x170e2,FULL,&result)==GB_RETURNED);CHECK(result.value==0&&calls==0&&schedules==0);
 fixture();mutation=1;put(CFG+7,7,1);put(CFG2+7,0,1);
 CHECK(gh_dispatch_pair(&helper,0x17048,256,256,&result)==GB_RETURNED);
 CHECK(get(TF_GP+364,1)==0&&get(TF_GP+84,4)==CFG2&&calls==1&&helper.last_request.target==0x9432&&helper.last_request.arguments[0]==250);
}
static void nested_interval_and_cancel(void){
 ++groups;fixture();put(TF_GP+364,1,1);fail_site=0x16f80;
 CHECK(gh_dispatch_pair(&helper,0xb57e,1,0,&result)==GB_HALT);
 CHECK(calls==1&&helper.boundary_va==0x16f80&&helper.last_request.target==56&&get(0x2000bf0c,1)==0);
 fixture();put(0x2000bfb4,77,1);put(0x2000be0c,0x1049a,4);memory.known[TF_GP+174-TF_RAM_BASE]=0;
 CHECK(gh_dispatch_pair(&helper,0x1049a,0,0,&result)==GB_HALT);
 CHECK(helper.boundary_va==0x90d0&&helper.boundary_address==TF_GP+174&&get(0x2000bfb4,1)==0&&get(0x2000be0c,4)==0x1049a&&calls==0);
}
int main(void){nested_primitive_boundary();internal_action_and_raw_pair();nested_interval_and_cancel();printf("INDEPENDENT_CORE_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;}
