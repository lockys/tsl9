#include "uid_helper.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define Q(x) do{++checks;if(!(x)){fprintf(stderr,"own line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static bc_value word(uint32_t x){bc_value v;v.value=x;v.known=UINT32_MAX;return v;}
typedef struct{
 uint8_t data[0x3000],mask[0x3000];ub_request log[100];unsigned n,copies,halt_slot,change_registers,mutate_right,alter_inner,alter_outer,return_transfer;
 bc_value inner;ub_model *model;
} fixture;
static fixture f;static ub_model m;
static void put(uint32_t a,bc_value v,unsigned width){unsigned i;Q(a+width<=sizeof f.data);for(i=0;i<width;i++){f.data[a+i]=(uint8_t)(v.value>>(i*8));f.mask[a+i]=(uint8_t)(v.known>>(i*8));}}
static bc_value get(uint32_t a,unsigned width){unsigned i;bc_value v={0,0};Q(a+width<=sizeof f.data);for(i=0;i<width;i++){v.value|=(uint32_t)f.data[a+i]<<(i*8);v.known|=(uint32_t)f.mask[a+i]<<(i*8);}return v;}
static bc_flow effect(void *ctx,const ub_request *q,bc_value *out){fixture *t=(fixture *)ctx;Q(t->n<100);t->log[t->n++]=*q;
 if(q->kind==UB_RETURN)return t->return_transfer?BC_TRANSFER:BC_RETURNED;
 if(q->address.known!=UINT32_MAX)return BC_HALT;
 if(q->pc==0x1c52){if(t->halt_slot)return BC_HALT;*out=word(0x9001);return BC_RETURNED;}
 if(q->pc==0x1c6e){*out=word(0xa003);return BC_RETURNED;}
 if(q->kind==UB_WRITE32)put(q->address.value,q->data,4);
 else { *out=get(q->address.value,q->kind==UB_READ8?1u:4u);
  if(q->pc==0x1c9c&&t->mutate_right){put(t->model->sp.value,word(out->value^1u),1);t->mutate_right=0;}}
 return BC_RETURNED;
}
static bc_flow copy(void *ctx,ub_model *s,const ub_request *q,bc_value *out){fixture *t=(fixture *)ctx;unsigned i;Q(t->n<100);t->log[t->n++]=*q;
 Q(q->args[0].known==UINT32_MAX&&q->args[1].known==UINT32_MAX);t->copies++;
 /* Synthetic source bytes are constants derived from the numeric offset, not device UID reads. */
 for(i=0;i<q->args[2].value;i++)put(q->args[0].value+i,word((q->args[1].value+i)&255u),1);
 if(t->copies==1){
  if(t->alter_inner)put(s->sp.value+12,t->inner,4);
  if(t->alter_outer)put(s->sp.value+44,word(0xdeadbeef),4);
  if(t->change_registers){s->sp=word(0x1800);s->s0=word(0xaaaa0000);s->s1=word(0x50000);s->s2=word(0x2200);
   put(0x1808,word(0x10101010),4);put(0x180c,word(0x33333333),4);put(0x1804,word(0x12121212),4);put(0x1800,word(0x34343434),4);}}
 *out=q->args[0];return BC_RETURNED;
}
static void setup(void){ub_backend b;memset(&f,0,sizeof f);memset(f.mask,255,sizeof f.mask);b.context=&f;b.effect=effect;b.copy=copy;ub_init(&m,&b);f.model=&m;m.sp=word(0x2000);m.ra=word(0x2223);m.s0=word(0x11111111);m.s1=word(0x22222222);m.s2=word(0x33333333);}
static const ub_request *nth(ub_kind k,unsigned n){unsigned i;for(i=0;i<f.n;i++)if(f.log[i].kind==k){if(!n)return &f.log[i];--n;}Q(0);return NULL;}
static void partial_prologue(void){groups++;setup();f.halt_slot=1;Q(ub_build(&m,word(0x2400))==BC_HALT);Q(f.n==2&&f.log[0].pc==0x1c4c&&f.log[1].pc==0x1c52);
 Q(m.sp.value==0x1ff0&&m.s1.value==0x40000&&m.s0.value==0x11111111&&m.s2.value==0x33333333&&m.ra.value==0x2223);
 Q(get(0x1ff4,4).value==0x22222222&&get(0x1ff8,4).value==0);Q(f.copies==0);
}
static void output_alias_return(void){const ub_request *q;groups++;setup();Q(ub_build(&m,word(0x1ffc))==BC_RETURNED);q=nth(UB_COPY,1);
 Q(q->args[0].value==0x2004&&q->args[1].value==0x1ffff7e8&&q->tail);Q(m.ra.value==0xefeeedec&&m.return_target.value==0xefeeedec);
 Q(q->continuation.value==0xefeeedec&&m.sp.value==0x2000&&m.s0.value==0x11111111); /* first copy overwrote saved RA */
}
static void fresh_registers(void){const ub_request *q;groups++;setup();f.change_registers=1;Q(ub_build(&m,word(0x2400))==BC_RETURNED);q=nth(UB_COPY,1);
 Q(q->slot.value==0x5004c&&q->raw_target.value==0xa003&&q->target.value==0xa002);Q(q->args[0].value==0x2208&&q->args[1].value==0xaaaa07e8&&q->args[2].value==6);
 Q(m.s0.value==0x10101010&&m.s1.value==0x12121212&&m.s2.value==0x34343434&&m.sp.value==0x1810&&m.return_target.value==0x33333332);
}
static void length_routes(void){bc_value length;groups++;setup();length.value=1;length.known=1;Q(ub_compare(&m,word(0x2400),length)==BC_RETURNED);Q(m.result.value==1&&f.n==1&&f.log[0].pc==0x1cc2&&f.log[0].target.value==0x2222&&m.sp.value==0x2000);
 setup();length.value=14;length.known=255;Q(ub_compare(&m,word(0x2400),length)==BC_HALT&&f.n==0&&m.boundary_pc==0x1c84);
 setup();f.return_transfer=1;Q(ub_compare(&m,word(0x2400),word(0))==BC_TRANSFER&&m.result.value==1&&m.sp.value==0x2000);
}
static void input_first(void){unsigned i;groups++;setup();Q(ub_compare(&m,word(0x1fe0),word(14))==BC_RETURNED);Q(m.result.value==0&&m.compared==14);
 for(i=0;i<14;i++){const ub_request *a=&f.log[14+2*i],*b=&f.log[15+2*i];Q(a->pc==0x1c9c&&b->pc==0x1ca4&&a->address.value==0x1fe0+i&&b->address.value==0x1fe0+i);}
 setup();f.mutate_right=1;Q(ub_compare(&m,word(0x1fe0),word(14))==BC_RETURNED);Q(m.result.value==1&&m.compared==1);Q(f.log[14].pc==0x1c9c&&f.log[15].pc==0x1ca4);
}
static void inner_routes(void){groups++;setup();f.alter_inner=1;f.inner.value=0x1c95;f.inner.known=0xfffffffeu;
 Q(ub_compare(&m,word(0x1fe0),word(14))==BC_RETURNED&&m.compared==14&&m.result.value==0);
 setup();f.alter_inner=1;f.inner.value=0x1c94;f.inner.known=0xfffffffdu;
 Q(ub_compare(&m,word(0x1fe0),word(14))==BC_HALT&&m.boundary==UB_UNKNOWN_CONTROL&&m.compared==0&&m.boundary_pc==0x1c80);
 setup();f.alter_inner=1;f.inner=word(0x6001);Q(ub_compare(&m,word(0x1fe0),word(14))==BC_TRANSFER&&m.compared==0&&m.return_target.value==0x6000);
}
static bc_request identity(uint32_t pc){bc_request q;memset(&q,0,sizeof q);q.kind=BC_IDENTITY;q.pc=pc;q.target=word(0x1c82);q.argc=2;q.args[0]=word(0x1fe0);q.args[1]=word(14);return q;}
static void outer_bridge(void){bc_model caller;bc_request q;bc_value out;groups++;setup();memset(&caller,0,sizeof caller);caller.body_sp=word(0x2000);q=identity(0x22ac);f.alter_outer=1;out=word(0x5555);
 Q(ub_identity_bridge(&caller,&q,&m,&out)==BC_TRANSFER);Q(m.compared==14&&m.result.value==0&&caller.body_sp.value==0x2000&&m.return_target.value==0xdeadbeee&&out.value==0x5555);
 setup();caller.body_sp=word(0x2000);q=identity(0x22da);q.args[1]=word(15);Q(ub_identity_bridge(&caller,&q,&m,&out)==BC_RETURNED&&out.value==1&&m.return_target.value==0x22dc&&f.n==1);
 setup();q.pc=0x22d8;Q(ub_identity_bridge(&caller,&q,&m,&out)==BC_HALT&&f.n==0);
}
static void budgets_prefix(void){bc_model caller;bc_request q;bc_value out;unsigned n;groups++;setup();m.budget=0;Q(ub_build(&m,word(0x2400))==BC_HALT&&m.sp.value==0x1ff0&&m.s1.value==0x22222222&&f.n==0);
 setup();m.budget=1;Q(ub_compare(&m,word(0x2400),word(14))==BC_HALT);Q(m.sp.value==0x1fe0&&m.s0.value==0x2400&&m.ra.value==0x2223&&f.n==1&&m.boundary_pc==0x1c90);
 setup();m.budget=2;memset(&caller,0,sizeof caller);caller.body_sp=word(0x2000);q=identity(0x22da);Q(ub_identity_bridge(&caller,&q,&m,&out)==BC_HALT);Q(caller.body_sp.value==0x1fd0&&m.ra.value==0x1c94&&f.n==2);n=f.n;
 Q(ub_build(&m,word(0x2400))==BC_HALT&&f.n==n);ub_new_activation(&m);Q(m.sp.value==0x1fd0&&m.operations==0&&m.flow==BC_RETURNED);
}
int main(void){partial_prologue();output_alias_return();fresh_registers();length_routes();input_first();inner_routes();outer_bridge();budgets_prefix();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true}\n",groups,checks);return 0;}
