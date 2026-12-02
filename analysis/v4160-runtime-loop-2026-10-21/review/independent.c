#include "runtime_loop.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define Q(x) do{++checks;if(!(x)){fprintf(stderr,"own line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static ri_value w(uint32_t v){ri_value x;x.value=v;x.known=UINT32_MAX;return x;}
typedef struct{
 ri_value memory[16384];ml_request log[256];unsigned n,calls,mode_reads,arg_reads,mmio;
 unsigned change_init,change_loop,change_dispatch,sample,omit_route,unknown_init_ra;
 uint32_t stop_pc;ri_flow stop_flow;
} fixture;
static fixture f;static ml_model m;
static ri_value *mem(uint32_t a){Q(a>=0x20000000&&a<=0x2000fffc&&!(a&3));return &f.memory[(a-0x20000000)/4];}
static void logq(const ml_request *q){Q(f.n<256);f.log[f.n++]=*q;}
static ri_flow effect(void *ctx,const ml_request *q,ri_value *out){(void)ctx;logq(q);if(q->pc==f.stop_pc)return f.stop_flow;
 if(q->kind==ML_RETURN)return RI_RETURNED;
 if(q->address.known!=UINT32_MAX)return RI_TRANSFER; /* explicit partial-address boundary */
 if(q->kind==ML_WRITE32){if(q->pc==0x81a6){f.mmio++;Q(q->address.value==0x40003004&&q->data.value==0x60);}else *mem(q->address.value)=q->data;}
 else if(q->kind==ML_READ8||q->kind==ML_READ32){*out=*mem(q->address.value);
  if(q->pc==0x9040&&f.sample)*mem(q->address.value)=w(0x4445);
  if(q->pc==0x9044){f.mode_reads++;if(f.sample)*mem(q->address.value)=w(1);}
  if(q->pc==0x9048){f.arg_reads++;if(f.sample)*mem(q->address.value)=w(0x9999);}
 }else Q(0);return RI_RETURNED;
}
static ri_flow call(void *ctx,ml_model *s,const ml_request *q,ml_call_result *out){(void)ctx;logq(q);f.calls++;
 if(q->pc==f.stop_pc)return f.stop_flow;
 if(!f.omit_route)out->returned_to=q->continuation;
 if(f.change_init&&q->pc==0x9254){s->r.sp=w(0x20000800);s->r.gp=w(0x20009900);s->r.a[0]=w(0xface);s->r.a[7]=w(0xcafe);*mem(0x2000080c)=w(0x8889);}
 if(f.unknown_init_ra&&q->pc==0x9254){s->r.sp=w(0x20000800);mem(0x2000080c)->value=0;mem(0x2000080c)->known=1;}
 if(f.change_init&&q->pc==0x9258)Q(q->registers.a[0].value==0xface&&q->registers.a[7].value==0xcafe&&q->registers.sp.value==0x20000800);
 if(f.change_init&&q->pc==0x928c){Q(q->tail&&q->registers.sp.value==0x20000810&&q->registers.ra.value==0x8889&&q->continuation.value==0x8888);s->r.ra=w(0xabcdef);s->r.a[0]=w(0x77);}
 if(f.change_loop&&q->pc==0x819c){if(f.calls==1){Q(q->target.value==0x3000);s->r.s[2]=w(0x20000100);s->r.s[1]=w(0x40003004);s->r.s[0]=w(0x55);}else {Q(q->target.value==0x4000);return RI_TRANSFER;}}
 if(f.change_loop&&q->pc==0x81a2)s->r.s[0]=w(0x60);
 if(f.change_dispatch&&q->pc==0x9058){Q(q->raw_target.value==0x3333&&q->target.value==0x3332&&q->registers.ra.value==0x905a);Q(q->registers.a[0].value==0xabcd&&q->registers.a[1].value==0x8001&&q->registers.a[4].value==0);Q(mem(0x2000be0c)->value==0&&mem(0x2000be10)->value==0);
  s->r.s[0].value=1;s->r.s[0].known=0xfffffffdu;s->r.s[1]=w(0xff);s->r.a[0]=w(0xdeadbeef);s->r.sp=w(0x20000800);*mem(0x2000080c)=w(0x7777);*mem(0x20000808)=w(42);*mem(0x20000804)=w(43);}
 return RI_RETURNED;
}
static void fresh(void){ml_backend b;memset(&f,0,sizeof f);b.context=&f;b.effect=effect;b.call=call;ml_init(&m,ML_ID2966_0EE64183,&b);m.r.sp=w(0x20010000);m.r.ra=w(0x1235);m.r.s[0]=w(1);m.r.s[1]=w(2);m.r.s[2]=w(3);}
static void initialize_live(void){groups++;fresh();f.change_init=1;Q(ml_initialize_9250(&m)==RI_RETURNED&&f.calls==15);Q(m.r.sp.value==0x20000810&&m.return_target.value==0x8888&&m.r.ra.value==0xabcdef&&m.result.value==0x77);Q(f.log[15].pc==0x9288&&f.log[15].address.value==0x2000080c);
 fresh();f.unknown_init_ra=1;Q(ml_initialize_9250(&m)==RI_HALT&&m.boundary==ML_UNKNOWN_CONTROL&&m.boundary_pc==0x928c&&f.calls==15&&m.r.sp.value==0x20000810);
}
static void link_prefix(void){groups++;fresh();m.budget=1;Q(ml_initialize_9250(&m)==RI_LIMIT&&m.r.ra.value==0x9258&&m.last_request.registers.ra.value==0x9258&&f.calls==0);
 fresh();m.backend.call=NULL;Q(ml_initialize_9250(&m)==RI_HALT&&m.boundary==ML_MISSING_PROVIDER&&m.r.ra.value==0x9258);
 fresh();m.r.a[1]=w(1);mem(0x2000be0c)->value=0x3333;mem(0x2000be0c)->known=0xfffffffdu;*mem(0x2000be08)=w(0);Q(ml_dispatch_901a(&m)==RI_HALT&&m.boundary==ML_UNKNOWN_CONTROL&&m.boundary_pc==0x9058&&m.r.ra.value==0x905a);Q(mem(0x2000be0c)->value==0&&mem(0x2000be10)->value==0&&f.log[f.n-1].pc==0x9054);
 fresh();m.profile=ML_UNKNOWN_IMAGE;Q(ml_loop_8180(&m)==RI_HALT&&m.operations==0&&m.r.sp.value==0x20010000);
}
static void loop_live(void){groups++;fresh();f.change_loop=1;*mem(0x20000000)=w(0x3001);*mem(0x20000100)=w(0x4001);Q(ml_loop_8180(&m)==RI_TRANSFER&&m.iterations==1&&f.mmio==1&&f.calls==4);Q(m.r.sp.value==0x2000fff0&&m.r.ra.value==0x819e&&m.last_request.pc==0x819c);}
static void dispatcher_live(void){groups++;fresh();m.r.a[1]=w(0x8001);*mem(0x2000be0c)=w(0x3333);*mem(0x2000be08)=w(0);*mem(0x2000be10)=w(0xabcd);f.sample=f.change_dispatch=1;
 Q(ml_dispatch_901a(&m)==RI_RETURNED&&m.result.value==0xf5&&m.result.known==0xfffffff5u);Q(m.r.sp.value==0x20000810&&m.r.s[0].value==42&&m.r.s[1].value==43&&m.return_target.value==0x7776);Q(f.mode_reads==1&&f.arg_reads==1&&f.calls==1);Q(f.log[3].pc==0x9040&&f.log[4].pc==0x9044&&f.log[5].pc==0x9048&&f.log[6].pc==0x9050&&f.log[7].pc==0x9054);
}
static void dispatcher_guards(void){groups++;fresh();m.r.a[1]=w(0x80000000);Q(ml_dispatch_901a(&m)==RI_RETURNED&&m.result.value==0&&m.slots_examined==15&&f.calls==0);
 fresh();m.r.a[1]=w(0x8004);*mem(0x2000be08+24+4)=w(0);Q(ml_dispatch_901a(&m)==RI_RETURNED&&m.result.value==0x8000&&m.slots_examined==3&&f.mode_reads==0&&f.arg_reads==0);
 fresh();m.r.a[1].value=0x20;m.r.a[1].known=0x20;Q(ml_dispatch_901a(&m)==RI_HALT&&m.boundary_pc==0x902c&&m.slots_examined==1);
}
static void main_limit(void){unsigned i,n;groups++;fresh();m.budget=22;Q(ml_main_9008(&m)==RI_LIMIT&&m.r.sp.value==0x2000ffe0&&m.r.ra.value==0x9012&&m.last_request.pc==0x8198);
 for(i=0;i<f.n;i++)Q(f.log[i].pc!=0x9012&&f.log[i].pc!=0x9018);n=f.n;Q(ml_main_suffix_9012(&m)==RI_LIMIT&&f.n==n);
 fresh();f.unknown_init_ra=1;Q(ml_main_9008(&m)==RI_HALT&&m.boundary==ML_UNKNOWN_CONTROL&&m.boundary_pc==0x928c);for(i=0;i<f.n;i++)Q(f.log[i].pc!=0x8182);
 fresh();m.r.sp=w(0x2000fff0);*mem(0x2000fffc)=w(0x7779);Q(ml_main_suffix_9012(&m)==RI_RETURNED&&m.result.value==0&&m.return_target.value==0x7778);
}
static void missing_route_and_handoff(void){ri_model ri;groups++;fresh();f.omit_route=1;Q(ml_initialize_9250(&m)==RI_HALT&&m.boundary==ML_UNKNOWN_CONTROL&&f.calls==1);
 fresh();memset(&ri,0,sizeof ri);ri.profile=RI_DEC2023_133D3705;ri.flow=RI_TRANSFER;ri.boundary=RI_MRET_BOUNDARY;ri.return_target=w(0x9008);ri.sp=w(0x20010000);ri.gp=w(0x20004000);ri.ra=w(0x6debe);ri.a0=w(0x55);m.r.a[3]=w(0x66);m.r.a[7]=w(0x77);f.stop_pc=0x9254;f.stop_flow=RI_HALT;Q(ml_main_from_resident(&m,&ri)==RI_HALT);Q(f.log[2].registers.a[0].value==0x55&&f.log[2].registers.a[3].value==0x66&&f.log[2].registers.a[7].value==0x77&&m.r.sp.value==0x2000ffe0);
 fresh();ri.return_target.known=0xfffffffe;Q(ml_main_from_resident(&m,&ri)==RI_HALT&&m.operations==0&&m.boundary==ML_BINDING);
}
int main(void){initialize_live();link_prefix();loop_live();dispatcher_live();dispatcher_guards();main_limit();missing_route_and_handoff();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true}\n",groups,checks);return 0;}
