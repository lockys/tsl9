#include "irq_frames.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define T(x) do {++checks;if(!(x)){fprintf(stderr,"line%u %s\n",(unsigned)__LINE__,#x);exit(1);}}while(0)
typedef struct {uint32_t address;iq_scalar value;} entry;
typedef struct {entry cells[180];unsigned count,events,calls,action;uint32_t fail_pc;int after;iq_request log[100];iq_scalar csr_value;} env;
static iq_scalar k(uint32_t v){iq_scalar s={v,UINT32_MAX};return s;}
static iq_scalar *cell(env *e,uint32_t a){
 unsigned i;for(i=0;i<e->count;i++)if(e->cells[i].address==a)return &e->cells[i].value;
 T(e->count<180);e->cells[e->count].address=a;e->cells[e->count].value=k(0xcccccccc);return &e->cells[e->count++].value;
}
static iq_flow effect(void *p,const iq_request *q,iq_scalar *out){
 env *e=(env *)p;T(e->events<100);e->log[e->events++]=*q;
 if(q->pc==e->fail_pc&&!e->after)return IQ_HALT;
 if(q->kind==IQ_READ32)*out=*cell(e,q->address);
 else if(q->kind==IQ_WRITE32)*cell(e,q->address)=q->value;
 else if(q->kind==IQ_CSR_WRITE)e->csr_value=q->value;
 if(q->pc==e->fail_pc)return IQ_HALT;
 return IQ_RETURNED;
}
static iq_flow cb(void *p,iq_model *m,const iq_request *q){
 env *e=(env *)p;unsigned reg,index=0;e->calls++;
 T(q->kind==IQ_CALLBACK&&q->pc==0x84da&&q->target.known==UINT32_MAX);
 T(m->gpr[1].value==0x84de&&q->target.value==(m->gpr[10].value&~1U));
 if(e->action==1){m->gpr[2].known=0;m->gpr[5]=k(0xabcd);*cell(e,0x1004)=k(0x7777);}
 if(e->action==2){
  m->gpr[2]=k(0x3000);m->gpr[3]=k(0x77770000);m->mepc=k(0x13579);m->csr804=k(0xa5);
  *cell(e,0x3000)=k(0x99999999);
  for(reg=1;reg<32;reg++)if(reg!=2&&reg!=3){*cell(e,0x3004+4*index)=k(0x5000+reg);index++;}
  cell(e,0x300c)->known=0xff00ff00;
 }
 if(e->action==3){*cell(e,0x1004)=k(0xdead);m->gpr[2]=k(0x8000);m->gpr[3]=k(0x9999);return IQ_TRANSFER;}
 return IQ_RETURNED;
}
static void setup(iq_model *m,env *e){
 iq_backend b;unsigned reg;memset(e,0,sizeof(*e));b.context=e;b.effect=effect;b.callback=cb;iq_init(m,&b);
 for(reg=1;reg<32;reg++)m->gpr[reg]=k(0x90000000+reg);
 m->gpr[2]=k(0x1080);m->gpr[3]=k(0x2000);m->mepc=k(0x9008);m->csr804.value=0x80;m->csr804.known=0x80;
 *cell(e,0x2180)=k(0x135);
}
static void partial_target(void){
 iq_model m;env e;setup(&m,&e);cell(&e,0x2180)->known=0xfffffffe;
 T(iq_irq_8498(&m)==IQ_TRANSFER&&m.boundary==IQ_MRET_BOUNDARY&&e.calls==1);
 T(m.gpr[10].value==0x9000000a);T(e.events==60);groups++;
 setup(&m,&e);cell(&e,0x2180)->known=0xfffffffc;
 T(iq_irq_8498(&m)==IQ_HALT&&m.boundary==IQ_UNKNOWN_TARGET&&e.calls==0);
 T(m.operations==30&&m.saved_words==29&&m.restored_words==0&&m.gpr[1].value==0x90000001);
 T(m.gpr[10].value==0x135&&m.gpr[10].known==0xfffffffc);groups++;
}
static void live_callback(void){
 iq_model m;env e;unsigned reg,index;setup(&m,&e);e.action=1;
 T(iq_irq_8498(&m)==IQ_HALT&&m.boundary==IQ_UNKNOWN_ADDRESS&&m.boundary_pc==0x84de);
 T(m.operations==31&&m.saved_words==29&&m.restored_words==0&&m.gpr[5].value==0xabcd);
 T(cell(&e,0x1004)->value==0x7777&&m.gpr[2].known==0);groups++;
 setup(&m,&e);e.action=2;T(iq_irq_8498(&m)==IQ_TRANSFER);index=0;
 for(reg=1;reg<32;reg++)if(reg!=2&&reg!=3){
  T(m.gpr[reg].value==0x5000+reg);T(e.log[30+index].address==0x3004+4*index);index++;
 }
 T(m.gpr[5].known==0xff00ff00&&m.gpr[2].value==0x3080&&m.gpr[3].value==0x77770000);
 T(m.mepc.value==0x13579&&m.csr804.value==0xa5&&e.log[59].target.value==0x13579);groups++;
 setup(&m,&e);e.action=3;T(iq_irq_8498(&m)==IQ_TRANSFER&&m.boundary==IQ_CALLBACK_BOUNDARY);
 T(m.restored_words==0&&m.gpr[2].value==0x8000&&m.gpr[3].value==0x9999&&cell(&e,0x1004)->value==0xdead);groups++;
}
static void restore_prefix(void){
 iq_model m;env e;setup(&m,&e);m.gpr[2]=k(0x1000);*cell(&e,0x1000)=k(0x12345678);cell(&e,0x1000)->known=0xffff;
 e.fail_pc=0x8452;e.after=1;T(iq_restore_8448(&m)==IQ_HALT);
 T(m.operations==3&&m.restored_words==0&&m.gpr[11].value==0x12345678&&m.gpr[11].known==0xffff);
 T(m.mepc.value==0x9008&&m.csr804.value==0xa0&&e.csr_value.value==0x12345678&&e.csr_value.known==0xffff);groups++;
 setup(&m,&e);m.gpr[2]=k(0x1000);*cell(&e,0x1000)=k(0x2468);*cell(&e,0x1004)=k(0x1111);cell(&e,0x1004)->known=0;
 *cell(&e,0x1008)=k(0x2222);cell(&e,0x1008)->known=0x00ff00ff;e.fail_pc=0x845a;
 T(iq_restore_8448(&m)==IQ_HALT&&m.restored_words==2&&m.operations==6);
 T(m.gpr[1].value==0x1111&&m.gpr[1].known==0&&m.gpr[4].known==0x00ff00ff&&m.gpr[5].value==0x90000005);
 T(m.mepc.value==0x2468&&m.gpr[2].value==0x1000);groups++;
}
static void observation_limits(void){
 iq_model m;env e;setup(&m,&e);m.max_operations=0;T(iq_restore_8448(&m)==IQ_OBSERVATION_LIMIT);
 T(m.operations==0&&e.events==0&&m.gpr[11].value==32&&m.csr804.value==0x80&&m.boundary_pc==0x844c);groups++;
 setup(&m,&e);m.max_operations=30;T(iq_irq_8498(&m)==IQ_OBSERVATION_LIMIT&&m.boundary_pc==0x84da);
 T(m.saved_words==29&&m.operations==30&&m.gpr[1].value==0x84de&&e.calls==0);
 T(m.last_request.kind==IQ_READ32&&m.last_request.pc==0x84d8);groups++;
 setup(&m,&e);m.backend.effect=0;T(iq_irq_8498(&m)==IQ_HALT&&m.boundary==IQ_PROVIDER_UNKNOWN);
 T(m.operations==1&&m.saved_words==0&&m.gpr[2].value==0x1000&&m.last_request.address==0x1004);groups++;
}
static void numeric_wrap_and_null(void){
 iq_model m;env e;unsigned reg,i=0;setup(&m,&e);m.gpr[2]=k(0x40);m.gpr[3]=k(0xffffff00);*cell(&e,0x80)=k(0);
 T(iq_irq_8498(&m)==IQ_TRANSFER&&e.calls==1&&m.gpr[2].value==0x40);
 for(reg=1;reg<32;reg++)if(reg!=2&&reg!=3){T(e.log[i].address==(uint32_t)(0xffffffc4+4*i));T(e.log[i].value.value==(reg==2?0x40:(reg==3?0xffffff00:0x90000000+reg)));i++;}
 T(e.log[29].address==0x80&&m.saved_words==29&&m.restored_words==29);groups++;
}
int main(void){partial_target();live_callback();restore_prefix();observation_limits();numeric_wrap_and_null();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true,\"target_executed\":false}\n",groups,checks);return 0;}
