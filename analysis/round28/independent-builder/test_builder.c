/* Independent 8CFA instruction-derived tests. All RAM and bytes are synthetic. */
#include "ble_transport.h"
#include <stdio.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define SIZE 65536u
#define FULL UINT32_MAX
typedef struct {uint32_t address,value,known,site;unsigned width;} store_record;
typedef struct {
 bt_machine machine;bt_backend io;bt_source source;uint8_t ram[SIZE],known[SIZE],bytes[2048],byteknown[2048],other[8];
 store_record stores[4096];unsigned reads,writes,calls,queries,posts;
 uint32_t handle,command,length,read_fail_address,write_fail,call_fail,query_sites[2],expected_task;
 da_flow failure;da_scalar queries_out[2],post_out;
 unsigned mutate_view,mutate_slot,mutate_source,mutate_task;
} fixture;
static fixture f;
static unsigned groups,checks,failures;
#define CHECK(x) do{++checks;if(!(x)){++failures;if(failures<=16)printf("FAIL line %u\n",(unsigned)__LINE__);}}while(0)
static uint32_t widthmask(unsigned width){return width==4?FULL:(UINT32_C(1)<<(8*width))-1;}
static void put(uint32_t address,uint32_t value,unsigned width,uint32_t known){
 unsigned i;CHECK(address>=RAM&&address-RAM<=SIZE-width);
 for(i=0;i<width;i++){f.ram[address-RAM+i]=(uint8_t)(value>>(i*8));f.known[address-RAM+i]=(uint8_t)(known>>(i*8));}
}
static da_flow read_memory(void *context,uint32_t address,unsigned width,uint32_t needed,uint32_t site,da_scalar *out){
 unsigned i;(void)context;(void)needed;(void)site;++f.reads;out->value=out->known=0;
 if(address==f.read_fail_address)return f.failure;
 if(address<RAM||width>4||address-RAM>SIZE-width)return DA_HALT;
 for(i=0;i<width;i++){out->value|=(uint32_t)f.ram[address-RAM+i]<<(8*i);out->known|=(uint32_t)f.known[address-RAM+i]<<(8*i);}
 return DA_RETURNED;
}
static da_flow write_memory(void *context,uint32_t address,uint32_t value,unsigned width,uint32_t known,uint32_t site){
 unsigned n=f.writes++;(void)context;CHECK(n<4096);
 if(n<4096){f.stores[n].address=address;f.stores[n].value=value&widthmask(width);f.stores[n].known=known&widthmask(width);f.stores[n].width=width;f.stores[n].site=site;}
 if(f.write_fail&&f.writes==f.write_fail)return f.failure;
 if(address<RAM||width>4||address-RAM>SIZE-width)return DA_HALT;
 put(address,value,width,known);
 if(f.mutate_task&&site==0x8dda)put(UINT32_C(0x2000409c),9,1,255);
 return DA_RETURNED;
}
static da_flow invoke(void *context,const bt_request *request,bt_result *out){
 unsigned n;(void)context;++f.calls;out->scalar.value=out->scalar.known=0;out->memory_effects=0;
 CHECK(request->argument_count==2&&request->memory_effects_required==0);
 CHECK(request->arguments[0].known==FULL&&request->arguments[1].known==FULL);
 if(f.call_fail&&f.calls==f.call_fail)return f.failure;
 if(request->target==316){
  n=f.queries++;CHECK(n<2);CHECK(n<2&&request->callsite==f.query_sites[n]);
  CHECK(request->arguments[0].value==f.handle&&request->arguments[1].value==BT_QUERY_ADDRESS);
  if(f.mutate_slot&&n==0)put(UINT32_C(0x200040a2),f.handle,2,65535);
  if(f.mutate_source)f.bytes[0]=0x73;
  if(f.mutate_view){f.source.data=f.other;f.source.available=1;f.command=0xe7;f.length=1;}
  if(n<2)out->scalar=f.queries_out[n];return DA_RETURNED;
 }
 CHECK(request->target==80&&request->callsite==0x8df4);++f.posts;
 CHECK(request->arguments[1].value==1);
 CHECK(request->arguments[0].value==(f.mutate_task?9u:f.expected_task));
 out->scalar=f.post_out;return DA_RETURNED;
}
static void init(void){
 unsigned i;memset(&f,0,sizeof(f));memset(f.known,255,sizeof(f.known));memset(f.byteknown,255,sizeof(f.byteknown));
 f.handle=0x2233;f.command=0xa0;f.length=3;f.failure=DA_HALT;
 f.query_sites[0]=0x8d32;f.query_sites[1]=0x8d58;f.expected_task=5;
 f.queries_out[0].value=f.queries_out[1].value=1;f.queries_out[0].known=f.queries_out[1].known=FULL;
 f.post_out.value=UINT32_C(0xcafebabe);f.post_out.known=UINT32_C(0x0fffffff);
 f.io.context=&f;f.io.read=read_memory;f.io.write=write_memory;f.io.invoke=invoke;
 f.source.kind=BT_BORROWED;f.source.data=f.bytes;f.source.known=f.byteknown;f.source.available=2048;
 for(i=0;i<2048;i++)f.bytes[i]=(uint8_t)(0x11*(i+1));for(i=0;i<8;i++)f.other[i]=(uint8_t)(0xe0+i);
 put(UINT32_C(0x2000409e),f.handle,2,65535);put(UINT32_C(0x200040a2),0xfffe,2,65535);
 put(UINT32_C(0x2000409c),5,1,255);put(UINT32_C(0x200040a0),7,1,255);
 bt_init(&f.machine,&f.io);
}
static da_flow run(da_scalar *out){return bt_build(&f.machine,f.handle,f.command,&f.source,f.length,out);}
static void basic_order(void){
 static const unsigned widths[10]={2,1,1,1,1,1,1,1,2,2};
 static const uint32_t sites[10]={0x8d90,0x8d94,0x8d9e,0x8da4,0x8e06,0x8e06,0x8e06,0x8dba,0x8dd6,0x8dda};
 static const unsigned offsets[10]={6,10,9,8,11,12,13,14,2,4};
 static const unsigned values[10]={0x7f55,3,0,0xa0,0x11,0x22,0x33,9,9,0};
 da_scalar out;unsigned i;init();++groups;CHECK(run(&out)==DA_RETURNED);
 CHECK(f.queries==1&&f.posts==1&&f.calls==2&&f.machine.calls==2&&f.writes==10&&f.machine.writes==10&&f.machine.commits==1);
 CHECK(out.value==f.post_out.value&&out.known==f.post_out.known);
 for(i=0;i<10;i++){CHECK(f.stores[i].site==sites[i]&&f.stores[i].width==widths[i]);CHECK(f.stores[i].address==BT_QUEUE_BASE+offsets[i]);CHECK(f.stores[i].value==values[i]);CHECK(f.stores[i].known==widthmask(widths[i]));}
}
static void raw_inputs_and_gates(void){
 da_scalar out;init();++groups;f.length=1040;f.source.data=f.source.known=0;f.source.available=0;
 CHECK(run(&out)==DA_RETURNED&&f.reads==0&&f.writes==0&&f.calls==0&&out.value==f.handle&&out.known==FULL);
 init();f.length=UINT32_MAX;CHECK(run(&out)==DA_RETURNED&&f.reads==0&&f.calls==0);
 init();f.handle=0x12233;CHECK(run(&out)==DA_RETURNED&&f.queries==0&&f.writes==0&&f.reads==2&&out.value==0x12233&&out.known==FULL);
 init();f.length=0;f.source.data=f.source.known=0;f.source.available=0;CHECK(run(&out)==DA_RETURNED&&f.writes==7&&f.calls==2&&f.machine.commits==1);
 CHECK(f.ram[BT_QUEUE_BASE-RAM+11]==0xa0);
 init();f.command=UINT32_C(0xfedcbaa0);CHECK(run(&out)==DA_RETURNED);CHECK(f.ram[BT_QUEUE_BASE-RAM+8]==0xa0&&f.ram[BT_QUEUE_BASE-RAM+14]==9);
}
static void queries_and_scalars(void){
 da_scalar out;init();++groups;f.queries_out[0].value=0x10001;
 CHECK(run(&out)==DA_RETURNED&&f.queries==1&&f.posts==0&&f.writes==0&&out.value==0x10001&&out.known==FULL);
 init();put(UINT32_C(0x200040a2),f.handle,2,65535);f.queries_out[0].value=0;f.queries_out[1].value=0x101;
 CHECK(run(&out)==DA_RETURNED&&f.queries==2&&f.writes==0&&out.value==0x101);
 init();f.mutate_slot=1;f.expected_task=7;f.queries_out[0].value=0;CHECK(run(&out)==DA_RETURNED&&f.queries==2&&f.posts==1);
 CHECK(f.stores[0].address==BT_QUEUE_BASE+BT_QUEUE_STRIDE+6);
 init();put(UINT32_C(0x200040a2),f.handle,2,65535);CHECK(run(&out)==DA_RETURNED&&f.queries==1&&f.posts==1);
 init();put(UINT32_C(0x2000409e),0x3344,2,65535);put(UINT32_C(0x200040a2),f.handle,2,65535);f.query_sites[0]=0x8d58;f.expected_task=7;
 CHECK(run(&out)==DA_RETURNED&&f.queries==1&&f.posts==1&&f.stores[0].address==BT_QUEUE_BASE+BT_QUEUE_STRIDE+6);
 init();f.queries_out[0].value=2;f.queries_out[0].known=2;
 CHECK(run(&out)==DA_RETURNED&&f.posts==0&&f.writes==0&&out.value==2&&out.known==2);
 init();f.handle=65534;CHECK(run(&out)==DA_RETURNED&&f.queries==0&&f.writes==0&&out.value==65534);
}
static void branch_knowledge(void){
 da_scalar out;init();++groups;f.known[0x409e]=0xfe;
 CHECK(run(&out)==DA_HALT&&f.machine.boundary_va==0x8d1a&&f.machine.boundary_address==UINT32_C(0x2000409e)&&f.machine.needed_mask==FULL);
 CHECK(f.calls==0&&f.writes==0);
 init();f.handle=0x3344;f.known[0x409e]=1;f.known[0x409f]=0;
 CHECK(run(&out)==DA_RETURNED&&f.queries==0&&f.writes==0&&out.value==0x3344);
 init();f.queries_out[0].value=1;f.queries_out[0].known=1;
 CHECK(run(&out)==DA_HALT&&f.machine.boundary_va==0x8d36&&f.machine.boundary_address==316&&f.machine.needed_mask==FULL&&f.writes==0);
}
static void view_snapshots_and_live_bytes(void){
 da_scalar out;init();++groups;f.mutate_view=1;f.mutate_source=1;
 CHECK(run(&out)==DA_RETURNED&&f.writes==10&&f.posts==1);
 CHECK(f.ram[BT_QUEUE_BASE-RAM+8]==0xa0&&f.ram[BT_QUEUE_BASE-RAM+10]==3);
 CHECK(f.ram[BT_QUEUE_BASE-RAM+11]==0x73&&f.ram[BT_QUEUE_BASE-RAM+12]==0x22&&f.ram[BT_QUEUE_BASE-RAM+13]==0x33);
 init();f.mutate_task=1;CHECK(run(&out)==DA_RETURNED&&f.posts==1&&f.machine.commits==1);
}
static void forward_aliases(void){
 da_scalar out;unsigned mode,i;uint32_t frame=BT_QUEUE_BASE+6;++groups;
 for(mode=0;mode<2;mode++){
  init();put(frame+5,0x99,1,255);put(frame+6,0x88,1,255);
  if(mode){f.source.kind=BT_MAPPED;f.source.address=frame+4;}
  else{f.source.data=f.ram+frame-RAM+4;f.source.known=f.known+frame-RAM+4;f.source.available=3;}
  CHECK(run(&out)==DA_RETURNED);for(i=0;i<3;i++)CHECK(f.ram[frame-RAM+5+i]==3);
  CHECK(f.ram[frame-RAM+8]==0xac);
 }
 init();f.source.kind=BT_MAPPED;f.source.address=frame+2;CHECK(run(&out)==DA_RETURNED);
 CHECK(f.ram[frame-RAM+5]==0xa0&&f.ram[frame-RAM+6]==0&&f.ram[frame-RAM+7]==3&&f.ram[frame-RAM+8]==0x46);
}
static void late_bounds_and_knowledge(void){
 da_scalar out;unsigned a,b,sum;uint32_t frame=BT_QUEUE_BASE+6;init();++groups;f.source.available=2;
 CHECK(run(&out)==DA_HALT&&f.machine.boundary_va==0x8dfa&&f.writes==6&&f.calls==1&&f.posts==0&&f.machine.commits==0);
 CHECK(f.ram[frame-RAM+5]==0x11&&f.ram[frame-RAM+6]==0x22&&f.ram[frame-RAM+7]==0);
 init();f.byteknown[1]=0x7f;CHECK(run(&out)==DA_RETURNED);
 CHECK(f.known[frame-RAM+6]==0x7f&&(f.known[frame-RAM+8]&0x80)==0&&f.machine.commits==1);
 for(a=0;a<2;a++){sum=(0xa0+3+0x11+(0x22|(a<<7))+0x33)&255;CHECK(((f.ram[frame-RAM+8]^sum)&f.known[frame-RAM+8])==0);}
 init();f.source.kind=BT_MAPPED;f.source.address=RAM+0x6000;put(f.source.address,0x33,1,255);put(f.source.address+1,0x44,1,0x3f);put(f.source.address+2,0x55,1,255);
 CHECK(run(&out)==DA_RETURNED&&f.known[frame-RAM+6]==0x3f&&(f.known[frame-RAM+8]&0xc0)==0);
 for(a=0;a<4;a++){sum=(0xa0+3+0x33+(4|(a<<6))+0x55)&255;CHECK(((f.ram[frame-RAM+8]^sum)&f.known[frame-RAM+8])==0);}
 init();f.byteknown[0]=0xf0;f.byteknown[1]=0x0f;CHECK(run(&out)==DA_RETURNED);
 for(a=0;a<16;a++)for(b=0;b<16;b++){sum=(0xa0+3+(0x10|a)+(2|(b<<4))+0x33)&255;CHECK(((f.ram[frame-RAM+8]^sum)&f.known[frame-RAM+8])==0);}
}
static void maximum_length(void){
 da_scalar out;unsigned i,sum;init();++groups;f.length=1039;sum=(0xa0+4+15)&255;
 for(i=0;i<f.length;i++)sum=(sum+f.bytes[i])&255;
 CHECK(run(&out)==DA_RETURNED&&f.writes==1046&&f.machine.commits==1&&f.posts==1);
 CHECK(f.ram[BT_QUEUE_BASE-RAM+6+5+1039]==sum);
 CHECK(f.ram[BT_QUEUE_BASE-RAM+2]==0x15&&f.ram[BT_QUEUE_BASE-RAM+3]==4);
}
static void failure_prefixes(void){
 static const unsigned offsets[10]={6,10,9,8,11,12,13,14,2,4};
 static const unsigned values[10]={0x7f55,3,0,0xa0,0x11,0x22,0x33,9,9,0};
 static const unsigned widths[10]={2,1,1,1,1,1,1,1,2,2};
 uint8_t expected[1062],saved[1062];da_scalar out;unsigned mode,k,j,b;++groups;
 for(mode=0;mode<2;mode++)for(k=1;k<=10;k++){
  init();f.write_fail=k;f.failure=mode?DA_TRANSFER:DA_HALT;memcpy(expected,f.ram+BT_QUEUE_BASE-RAM,sizeof(expected));
  for(j=0;j+1<k;j++)for(b=0;b<widths[j];b++)expected[offsets[j]+b]=(uint8_t)(values[j]>>(b*8));
  CHECK(run(&out)==f.failure&&f.writes==k&&f.calls==1&&f.posts==0&&f.machine.commits==0);
  CHECK(f.machine.boundary_va==f.stores[k-1].site&&f.machine.boundary_address==f.stores[k-1].address);
  CHECK(memcmp(expected,f.ram+BT_QUEUE_BASE-RAM,sizeof(expected))==0);
  if(mode){memcpy(saved,f.ram+BT_QUEUE_BASE-RAM,sizeof(saved));CHECK(run(&out)==DA_TRANSFER&&f.writes==k&&f.calls==1);CHECK(memcmp(saved,f.ram+BT_QUEUE_BASE-RAM,sizeof(saved))==0);}
 }
 for(mode=0;mode<2;mode++){
  init();f.call_fail=1;f.failure=mode?DA_TRANSFER:DA_HALT;
  CHECK(run(&out)==f.failure&&f.machine.boundary_va==0x8d32&&f.machine.boundary_address==316&&f.writes==0&&f.machine.commits==0);
  init();f.call_fail=2;f.failure=mode?DA_TRANSFER:DA_HALT;
  CHECK(run(&out)==f.failure&&f.machine.boundary_va==0x8df4&&f.machine.boundary_address==80&&f.writes==10&&f.machine.commits==1);
  CHECK(f.ram[BT_QUEUE_BASE-RAM+2]==9&&f.ram[BT_QUEUE_BASE-RAM+4]==0&&f.ram[BT_QUEUE_BASE-RAM+14]==9);
 }
 init();f.known[0x409c]=0;CHECK(run(&out)==DA_HALT&&f.machine.boundary_va==0x8dee&&f.machine.boundary_address==UINT32_C(0x2000409c));
 CHECK(f.machine.needed_mask==255&&f.writes==10&&f.calls==1&&f.machine.commits==1);
 init();f.source.kind=BT_MAPPED;f.source.address=RAM+0x6000;put(f.source.address,0x11,1,255);put(f.source.address+1,0x22,1,255);f.read_fail_address=f.source.address+2;
 CHECK(run(&out)==DA_HALT&&f.machine.boundary_va==0x8dfa&&f.machine.boundary_address==f.source.address+2&&f.writes==6&&f.machine.commits==0);
}
int main(void){
 basic_order();raw_inputs_and_gates();queries_and_scalars();branch_knowledge();view_snapshots_and_live_bytes();forward_aliases();late_bounds_and_knowledge();maximum_length();failure_prefixes();
 printf("INDEPENDENT_BUILDER_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;
}
