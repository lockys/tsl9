#include "ble_lifecycle.h"
#include <stdio.h>
#include <string.h>
#define BASE UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
#define FULL UINT32_MAX
typedef struct {
 bl_machine machine;bl_backend io;uint8_t ram[65536],mask[65536],adv,adv_known;uint16_t mtu,mtu_known;
 unsigned reads,writes,calls;uint32_t read_address[8],read_site[8],task,callsite;
 uint32_t stop_read,unknown_read;da_flow provider_flow;int mutate_second_task;da_scalar last_task;
} fixture;
static fixture f;static unsigned groups,checks,failures;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line=%d %s\n",__LINE__,#x);}}while(0)
static void poke(uint32_t a,uint32_t x,unsigned n){unsigned i;for(i=0;i<n;i++){f.ram[a-BASE+i]=(uint8_t)(x>>(8*i));f.mask[a-BASE+i]=255;}}
static da_flow read_ram(void *p,uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar *out){
 unsigned i;(void)need;CHECK(p==&f);CHECK(f.reads<8);f.read_address[f.reads]=a;f.read_site[f.reads++]=site;out->value=out->known=0;
 if(a<BASE||a-BASE>65536u-n||n>4)return DA_HALT;if(site==f.stop_read)return DA_HALT;
 for(i=0;i<n;i++){out->value|=(uint32_t)f.ram[a-BASE+i]<<(8*i);out->known|=(uint32_t)f.mask[a-BASE+i]<<(8*i);}
 if(site==f.unknown_read)out->known=0;
 if(f.mutate_second_task&&site==0x8780)poke(GP+160,42,1);return DA_RETURNED;
}
static da_flow write_ram(void *p,uint32_t a,uint32_t v,unsigned n,uint32_t known,uint32_t site){
 CHECK(p==&f);(void)a;(void)v;(void)n;(void)known;(void)site;++f.writes;return DA_HALT;
}
static da_flow invoke(void *p,const bl_request *r,da_scalar *out){
 CHECK(p==&f);++f.calls;f.callsite=r->callsite;
 CHECK(r->target==88&&r->callsite==0x87bc&&r->argument_count==3);
 CHECK(r->arguments[0].value==f.task&&r->arguments[1].value==4&&r->arguments[2].value==4800);
 CHECK(r->arguments[1].known==FULL&&r->arguments[2].known==FULL);
 CHECK(r->byte==0&&r->byte_known==0&&r->half==0&&r->half_known==0);f.last_task=r->arguments[0];
 out->value=0x89abcdef;out->known=0x00ff00ff;return f.provider_flow;
}
static void fresh(void){
 bl_storage s;memset(&f,0,sizeof(f));memset(f.mask,255,sizeof(f.mask));f.io.context=&f;f.io.read=read_ram;f.io.write=write_ram;f.io.invoke=invoke;
 poke(GP+158,7,2);poke(GP+162,9,2);poke(GP+156,3,1);poke(GP+160,4,1);
 f.task=3;f.provider_flow=DA_RETURNED;f.adv=0xa5;f.adv_known=0x3f;f.mtu=0x1234;f.mtu_known=0x0fff;
 s.advertise=&f.adv;s.advertise_known=&f.adv_known;s.mtu=&f.mtu;s.mtu_known=&f.mtu_known;bl_init(&f.machine,&f.io,s);
}
static void group(const char *s){++groups;printf("GROUP %s\n",s);}
static void accepted_intervals(void){
 uint32_t i;da_scalar ignored;group("all accepted intervals and modulo16 aliases return without parameter work");
 for(i=12;i<=24;i++){fresh();CHECK(bl_parameters(&f.machine,7,i,0,200,&ignored)==DA_RETURNED);CHECK(f.calls==0&&f.writes==0&&f.reads==1&&f.read_address[0]==GP+158);}
 for(i=0;i<4;i++){static const uint32_t values[]={65548,65560,0xabcd000c,0xffff0018};fresh();CHECK(bl_parameters(&f.machine,7,values[i],0,200,&ignored)==DA_RETURNED);CHECK(f.calls==0&&f.reads==1);}
}
static void rejected_fields(void){
 static const uint32_t bad[]={0,11,25,65535,65547,65561};unsigned i;da_scalar ignored;group("bad intervals and raw32 latency timeout request exactly event4 delay4800");
 for(i=0;i<sizeof(bad)/sizeof(bad[0]);i++){fresh();CHECK(bl_parameters(&f.machine,7,bad[i],0,200,&ignored)==DA_RETURNED);CHECK(f.calls==1&&f.reads==2&&f.writes==0);}
 fresh();CHECK(bl_parameters(&f.machine,7,12,65536,200,&ignored)==DA_RETURNED);CHECK(f.calls==1);
 fresh();CHECK(bl_parameters(&f.machine,7,12,0,65736,&ignored)==DA_RETURNED);CHECK(f.calls==1);
 fresh();CHECK(bl_parameters(&f.machine,7,12,1,200,&ignored)==DA_RETURNED);CHECK(f.calls==1);
 fresh();CHECK(bl_parameters(&f.machine,7,12,0,199,&ignored)==DA_RETURNED);CHECK(f.calls==1);
}
static void handle_selection(void){
 da_scalar ignored;group("raw handle compare duplicate priority FFFE and fresh selected task");fresh();
 CHECK(bl_parameters(&f.machine,0x10007,25,0,200,&ignored)==DA_RETURNED);CHECK(f.calls==0&&f.reads==2);
 fresh();poke(GP+162,7,2);CHECK(bl_parameters(&f.machine,7,25,0,200,&ignored)==DA_RETURNED);CHECK(f.calls==1&&f.reads==2&&f.read_address[1]==GP+156);
 fresh();f.task=42;f.mutate_second_task=1;CHECK(bl_parameters(&f.machine,9,25,0,200,&ignored)==DA_RETURNED);CHECK(f.reads==3&&f.read_address[2]==GP+160&&f.last_task.value==42);
 fresh();poke(GP+158,65534,2);CHECK(bl_parameters(&f.machine,65534,25,0,200,&ignored)==DA_RETURNED);CHECK(f.calls==1&&f.reads==2);
}
static void failures_and_lifetime(void){
 da_scalar ignored;unsigned before;group("HALT and TRANSFER preserve selected prefix and do not touch stack replacement storage");fresh();f.provider_flow=DA_HALT;
 CHECK(bl_parameters(&f.machine,7,25,0,200,&ignored)==DA_HALT);CHECK(f.machine.boundary_va==0x87bc&&f.machine.boundary_address==88&&f.reads==2&&f.calls==1&&f.writes==0);
 CHECK(f.adv==0xa5&&f.adv_known==0x3f&&f.mtu==0x1234&&f.mtu_known==0x0fff);
 fresh();f.provider_flow=DA_TRANSFER;CHECK(bl_parameters(&f.machine,7,25,0,200,&ignored)==DA_TRANSFER);
 before=f.calls+f.reads;CHECK(bl_parameters(&f.machine,9,25,0,200,&ignored)==DA_TRANSFER);CHECK(before==f.calls+f.reads);
 fresh();f.io.invoke=0;CHECK(bl_parameters(&f.machine,7,25,0,200,&ignored)==DA_HALT);CHECK(f.machine.boundary_va==0x87bc&&f.calls==0&&f.writes==0);
}
static void unknown_matching(void){
 da_scalar ignored;group("unknown handle stops at its local comparison without invented slot");fresh();f.unknown_read=0x8778;
 CHECK(bl_parameters(&f.machine,7,25,0,200,&ignored)==DA_HALT);CHECK(f.machine.boundary_va==0x877c&&f.calls==0&&f.reads==1&&f.writes==0);
 fresh();f.stop_read=0x8780;CHECK(bl_parameters(&f.machine,9,25,0,200,&ignored)==DA_HALT);CHECK(f.machine.boundary_va==0x8780&&f.calls==0&&f.reads==2);
}
int main(void){accepted_intervals();rejected_fields();handle_selection();failures_and_lifetime();unknown_matching();printf("INDEPENDENT_PARAMETERS_RESULT groups=%u checks=%u failures=%u original_executed=no hardware=no\n",groups,checks,failures);return failures?1:0;}
