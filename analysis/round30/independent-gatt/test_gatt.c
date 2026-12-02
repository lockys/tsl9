/* Independent original-operand tests; only reconstructed C executes. */
#include "gatt_parser.h"
#include <stdio.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define SIZE 65536u
#define FULL UINT32_MAX
#define STATE UINT32_C(0x200040a4)
#define LAST UINT32_C(0x200040a8)
#define CMD UINT32_C(0x200040ac)
#define SUM UINT32_C(0x200040ad)
#define COUNT UINT32_C(0x20004092)
#define LENGTH UINT32_C(0x20004096)
#define STREAM UINT32_C(0x30000000)
typedef struct {uint32_t address,value,known,site;unsigned width;} record;
typedef struct {
 gp_machine machine;gp_backend io;bt_source attribute,payload;
 uint8_t ram[SIZE],known[SIZE],attr[12],attrknown[12],value[32],valueknown[32],other[12];
 record writes_log[64];unsigned reads,writes,calls,clocks,ccc,dispatches;
 uint32_t rawclock,clockknown,handle,offset,call_fail,write_fail,read_fail_site;
 unsigned clock_mutates,dispatch_mutates,length_mutates,read_mutates,last_reads,stream_active,stream_reads,max_stream;
 da_flow failure;da_scalar ccc_out;
 unsigned dispatch_command[4],dispatch_length[4];
} fixture;
static fixture f;static uint8_t expected_ram[SIZE];
static unsigned groups,checks,failures;
#define CHECK(x) do{++checks;if(!(x)){++failures;if(failures<=16)printf("FAIL line %u\n",(unsigned)__LINE__);}}while(0)
static uint32_t mask(unsigned n){return n==4?FULL:(UINT32_C(1)<<(8*n))-1;}
static void put(uint32_t a,uint32_t v,unsigned n,uint32_t k){
 unsigned i;for(i=0;i<n;i++){f.ram[a-RAM+i]=(uint8_t)(v>>(8*i));f.known[a-RAM+i]=(uint8_t)(k>>(8*i));}
}
static uint32_t get(uint32_t a,unsigned n){uint32_t v=0;unsigned i;for(i=0;i<n;i++)v|=(uint32_t)f.ram[a-RAM+i]<<(8*i);return v;}
static void attrput(unsigned off,uint32_t v,unsigned n){unsigned i;for(i=0;i<n;i++)f.attr[off+i]=(uint8_t)(v>>(8*i));}
static da_flow read_memory(void *p,uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar*out){
 unsigned i;(void)p;(void)need;++f.reads;out->value=out->known=0;if(site==0x8bb0)++f.last_reads;if(site==f.read_fail_site)return f.failure;
 if(f.read_mutates&&site==0x8c0e)put(STATE,0,1,255);
 if(f.stream_active&&a>=STREAM&&a<STREAM+0x20000){
  uint32_t off=a-STREAM;++f.stream_reads;if(off>f.max_stream)f.max_stream=off;
  if(f.stream_reads>65540||off>=65537)return DA_HALT;out->value=0;out->known=255;return DA_RETURNED;
 }
 if(a<RAM||n>4||a-RAM>SIZE-n)return DA_HALT;
 for(i=0;i<n;i++){out->value|=(uint32_t)f.ram[a-RAM+i]<<(8*i);out->known|=(uint32_t)f.known[a-RAM+i]<<(8*i);}return DA_RETURNED;
}
static da_flow write_memory(void *p,uint32_t a,uint32_t v,unsigned n,uint32_t k,uint32_t site){
 unsigned j=f.writes++;(void)p;
 if(j<64){f.writes_log[j].address=a;f.writes_log[j].value=v&mask(n);f.writes_log[j].known=k&mask(n);f.writes_log[j].width=n;f.writes_log[j].site=site;}
 if(f.write_fail&&f.writes==f.write_fail)return f.failure;
 if(a<RAM||n>4||a-RAM>SIZE-n)return DA_HALT;put(a,v,n,k);
 if(f.length_mutates&&site==0x8cc0)put(LENGTH,1,2,65535);
 return DA_RETURNED;
}
static da_flow invoke(void *p,const gp_request*r,da_scalar*out){
 unsigned d;(void)p;++f.calls;out->value=out->known=0;
 if(f.call_fail&&f.calls==f.call_fail)return f.failure;
 if(r->kind==GP_ROM&&r->target==124){
  ++f.clocks;CHECK(r->callsite==0x81ba&&r->argument_count==0);
  if(f.clock_mutates){put(LAST,100,4,FULL);f.value[0]=0x55;f.payload.data=f.other;f.payload.available=0;}
  out->value=f.rawclock;out->known=f.clockknown;return DA_RETURNED;
 }
 if(r->kind==GP_ROM&&r->target==324){
  ++f.ccc;CHECK(r->callsite==0x8b6a&&r->argument_count==6);
  CHECK(r->arguments[0].value==f.handle&&r->arguments[0].known==FULL);
  CHECK(r->arguments[1].value==0&&r->arguments[1].known==0&&r->arguments[2].value==0&&r->arguments[2].known==0);
  CHECK(r->arguments[3].value==UINT32_C(0xfedc1234)&&r->arguments[4].value==f.offset&&r->arguments[5].value==1);
  CHECK(r->attribute.kind==BT_BORROWED&&r->attribute.data==f.attr&&r->attribute.known==f.attrknown&&r->attribute.available==12);
  CHECK(r->payload.kind==BT_BORROWED&&r->payload.data==f.value&&r->payload.known==f.valueknown);
  out->value=f.ccc_out.value;out->known=f.ccc_out.known;return DA_RETURNED;
 }
 CHECK(r->kind==GP_NATIVE&&r->target==0x13e6a&&r->callsite==0x8cec&&r->argument_count==4);
 d=f.dispatches++;CHECK(d<4);CHECK(r->arguments[0].value==f.handle&&r->arguments[0].known==FULL);
 CHECK(r->arguments[2].value==GP_RX_ADDRESS&&r->arguments[2].known==FULL);
 CHECK(r->payload.kind==BT_MAPPED&&r->payload.address==GP_RX_ADDRESS);
 CHECK(get(STATE,1)==6);if(d<4){f.dispatch_command[d]=r->arguments[1].value;f.dispatch_length[d]=r->arguments[3].value;}
 if(f.dispatch_mutates&&d==0){put(STATE,5,1,255);f.value[8]=0x55;f.payload.data=f.other;f.payload.available=0;}
 out->value=UINT32_C(0xdeadbeef);out->known=UINT32_C(0x77777777);return DA_RETURNED;
}
static void init(void){
 static const uint8_t frame[8]={0x55,0x7f,0xa0,0,2,0x11,0x22,0xd5};
 memset(&f,0,sizeof(f));memset(f.known,255,sizeof(f.known));memset(f.attrknown,255,sizeof(f.attrknown));memset(f.valueknown,255,sizeof(f.valueknown));
 f.rawclock=160;f.clockknown=0x7fffffff;f.handle=UINT32_C(0x12342233);f.offset=UINT32_C(0x87654321);f.failure=DA_HALT;
 f.ccc_out.value=0x324ab;f.ccc_out.known=0x0fffffff;
 f.attr[0]=2;attrput(4,RAM+0x5000,4);attrput(10,0x3344,2);
 put(RAM+0x5000,0xbeef,2,65535);put(RAM+0x5002,0xbeef,2,65535);put(RAM+0x4024,RAM+0x5002,4,FULL);put(RAM+0x402a,0x3344,2,65535);put(LAST,100,4,FULL);
 memcpy(f.value,frame,8);f.attribute.kind=BT_BORROWED;f.attribute.data=f.attr;f.attribute.known=f.attrknown;f.attribute.available=12;
 f.payload.kind=BT_BORROWED;f.payload.data=f.value;f.payload.known=f.valueknown;f.payload.available=32;
 f.io.context=&f;f.io.read=read_memory;f.io.write=write_memory;f.io.invoke=invoke;gp_init(&f.machine,&f.io);
}
static da_flow run(uint32_t n,da_scalar*out){return gp_write(&f.machine,f.handle,&f.attribute,&f.payload,n,f.offset,out);}
static void gates_and_ccc(void){
 da_scalar out;init();++groups;f.attr[8]=0x20;f.attrknown[8]=0x20;f.attribute.available=9;f.payload.data=f.payload.known=0;
 CHECK(run(999,&out)==DA_RETURNED&&out.value==8&&out.known==FULL&&f.reads==0&&f.calls==0&&f.writes==0);
 init();f.attr[0]=3;f.attribute.available=9;CHECK(run(8,&out)==DA_RETURNED&&out.value==0&&f.reads==0&&f.calls==0);
 init();put(RAM+0x5000,0x2902,2,65535);CHECK(run(UINT32_C(0xfedc1234),&out)==DA_RETURNED&&f.ccc==1&&f.clocks==0&&f.writes==0&&out.value==f.ccc_out.value&&out.known==f.ccc_out.known);
 init();put(RAM+0x5002,0xabcd,2,65535);CHECK(run(8,&out)==DA_RETURNED&&out.value==0&&f.clocks==0&&f.writes==0);
 init();attrput(10,0x7788,2);CHECK(run(8,&out)==DA_RETURNED&&out.value==0&&f.clocks==0&&f.writes==0);
 init();f.attribute.available=8;CHECK(run(8,&out)==DA_HALT&&f.machine.boundary_va==0x8b2e&&f.reads==0&&f.calls==0);
}
static void full_frame_and_order(void){
 static const uint32_t sites[22]={0x8bc2,0x8c1e,0x8c34,0x8c38,0x8c44,0x8c48,0x8c52,0x8c5e,0x8c66,0x8c52,0x8c70,0x8c7a,0x8c8e,0x8c52,0x8cb2,0x8cc0,0x8c52,0x8cb2,0x8cc0,0x8c8e,0x8c52,0x8cf0};
 da_scalar out;unsigned i;init();++groups;CHECK(run(8,&out)==DA_RETURNED&&out.value==0&&out.known==FULL);
 CHECK(f.clocks==1&&f.dispatches==1&&f.calls==2&&f.writes==22&&f.machine.calls==2&&f.machine.dispatches==1);
 CHECK(f.dispatch_command[0]==0xa0&&f.dispatch_length[0]==2&&get(GP_RX_ADDRESS,2)==0x2211&&get(COUNT,2)==2&&get(LENGTH,2)==2&&get(SUM,1)==0xd5&&get(STATE,1)==0&&get(LAST,4)==100);
 for(i=0;i<22;i++)CHECK(f.writes_log[i].site==sites[i]);
 CHECK(f.writes_log[0].width==4&&f.writes_log[8].width==2&&f.writes_log[14].width==2&&f.writes_log[15].width==1);
}
static void timeout_clock_and_zero_length(void){
 da_scalar out;init();++groups;put(STATE,5,1,255);put(LAST,UINT32_C(100)-299,4,FULL);f.payload.data=f.payload.known=0;
 CHECK(run(0,&out)==DA_RETURNED&&get(STATE,1)==5&&get(LAST,4)==100&&f.writes==1&&f.clocks==1);
 init();put(STATE,5,1,255);put(LAST,UINT32_C(100)-300,4,FULL);CHECK(run(0,&out)==DA_RETURNED&&get(STATE,1)==0&&f.writes==2&&f.writes_log[0].site==0x8bbe&&f.writes_log[1].site==0x8bc2);
 init();f.rawclock=26;put(STATE,5,1,255);put(LAST,UINT32_C(0x0ffffff0),4,FULL);CHECK(run(0,&out)==DA_RETURNED&&get(STATE,1)==0&&get(LAST,4)==16);
 init();f.rawclock=26;put(STATE,5,1,255);put(LAST,UINT32_C(0xffffff00),4,FULL);CHECK(run(0,&out)==DA_RETURNED&&get(STATE,1)==5&&get(LAST,4)==16);
 init();f.rawclock=UINT32_C(0x800000a0);CHECK(run(0,&out)==DA_RETURNED&&get(LAST,4)==100);
 init();f.clock_mutates=1;put(LAST,0,4,FULL);put(STATE,2,1,255);f.value[0]=0;CHECK(run(1,&out)==DA_RETURNED&&get(CMD,1)==0x55&&get(STATE,1)==3&&f.clocks==1);
 init();f.call_fail=1;CHECK(run(8,&out)==DA_HALT&&f.machine.boundary_va==0x81ba&&f.writes==0&&f.dispatches==0);
 init();f.clockknown=0x7ffffffe;CHECK(run(0,&out)==DA_HALT&&f.machine.boundary_va==0x81ba&&f.machine.needed_mask==0x7fffffff&&f.last_reads==0&&f.writes==0);
}
static void parser_edges(void){
 da_scalar out;init();++groups;put(STATE,4,1,255);put(LENGTH,1,2,65535);put(COUNT,9,2,65535);f.value[0]=2;
 CHECK(run(1,&out)==DA_RETURNED&&get(LENGTH,2)==3&&get(COUNT,2)==0&&get(STATE,1)==5&&get(SUM,1)==2);
 init();put(STATE,4,1,255);put(LENGTH,0x500,2,65535);put(SUM,0xfa,1,255);f.value[0]=0x34;
 CHECK(run(1,&out)==DA_RETURNED&&get(LENGTH,2)==0x534&&get(COUNT,2)==0&&get(STATE,1)==0&&get(SUM,1)==0x2e);
 init();put(STATE,5,1,255);put(COUNT,1040,2,65535);put(LENGTH,1040,2,65535);put(SUM,7,1,255);f.value[0]=0xab;
 CHECK(run(1,&out)==DA_RETURNED&&get(COUNT,2)==1040&&get(SUM,1)==7&&get(STATE,1)==0&&f.writes==2);
 init();put(STATE,5,1,255);put(COUNT,1039,2,65535);put(LENGTH,1040,2,65535);put(SUM,7,1,255);f.value[0]=0xab;
 CHECK(run(1,&out)==DA_RETURNED&&get(COUNT,2)==1040&&get(GP_RX_ADDRESS+1039,1)==0xab&&get(STATE,1)==6&&get(SUM,1)==0xb2);
 init();f.value[0]=0x55;f.value[1]=0x55;f.value[2]=0x7f;CHECK(run(3,&out)==DA_RETURNED&&get(STATE,1)==0&&f.dispatches==0);
 init();f.value[4]=0;f.value[5]=0xa0;CHECK(run(6,&out)==DA_RETURNED&&f.dispatches==1&&f.dispatch_length[0]==0&&get(STATE,1)==0);
}
static void aliases_and_live_reads(void){
 da_scalar out;init();++groups;put(STATE,2,1,255);f.payload.data=f.ram+STATE-RAM;f.payload.known=f.known+STATE-RAM;f.payload.available=1;
 CHECK(run(1,&out)==DA_RETURNED&&get(STATE,1)==3&&get(CMD,1)==2&&get(SUM,1)==2);
 init();put(STATE,2,1,255);put(GP_RX_ADDRESS+100,0xa1,1,255);f.read_mutates=1;
 f.payload.kind=BT_MAPPED;f.payload.address=GP_RX_ADDRESS+100;
 CHECK(run(1,&out)==DA_RETURNED&&get(STATE,1)==3&&get(CMD,1)==0xa1&&get(SUM,1)==0xa1);
 init();put(STATE,5,1,255);put(LENGTH,3,2,65535);put(GP_RX_ADDRESS-1,0x11,1,255);put(GP_RX_ADDRESS,0x22,1,255);
 f.payload.data=f.ram+GP_RX_ADDRESS-RAM-1;f.payload.known=f.known+GP_RX_ADDRESS-RAM-1;f.payload.available=2;
 CHECK(run(2,&out)==DA_RETURNED&&get(GP_RX_ADDRESS,2)==0x1111&&get(SUM,1)==0x22&&get(COUNT,2)==2);
 init();put(STATE,5,1,255);put(LENGTH,2,2,65535);f.length_mutates=1;f.value[0]=0x11;
 CHECK(run(1,&out)==DA_RETURNED&&get(STATE,1)==6&&get(LENGTH,2)==1&&get(COUNT,2)==1);
 init();f.dispatch_mutates=1;f.value[8]=0;f.value[9]=0x7f;f.value[10]=0xa1;f.value[11]=0;f.value[12]=0;f.value[13]=0xa1;
 CHECK(run(14,&out)==DA_RETURNED&&f.dispatches==2&&f.dispatch_command[1]==0xa1&&get(STATE,1)==0&&f.clocks==1);
}
static void partial_knowledge(void){
 da_scalar out;unsigned b;uint8_t written,known;init();++groups;put(STATE,2,1,255);f.value[0]=0xa2;f.valueknown[0]=0x0f;
 CHECK(run(1,&out)==DA_RETURNED&&get(STATE,1)==3&&f.known[CMD-RAM]==0x0f);
 written=f.ram[SUM-RAM];known=f.known[SUM-RAM];for(b=2;b<256;b+=16)CHECK(((written^b)&known)==0);
 init();put(STATE,5,1,255);put(LENGTH,2,2,65535);f.value[0]=0xa2;f.valueknown[0]=0x0f;
 CHECK(run(1,&out)==DA_RETURNED&&f.known[GP_RX_ADDRESS-RAM]==0x0f&&get(COUNT,2)==1&&get(STATE,1)==5);
 written=f.ram[SUM-RAM];known=f.known[SUM-RAM];for(b=2;b<256;b+=16)CHECK(((written^b)&known)==0);
 init();f.value[0]=0x80;f.valueknown[0]=0x80;CHECK(run(1,&out)==DA_RETURNED&&get(STATE,1)==0);
 init();f.valueknown[0]=0xfe;CHECK(run(1,&out)==DA_HALT&&f.machine.boundary_va==0x8c18&&get(STATE,1)==0&&f.writes==1);
}
static void raw32_loop_bound(void){
 da_scalar out;uint32_t n;++groups;
 for(n=65536;n<=65537;n++){
  init();f.stream_active=1;f.payload.kind=BT_MAPPED;f.payload.address=STREAM;
  CHECK(run(n,&out)==DA_HALT&&f.machine.boundary_va==0x8c0e&&f.machine.boundary_address==STREAM+65537);
  CHECK(f.stream_reads==65538&&f.max_stream==65537&&f.dispatches==0&&f.clocks==1&&get(LAST,4)==100);
 }
}
static void failure_prefixes(void){
 static const uint32_t addresses[22]={LAST,STATE,STATE,SUM,STATE,CMD,SUM,STATE,LENGTH,SUM,COUNT,LENGTH,STATE,SUM,COUNT,GP_RX_ADDRESS,SUM,COUNT,GP_RX_ADDRESS+1,STATE,SUM,STATE};
 static const unsigned widths[22]={4,1,1,1,1,1,1,1,2,1,2,2,1,1,2,1,1,2,1,1,1,1};
 static const unsigned values[22]={100,1,2,0,3,0xa0,0xa0,4,0,0xa0,0,2,5,0xa2,1,0x11,0xb3,2,0x22,6,0xd5,0};
 unsigned mode,k,j,b;da_scalar out;++groups;
 for(mode=0;mode<2;mode++)for(k=1;k<=22;k++){
  init();f.write_fail=k;f.failure=mode?DA_TRANSFER:DA_HALT;memcpy(expected_ram,f.ram,SIZE);
  for(j=0;j+1<k;j++)for(b=0;b<widths[j];b++)expected_ram[addresses[j]-RAM+b]=(uint8_t)(values[j]>>(8*b));
  CHECK(run(8,&out)==f.failure&&f.writes==k&&f.calls==(k==22?2u:1u));
  CHECK(f.machine.boundary_va==f.writes_log[k-1].site&&f.machine.boundary_address==addresses[k-1]);
  CHECK(memcmp(expected_ram,f.ram,SIZE)==0);
  if(mode){unsigned calls=f.calls;CHECK(run(8,&out)==DA_TRANSFER&&f.writes==k&&f.calls==calls&&memcmp(expected_ram,f.ram,SIZE)==0);}
 }
 for(mode=0;mode<2;mode++){
  init();f.call_fail=2;f.failure=mode?DA_TRANSFER:DA_HALT;
  CHECK(run(8,&out)==f.failure&&f.machine.boundary_va==0x8cec&&get(STATE,1)==6&&f.writes==21);
 }
 init();put(STATE,5,1,255);put(LENGTH,2,2,65535);put(SUM,7,1,255);f.value[0]=0x11;f.read_fail_site=0x8cc4;
 CHECK(run(1,&out)==DA_HALT&&f.machine.boundary_va==0x8cc4&&get(COUNT,2)==1&&get(GP_RX_ADDRESS,1)==0x11&&get(SUM,1)==7&&get(STATE,1)==5);
}
int main(void){
 gates_and_ccc();full_frame_and_order();timeout_clock_and_zero_length();parser_edges();aliases_and_live_reads();partial_knowledge();raw32_loop_bound();failure_prefixes();
 printf("INDEPENDENT_GATT_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;
}
