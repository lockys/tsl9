/* Additional review probes; product/test sources are included unchanged. */
#define main candidate_main
#include "../model-root/experiments/tsl9-contract-model/tests/test_dnd_actions.c"
#undef main

static unsigned probe_mode;
static gb_flow probe_invoke(void *p,gh_model *m,const gh_request *r,gb_scalar *out){
 (void)p;(void)m;++calls;
 CHECK(r->kind==GH_ROM);
 if(r->callsite==stop_site){put(TF_GP+187,99,1);return transfer_call?GB_TRANSFER:GB_HALT;}
 if(r->callsite==0x16f80){
  CHECK(r->target==56&&r->argument_count==0);
  if(probe_mode==1){put(TF_GP+84,CFG2,4);put(CFG2+8,16,1);put(CFG2+4,0,1);put(0x2000bee0,1,1);put(TF_GP+354,0,1);}
  out->value=0;out->known=0;return GB_RETURNED;
 }
 if(r->callsite==0x16fbc||r->callsite==0x16fd4){CHECK(r->target==88&&r->argument_count==3);out->value=0;out->known=0;return GB_RETURNED;}
 if(r->callsite==0xa1c2){
  CHECK(r->target==56&&r->argument_count==0);
  put(TF_GP+188,0,1);put(TF_GP+182,0,1);put(TF_GP+186,7,1);put(TF_GP+187,9,1);
  if(probe_mode==2){put(0x2000bfb1,2,1);put(CFG+5,3,1);}
  out->value=0;out->known=1;return GB_RETURNED;
 }
 return GB_HALT;
}
static gb_flow probe_schedule(void *p,gh_model *m,uint32_t callback,uint32_t mode,uint32_t ticks,uint32_t arg,gb_scalar *out){
 (void)p;CHECK(callback==0x9e94&&mode==0&&ticks==10000&&arg==0);
 CHECK(calls==3&&get(TF_GP+180,1)==0&&get(0x2000bf0c,1)==165);
 ++schedules;out->value=0;out->known=0;
 return m->last_request.callsite==stop_site?(transfer_call?GB_TRANSFER:GB_HALT):GB_RETURNED;
}
static void exhaustive_unsigned_and_masks(void){
 static const uint32_t high[]={0,0x100u,0x80000000u,0xffffff00u};
 unsigned h,x;++groups;
 for(h=0;h<4;h++)for(x=0;x<256;x++){
  uint32_t a=high[h]|x;int admitted=x>=1&&x<=18,reset=admitted&&(a<=11||a==18);
  fixture();put(0x2000bf0c,165,1);put(TF_GP+180,7,1);
  CHECK(run(0xb57e,a)==GB_RETURNED);
  CHECK(get(0x2000bf0c,1)==(admitted?x:165u));
  CHECK(get(TF_GP+180,1)==(reset?0u:7u));CHECK(calls==0&&schedules==0);
 }
 for(x=0;x<256;x++){
  fixture();put(CFG+8,16,1);known(CFG+8,16);put(0x2000bee0,1,1);
  put(TF_GP+354,x,1);known(TF_GP+354,1);
  CHECK(run(0x9e94,0)==GB_RETURNED);CHECK(get(TF_GP+180,1)==((x^1u)&1u));
 }
 fixture();known(0x2000bee0,0);known(TF_GP+354,0);put(TF_GP+180,9,1);
 CHECK(run(0x9e94,0)==GB_RETURNED);CHECK(get(TF_GP+180,1)==0);
 fixture();put(CFG+8,16,1);put(0x2000bee0,1,1);put(TF_GP+354,2,1);
 CHECK(run(0x9ee2,0)==GB_RETURNED);CHECK(schedules==0&&get(TF_GP+180,1)==0);
}
static void callback_order_and_mutation(void){
 ++groups;fixture();probe_mode=1;helper.backend.invoke=probe_invoke;helper.backend.schedule=probe_schedule;
 put(TF_GP+364,1,1);put(TF_GP+180,7,1);put(0x2000bf0c,165,1);
 CHECK(run(0xb57e,1)==GB_RETURNED);CHECK(calls==3&&schedules==1&&get(0x2000bf0c,1)==1);
 fixture();probe_mode=1;helper.backend.invoke=probe_invoke;helper.backend.schedule=probe_schedule;
 put(TF_GP+364,1,1);put(TF_GP+180,7,1);put(0x2000bf0c,165,1);stop_site=0x9f1a;transfer_call=1;
 CHECK(run(0xb57e,1)==GB_TRANSFER);CHECK(calls==3&&schedules==1&&get(TF_GP+180,1)==0&&get(0x2000bf0c,1)==165);
 fixture();probe_mode=0;helper.backend.invoke=probe_invoke;put(CFG+9,3,1);
 CHECK(run(0xa128,1)==GB_RETURNED);CHECK(get(TF_GP+186,1)==0&&get(TF_GP+187,1)==9&&get(0x2000bf0c,1)==1);
 fixture();probe_mode=2;helper.backend.invoke=probe_invoke;put(CFG+5,2,1);put(CFG+9,3,1);
 CHECK(run(0xa212,1)==GB_RETURNED);CHECK(cb==0x9e8e&&schedules==1&&get(0x2000bfb1,1)==2&&get(0x2000bfb4,1)==0);
}
static void nested_boundary_and_absence(void){
 static const uint32_t inner_sites[]={0x16f80,0x16fbc,0x16fd4};
 da_machine machine;da_scalar result;unsigned f,s;++groups;
 da_init(&machine,NULL);CHECK(da_run(&machine,0xa212,1,&result)==DA_HALT);CHECK(machine.boundary_va==0x8298&&machine.boundary_address==0x2000bfb1);
 da_init(&machine,NULL);CHECK(da_run(&machine,0xb57e,1,&result)==DA_HALT);CHECK(machine.boundary_va==0xb594);
 for(f=0;f<2;f++)for(s=0;s<3;s++){
  fixture();probe_mode=0;helper.backend.invoke=probe_invoke;put(TF_GP+364,1,1);put(0x2000bf0c,165,1);
  stop_site=inner_sites[s];transfer_call=(int)f;
  CHECK(run(0xb57e,1)==(f?GB_TRANSFER:GB_HALT));
  CHECK(get(TF_GP+187,1)==99&&get(0x2000bf0c,1)==165&&schedules==0);
  /* Existing16F4A executes locally: retain the actual inner stop instruction. */
  if(helper.boundary_va!=stop_site)printf("INNER_BOUNDARY flow=%u actual=%x expected=%x\n",f,helper.boundary_va,stop_site);
  CHECK(helper.boundary_va==stop_site);
 }
}
static void registry_put(ta_model *m,uint32_t address,uint32_t v,unsigned width){
 unsigned i;for(i=0;i<width;i++){m->memory.ram[address-TF_RAM_BASE+i]=(uint8_t)(v>>(8*i));m->memory.known[address-TF_RAM_BASE+i]=255;}
}
static void actual_registry_callbacks(void){
 static ta_model registry_model;unsigned i;++groups;
 for(i=0;i<8;i++){
  memset(&registry_model,0,sizeof(registry_model));registry_model.ota.image=TC_RUNTIME;
  memset(registry_model.memory.known,255,sizeof(registry_model.memory.known));
  registry_put(&registry_model,TF_GP+84,CFG,4);registry_put(&registry_model,CFG+8,16,1);
  registry_put(&registry_model,0x2000bee0,1,1);registry_put(&registry_model,TF_GP+354,i,1);
  registry_model.memory.known[TF_GP+354-TF_RAM_BASE]=1;
  registry_put(&registry_model,TF_REGISTRY+4,0x9e94,4);registry_put(&registry_model,TF_GP+180,9,1);
  ta_set_helper_backend(&registry_model,NULL);
  CHECK(ta_dispatch_runtime(&registry_model,1)==0);
  CHECK(registry_model.memory.ram[TF_GP+180-TF_RAM_BASE]==((i^1u)&1u));
  CHECK(registry_model.memory.ram[TF_REGISTRY+4-TF_RAM_BASE]==0&&registry_model.memory.unknown_effects==0);
 }
 memset(&registry_model,0,sizeof(registry_model));registry_model.ota.image=TC_RUNTIME;
 memset(registry_model.memory.known,255,sizeof(registry_model.memory.known));
 registry_put(&registry_model,TF_REGISTRY+4,0x1049a,4);registry_put(&registry_model,0x2000bfb4,1,1);
 registry_put(&registry_model,0x2000bf0c,165,1);ta_set_helper_backend(&registry_model,NULL);
 CHECK(ta_dispatch_runtime(&registry_model,1)==0);
 CHECK(registry_model.memory.ram[0xbfb4]==0&&registry_model.memory.ram[0xbf0c]==165&&registry_model.memory.unknown_effects==0);
}
int main(void){
 unsigned old_groups,old_checks,old_failures;
 (void)candidate_main();
 old_groups=groups;old_checks=checks;old_failures=failures;
 exhaustive_unsigned_and_masks();callback_order_and_mutation();nested_boundary_and_absence();actual_registry_callbacks();
 printf("INDEPENDENT_ACTIONS_RESULT groups=%u checks=%u failures=%u\n",groups-old_groups,checks-old_checks,failures-old_failures);
 return failures?1:0;
}
