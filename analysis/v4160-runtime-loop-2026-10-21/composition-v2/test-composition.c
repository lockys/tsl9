/* Own host composition. Original/carrier bytes are data, never executed. */
#include "reset_entry_bridge.h"
#include "runtime_loop.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
static unsigned checks,groups;
#define T(x) do{++checks;if(!(x)){fprintf(stderr,"line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint8_t runtime[76800],primary[191078],tail[136];
typedef struct{
 uint8_t memory[65536],known[65536];rc_model rc;ri_model ri;ml_model main,dispatch;
 ri_value mepc,mstatus,csr804,mtvec,bc0;ml_registers incoming;
 unsigned tail_present,synthetic_missing,corrupt_code,unknown_code,seed_transfer;
 unsigned missing,binds,mrets,handoffs,ri_effects,ml_effects,ml_calls,ml_returns,mmio,polls;
 unsigned stop_call,omit_route,wrong_route,unknown_slot,dispatch_enabled,callback_stop,mutate_frame,mutate_live;
 ri_flow stop_flow;uint32_t missing_at,mret_override,mmio_address,mmio_value,events;
 unsigned unknown_mret,dispatch_calls;ml_request trace[256];unsigned trace_count;
} fixture;
static fixture f;
static ri_value w(uint32_t n){ri_value v={n,UINT32_MAX};return v;}
static ri_value get(uint32_t a,unsigned n){ri_value v={0,0};unsigned i;T(a>=RAM&&a-RAM<=65536-n);for(i=0;i<n;i++){v.value|=(uint32_t)f.memory[a-RAM+i]<<(i*8);v.known|=(uint32_t)f.known[a-RAM+i]<<(i*8);}return v;}
static void put(uint32_t a,ri_value v,unsigned n){unsigned i;T(a>=RAM&&a-RAM<=65536-n);for(i=0;i<n;i++){f.memory[a-RAM+i]=(uint8_t)(v.value>>(i*8));f.known[a-RAM+i]=(uint8_t)(v.known>>(i*8));}}
static ri_value raw(const uint8_t *p,uint32_t at){ri_value v=w(0);unsigned i;for(i=0;i<4;i++)v.value|=(uint32_t)p[at+i]<<(8*i);return v;}
static void trace(const ml_request *q){T(f.trace_count<256);f.trace[f.trace_count++]=*q;}
static ri_flow ri_effect(void *ctx,const ri_request *q,ri_value *out){
 T(ctx==&f);++f.ri_effects;*out=w(0);
 if(q->kind==RI_MRET){T(q->pc==0x6debe);++f.mrets;if(f.mret_override)f.mepc=w(f.mret_override);if(f.unknown_mret)f.mepc.known=0;*out=f.mepc;return RI_RETURNED;}
 if(q->kind==RI_RETURN)return RI_RETURNED;
 T(q->address.known==UINT32_MAX);
 if(q->kind==RI_READ32){uint32_t a=q->address.value;
  if(a>=RAM&&a<=RAM+65532){*out=get(a,4);return RI_RETURNED;}
  if(a>=0x40000&&a-0x40000<=sizeof primary-4){*out=raw(primary,a-0x40000);return RI_RETURNED;}
  if(f.tail_present&&a>=0x6eaa4&&a-0x6eaa4<=sizeof tail-4){*out=raw(tail,a-0x6eaa4);return RI_RETURNED;}
  ++f.missing;f.missing_at=a;if(f.synthetic_missing&&a==0x6eb2c){out->value=0xbadc0de;out->known=0;return RI_RETURNED;}return RI_HALT;
 }
 T(q->kind==RI_WRITE32);
 if(f.seed_transfer&&q->stage==RI_SEED&&q->address.value==RAM+0x18)return RI_TRANSFER;
 put(q->address.value,q->data,4);
 if(q->stage==RI_SEED&&q->address.value==RAM+0x3c){if(f.corrupt_code)f.memory[0x10]^=1;if(f.unknown_code)f.known[0x10]=0;}
 return RI_RETURNED;
}
static ri_flow bind(void *ctx,const ri_request *q){uint32_t start,source;unsigned n,i;T(ctx==&f);++f.binds;
 if(q->kind==RI_BIND_COPY){start=0x10;source=0x280;n=18;}else{T(q->kind==RI_BIND_ZERO);start=0x22;source=0x292;n=30;}
 T(q->target.value==RAM+start&&q->target.known==UINT32_MAX);
 for(i=0;i<n;i++)if(f.known[start+i]!=255||f.memory[start+i]!=primary[source+i])return RI_HALT;
 return RI_RETURNED;
}
static rc_flow reset_effect(void *ctx,const rc_request *q,rc_scalar *out){ri_value v;T(ctx==&f);out->value=out->known=0;
 switch(q->kind){
 case RC_READ32:T(q->pc==0x186ce&&q->address>=0x1ab60&&q->address<=0x1abdc);v=raw(runtime,q->address-0x8000);out->value=v.value;out->known=v.known;break;
 case RC_WRITE32:v.value=q->value;v.known=q->known;put(q->address,v,4);break;
 case RC_CSR_SET:T(q->csr==0x300);f.mstatus.value|=q->value;f.mstatus.known|=q->value;break;
 case RC_CSR_WRITE:v.value=q->value;v.known=q->known;if(q->csr==0x341)f.mepc=v;else if(q->csr==0xbc0)f.bc0=v;else if(q->csr==0x804)f.csr804=v;else{T(q->csr==0x305);f.mtvec=v;}break;
 case RC_CLOCK:T(q->target==0x1874a);f.mepc=w(0xdead0000);break; /* explicit synthetic clock provider */
 case RC_HANDOFF:++f.handoffs;return ri_reset_handoff(&f.ri,q,out);
 default:T(0);
 }return RC_RETURNED;
}
static ri_flow ml_effect(void *ctx,const ml_request *q,ri_value *out){T(ctx==&f);trace(q);++f.ml_effects;*out=w(0);
 if(q->kind==ML_RETURN){++f.ml_returns;T(q->pc==0x906e);return RI_RETURNED;}
 T(q->address.known==UINT32_MAX);
 if(q->kind==ML_READ32||q->kind==ML_READ8){*out=get(q->address.value,q->kind==ML_READ8?1:4);return RI_RETURNED;}
 T(q->kind==ML_WRITE32);
 if(q->pc==0x900a){T(q->address.value==RAM+0xfffc&&q->data.value==0x6debe);T(q->registers.gp.value==f.ri.gp.value&&q->registers.gp.known==f.ri.gp.known);T(!memcmp(q->registers.a,f.incoming.a,sizeof f.incoming.a));}
 if(q->pc==0x81a6){++f.mmio;f.mmio_address=q->address.value;f.mmio_value=q->data.value;T(q->address.value==(f.mutate_live?0x40003004u:0x40003000u));T(q->data.value==(f.mutate_live?0xbbbbu:0xaaaau));}
 else put(q->address.value,q->data,4);
 return RI_RETURNED;
}
static ri_flow ml_call(void *ctx,ml_model *m,const ml_request *q,ml_call_result *out){T(ctx==&f);trace(q);++f.ml_effects;++f.ml_calls;
 if(f.stop_call&&f.ml_calls==f.stop_call)return f.stop_flow;
 if(q->pc==0x9254){T(q->registers.sp.value==RAM+0xffe0&&q->registers.ra.value==0x9258);T(q->registers.a[3].value==0xd0000003&&q->registers.a[3].known==0xffff000f);}
 if(f.mutate_frame&&q->pc==0x9254){m->r.gp=w(RAM+0x5000);m->r.sp=w(RAM+0xffd0);m->r.a[3]=w(0xabcdef01);put(RAM+0xffdc,w(0x900f),4);}
 if(f.mutate_frame&&q->pc==0x9258){T(q->registers.gp.value==RAM+0x5000&&q->registers.sp.value==RAM+0xffd0&&q->registers.a[3].value==0xabcdef01);}
 if(q->pc==0x928c&&f.unknown_slot){ri_value unknown={0,0};put(RAM,unknown,4);}
 if(q->pc==0x819c){
  ++f.polls;T(q->target.value==(f.polls==1?0x200007d0u:(f.mutate_live?0x20000880u:0x20000800u)));
  if(f.mutate_live&&f.polls==1){m->r.s[0]=w(0xbbbb);m->r.s[1]=w(0x40003004);m->r.s[2]=w(RAM+4);put(RAM+4,w(0x20000881),4);}
  if(f.dispatch_enabled){ri_flow flow;f.dispatch.r=m->r;f.dispatch.r.a[0]=w(0xab000003);f.dispatch.r.a[1]=w(f.events);ml_new_activation(&f.dispatch);
   flow=ml_dispatch_901a(&f.dispatch);if(flow!=RI_RETURNED)return flow;
   T(f.dispatch.return_target.value==0x819e&&f.dispatch.return_target.known==UINT32_MAX);f.events=f.dispatch.result.value;m->r=f.dispatch.r;out->returned_to=f.dispatch.return_target;return RI_RETURNED;
  }
 }
 if(q->pc==0x9058){++f.dispatch_calls;T(m==&f.dispatch&&q->target.value==0x1056e&&q->registers.a[0].value==0xdeadbeef);T(get(RAM+0xbe0c,4).value==0&&get(RAM+0xbe10,4).value==0);
  if(f.callback_stop)return f.stop_flow;
  m->r.a[0]=w(0x12345678); /* callback result is later overwritten by original dispatcher */
 }
 if(q->pc==0x81a2&&!f.mutate_live)put(RAM,w(0x20000801),4);
 if(!f.omit_route)out->returned_to=f.wrong_route?w(0x8888):q->continuation;
 return RI_RETURNED;
}
static void fresh(void){rc_backend r;ri_backend i;ml_backend m;unsigned j;memset(&f,0,sizeof f);f.tail_present=1;f.events=0x8005;
 r.context=&f;r.invoke=reset_effect;rc_init(&f.rc,&r);i.context=&f;i.effect=ri_effect;i.bind=bind;ri_init(&f.ri,RI_DEC2023_133D3705,&i);
 m.context=&f;m.effect=ml_effect;m.call=ml_call;ml_init(&f.main,ML_ID2966_0EE64183,&m);ml_init(&f.dispatch,ML_ID2966_0EE64183,&m);
 for(j=0;j<8;j++){f.main.r.a[j].value=0xd0000000+j;f.main.r.a[j].known=0xffff000f;}f.main.r.s[0]=w(8);f.main.r.s[1]=w(9);f.main.r.s[2]=w(18);
 f.mstatus.value=0xa5004001;f.mstatus.known=0xfffffffe;f.main.budget=32;
}
static void snapshot(void){f.incoming=f.main.r;f.incoming.sp=f.ri.sp;f.incoming.gp=f.ri.gp;f.incoming.ra=f.ri.ra;f.incoming.a[0]=f.ri.a0;f.incoming.a[1]=f.ri.a1;f.incoming.a[2]=f.ri.a2;f.incoming.a[4]=f.ri.a4;f.incoming.a[5]=f.ri.a5;}
static void conditional(void){f.synthetic_missing=1;T(rc_reset(&f.rc)==RC_TRANSFER&&f.ri.boundary==RI_MRET_BOUNDARY&&f.mrets==1);T(f.ri.return_target.value==0x9008&&f.ri.return_target.known==UINT32_MAX);T(f.binds==3&&f.ri.seed_words==12&&f.ri.first_words==2957&&f.ri.second_words==35&&f.ri.zero_words==456);snapshot();}
static void not_admitted(void){
 ++groups;fresh();f.tail_present=0;T(rc_reset(&f.rc)==RC_HALT&&f.missing_at==0x6eaa4&&f.mrets==0&&f.ri.zero_words==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.main.boundary==ML_BINDING&&f.ml_effects==0&&f.main.operations==0);
 ++groups;fresh();T(rc_reset(&f.rc)==RC_HALT&&f.missing_at==0x6eb2c&&f.mrets==0&&f.ri.second_words==34&&f.ri.zero_words==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
 ++groups;fresh();conditional();f.main.profile=ML_UNKNOWN_IMAGE;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
 ++groups;fresh();conditional();f.ri.profile=RI_UNKNOWN_PROFILE;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.unknown_mret=1;T(rc_reset(&f.rc)==RC_TRANSFER&&f.mrets==1&&f.ri.return_target.known==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.mret_override=0x900a;T(rc_reset(&f.rc)==RC_TRANSFER&&f.ri.return_target.value==0x900a);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.seed_transfer=1;T(rc_reset(&f.rc)==RC_TRANSFER&&f.mrets==0&&f.ri.boundary==RI_PROVIDER_TRANSFER);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.corrupt_code=1;T(rc_reset(&f.rc)==RC_HALT&&f.binds==1&&f.ri.first_words==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.unknown_code=1;T(rc_reset(&f.rc)==RC_HALT&&f.binds==1&&f.ri.first_words==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0);
}
static void ordinary_flow(void){unsigned j,n;
 ++groups;fresh();conditional();T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT);T(f.main.boundary==ML_BUDGET&&f.main.operations==32&&f.main.iterations==2&&f.polls==2&&f.mmio==2&&f.ml_calls==21&&f.ml_returns==0);T(f.main.r.sp.value==RAM+0xffe0&&get(RAM+0xfffc,4).value==0x6debe&&get(RAM+0xffec,4).value==0x9012);T(f.mstatus.value==(0xa5004001u|0x1888u)&&f.mstatus.known==(0xfffffffeu|0x1888u));
 for(j=0;j<f.trace_count;j++)T(f.trace[j].pc!=0x9012&&f.trace[j].pc!=0x9018);n=f.trace_count;T(ml_main_suffix_9012(&f.main)==RI_LIMIT&&f.trace_count==n);
 ++groups;fresh();conditional();f.stop_call=3;f.stop_flow=RI_HALT;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.main.r.sp.value==RAM+0xffe0&&f.ml_calls==3&&f.mmio==0&&f.main.operations==5);
 ++groups;fresh();conditional();f.stop_call=3;f.stop_flow=RI_TRANSFER;T(ml_main_from_resident(&f.main,&f.ri)==RI_TRANSFER&&f.ml_calls==3&&f.mmio==0);
 ++groups;fresh();conditional();f.omit_route=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.main.boundary==ML_UNKNOWN_CONTROL&&f.ml_calls==1&&f.mmio==0);
 ++groups;fresh();conditional();f.wrong_route=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_TRANSFER&&f.main.boundary==ML_OTHER_RETURN&&f.ml_calls==1&&f.mmio==0);
 ++groups;fresh();conditional();f.unknown_slot=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.main.boundary==ML_UNKNOWN_CONTROL&&f.main.boundary_pc==0x819c&&f.ml_calls==15&&f.mmio==0);
 ++groups;fresh();conditional();f.mutate_frame=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT&&f.main.r.gp.value==RAM+0x5000&&f.main.r.sp.value==RAM+0xffd0&&f.main.iterations==2);T(get(RAM+0xffdc,4).value==0x9012&&get(RAM+0xfffc,4).value==0x6debe);
 ++groups;fresh();conditional();f.mutate_live=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT&&f.polls==2&&f.mmio==2&&f.mmio_address==0x40003004&&f.mmio_value==0xbbbb&&f.main.r.s[2].value==RAM+4);
 ++groups;fresh();conditional();f.main.budget=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT&&f.main.operations==1&&f.ml_calls==0&&f.main.r.sp.value==RAM+0xffe0&&f.ml_returns==0);
}
static void nested_dispatch(void){unsigned k;
 for(k=0;k<3;k++){
  ++groups;fresh();conditional();f.dispatch_enabled=1;f.main.budget=27;put(RAM+0xbe08,w(0),4);put(RAM+0xbe0c,w(0x1056f),4);put(RAM+0xbe10,w(0xdeadbeef),4);
  if(k){f.callback_stop=1;f.stop_flow=k==1?RI_HALT:RI_TRANSFER;}
  T(ml_main_from_resident(&f.main,&f.ri)==(k?f.stop_flow:RI_LIMIT));T(f.dispatch_calls==1);
  if(!k){T(f.main.iterations==1&&f.mmio==1&&f.dispatch.result.value==0x8004&&f.events==0x8004&&f.ml_returns==1&&f.main.r.sp.value==RAM+0xffe0);}
  else T(f.mmio==0&&f.ml_returns==0&&f.main.iterations==0&&f.dispatch.r.sp.value==RAM+0xffd0);
 }
}
static void file(const char *p,uint8_t *b,size_t n){FILE *f0=fopen(p,"rb");T(f0);T(fread(b,1,n,f0)==n);T(fgetc(f0)==EOF);T(fclose(f0)==0);}
int main(int argc,char **argv){T(argc==4);file(argv[1],runtime,sizeof runtime);file(argv[2],primary,sizeof primary);file(argv[3],tail,sizeof tail);not_admitted();ordinary_flow();nested_dispatch();printf("{\"passed\":true,\"groups\":%u,\"assertions\":%u,\"strict_source_no_main\":true,\"shared_RAM_CSR\":true,\"nested_dispatch_synthetic_policy\":true,\"target_execution\":false,\"physical\":false}\n",groups,checks);return 0;}
