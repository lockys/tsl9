/* Synthetic host composition. No target CPU, device, real UID or packet. */
#include "boot_fp_bridge.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define RAM TF_RAM_BASE
#define PAYLOAD (RAM+0x90aau)
#define SOURCE (PAYLOAD+2u)
#define FLASH UINT32_C(0x08008000)
static unsigned checks,groups;
#define T(c) do {++checks;if(!(c)){fprintf(stderr,"line %d: %s\n",__LINE__,#c);exit(1);}}while(0)
typedef struct {
 tf_model memory; fp_model fp; bc_model bc;
 uint8_t flash[98304],known[98304];
 fp_request events[2000]; unsigned count,programs,stores,clears,sets,replies,reads;
 uint32_t ctrl,source,destination;
 unsigned live,stop_store,transfer_store,busy,unknown_status,corrupt,read_mutation;
 unsigned expected_read_source,live_words;
} fixture;
static fixture f;
static void put(uint32_t a,uint32_t v,uint32_t k,unsigned n){
 unsigned i;for(i=0;i<n;i++){
  if(a+i>=RAM&&a+i-RAM<TF_RAM_SIZE){f.memory.ram[a+i-RAM]=(uint8_t)(v>>(8*i));f.memory.known[a+i-RAM]=(uint8_t)(k>>(8*i));}
  else {T(a+i>=FLASH&&a+i-FLASH<sizeof f.flash);f.flash[a+i-FLASH]=(uint8_t)(v>>(8*i));f.known[a+i-FLASH]=(uint8_t)(k>>(8*i));}
 }
}
static bc_value get(uint32_t a,unsigned n){
 bc_value v={0,0};unsigned i;for(i=0;i<n;i++){
  if(a+i>=RAM&&a+i-RAM<TF_RAM_SIZE){v.value|=(uint32_t)f.memory.ram[a+i-RAM]<<(8*i);v.known|=(uint32_t)f.memory.known[a+i-RAM]<<(8*i);}
  else {T(a+i>=FLASH&&a+i-FLASH<sizeof f.flash);v.value|=(uint32_t)f.flash[a+i-FLASH]<<(8*i);v.known|=(uint32_t)f.known[a+i-FLASH]<<(8*i);}
 }return v;
}
static void mutate(uint32_t address){bc_value v=get(address,4);put(address,v.value^UINT32_C(0xa5c37e19),v.known,4);}
static fp_flow primitive(void *context,fp_model *m,const fp_request *q,fp_scalar *r){
 (void)context;T(m==&f.fp);T(f.count<2000);f.events[f.count++]=*q;
 r->value=0;r->known=UINT32_MAX;T(q->width==32);
 switch(q->kind){
 case FP_CSR_CLEAR:T(q->va==0x20f6&&q->address==0x800&&q->value==136&&q->known==UINT32_MAX);++f.clears;if(f.live)mutate(f.source);break;
 case FP_CSR_SET:T(q->va==0x2118&&q->address==0x800&&q->value==136);++f.sets;break;
 case FP_READ_REGISTER:
  if(q->address==0x40022010)r->value=f.ctrl;
  else {T(q->address==0x4002200c);if(f.busy)r->value=3;if(f.unknown_status)r->known=0;}break;
 case FP_WRITE_REGISTER:if(q->address==0x40022010)f.ctrl=q->value;break;
 case FP_WORD_STORE:{
  bc_value v=get(f.source+q->offset,4);T(q->va==0x3078&&q->address==f.destination+q->offset);
  T(q->value==v.value&&q->known==v.known);
  if(f.stop_store&&f.stores+1==f.stop_store)return FP_HALT;
  if(f.transfer_store&&f.stores+1==f.transfer_store)return FP_TRANSFER;
  put(q->address,q->value,q->known,4);++f.stores;
  if(f.live){++f.live_words;if(q->offset+4<256)mutate(f.source+q->offset+4);}break;
 }
 case FP_SOURCE_READ:T(0);break; /* aligned shared SRAM is read by old FP itself */
 default:T(0);
 }return FP_RETURNED;
}
static bc_flow command(void *context,bc_model *m,const bc_request *q,bc_value *out){
 (void)context;T(m==&f.bc);out->value=out->known=0;
 switch(q->kind){
 case BC_READ8:case BC_READ32:
  T(q->args[0].known==UINT32_MAX);
  if(q->pc==0x2282){T(!f.expected_read_source);f.expected_read_source=1;++f.reads;
   if(f.read_mutation&&f.reads==1)mutate(SOURCE);}
  if(q->pc==0x2288){T(f.expected_read_source);f.expected_read_source=0;}
  *out=get(q->args[0].value,q->kind==BC_READ8?1:4);
  if(f.corrupt&&q->pc==0x2282&&f.reads==2)out->value^=1;
  break;
 case BC_WRITE8:case BC_WRITE32:put(q->args[0].value,q->args[1].value,q->args[1].known,q->kind==BC_WRITE8?1:4);break;
 case BC_PROGRAM256:
  T(q->pc==0x2272&&q->argc==2&&q->target.value==0x20e6);
  T(q->args[0].value==FLASH+f.programs*256&&q->args[1].value==SOURCE+f.programs*256);
  f.source=q->args[1].value;f.destination=q->args[0].value;++f.programs;
  return bc_fp_program(q,&f.fp);
 case BC_REPLY:T(q->target.value==0x2aa0&&q->args[1].value=='W'&&q->args[2].value==0&&q->args[3].value==0);++f.replies;break;
 default:T(0);
 }return BC_RETURNED;
}
static void init(void){
 unsigned i;fp_backend fpb;bc_backend bcb;memset(&f,0,sizeof f);
 fpb.context=&f;fpb.invoke=primitive;bcb.context=&f;bcb.invoke=command;
 fp_init(&f.fp,&f.memory,FP_BOOT,&fpb);bc_init(&f.bc,&bcb);
 f.bc.gp.value=TF_GP;f.bc.gp.known=UINT32_MAX;
 f.bc.body_sp.value=RAM+0x8000;f.bc.body_sp.known=UINT32_MAX;
 put(TF_GP+139,1,255,1);put(PAYLOAD,0,65535,2);
 for(i=0;i<1024;i++)put(SOURCE+i,(i*29u+7u)&255u,255,1);
}
static void event(unsigned *index,fp_kind kind,uint32_t pc,uint32_t address){
 const fp_request *q;T(*index<f.count);q=&f.events[(*index)++];T(q->kind==kind&&q->va==pc&&q->address==address);
}
/* Independent expected original-helper request order, not a second engine. */
static void sequence(void){
 unsigned j,i=0,k;
 for(j=0;j<4;j++){
  event(&i,FP_CSR_CLEAR,0x20f6,0x800);
  event(&i,FP_WRITE_REGISTER,0x2ffa,0x40022004);T(f.events[i-1].value==0x45670123);
  event(&i,FP_WRITE_REGISTER,0x3000,0x40022004);T(f.events[i-1].value==0xcdef89ab);
  event(&i,FP_WRITE_REGISTER,0x3002,0x40022024);T(f.events[i-1].value==0x45670123);
  event(&i,FP_WRITE_REGISTER,0x3004,0x40022024);T(f.events[i-1].value==0xcdef89ab);
  event(&i,FP_WRITE_REGISTER,0x2fe6,0x4002200c);T(f.events[i-1].value==49);
  event(&i,FP_READ_REGISTER,0x301a,0x40022010);event(&i,FP_WRITE_REGISTER,0x3026,0x40022010);
  event(&i,FP_WRITE_REGISTER,0x3028,0x40022014);T(f.events[i-1].value==FLASH+j*256);
  event(&i,FP_READ_REGISTER,0x302a,0x40022010);event(&i,FP_WRITE_REGISTER,0x3030,0x40022010);
  event(&i,FP_READ_REGISTER,0x3032,0x4002200c);event(&i,FP_READ_REGISTER,0x3038,0x40022010);event(&i,FP_WRITE_REGISTER,0x3040,0x40022010);
  event(&i,FP_READ_REGISTER,0x3048,0x40022010);event(&i,FP_WRITE_REGISTER,0x3052,0x40022010);
  event(&i,FP_READ_REGISTER,0x3054,0x4002200c);event(&i,FP_READ_REGISTER,0x305e,0x4002200c);
  for(k=0;k<64;k++){event(&i,FP_WORD_STORE,0x3078,FLASH+j*256+k*4);event(&i,FP_READ_REGISTER,0x307c,0x4002200c);}
  event(&i,FP_READ_REGISTER,0x3088,0x40022010);event(&i,FP_WRITE_REGISTER,0x3090,0x40022010);event(&i,FP_READ_REGISTER,0x3096,0x4002200c);
  event(&i,FP_READ_REGISTER,0x309c,0x40022010);event(&i,FP_WRITE_REGISTER,0x30a4,0x40022010);
  event(&i,FP_READ_REGISTER,0x300c,0x40022010);event(&i,FP_WRITE_REGISTER,0x3012,0x40022010);event(&i,FP_CSR_SET,0x2118,0x800);
 }T(i==f.count);
}
static void run(void){T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1026)==BC_RETURNED);}
static void success(void){
 ++groups;init();run();T(f.programs==4&&f.stores==256&&f.clears==4&&f.sets==4&&f.replies==1&&f.reads==256);sequence();
 T(!memcmp(f.flash,f.memory.ram+SOURCE-RAM,1024));
 ++groups;init();f.live=1;run();T(f.live_words==256&&f.replies==1);sequence();T(!memcmp(f.flash,f.memory.ram+SOURCE-RAM,1024));
}
static void boundaries(void){
 unsigned i;
 ++groups;init();f.stop_store=68;T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1026)==BC_HALT);
 T(f.programs==2&&f.stores==67&&f.clears==2&&f.sets==1&&f.reads==0&&f.replies==0&&f.bc.boundary_pc==0x2272);
 T(f.fp.source_offset==12&&f.fp.words_written==3);for(i=0;i<268;i++)T(f.flash[i]==f.memory.ram[SOURCE-RAM+i]);
 T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1026)==BC_HALT&&f.programs==2);
 ++groups;init();f.transfer_store=68;T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1026)==BC_TRANSFER);
 T(f.stores==67&&f.sets==1&&f.replies==0&&f.reads==0);
 ++groups;init();f.busy=1;f.fp.spin_budget=3;T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1026)==BC_HALT);T(f.fp.boundary_kind==FP_SPIN_BUDGET&&f.stores==0&&f.sets==0);
 ++groups;init();f.unknown_status=1;T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1026)==BC_HALT);T(f.fp.boundary_kind==FP_CONDITION_UNKNOWN&&f.stores==0);
 ++groups;init();put(SOURCE+4,0,0,4);T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1026)==BC_HALT);T(f.stores==256&&f.bc.boundary==BC_CONDITION_UNKNOWN&&f.bc.boundary_pc==0x228a&&f.replies==0);
 ++groups;init();f.corrupt=1;run();T(f.programs==4&&f.replies==0&&f.reads==2&&f.bc.boundary==BC_NONE);
 ++groups;init();f.read_mutation=1;run();T(f.programs==4&&f.reads==1&&f.replies==0); /* Flash read then fresh changed source */
 ++groups;init();put(TF_GP+139,0,255,1);run();T(f.programs==0&&f.count==0);
 ++groups;init();T(bc_dispatch(&f.bc,0,'W',PAYLOAD,1025)==BC_RETURNED);T(f.programs==0&&f.count==0);
 ++groups;init();put(PAYLOAD+1,96,255,1);run();T(f.programs==0&&f.count==0);
}
static void bridge_rejection(void){
 bc_request q;unsigned i;++groups;init();memset(&q,0,sizeof q);q.kind=BC_PROGRAM256;q.argc=2;q.target.value=0x20e6;q.target.known=UINT32_MAX;
 q.args[0].value=FLASH;q.args[1].value=SOURCE;q.args[0].known=q.args[1].known=UINT32_MAX;
 T(bc_fp_program(NULL,&f.fp)==BC_HALT&&bc_fp_program(&q,NULL)==BC_HALT);
 for(i=0;i<5;i++){
  bc_request bad=q;if(i==0)bad.target.value++;if(i==1)bad.args[1].known=0;if(i==2)bad.argc=1;if(i==3)bad.kind=BC_REPLY;if(i==4)f.fp.image=FP_RUNTIME;
  T(bc_fp_program(&bad,&f.fp)==BC_HALT&&f.count==0);
 }
}
int main(void){success();boundaries();bridge_rejection();printf("{\"passed\":true,\"groups\":%u,\"assertions\":%u,\"program_calls_success\":4,\"live_source_words\":256,\"helper_requests_success\":616,\"target_execution\":false,\"hardware\":false,\"UID_packet_created\":false}\n",groups,checks);return 0;}
