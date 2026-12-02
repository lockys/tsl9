#include "boot_command.h"
#include "boot_fp_bridge.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define Q(x) do{++checks;if(!(x)){fprintf(stderr,"own line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static bc_value val(uint32_t v,uint32_t k){bc_value r;r.value=v;r.known=k;return r;}
typedef struct{
 bc_request log[600];unsigned n,low_changes_high,live_frames,mismatch,unknown_metadata;
 bc_kind terminal_kind;bc_flow terminal_flow;unsigned terminal_on;
 bc_value active,low,high,slot,uid,mode;
} fixture;
static fixture f;static bc_model m;
static bc_flow provider(void *ctx,bc_model *s,const bc_request *q,bc_value *out){
 fixture *t=(fixture *)ctx;Q(t->n<600);t->log[t->n++]=*q;
 if(t->terminal_on&&q->kind==t->terminal_kind)return t->terminal_flow;
 if(q->kind==BC_READ8){
  if(q->pc==0x2202||q->pc==0x231e)*out=t->active;
  else if(q->pc==0x2210){*out=t->low;if(t->low_changes_high)t->high=val(1,255);}
  else if(q->pc==0x2214)*out=t->high;
  else if(q->pc==0x22e2)*out=t->mode;
  else Q(0);
 }else if(q->kind==BC_READ32){
  if(q->pc==0x2256)*out=t->slot;
  else if(q->pc==0x22dc){*out=val(0x5000,UINT32_MAX);if(t->live_frames)Q(q->args[0].value==0x3008);}
  else if(q->pc==0x22de){*out=val(271,UINT32_MAX);if(t->live_frames)Q(q->args[0].value==0x300c);}
  else if(q->pc==0x22f6){*out=val(0x9000,UINT32_MAX);if(t->live_frames)Q(q->args[0].value==0x7008);}
  else if(q->pc==0x22f8){*out=val(42,UINT32_MAX);if(t->live_frames)Q(q->args[0].value==0x700c);}
  else if(q->pc==0x2282)*out=val(0,UINT32_MAX);
  else if(q->pc==0x2288)*out=val(t->mismatch?1u:0u,UINT32_MAX);
  else Q(0);
 }else if(q->kind==BC_IDENTITY){*out=t->uid;if(t->live_frames){s->body_sp=val(0x3000,UINT32_MAX);s->gp=val(0x4100,UINT32_MAX);}}
 else if(q->kind==BC_CANCEL_STARTUP&&t->live_frames)s->body_sp=val(0x6000,UINT32_MAX);
 else if(q->kind==BC_METADATA){*out=val(0xdeadbeef,t->unknown_metadata?0u:UINT32_MAX);if(t->live_frames)s->body_sp=val(0x7000,UINT32_MAX);}
 return BC_RETURNED;
}
static void setup(void){bc_backend b;memset(&f,0,sizeof f);b.context=&f;b.invoke=provider;bc_init(&m,&b);m.gp=val(0x2100,UINT32_MAX);m.body_sp=val(0x1000,UINT32_MAX);f.active=val(1,255);f.low=f.high=val(0,255);f.slot=val(0x8123,UINT32_MAX);f.uid=val(0,UINT32_MAX);f.mode=val(1,255);}
static unsigned count(bc_kind k){unsigned i,n=0;for(i=0;i<f.n;i++)if(f.log[i].kind==k)++n;return n;}
static const bc_request *event(bc_kind k,unsigned index){unsigned i;for(i=0;i<f.n;i++)if(f.log[i].kind==k){if(index==0)return &f.log[i];--index;}Q(0);return NULL;}
static void low_first(void){groups++;setup();f.low_changes_high=1;Q(bc_dispatch(&m,1,'W',0x2002,1026)==BC_RETURNED);Q(f.n==3&&f.log[1].pc==0x2210&&f.log[2].pc==0x2214);Q(m.page.value==256&&count(BC_PROGRAM256)==0);}
static void slot_and_wrap(void){const bc_request *q;groups++;setup();f.terminal_on=1;f.terminal_kind=BC_INDIRECT_COPY;f.terminal_flow=BC_TRANSFER;f.slot=val(0x8123,0xfffffff0u);
 Q(bc_dispatch(&m,2,'W',UINT32_MAX,1026)==BC_TRANSFER);Q(f.n==5&&f.log[1].args[0].value==0&&f.log[2].args[0].value==UINT32_MAX);
 Q(f.log[3].pc==0x2256&&f.log[3].args[0].value==0x4004c);q=&f.log[4];Q(q->pc==0x225e&&q->nominal_slot==0x4004c);
 Q(q->raw_target.value==0x8123&&q->raw_target.known==0xfffffff0u&&q->target.value==0x8122&&q->target.known==0xfffffff1u);
 Q(q->args[0].value==0&&q->args[1].value==1&&q->args[2].value==1024&&count(BC_PROGRAM256)==0);
 Q(bc_dispatch(&m,2,'E',0,0)==BC_TRANSFER&&f.n==5);
}
static void program_then_live_compare(void){unsigned i;const bc_request *q;groups++;setup();f.mismatch=1;
 Q(bc_dispatch(&m,2,'W',0x2002,1026)==BC_RETURNED);Q(count(BC_PROGRAM256)==4&&count(BC_REPLY)==0);
 for(i=0;i<4;i++){q=event(BC_PROGRAM256,i);Q(q->pc==0x2272&&q->target.value==0x20e6&&q->args[0].value==0x08008000u+256*i&&q->args[1].value==0x2004+256*i);}
 Q(f.log[f.n-2].pc==0x2282&&f.log[f.n-1].pc==0x2288);Q(count(BC_READ32)==2);
 setup();Q(bc_dispatch(&m,2,'W',0x2002,1026)==BC_RETURNED);Q(count(BC_PROGRAM256)==4&&count(BC_READ32)==512&&count(BC_REPLY)==1);
 q=event(BC_REPLY,0);Q(q->args[2].value==0&&q->args[3].value==0&&q->argc==4);
}
static void saved_stack_live(void){const bc_request *q;groups++;setup();f.live_frames=1;f.unknown_metadata=1;
 Q(bc_dispatch(&m,3,'S',0xfffffff0u,271)==BC_RETURNED);Q(f.log[0].pc==0x22d6&&f.log[0].args[0].value==0x100c&&f.log[0].args[1].value==271);
 Q(f.log[1].pc==0x22d8&&f.log[1].args[0].value==0x1008&&f.log[1].args[1].value==0xfffffff0u);
 Q(f.log[2].args[0].value==0xfffffff1u&&f.log[2].args[1].value==14);
 Q(f.log[3].pc==0x22dc&&f.log[4].pc==0x22de&&f.log[5].pc==0x22e2&&f.log[5].args[0].value==0x5000);
 q=event(BC_WRITE8,0);Q(q->pc==0x22ec&&q->args[0].value==0x418b&&q->args[1].value==1);
 Q(count(BC_CANCEL_STARTUP)==1&&count(BC_METADATA)==1);q=event(BC_REPLY,0);Q(q->args[2].value==0x9000&&q->args[3].value==42);
}
static void failed_start(void){const bc_request *q;groups++;setup();f.uid=val(8,8);f.live_frames=1;
 Q(bc_dispatch(&m,3,'S',0x2000,0)==BC_RETURNED);Q(f.log[2].args[1].value==255);
 Q(f.log[3].pc==0x22dc&&f.log[4].pc==0x22de&&count(BC_READ8)==0);
 Q(count(BC_METADATA)==0&&count(BC_CANCEL_STARTUP)==0&&count(BC_WRITE8)==2);
 q=event(BC_WRITE8,1);Q(q->pc==0x2318&&q->args[0].value==0x5000&&q->args[1].value==255);
 q=event(BC_REPLY,0);Q(q->args[2].value==0x5000&&q->args[3].value==271);
 setup();f.mode=val(1,1);Q(bc_dispatch(&m,3,'S',0x2000,15)==BC_HALT&&m.boundary==BC_CONDITION_UNKNOWN&&m.boundary_pc==0x22e8);Q(count(BC_WRITE8)==0);
}
static void U_and_E(void){const bc_request *q;groups++;setup();Q(bc_dispatch(&m,6,'U',UINT32_MAX,271)==BC_RETURNED);
 Q(f.log[0].pc==0x22a8&&f.log[0].args[1].value==0&&f.log[1].args[0].value==0&&f.log[1].args[1].value==14);
 q=event(BC_REPLY,0);Q(q->pc==0x22c6&&q->target.value==0x2aba&&q->argc==3&&q->args[2].value==0);
 setup();Q(bc_dispatch(&m,7,'E',UINT32_MAX,UINT32_MAX)==BC_RETURNED);Q(f.n==5&&count(BC_IDENTITY)==0&&count(BC_SCHEDULE)==2);
 q=event(BC_SCHEDULE,0);Q(q->args[0].value==0x192c&&q->args[2].value==200);q=event(BC_SCHEDULE,1);Q(q->args[0].value==0x20e2&&q->args[2].value==400);
}
static void partial_and_budget(void){const bc_request *q;unsigned n;groups++;setup();f.active=val(1,1);f.low=val(0,0xf0);f.terminal_on=1;f.terminal_kind=BC_PROGRAM256;f.terminal_flow=BC_HALT;
 Q(bc_dispatch(&m,1,'W',0x2002,1026)==BC_HALT&&m.program_attempts==1);q=event(BC_PROGRAM256,0);Q(q->args[0].known==0xffffc3ffu&&q->args[1].known==UINT32_MAX);
 setup();f.active=val(0,0xfe);Q(bc_dispatch(&m,1,'W',0x2002,0)==BC_HALT&&m.boundary_pc==0x2206&&f.n==1);
 setup();m.observation_budget=2;Q(bc_dispatch(&m,1,'E',0,0)==BC_HALT);Q(m.operations==2&&f.n==2&&m.last_request.kind==BC_SCHEDULE&&m.boundary_pc==0x233a);n=f.n;
 Q(bc_dispatch(&m,1,'S',0,0)==BC_HALT&&f.n==n);bc_new_activation(&m);Q(m.operations==0&&m.flow==BC_RETURNED&&f.n==n);
}
static void nonreturn_metadata(void){unsigned n;groups++;setup();f.terminal_on=1;f.terminal_kind=BC_METADATA;f.terminal_flow=BC_TRANSFER;
 Q(bc_dispatch(&m,1,'S',0x2000,15)==BC_TRANSFER);Q(count(BC_WRITE8)==1&&count(BC_REPLY)==0);Q(m.last_request.pc==0x22f4);
 n=f.n;Q(bc_dispatch(&m,1,'W',0x2000,1026)==BC_TRANSFER&&f.n==n);
}
/* Synthetic link seam only: captures arguments instead of simulating Flash. */
static unsigned fp_calls;static fp_source fp_seen;static uint32_t fp_destination;static fp_flow fp_result;
fp_flow fp_program_page(fp_model *engine,uint32_t destination,const fp_source *source){(void)engine;++fp_calls;fp_seen=*source;fp_destination=destination;return fp_result;}
static void bridge(void){bc_request q;fp_model engine;unsigned n;groups++;memset(&q,0,sizeof q);memset(&engine,0,sizeof engine);engine.image=FP_BOOT;q.kind=BC_PROGRAM256;q.argc=2;q.target=val(0x20e6,UINT32_MAX);q.args[0]=val(0x08009000,UINT32_MAX);q.args[1]=val(0x20000001,UINT32_MAX);fp_calls=0;fp_result=FP_RETURNED;
 Q(bc_fp_program(&q,&engine)==BC_RETURNED&&fp_calls==1&&fp_destination==0x08009000);Q(fp_seen.kind==FP_ADDRESS&&fp_seen.address==0x20000001&&!fp_seen.data&&!fp_seen.known&&fp_seen.available==0);
 fp_result=FP_TRANSFER;Q(bc_fp_program(&q,&engine)==BC_TRANSFER);fp_result=FP_HALT;Q(bc_fp_program(&q,&engine)==BC_HALT);n=fp_calls;
 q.args[1].known=0xfffffffe;Q(bc_fp_program(&q,&engine)==BC_HALT&&fp_calls==n);q.args[1].known=UINT32_MAX;engine.image=FP_RUNTIME;Q(bc_fp_program(&q,&engine)==BC_HALT&&fp_calls==n);
 engine.image=FP_BOOT;q.target.value=0x20e8;Q(bc_fp_program(&q,&engine)==BC_HALT&&fp_calls==n);Q(bc_fp_program(NULL,&engine)==BC_HALT&&bc_fp_program(&q,NULL)==BC_HALT);
}
int main(void){low_first();slot_and_wrap();program_then_live_compare();saved_stack_live();failed_start();U_and_E();partial_and_budget();nonreturn_metadata();bridge();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true}\n",groups,checks);return 0;}
