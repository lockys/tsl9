#include "dnd_actions.h"
#include <stdio.h>
#include <string.h>
#define BASE UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
#define CFG UINT32_C(0x2000c298)
#define CFG2 UINT32_C(0x2000c500)
#define TABLE UINT32_C(0x2000be08)
#define FULL UINT32_MAX
typedef struct {unsigned kind,width,argc;uint32_t target,site,args[3];} observation;
static unsigned char mem[131072],known[131072];
static observation logbook[512];
static unsigned log_count,calls,schedules,writes,groups,checks,failures;
static da_machine machine;
static da_backend io;
static da_scalar result;
static uint32_t random_value,random_known,register_value,register_known;
static uint32_t stop_site,mutate_site,mutate_kind,last_cb,last_delay;
static da_flow stop_flow;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line=%d %s\n",__LINE__,#x);}}while(0)
static void put(uint32_t address,uint32_t value,unsigned width){
 unsigned i;for(i=0;i<width;i++){mem[address-BASE+i]=(unsigned char)(value>>(8*i));known[address-BASE+i]=255;}
}
static uint32_t get(uint32_t address,unsigned width){
 uint32_t value=0;unsigned i;for(i=0;i<width;i++)value|=(uint32_t)mem[address-BASE+i]<<(8*i);return value;
}
static void unknown(uint32_t address,unsigned width){memset(known+address-BASE,0,width);}
static observation *record(unsigned kind,uint32_t target,uint32_t site,unsigned width){
 observation *o;CHECK(log_count<512);if(log_count>=512)return &logbook[511];
 o=&logbook[log_count++];memset(o,0,sizeof(*o));o->kind=kind;o->target=target;o->site=site;o->width=width;return o;
}
static da_flow read_cb(void *context,uint32_t address,unsigned width,uint32_t mask,uint32_t site,uint32_t *out){
 uint32_t value=0,bits=0;unsigned i;(void)context;record(0,address,site,width);
 if(address<BASE||address-BASE>sizeof(mem)-width||width>4)return DA_HALT;
 for(i=0;i<width;i++){value|=(uint32_t)mem[address-BASE+i]<<(8*i);bits|=(uint32_t)known[address-BASE+i]<<(8*i);}
 if((bits&mask)!=mask)return DA_HALT;*out=value;if(site==mutate_site&&mutate_kind==1)put(GP+84,CFG2,4);return DA_RETURNED;
}
static da_flow write_cb(void *context,uint32_t address,uint32_t value,unsigned width,uint32_t site){
 (void)context;record(1,address,site,width);++writes;
 if(address<BASE||address-BASE>sizeof(mem)-width||width>4||site==stop_site)return DA_HALT;
 put(address,value,width);return DA_RETURNED;
}
static void mutate(void){
 if(mutate_kind==1)put(GP+84,CFG2,4);
 if(mutate_kind==2)put(GP+365,9,1);
 if(mutate_kind==3){put(GP+174,9,1);put(TABLE+6*12+4,0x1234,4);put(TABLE+6*12+8,0x9876,4);}
}
static da_flow call_cb(void *context,da_kind kind,uint32_t target,uint32_t site,const uint32_t *args,unsigned argc,da_scalar *out){
 observation *o=record(2,target,site,0);unsigned i;int permitted=0;(void)context;++calls;
 o->width=(unsigned)kind;o->argc=argc;for(i=0;i<argc&&i<3;i++)o->args[i]=args[i];
 out->value=0;out->known=0;
 if(kind==DA_ROM){
  switch(target){
  case 56:permitted=argc==0;out->value=random_value;out->known=random_known;break;
  case 72:permitted=argc==3&&args[0]==GP+364&&args[1]==0&&args[2]==1;break;
  case 80:case 92:permitted=argc==2;break;
  case 88:permitted=argc==3;break;
  case 104:permitted=argc==1;break;
  case 128:permitted=argc==1&&args[0]==0x170e2;out->value=register_value;out->known=register_known;break;
  default:break;
  }
 }else if(kind==DA_NATIVE){permitted=(target==0x9432||target==0x13b5c)&&argc==1;}
 CHECK(permitted);if(!permitted)return DA_HALT;
 if(site==stop_site)return stop_flow;
 if(kind==DA_ROM&&target==72)put(GP+364,0,1);
 if(site==mutate_site)mutate();
 return DA_RETURNED;
}
static da_flow schedule_cb(void *context,uint32_t callback,uint32_t delay,uint32_t site){
 observation *o=record(3,callback,site,0);(void)context;++schedules;o->args[0]=delay;
 last_cb=callback;last_delay=delay;
 CHECK(callback==0x13b5c||callback==0x1049a||callback==0x9e8e||callback==0x9e94);
 return site==stop_site?stop_flow:DA_RETURNED;
}
static void fixture(void){
 memset(mem,0,sizeof(mem));memset(known,255,sizeof(known));memset(logbook,0,sizeof(logbook));
 memset(&io,0,sizeof(io));io.read=read_cb;io.write=write_cb;io.call=call_cb;io.schedule=schedule_cb;
 da_init(&machine,&io);result.value=0;result.known=0;
 log_count=calls=schedules=writes=0;random_value=0;random_known=FULL;register_value=7;register_known=FULL;
 stop_site=mutate_site=mutate_kind=last_cb=last_delay=0;stop_flow=DA_HALT;
 put(GP+84,CFG,4);put(GP+175,1,1);put(GP+365,7,1);put(GP+174,5,1);put(0x2000bfb1,2,1);
}
static da_flow pair(uint32_t entry,uint32_t a0,uint32_t a1){return da_run_pair(&machine,entry,a0,a1,&result);}
static observation *nth_call(unsigned n){unsigned i;for(i=0;i<log_count;i++)if(logbook[i].kind==2){if(!n--)return &logbook[i];}CHECK(0);return &logbook[511];}
static unsigned read_count(uint32_t address){unsigned i,n=0;for(i=0;i<log_count;i++)if(logbook[i].kind==0&&logbook[i].target==address)++n;return n;}
static void expect_call(unsigned n,unsigned kind,uint32_t target,uint32_t a0,uint32_t a1,uint32_t a2){
 observation *o=nth_call(n);CHECK(o->width==kind&&o->target==target);
 if(o->argc>0)CHECK(o->args[0]==a0);if(o->argc>1)CHECK(o->args[1]==a1);if(o->argc>2)CHECK(o->args[2]==a2);
}
static void readers_and_gate(void){
 static const uint32_t entries[]={0x81aa,0x843a,0x8294,0x9edc,0xab12};
 static const uint32_t addresses[]={GP+175,GP+364,0x2000bfb1,GP+180,0x2000bee0};unsigned i;
 ++groups;for(i=0;i<5;i++){fixture();put(addresses[i],255,1);CHECK(da_recognizes(entries[i]));CHECK(pair(entries[i],FULL,FULL)==DA_RETURNED);CHECK(result.value==255&&result.known==FULL);}
 fixture();put(CFG+4,8,1);unknown(GP+193,3);CHECK(pair(0x8214,FULL,0)==DA_RETURNED);CHECK(result.value==0&&result.known==FULL);
 fixture();unknown(GP+84,4);CHECK(pair(0x8214,FULL,0)==DA_HALT);CHECK(machine.boundary_va==0x8218&&machine.boundary_address==GP+84);
 for(i=0;i<3;i++){fixture();put(GP+193+i,i+1,1);CHECK(pair(0x8214,i,0)==DA_RETURNED);CHECK(result.value==(i<2?1u:0u));}
 fixture();unknown(GP+196,1);CHECK(pair(0x8214,3,0)==DA_RETURNED);CHECK(result.value==0&&read_count(GP+196)==0);
}
static void raw_enable(void){
 unsigned cfg7;++groups;
 for(cfg7=0;cfg7<8;cfg7++){
  fixture();put(CFG+7,cfg7,1);known[CFG+7-BASE]=7;CHECK(pair(0x17048,256,0)==DA_RETURNED);
  CHECK(get(GP+364,1)==0&&calls==(cfg7?1u:0u)&&schedules==0&&result.known==0);
  if(cfg7)expect_call(0,DA_ROM,88,7,2,cfg7*960000u);
 }
 fixture();put(GP+175,0,1);put(GP+364,88,1);unknown(GP+84,4);CHECK(pair(0x17048,1,FULL)==DA_RETURNED);
 CHECK(get(GP+364,1)==88&&calls==0&&writes==0&&schedules==0);
 fixture();CHECK(pair(0x17048,256,256)==DA_RETURNED);CHECK(calls==1);expect_call(0,DA_NATIVE,0x9432,250,0,0);
 fixture();CHECK(pair(0x17048,FULL,0)==DA_RETURNED);CHECK(get(GP+364,1)==255&&calls==3);
 expect_call(0,DA_ROM,56,0,0,0);expect_call(1,DA_ROM,88,7,1,3200);expect_call(2,DA_ROM,88,7,4,80);
}
static void interval_vectors(void){
 static const uint32_t n[]={0,1,2,3,14,1};
 static const uint32_t q[]={1000,1000,2000,5000,5000,FULL};
 static const uint32_t ticks[]={4800,4800,8000,16000,104000,4190};unsigned i;
 ++groups;for(i=0;i<6;i++){
  fixture();put(GP+364,1,1);put(CFG+3,n[i],1);put(CFG+4,1,1);random_value=q[i];
  CHECK(pair(0x16f4a,0,0)==DA_RETURNED);CHECK(calls==3&&result.known==0);
  expect_call(1,DA_ROM,88,7,1,ticks[i]);expect_call(2,DA_ROM,88,7,4,80);
 }
 fixture();unknown(GP+84,4);CHECK(pair(0x16f4a,0,0)==DA_RETURNED);CHECK(calls==0&&read_count(GP+84)==0);
 fixture();put(GP+364,1,1);random_known=0;CHECK(pair(0x16f4a,0,0)==DA_RETURNED);expect_call(1,DA_ROM,88,7,1,3200);
 fixture();put(GP+364,1,1);put(CFG+4,1,1);random_known=0;CHECK(pair(0x16f4a,0,0)==DA_HALT);CHECK(calls==1);
 fixture();put(GP+364,1,1);stop_site=0x16f80;CHECK(pair(0x16f4a,0,0)==DA_HALT);CHECK(machine.boundary_va==0x16f80&&calls==1);
 fixture();put(GP+364,1,1);put(CFG+3,1,1);put(CFG2+3,14,1);put(CFG2+4,1,1);random_value=1000;mutate_site=0x16f80;mutate_kind=1;
 CHECK(pair(0x16f4a,0,0)==DA_RETURNED);expect_call(1,DA_ROM,88,7,1,4800);CHECK(read_count(CFG2+3)==0&&read_count(CFG2+4)==1);
 fixture();put(GP+364,1,1);mutate_site=0x16fbc;mutate_kind=2;CHECK(pair(0x16f4a,0,0)==DA_RETURNED);
 expect_call(1,DA_ROM,88,7,1,3200);expect_call(2,DA_ROM,88,9,4,80);
}
static void special_interval_gate(void){
 ++groups;fixture();put(GP+364,1,1);put(CFG+3,15,1);put(GP+194,2,1);
 CHECK(pair(0x16f4a,0,0)==DA_RETURNED);CHECK(calls==0);
 fixture();put(GP+364,1,1);put(CFG+3,15,1);put(GP+194,3,1);unknown(CFG+8,1);unknown(GP+180,1);
 CHECK(pair(0x16f4a,0,0)==DA_RETURNED);CHECK(calls==3);expect_call(1,DA_ROM,88,7,1,3200);
 fixture();put(GP+364,1,1);put(CFG+3,15,1);put(CFG+8,16,1);CHECK(pair(0x16f4a,0,0)==DA_RETURNED);CHECK(calls==0);
 fixture();put(GP+364,1,1);put(CFG+3,15,1);put(CFG+8,16,1);put(GP+180,2,1);CHECK(pair(0x16f4a,0,0)==DA_RETURNED);CHECK(calls==3);
}
static void consumed_masks_and_pointer_granularity(void){
 ++groups;fixture();put(GP+364,1,1);put(CFG+3,1,1);known[CFG+3-BASE]=15;known[CFG+4-BASE]=1;
 CHECK(pair(0x16f4a,0,0)==DA_RETURNED);expect_call(1,DA_ROM,88,7,1,3200);
 fixture();put(GP+364,1,1);put(CFG+3,0,1);put(CFG2+3,14,1);put(CFG2+4,0,1);mutate_site=0x16f60;mutate_kind=1;
 CHECK(pair(0x16f4a,0,0)==DA_RETURNED);CHECK(read_count(CFG+3)==1&&read_count(CFG2+3)==1);expect_call(1,DA_ROM,88,7,1,96000);
 fixture();put(CFG+3,15,1);put(CFG+8,9,1);known[CFG+3-BASE]=known[CFG+8-BASE]=15;
 put(CFG2+3,0,1);put(0x2000bfb1,1,1);mutate_site=0x170fe;mutate_kind=1;
 CHECK(pair(0x170e2,0,1)==DA_RETURNED);CHECK(get(GP+187,1)==3&&read_count(CFG2+3)==0&&result.value==0);
 fixture();put(GP+364,1,1);put(CFG+3,15,1);put(CFG+4,8,1);known[CFG+4-BASE]=8;
 CHECK(pair(0x16f4a,0,0)==DA_HALT);CHECK(machine.boundary_va==0x16f96&&calls==1);
 fixture();put(CFG+4,16,1);known[CFG+4-BASE]=16;put(0x2000bee0,1,1);
 CHECK(pair(0x170e2,0,2)==DA_RETURNED);CHECK(calls==0&&result.value==0);
 fixture();known[CFG+6-BASE]=1;CHECK(pair(0x17176,0,0)==DA_RETURNED);CHECK(calls==2);
}
static void disable_prefix(void){
 unsigned f;++groups;fixture();unknown(GP+175,1);put(0x2000bfb4,77,1);mutate_site=0x170b6;mutate_kind=2;
 CHECK(pair(0x17048,0,0)==DA_RETURNED);CHECK(get(GP+364,1)==0&&get(0x2000bfb4,1)==0);
 CHECK(read_count(GP+175)==0&&calls==2&&schedules==1&&last_cb==0x13b5c&&last_delay==20);
 expect_call(0,DA_ROM,92,7,2,0);expect_call(1,DA_ROM,92,9,1,0);
 for(f=0;f<2;f++){
  fixture();put(0x2000bfb4,77,1);stop_site=0x170b6;stop_flow=f?DA_TRANSFER:DA_HALT;
  CHECK(pair(0x17048,0,0)==stop_flow);CHECK(get(GP+364,1)==0&&get(0x2000bfb4,1)==77&&calls==1&&schedules==0);
 }
 fixture();stop_site=0x170d0;put(0x2000bfb4,77,1);CHECK(pair(0x17048,0,0)==DA_HALT);CHECK(calls==2&&schedules==1&&get(0x2000bfb4,1)==77);
}
static void task_masks_and_internal_actions(void){
 static const uint32_t masks[]={8,9,UINT32_C(0x10000001),UINT32_C(0x80000007)};
 static const uint32_t values[]={0,8,UINT32_C(0x10000000),UINT32_C(0x80000006)};unsigned i;
 ++groups;for(i=0;i<4;i++){
  fixture();put(CFG+8,9,1);CHECK(pair(0x170e2,FULL,masks[i])==DA_RETURNED);CHECK(result.value==values[i]&&result.known==FULL);
  CHECK(calls==0&&schedules==(i?1u:0u));if(i)CHECK(last_cb==0x1049a&&last_delay==9000&&get(0x2000bfb4,1)==1);
 }
 fixture();put(CFG+4,16,1);put(0x2000bee0,2,1);CHECK(pair(0x170e2,0,UINT32_C(0x10000002))==DA_RETURNED);CHECK(result.value==UINT32_C(0x10000000)&&calls==0&&writes==0);
 fixture();unknown(0x2000bee0,1);CHECK(pair(0x170e2,0,2)==DA_RETURNED);CHECK(read_count(0x2000bee0)==0&&calls==3&&schedules==1&&result.value==0);
 expect_call(0,DA_NATIVE,0x9432,2,0,0);expect_call(1,DA_ROM,92,7,2,0);expect_call(2,DA_ROM,92,7,1,0);
 fixture();CHECK(pair(0x170e2,0,UINT32_C(0x80000004))==DA_RETURNED);CHECK(calls==1&&result.value==UINT32_C(0x80000000));expect_call(0,DA_NATIVE,0x13b5c,0,0,0);
 fixture();stop_site=0x1716c;stop_flow=DA_TRANSFER;CHECK(pair(0x170e2,0,4)==DA_TRANSFER);CHECK(machine.boundary_va==0x1716c&&calls==1);
 fixture();put(CFG+8,9,1);unknown(0x2000bfb1,1);CHECK(pair(0x170e2,0,1)==DA_HALT);CHECK(machine.boundary_va==0x8298&&calls==0&&schedules==0);
}
static void registration(void){
 ++groups;fixture();register_value=FULL;CHECK(pair(0x17176,0,0)==DA_RETURNED);CHECK(get(GP+365,1)==255&&calls==2&&result.known==0);
 expect_call(0,DA_ROM,72,GP+364,0,1);expect_call(1,DA_ROM,128,0x170e2,0,0);
 fixture();register_value=0x123456ab;register_known=255;CHECK(pair(0x17176,0,0)==DA_RETURNED);CHECK(get(GP+365,1)==0xab);
 fixture();register_value=0x123456ab;register_known=127;put(GP+365,77,1);CHECK(pair(0x17176,0,0)==DA_HALT);CHECK(machine.boundary_va==0x1719a&&get(GP+365,1)==77);
 fixture();stop_site=0x1718a;put(GP+364,99,1);CHECK(pair(0x17176,0,0)==DA_HALT);CHECK(calls==1&&get(GP+364,1)==99&&get(GP+365,1)==7);
 fixture();put(CFG2+6,1,1);put(GP+175,0,1);mutate_site=0x17198;mutate_kind=1;
 CHECK(pair(0x17176,0,0)==DA_RETURNED);CHECK(calls==2&&get(GP+364,1)==0&&read_count(CFG2+6)==1&&read_count(GP+175)==1);
}
static void cancellation_order(void){
 uint32_t slot=TABLE+6*12;unsigned i;++groups;
 fixture();put(slot,37,1);put(slot+4,0x1049a,4);unknown(GP+174,1);put(0x2000bfb4,77,1);
 CHECK(pair(0x1049a,0,0)==DA_HALT);CHECK(get(0x2000bfb4,1)==0&&get(slot+4,4)==0x1049a&&get(slot+8,4)==0);
 CHECK(machine.boundary_va==0x90d0&&machine.boundary_address==GP+174&&calls==0);
 fixture();put(slot,37,1);put(slot+4,0x1049a,4);put(slot+8,0x2000d000,4);mutate_site=0x90bc;mutate_kind=3;
 CHECK(pair(0x1049a,0,0)==DA_RETURNED);CHECK(get(slot,1)==37&&get(slot+4,4)==0&&get(slot+8,4)==0&&calls==2);
 expect_call(0,DA_ROM,104,0x2000d000,0,0);expect_call(1,DA_ROM,92,9,64,0);
 fixture();put(slot,37,1);put(slot+4,0x1049a,4);put(slot+8,0x2000d000,4);stop_site=0x90bc;stop_flow=DA_TRANSFER;
 CHECK(pair(0x1049a,0,0)==DA_TRANSFER);CHECK(get(slot+4,4)==0x1049a&&get(slot+8,4)==0x2000d000&&read_count(GP+174)==0&&calls==1);
 i=log_count;CHECK(pair(0x17024,0,0)==DA_TRANSFER);CHECK(log_count==i);
 fixture();put(slot,37,1);put(slot+4,0x1049a,4);put(slot+8,0,4);stop_site=0x90ec;
 CHECK(pair(0x1049a,0,0)==DA_HALT);CHECK(get(slot+4,4)==0&&get(slot+8,4)==0&&get(slot,1)==37&&calls==1);
 fixture();put(TABLE+4,0x1049a,4);put(TABLE+14*12+4,0x1049a,4);CHECK(pair(0x1049a,0,0)==DA_RETURNED);
 CHECK(get(TABLE+4,4)==0&&get(TABLE+14*12+4,4)==0x1049a&&calls==1);expect_call(0,DA_ROM,92,5,1,0);
 fixture();for(i=0;i<15;i++)put(TABLE+i*12+4,0x1234,4);unknown(GP+174,1);
 CHECK(pair(0x908e,0x1049a,0)==DA_RETURNED);CHECK(result.value==1&&result.known==FULL&&calls==0&&read_count(GP+174)==0);
 fixture();CHECK(pair(0x908e,0,0)==DA_RETURNED);CHECK(calls==1);expect_call(0,DA_ROM,92,5,1,0);
 fixture();put(slot+4,0x1049a,4);put(slot+8,0,4);stop_site=0x90dc;CHECK(pair(0x1049a,0,0)==DA_HALT);
 CHECK(machine.boundary_va==0x90dc&&get(slot+4,4)==0x1049a&&calls==0);
 fixture();put(slot+4,0x1049a,4);put(slot+8,0x2000d000,4);stop_site=0x90e0;CHECK(pair(0x1049a,0,0)==DA_HALT);
 CHECK(machine.boundary_va==0x90e0&&get(slot+4,4)==0&&get(slot+8,4)==0x2000d000&&calls==1);
}
static void post_event_and_feedback(void){
 ++groups;fixture();unknown(GP+365,1);CHECK(pair(0x17024,0,0)==DA_RETURNED);CHECK(calls==0);
 fixture();put(GP+364,1,1);CHECK(pair(0x17024,0,0)==DA_RETURNED);CHECK(calls==1&&result.known==0);expect_call(0,DA_ROM,80,7,1,0);
 fixture();CHECK(pair(0x9770,0,0)==DA_RETURNED);expect_call(0,DA_NATIVE,0x9432,2,0,0);
 fixture();CHECK(pair(0x9770,256,0)==DA_RETURNED);expect_call(0,DA_NATIVE,0x9432,250,0,0);
 fixture();stop_site=0x977a;stop_flow=DA_HALT;CHECK(pair(0x9770,256,0)==DA_HALT);CHECK(machine.boundary_va==0x977a);
}
static void internal_failure_and_compatibility(void){
 unsigned i;uint32_t old_log_count,old_calls,old_schedules,old_writes;observation saved[512];da_scalar saved_result;da_flow saved_flow;
 ++groups;fixture();put(GP+364,1,1);stop_site=0x16f80;CHECK(pair(0xb57e,1,0)==DA_HALT);
 CHECK(machine.boundary_va==0x16f80&&calls==1&&get(0x2000bf0c,1)==0&&read_count(GP+180)==0);
 for(i=0;i<2;i++){
  fixture();saved_flow=da_run(&machine,0x170e2,7,&result);saved_result=result;old_log_count=log_count;old_calls=calls;old_schedules=schedules;old_writes=writes;
  memcpy(saved,logbook,sizeof(saved));CHECK(saved_flow==DA_RETURNED&&result.value==0);
  fixture();CHECK(pair(0x170e2,7,0)==saved_flow);CHECK(result.value==saved_result.value&&result.known==saved_result.known);
  CHECK(log_count==old_log_count&&calls==old_calls&&schedules==old_schedules&&writes==old_writes&&memcmp(saved,logbook,sizeof(saved))==0);
 }
}
int main(void){
 readers_and_gate();raw_enable();interval_vectors();special_interval_gate();consumed_masks_and_pointer_granularity();disable_prefix();
 task_masks_and_internal_actions();registration();cancellation_order();post_event_and_feedback();internal_failure_and_compatibility();
 printf("INDEPENDENT_CORE_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);
 return failures?1:0;
}
