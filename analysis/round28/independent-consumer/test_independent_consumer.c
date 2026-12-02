#include "ble_transport.h"
#include <stdio.h>
#include <string.h>
#define BASE UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
#define FULL UINT32_MAX
typedef struct {uint32_t target,site,args[6],known[6];unsigned n;} logged;
typedef struct {
 bt_machine machine;bt_backend io;uint8_t ram[65536],mask[65536];logged log[32];unsigned calls,reads,writes,queries,slot;
 uint32_t qvalue,qmask,mtu,mtumask,allocation,allocation_mask,submit,submit_mask,message,expected_task,expected_handle;
 uint32_t stop_site,read_unknown_site;da_flow stop_flow;unsigned mutate;int no_copy_effects;
} fixture;
static fixture f;static unsigned groups,checks,failures;
enum {M_ALLOC=1,M_COPY=2,M_QUERY=4,M_SUBMIT=8,M_FREE=16,M_ALLOC_FAIL=32};
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line=%d %s\n",__LINE__,#x);}}while(0)
static uint32_t queue(void){return BT_QUEUE_BASE+f.slot*BT_QUEUE_STRIDE;}
static uint32_t descriptor(void){return BT_DESCRIPTOR_BASE+f.slot*8u;}
static int span(uint32_t a,unsigned n){return a>=BASE&&n<=65536u&&a-BASE<=65536u-n;}
static void poke(uint32_t a,uint32_t x,unsigned n){unsigned i;CHECK(span(a,n));for(i=0;i<n;i++){f.ram[a-BASE+i]=(uint8_t)(x>>(8*i));f.mask[a-BASE+i]=255;}}
static uint32_t peek(uint32_t a,unsigned n){unsigned i;uint32_t x=0;CHECK(span(a,n));for(i=0;i<n;i++)x|=(uint32_t)f.ram[a-BASE+i]<<(8*i);return x;}
static da_flow read_ram(void *p,uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar *out){
 unsigned i;(void)need;CHECK(p==&f);++f.reads;out->value=out->known=0;if(!span(a,n)||n>4)return DA_HALT;
 for(i=0;i<n;i++){out->value|=(uint32_t)f.ram[a-BASE+i]<<(8*i);out->known|=(uint32_t)f.mask[a-BASE+i]<<(8*i);}
 if(site==f.read_unknown_site)out->known=0;if(site==f.stop_site)return f.stop_flow;return DA_RETURNED;
}
static da_flow write_ram(void *p,uint32_t a,uint32_t x,unsigned n,uint32_t known,uint32_t site){
 unsigned i;CHECK(p==&f);++f.writes;if(!span(a,n)||n>4)return DA_HALT;
 if(site==f.stop_site){f.ram[a-BASE]=0xee;f.mask[a-BASE]=255;return f.stop_flow;}
 for(i=0;i<n;i++){f.ram[a-BASE+i]=(uint8_t)(x>>(8*i));f.mask[a-BASE+i]=(uint8_t)(known>>(8*i));}return DA_RETURNED;
}
static da_flow invoke(void *p,const bt_request *r,bt_result *out){
 unsigned i;logged *entry;CHECK(p==&f);CHECK(f.calls<32);entry=&f.log[f.calls++];
 entry->target=r->target;entry->site=r->callsite;entry->n=r->argument_count;CHECK(r->argument_count<=6);
 for(i=0;i<r->argument_count;i++){entry->args[i]=r->arguments[i].value;entry->known[i]=r->arguments[i].known;}
 out->scalar.value=out->scalar.known=0;out->memory_effects=0;
 if(r->target==316){++f.queries;CHECK(r->argument_count==2&&r->arguments[0].value==f.expected_handle&&r->arguments[1].value==BT_QUERY_ADDRESS);
  if(f.mutate&M_QUERY){poke(GP+156,99,1);poke(GP+158,77,2);poke(queue()+2,0,2);poke(GP+42,0x1234,2);}
  out->scalar.value=f.qvalue;out->scalar.known=f.qmask;
 }else if(r->target==184){CHECK(r->argument_count==1&&r->arguments[0].value==f.expected_handle);out->scalar.value=f.mtu;out->scalar.known=f.mtumask;
 }else if(r->target==296){CHECK(r->argument_count==5&&r->arguments[0].value==f.expected_handle&&r->arguments[1].value==27&&r->arguments[3].value==0&&r->arguments[4].value==0);
  if(f.mutate&M_ALLOC){poke(queue()+4,4,2);poke(descriptor()+2,3,2);poke(descriptor()+4,0x2000d020,4);}
  if(f.mutate&M_ALLOC_FAIL)poke(queue(),0,1);
  out->scalar.value=f.allocation;out->scalar.known=f.allocation_mask;
 }else if(r->target==76){
  uint32_t dst=r->arguments[0].value,src=r->arguments[1].value,n=r->arguments[2].value;
  CHECK(r->argument_count==3&&r->memory_effects_required==1);if(f.no_copy_effects)return DA_RETURNED;
  if(!span(dst,n)||!span(src,n))return DA_HALT;
  for(i=0;i<n;i++){f.ram[dst-BASE+i]=f.ram[src-BASE+i];f.mask[dst-BASE+i]=f.mask[src-BASE+i];if(r->callsite==f.stop_site)return f.stop_flow;}
  if(f.mutate&M_COPY){poke(descriptor()+4,0x2000d030,4);poke(GP+42,0x1111,2);}
  out->memory_effects=1;
 }else if(r->target==212){CHECK(r->argument_count==3&&r->arguments[0].value==f.expected_handle&&r->arguments[1].value==descriptor()&&r->arguments[2].value==0);
  if(f.mutate&M_SUBMIT){poke(queue()+4,7,2);poke(descriptor()+2,4,2);}
  out->scalar.value=f.submit;out->scalar.known=f.submit_mask;
 }else if(r->target==300){
  if(r->callsite==0x8988){CHECK(r->argument_count==2&&r->arguments[0].value==descriptor()&&r->arguments[1].value==27);if(f.mutate&M_FREE)poke(queue(),0,1);}
 }else if(r->target==80){CHECK(r->argument_count==2&&r->arguments[0].value==f.expected_task);
 }else if(r->target==88){CHECK(r->argument_count==3&&r->arguments[0].value==f.expected_task&&r->arguments[1].value==2&&r->arguments[2].value==2);
 }else if(r->target==108){out->scalar.value=f.message;out->scalar.known=FULL;
 }else if(r->target==104||r->target==420||r->target==424){
 }else{CHECK(0);return DA_HALT;}
 if(r->callsite==f.stop_site)return f.stop_flow;return DA_RETURNED;
}
static void fresh(void){
 unsigned i;memset(&f,0,sizeof(f));memset(f.mask,255,sizeof(f.mask));f.io.context=&f;f.io.read=read_ram;f.io.write=write_ram;f.io.invoke=invoke;
 f.qvalue=1;f.qmask=FULL;f.mtu=23;f.mtumask=FULL;f.allocation=0x2000d000;f.allocation_mask=FULL;f.submit_mask=FULL;f.stop_flow=DA_HALT;f.expected_task=3;f.expected_handle=7;
 poke(GP+156,3,1);poke(GP+160,4,1);poke(GP+158,7,2);poke(GP+162,7,2);poke(GP+42,0x77,2);
 poke(queue(),41,1);poke(queue()+2,12,2);poke(queue()+4,2,2);poke(descriptor()+2,5,2);
 for(i=0;i<32;i++){f.ram[queue()+6-BASE+i]=(uint8_t)(0x40+i);f.mask[queue()+6-BASE+i]=255;}
 bt_init(&f.machine,&f.io);
}
static void group(const char *s){++groups;printf("GROUP %s\n",s);}
static unsigned count(uint32_t target){unsigned i,n=0;for(i=0;i<f.calls;i++)if(f.log[i].target==target)++n;return n;}
static void event1(void){
 da_scalar out;group("event1 raw remainder saved handle/task and pre-query remaining");fresh();f.mutate=M_QUERY;
 CHECK(bt_events(&f.machine,3,0xcafe0003,&out)==DA_RETURNED);CHECK(out.value==0xcafe0002&&out.known==FULL);
 CHECK(peek(descriptor()+2,2)==10&&peek(queue(),1)==10);CHECK(f.calls==3&&f.log[0].target==316&&f.log[1].target==184&&f.log[2].target==80&&f.log[2].args[1]==2);
 CHECK(peek(GP+156,1)==99&&peek(GP+158,2)==77);
}
static void chunk_edges(void){
 static const uint32_t mtu[]={0,1,2,3,4,23,65539};static const uint32_t chunk[]={6,6,6,0,1,6,0};unsigned i;da_scalar out;
 group("signed16 remaining and wrapped low16 MTU limits");
 for(i=0;i<sizeof(mtu)/sizeof(mtu[0]);i++){fresh();poke(queue()+2,6,2);poke(queue()+4,0,2);f.mtu=mtu[i];CHECK(bt_events(&f.machine,3,1,&out)==DA_RETURNED);CHECK(peek(descriptor()+2,2)==chunk[i]&&peek(queue(),1)==10&&out.value==0);}
 fresh();poke(queue()+2,0,2);poke(queue()+4,1,2);CHECK(bt_events(&f.machine,3,1,&out)==DA_RETURNED);CHECK(peek(queue()+2,2)==0&&peek(queue()+4,2)==1&&peek(queue(),1)==41&&count(184)==0);
 fresh();poke(queue()+2,0x8000,2);poke(queue()+4,0,2);CHECK(bt_events(&f.machine,3,1,&out)==DA_RETURNED);CHECK(count(184)==0);
 fresh();poke(queue()+2,0,2);poke(queue()+4,0x8001,2);CHECK(bt_events(&f.machine,3,1,&out)==DA_RETURNED);CHECK(peek(descriptor()+2,2)==20);
}
static void successful_event2(void){
 da_scalar out;group("event2 live cursor/chunk and fixed descriptor submit with post-submit progress");fresh();f.mutate=M_ALLOC|M_COPY|M_QUERY|M_SUBMIT;f.qvalue=3;
 CHECK(bt_events(&f.machine,3,0xbeef0006,&out)==DA_RETURNED);CHECK(out.value==0xbeef0004&&out.known==FULL);
 CHECK(f.calls==5&&f.log[0].target==296&&f.log[1].target==76&&f.log[2].target==316&&f.log[3].target==212&&f.log[4].target==80);
 CHECK(f.log[0].args[2]==5&&f.log[1].args[0]==0x2000d000&&f.log[1].args[1]==queue()+10&&f.log[1].args[2]==3);
 CHECK(peek(descriptor()+4,4)==0x2000d030&&peek(descriptor(),2)==0x1234&&peek(queue()+4,2)==11);
 CHECK(peek(0x2000d000,1)==0x44&&peek(queue(),1)==41&&f.log[4].args[1]==1);
}
static void retries(void){
 da_scalar out;group("allocation failure and post-cleanup retry use fresh wrapped bytes");fresh();f.allocation=0;f.mutate=M_ALLOC_FAIL;
 CHECK(bt_events(&f.machine,3,2,&out)==DA_RETURNED);CHECK(peek(descriptor()+4,4)==0&&peek(queue(),1)==255&&count(300)==0&&count(88)==1&&count(76)==0);
 fresh();f.qvalue=2;f.mutate=M_FREE;CHECK(bt_events(&f.machine,3,2,&out)==DA_RETURNED);CHECK(peek(queue(),1)==255&&count(300)==1&&count(212)==0&&count(88)==1&&peek(queue()+4,2)==2);
 fresh();f.submit=17;f.mutate=M_FREE;CHECK(bt_events(&f.machine,3,2,&out)==DA_RETURNED);CHECK(count(212)==1&&count(300)==1&&count(88)==1&&peek(queue(),1)==255);
 fresh();poke(queue(),0,1);poke(descriptor()+4,0x12345678,4);CHECK(bt_events(&f.machine,3,2,&out)==DA_RETURNED);CHECK(f.calls==0&&peek(queue()+2,2)==0&&peek(descriptor()+4,4)==0x12345678&&peek(queue()+4,2)==2);
}
static void event_priority(void){
 da_scalar out;group("message and event8 precede task match and lower event bits");fresh();f.message=0;CHECK(bt_events(&f.machine,0x100003,0xa000800f,&out)==DA_RETURNED);
 CHECK(out.value==0xa000000f&&f.calls==1&&f.log[0].target==108&&f.log[0].args[0]==0x100003&&f.reads==0);
 fresh();CHECK(bt_events(&f.machine,0x100003,0x8000000f,&out)==DA_RETURNED);CHECK(out.value==0x80000007&&f.calls==1&&f.log[0].target==420&&f.log[0].args[0]==0x100003&&f.log[0].args[1]==0&&f.log[0].args[2]==0x19a78&&f.reads==0);
 fresh();CHECK(bt_events(&f.machine,0x103,7,&out)==DA_RETURNED);CHECK(out.value==0&&out.known==FULL&&f.calls==0);
 fresh();poke(GP+160,3,1);CHECK(bt_events(&f.machine,3,7,&out)==DA_RETURNED);CHECK(out.value==6&&count(296)==0&&peek(descriptor()+2,2)==10);
}
static void partial_and_unknown(void){
 da_scalar out;unsigned before;group("partial provider prefix and undecidable scalars halt or transfer without suffix");fresh();f.stop_site=0x88f8;
 CHECK(bt_events(&f.machine,3,1,&out)==DA_HALT);CHECK(peek(descriptor()+2,1)==0xee&&peek(queue(),1)==41&&count(80)==0&&out.known==0);
 fresh();f.stop_site=0x896a;f.stop_flow=DA_TRANSFER;CHECK(bt_events(&f.machine,3,2,&out)==DA_TRANSFER);
 CHECK(peek(descriptor()+4,4)==0x2000d000&&peek(0x2000d000,1)==0x42&&count(316)==0&&count(300)==0);
 before=f.calls+f.reads+f.writes;CHECK(bt_events(&f.machine,3,1,&out)==DA_TRANSFER);CHECK(before==f.calls+f.reads+f.writes);
 fresh();f.no_copy_effects=1;CHECK(bt_events(&f.machine,3,2,&out)==DA_HALT);CHECK(count(316)==0&&peek(descriptor()+4,4)==0x2000d000);
 fresh();f.qmask=0;CHECK(bt_events(&f.machine,3,1,&out)==DA_HALT);CHECK(count(184)==0&&peek(queue(),1)==41);
 fresh();f.read_unknown_site=0x885e;CHECK(bt_events(&f.machine,3,1,&out)==DA_RETURNED);
 CHECK(f.calls==3&&f.log[0].known[0]==0xffff0000&&f.log[1].known[0]==0xffff0000&&out.known==FULL);
 fresh();f.io.invoke=0;CHECK(bt_events(&f.machine,3,1,&out)==DA_HALT);CHECK(f.machine.boundary_va==0x8890&&f.machine.boundary_address==316&&f.calls==0&&out.known==0);
}
static void message_and_config(void){
 da_scalar out;group("message cleanup and event4 have explicit fixed operands");fresh();f.message=0x2000d100;poke(f.message,176,1);poke(f.message+4,27,1);
 CHECK(bt_events(&f.machine,3,0x8001,&out)==DA_RETURNED);CHECK(out.value==1&&f.calls==3&&f.log[1].target==300&&f.log[1].args[0]==f.message+8&&f.log[1].args[1]==27&&f.log[2].target==104&&f.log[2].args[0]==f.message);
 fresh();CHECK(bt_events(&f.machine,3,0x12340004,&out)==DA_RETURNED);CHECK(out.value==0x12340000&&f.calls==1&&f.log[0].target==424&&f.log[0].n==6);
 CHECK(f.log[0].args[0]==7&&f.log[0].args[1]==12&&f.log[0].args[2]==24&&f.log[0].args[3]==0&&f.log[0].args[4]==200&&f.log[0].args[5]==3);
}
static void slot_and_handle(void){
 da_scalar out;group("slot1 uses its own metadata and consumer does not inherit the builder FFFE gate");fresh();f.slot=1;f.expected_task=4;
 poke(queue(),17,1);poke(queue()+2,9,2);poke(queue()+4,0,2);CHECK(bt_events(&f.machine,4,0x101,&out)==DA_RETURNED);
 CHECK(out.value==0x100&&peek(descriptor()+2,2)==9&&peek(queue(),1)==10&&peek(BT_QUEUE_BASE+2,2)==12);
 fresh();f.expected_handle=65534;poke(GP+158,65534,2);CHECK(bt_events(&f.machine,3,1,&out)==DA_RETURNED);CHECK(count(316)==1&&count(184)==1&&count(80)==1);
}
static void unknown_prefix_and_masks(void){
 da_scalar out;unsigned i;group("unknown allocation result is stored before branch; consumed scalar masks stay precise");fresh();f.allocation_mask=0;
 CHECK(bt_events(&f.machine,3,2,&out)==DA_HALT);for(i=0;i<4;i++)CHECK(f.mask[descriptor()+4-BASE+i]==0);
 CHECK(count(76)==0&&count(300)==0&&count(316)==0&&out.known==0);
 fresh();f.qvalue=3;f.qmask=1;CHECK(bt_events(&f.machine,3,2,&out)==DA_RETURNED);CHECK(count(212)==1&&peek(queue()+4,2)==7);
 fresh();f.mtumask=65535;CHECK(bt_events(&f.machine,3,1,&out)==DA_RETURNED);CHECK(peek(descriptor()+2,2)==10);
 fresh();f.submit_mask=0;CHECK(bt_events(&f.machine,3,2,&out)==DA_HALT);CHECK(count(212)==1&&count(300)==0&&count(80)==0&&peek(descriptor(),2)==0x77&&peek(queue()+4,2)==2);
 fresh();f.read_unknown_site=0x892a;CHECK(bt_events(&f.machine,3,2,&out)==DA_HALT);CHECK(f.machine.boundary_va==0x892e&&f.machine.needed_mask==255&&f.calls==0);
}
int main(void){event1();chunk_edges();successful_event2();retries();event_priority();partial_and_unknown();message_and_config();slot_and_handle();unknown_prefix_and_masks();printf("INDEPENDENT_CONSUMER_RESULT groups=%u checks=%u failures=%u original_executed=no hardware=no\n",groups,checks,failures);return failures?1:0;}
