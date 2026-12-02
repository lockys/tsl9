/* Independent instruction-derived state/85C0/13C22 tests; synthetic values. */
#include "ble_lifecycle.h"
#include <stdio.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define SIZE 65536u
#define FULL UINT32_MAX
typedef struct {uint32_t address,value,known,site;unsigned width;} write_record;
typedef struct {
 bl_machine machine;bl_backend io;bt_source source;bl_storage storage;
 uint8_t ram[SIZE],known[SIZE],event[16],eventknown[16],other[16];
 uint8_t flag,flagknown;uint16_t half,halfknown;
 write_record log[16];unsigned reads,writes,calls,posts,mtus,flags,terminates,slot;
 uint32_t expected_handle,expected_task,expected_flag,call_fail,write_fail,read_fail_site;
 unsigned mutate_post,free_after_mtu,mutate_release,mutate_view;
 da_flow failure;da_scalar flag_out,terminate_out;
} fixture;
static fixture f;static unsigned groups,checks,failures;
#define CHECK(x) do{++checks;if(!(x)){++failures;if(failures<=16)printf("FAIL line %u\n",(unsigned)__LINE__);}}while(0)
static uint32_t mask(unsigned width){return width==4?FULL:(UINT32_C(1)<<(8*width))-1;}
static void put(uint32_t address,uint32_t value,unsigned width,uint32_t known){
 unsigned i;CHECK(address>=RAM&&address-RAM<=SIZE-width);
 for(i=0;i<width;i++){f.ram[address-RAM+i]=(uint8_t)(value>>(8*i));f.known[address-RAM+i]=(uint8_t)(known>>(8*i));}
}
static unsigned get16(uint32_t a){return f.ram[a-RAM]|((unsigned)f.ram[a-RAM+1]<<8);}
static void event16(unsigned off,unsigned value){f.event[off]=(uint8_t)value;f.event[off+1]=(uint8_t)(value>>8);}
static da_flow read_memory(void *p,uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar *out){
 unsigned i;(void)p;(void)need;++f.reads;out->value=out->known=0;
 if(site==f.read_fail_site)return f.failure;
 if(a<RAM||n>4||a-RAM>SIZE-n)return DA_HALT;
 for(i=0;i<n;i++){out->value|=(uint32_t)f.ram[a-RAM+i]<<(8*i);out->known|=(uint32_t)f.known[a-RAM+i]<<(8*i);}
 return DA_RETURNED;
}
static da_flow write_memory(void *p,uint32_t a,uint32_t value,unsigned n,uint32_t known,uint32_t site){
 unsigned j=f.writes++;(void)p;CHECK(j<16);
 if(j<16){f.log[j].address=a;f.log[j].value=value&mask(n);f.log[j].known=known&mask(n);f.log[j].width=n;f.log[j].site=site;}
 if(f.write_fail&&f.writes==f.write_fail)return f.failure;
 if(a<RAM||n>4||a-RAM>SIZE-n)return DA_HALT;put(a,value,n,known);return DA_RETURNED;
}
static da_flow invoke(void *p,const bl_request *r,da_scalar *out){
 uint32_t task=UINT32_C(0x2000409c)+4*f.slot;(void)p;++f.calls;out->value=out->known=0;
 if(f.call_fail&&f.calls==f.call_fail)return f.failure;
 if(r->target==80){
  ++f.posts;CHECK(r->callsite==0x8aaa&&r->argument_count==2);
  CHECK(r->arguments[0].value==f.expected_task&&r->arguments[0].known==FULL&&r->arguments[1].value==4&&r->arguments[1].known==FULL);
  CHECK(get16(task+2)==f.expected_handle);CHECK(r->byte==0&&r->half==0);
  if(f.mutate_post){put(task,9,1,255);put(task+2,0x4455,2,65535);f.expected_task=9;f.expected_handle=0x4455;}
  out->value=0x80;out->known=255;return DA_RETURNED;
 }
 if(r->target==216){
  ++f.mtus;CHECK(r->callsite==0x8ac2&&r->argument_count==3);
  CHECK(r->arguments[0].value==f.expected_handle&&r->arguments[0].known==FULL);
  CHECK(r->arguments[1].value==0&&r->arguments[1].known==0);
  CHECK(r->arguments[2].value==f.expected_task&&r->arguments[2].known==FULL);
  CHECK(r->half==&f.half&&r->half_known==&f.halfknown&&*r->half==247&&*r->half_known==65535);
  CHECK(r->byte==0&&r->byte_known==0);
  if(f.free_after_mtu==1){put(UINT32_C(0x2000409e),0xfffe,2,65535);f.known[0x40a2]=f.known[0x40a3]=0;}
  if(f.free_after_mtu==2)put(UINT32_C(0x200040a2),0xfffe,2,65535);
  out->value=0x216;out->known=0xffff;return DA_RETURNED;
 }
 if(r->target==372){
  ++f.flags;CHECK(r->callsite==0x85da&&r->argument_count==3);
  CHECK(r->arguments[0].value==773&&r->arguments[0].known==FULL&&r->arguments[1].value==1&&r->arguments[1].known==FULL);
  CHECK(r->arguments[2].value==0&&r->arguments[2].known==0);
  CHECK(r->byte==&f.flag&&r->byte_known==&f.flagknown&&*r->byte==f.expected_flag&&*r->byte_known==255);
  CHECK(r->half==0&&r->half_known==0);
  if(f.mutate_release)event16(4,0x3344);
  if(f.mutate_view){f.source.data=f.other;f.source.known=f.other;f.source.available=0;}
  out->value=f.flag_out.value;out->known=f.flag_out.known;return DA_RETURNED;
 }
 CHECK(r->target==380&&r->callsite==0x8a82&&r->argument_count==1);++f.terminates;
 CHECK(r->arguments[0].value==f.expected_handle&&r->arguments[0].known==FULL&&r->half==0&&r->byte==0);
 out->value=f.terminate_out.value;out->known=f.terminate_out.known;return DA_RETURNED;
}
static void init(void){
 memset(&f,0,sizeof(f));memset(f.known,255,sizeof(f.known));memset(f.eventknown,255,sizeof(f.eventknown));
 f.flag=0x55;f.flagknown=0;f.half=0xbeef;f.halfknown=0;f.failure=DA_HALT;
 f.expected_handle=0x2233;f.expected_task=5;f.expected_flag=0;
 f.flag_out.value=0x372ab;f.flag_out.known=0x0fffffff;f.terminate_out.value=0x380ab;f.terminate_out.known=0x00ffffff;
 f.io.context=&f;f.io.read=read_memory;f.io.write=write_memory;f.io.invoke=invoke;
 f.storage.advertise=&f.flag;f.storage.advertise_known=&f.flagknown;f.storage.mtu=&f.half;f.storage.mtu_known=&f.halfknown;
 f.source.kind=BT_BORROWED;f.source.data=f.event;f.source.known=f.eventknown;f.source.available=16;
 f.event[2]=5;event16(10,0x2233);event16(4,0x2233);
 put(UINT32_C(0x2000409c),5,1,255);put(UINT32_C(0x200040a0),7,1,255);
 put(UINT32_C(0x2000409e),0xfffe,2,65535);put(UINT32_C(0x200040a2),0x7788,2,65535);
 put(UINT32_C(0x2000c792),0x2233,2,65535);put(UINT32_C(0x2000c796),0x3344,2,65535);
 put(UINT32_C(0x2000c794),1,1,255);put(UINT32_C(0x2000c795),1,1,255);put(UINT32_C(0x2000c798),1,1,255);put(UINT32_C(0x2000c799),1,1,255);
 bl_init(&f.machine,&f.io,f.storage);
}
static void release_fixture(void){init();f.event[2]=6;f.expected_flag=1;put(UINT32_C(0x2000409e),0x2233,2,65535);}
static void raw_gates(void){
 static const uint32_t states[]={0,1,5,0x10004,FULL};da_scalar out;unsigned i;++groups;
 for(i=0;i<sizeof(states)/sizeof(states[0]);i++){init();f.source.data=f.source.known=0;f.source.available=0;CHECK(bl_state(&f.machine,states[i],&f.source,&out)==DA_RETURNED&&out.value==states[i]&&out.known==FULL&&f.reads==0&&f.writes==0&&f.calls==0);}
 init();f.event[2]=6;f.source.available=3;CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED&&out.value==4&&f.reads==0&&f.calls==0);
 init();f.source.available=3;CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_RETURNED&&out.value==2&&f.reads==0&&f.calls==0);
 init();f.source.available=11;CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_HALT&&f.machine.boundary_va==0x8a6a&&f.reads==1&&f.calls==0&&f.writes==0);
 release_fixture();f.source.available=5;CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_HALT&&f.machine.boundary_va==0x8af4&&f.reads==0&&f.writes==0);
}
static void typed_flag_helper(void){
 da_scalar out;init();++groups;f.expected_flag=0xa5;
 CHECK(bl_advertise(&f.machine,UINT32_C(0x123456a5),&out)==DA_RETURNED);
 CHECK(f.flag==0xa5&&f.flagknown==255&&f.calls==1&&f.flags==1&&f.writes==0&&f.reads==0);
 CHECK(out.value==f.flag_out.value&&out.known==f.flag_out.known);
 CHECK(f.machine.last_request.byte==&f.flag&&f.machine.last_request.byte_known==&f.flagknown);
}
static void assignment_paths(void){
 da_scalar out;init();++groups;CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED);
 CHECK(f.writes==1&&f.calls==3&&f.posts==1&&f.mtus==1&&f.flags==1&&f.terminates==0);
 CHECK(f.log[0].site==0x8a9e&&f.log[0].address==UINT32_C(0x2000409e)&&f.log[0].width==2&&f.log[0].value==0x2233);
 CHECK(f.half==247&&f.halfknown==65535&&f.flag==0&&out.value==f.flag_out.value&&out.known==f.flag_out.known);
 init();f.slot=1;f.expected_task=7;put(UINT32_C(0x2000409e),0x7788,2,65535);put(UINT32_C(0x200040a2),0xfffe,2,65535);
 CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED&&get16(UINT32_C(0x200040a2))==0x2233&&f.posts==1&&f.flags==1);
 init();put(UINT32_C(0x2000409e),0x6677,2,65535);
 CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED&&f.terminates==1&&f.writes==0&&f.posts==0&&f.mtus==0&&f.flags==0);
 CHECK(out.value==f.terminate_out.value&&out.known==f.terminate_out.known);
 init();event16(10,0xfffe);f.expected_handle=0xfffe;f.expected_flag=1;
 CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED&&f.posts==1&&f.mtus==1&&f.flags==1);
}
static void assignment_live_reads(void){
 da_scalar out;init();++groups;f.mutate_post=1;
 CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED&&f.expected_task==9&&f.expected_handle==0x4455&&f.mtus==1);
 init();f.free_after_mtu=1;f.expected_flag=1;
 CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED&&f.flags==1); /* unknown slot1 is gated off */
 init();f.free_after_mtu=2;f.expected_flag=1;
 CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_RETURNED&&f.flags==1);
}
static void release_live_source_and_cleanup(void){
 da_scalar out;release_fixture();++groups;f.mutate_release=1;f.mutate_view=1;
 CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_RETURNED&&f.calls==1&&f.writes==4);
 CHECK(out.value==0x3344&&out.known==FULL&&get16(UINT32_C(0x2000409e))==0xfffe);
 CHECK(get16(UINT32_C(0x2000c792))==0x2233&&get16(UINT32_C(0x2000c796))==0xfffe&&f.ram[0xc798]==0&&f.ram[0xc799]==0);
 CHECK(f.log[1].site==0x13ca6&&f.log[1].address==UINT32_C(0x2000c796)&&f.log[2].site==0x13c6c&&f.log[3].site==0x13c90);
 release_fixture();put(UINT32_C(0x2000409e),0x7788,2,65535);put(UINT32_C(0x200040a2),0x2233,2,65535);
 CHECK(bl_state(&f.machine,3,&f.source,&out)==DA_RETURNED&&get16(UINT32_C(0x200040a2))==0xfffe&&out.value==0x2233);
 release_fixture();event16(4,0x5566);CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_RETURNED&&out.value==2&&f.writes==0&&f.calls==0);
 release_fixture();event16(4,0xfffe);put(UINT32_C(0x2000409e),0xfffe,2,65535);
 CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_RETURNED&&f.calls==1&&f.writes==1&&out.value==0xfffe);
}
static void registration_modes(void){
 da_scalar out;init();++groups;CHECK(bl_registration(&f.machine,0x2233,0,&out)==DA_RETURNED&&f.writes==3&&f.calls==0&&out.value==0x2233&&out.known==FULL);
 CHECK(f.log[0].site==0x13ca6&&f.log[0].width==2&&f.log[0].value==0xfffe&&f.log[1].site==0x13c6c&&f.log[2].site==0x13c90);
 init();CHECK(bl_registration(&f.machine,0x2233,1,&out)==DA_RETURNED&&f.writes==2&&f.log[0].site==0x13c8c&&f.log[0].value==1&&f.log[1].site==0x13c90);
 init();put(UINT32_C(0x2000c796),0xfffe,2,65535);
 CHECK(bl_registration(&f.machine,UINT32_C(0x12345566),2,&out)==DA_RETURNED&&f.writes==3&&f.log[0].site==0x13c68&&get16(UINT32_C(0x2000c796))==0x5566&&out.value==UINT32_C(0x12345566));
 init();CHECK(bl_registration(&f.machine,0x5566,2,&out)==DA_RETURNED&&f.writes==0&&out.value==0x5566);
 init();CHECK(bl_registration(&f.machine,UINT32_C(0x12342233),255,&out)==DA_RETURNED&&f.writes==0&&out.value==UINT32_C(0x12342233));
 init();CHECK(bl_registration(&f.machine,0x2233,UINT32_C(0x10001),&out)==DA_RETURNED&&f.writes==3&&f.log[0].site==0x13ca6);
 init();CHECK(bl_registration(&f.machine,0x2233,UINT32_C(0x10002),&out)==DA_RETURNED&&f.writes==3&&f.log[0].site==0x13ca6);
 init();f.known[0xc796]=f.known[0xc797]=0;CHECK(bl_registration(&f.machine,0x2233,255,&out)==DA_RETURNED&&f.writes==3);
}
static void release_source_aliases(void){
 da_scalar out;release_fixture();++groups;f.source.kind=BT_MAPPED;f.source.address=UINT32_C(0x2000c78e);put(f.source.address+2,6,1,255);
 CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_RETURNED&&f.calls==1&&f.writes==4);
 CHECK(out.value==0x2233&&get16(f.source.address+4)==0xfffe); /* returned register predates helper stores */
 release_fixture();f.source.data=f.ram+0x409a;f.source.known=f.known+0x409a;f.source.available=6;put(UINT32_C(0x2000409c),6,1,255);
 CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_RETURNED&&f.calls==1&&f.writes==1);
 CHECK(out.value==0xfffe&&get16(UINT32_C(0x2000c792))==0x2233); /* Runtime clear itself changes the second source load */
}
static void mapped_source_and_prefixes(void){
 da_scalar out;unsigned i,mode,k;uint8_t saved[8];++groups;
 release_fixture();f.source.kind=BT_MAPPED;f.source.address=RAM+0x6000;for(i=0;i<16;i++)put(f.source.address+i,f.event[i],1,255);f.read_fail_site=0x8b1c;
 CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_HALT&&f.machine.boundary_va==0x8b1c&&f.machine.boundary_address==f.source.address+4&&f.calls==1&&f.writes==1);
 CHECK(get16(UINT32_C(0x2000409e))==0xfffe&&get16(UINT32_C(0x2000c792))==0x2233);
 for(mode=0;mode<2;mode++)for(k=1;k<=3;k++){
  init();f.call_fail=k;f.failure=mode?DA_TRANSFER:DA_HALT;
  CHECK(bl_state(&f.machine,4,&f.source,&out)==f.failure&&f.calls==k&&f.writes==1&&get16(UINT32_C(0x2000409e))==0x2233);
  CHECK(f.machine.boundary_va==(k==1?0x8aaau:k==2?0x8ac2u:0x85dau));
  CHECK(f.half==(k==1?0xbeefu:247u));
  if(mode){unsigned calls=f.calls;CHECK(bl_state(&f.machine,4,&f.source,&out)==DA_TRANSFER&&f.calls==calls);}
 }
 for(mode=0;mode<2;mode++)for(k=1;k<=4;k++){
  release_fixture();f.write_fail=k;f.failure=mode?DA_TRANSFER:DA_HALT;
  CHECK(bl_state(&f.machine,2,&f.source,&out)==f.failure&&f.writes==k&&f.calls==(k==1?0u:1u));
  CHECK(f.machine.boundary_va==f.log[k-1].site&&f.machine.boundary_address==f.log[k-1].address);
  CHECK(get16(UINT32_C(0x2000409e))==(k==1?0x2233u:0xfffeu));
  CHECK(get16(UINT32_C(0x2000c792))==(k<=2?0x2233u:0xfffeu));
  CHECK(f.ram[0xc794]==(k<=3?1:0)&&f.ram[0xc795]==1);
  if(mode){memcpy(saved,f.ram+0xc792,8);CHECK(bl_state(&f.machine,2,&f.source,&out)==DA_TRANSFER&&f.writes==k);CHECK(memcmp(saved,f.ram+0xc792,8)==0);}
 }
}
int main(void){
 raw_gates();typed_flag_helper();assignment_paths();assignment_live_reads();release_live_source_and_cleanup();registration_modes();release_source_aliases();mapped_source_and_prefixes();
 printf("INDEPENDENT_STATE_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;
}
