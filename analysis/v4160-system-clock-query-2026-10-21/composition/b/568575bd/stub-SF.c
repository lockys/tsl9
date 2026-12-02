/* Own host composition. Original/carrier bytes are data, never executed. */
#include "reset_entry_bridge.h"
#include "system_clock_query.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
static unsigned checks,groups;
#define T(x) do{++checks;if(!(x)){fprintf(stderr,"line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint8_t runtime[76800],primary[191078],tail[136];
typedef struct{
 uint8_t memory[65536],known[65536];rc_model rc;ri_model ri;ml_model main,dispatch;sf_model sf;
 ri_value mepc,mstatus,csr804,mtvec,bc0;ml_registers incoming;
 unsigned tail_present,synthetic_missing,corrupt_code,unknown_code,seed_transfer;
 unsigned missing,binds,mrets,handoffs,ri_effects,ml_effects,ml_calls,ml_returns,mmio,polls;
 unsigned stop_call,omit_route,wrong_route,unknown_slot,dispatch_enabled,callback_stop,mutate_frame,mutate_live;
 ri_flow stop_flow;uint32_t missing_at,mret_override,mmio_address,mmio_value,events;
 unsigned unknown_mret,dispatch_calls;ml_request trace[256];unsigned trace_count;
 unsigned sf_calls,sf_effects,sf_writes,clock_mode,middle,sf_stop_pc,sf_move_gp,sf_bad_ra,sf_unknown_ra,sf_replace,sf_unknown;sf_request sf_trace[128];unsigned sf_count;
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
static ri_flow sf_effect(void *ctx,sf_model *m,const sf_request *q,ri_value *out){unsigned n,i;T(ctx==&f&&m==&f.sf);T(f.sf_count<128);f.sf_trace[f.sf_count++]=*q;++f.sf_effects;*out=w(0);
 if(q->pc==f.sf_stop_pc)return f.stop_flow;
 if(q->kind==SF_RETURN){T(q->pc==0x18876||q->pc==0x19762);return RI_RETURNED;}
 T(q->address.known==UINT32_MAX);
 if(q->kind==SF_READ32){
  if(q->address.value==0x40021004){
   if(q->pc==0x18838){*out=w(f.clock_mode==2?8:4);if(f.sf_unknown)out->known=0;}
   else if(q->pc==0x18882)*out=w(15u<<18);
   else if(q->pc==0x18884)*out=w(0x10000);
   else if(q->pc==0x188b4)*out=w(0xc00000);
   else if(q->pc==0x188ce)*out=w(0x20000);
   else {T(q->pc==0x18858);*out=w(f.clock_mode==1?8u<<4:0);}
  }else if(q->address.value==0x40023800)*out=w(16);
  else *out=get(q->address.value,4);
 }else if(q->kind==SF_READ8){*out=get(q->address.value,1);if(f.sf_replace&&q->pc==0x18864)put(m->r.gp.value+108,w(100),4);}
 else{
  n=q->kind==SF_WRITE8?1:q->kind==SF_WRITE16?2:4;++f.sf_writes;put(q->address.value,q->data,n);
  if(f.sf_move_gp&&q->pc==0x18850){m->r.gp=w(RAM+0x5000);for(i=0;i<16;i++)put(RAM+0x5040+i,get(GP+64+i,1),1);put(RAM+0x506c,w(77),4);}
  if(q->pc==0x18872){if(f.sf_bad_ra)m->r.ra=w(0x9999);if(f.sf_unknown_ra)m->r.ra.known=0;}
 }
 return RI_RETURNED;
}
static ri_flow ml_effect(void *ctx,const ml_request *q,ri_value *out){T(ctx==&f);trace(q);++f.ml_effects;*out=w(0);
 if(q->kind==ML_READ32){*out=get(q->address.value,4);return RI_RETURNED;}
 T(q->kind==ML_WRITE32&&q->address.known==UINT32_MAX);
 if(q->pc==0x81a6){++f.mmio;T(q->address.value==0x40003000&&q->data.value==0xaaaa);}
 else put(q->address.value,q->data,4);
 return RI_RETURNED;
}
static ri_flow ml_call(void *ctx,ml_model *m,const ml_request *q,ml_call_result *out){T(ctx==&f&&m==&f.main);trace(q);++f.ml_calls;
 if(q->pc==0x9254||q->pc==0x925c){++f.sf_calls;out->returned_to=q->continuation;return RI_RETURNED;}
 if(q->pc==0x9258&&f.middle){m->r.gp=w(RAM+0x5000);m->r.sp=w(RAM+0xffd0);m->r.a[0]=w(0x7654);put(RAM+0xffdc,w(0x900f),4);put(RAM+0x506c,w(120000000),4);}
 out->returned_to=q->continuation;return RI_RETURNED;
}
static void fresh(void){rc_backend rb;ri_backend ib;ml_backend mb;sf_backend sb;unsigned i;memset(&f,0,sizeof f);f.tail_present=1;
 rb.context=&f;rb.invoke=reset_effect;rc_init(&f.rc,&rb);ib.context=&f;ib.effect=ri_effect;ib.bind=bind;ri_init(&f.ri,RI_DEC2023_133D3705,&ib);
 mb.context=&f;mb.effect=ml_effect;mb.call=ml_call;ml_init(&f.main,ML_ID2966_0EE64183,&mb);f.main.budget=32;
 sb.context=&f;sb.effect=sf_effect;sf_init(&f.sf,SF_ID2966_0EE64183,&sb);
 for(i=0;i<8;i++){f.main.r.a[i].value=0xd0000000+i;f.main.r.a[i].known=0xffff000f;}f.main.r.s[0]=w(8);f.main.r.s[1]=w(9);f.main.r.s[2]=w(18);
 f.mstatus.value=0xa5004001;f.mstatus.known=0xfffffffe;
}
static void conditional(void){f.synthetic_missing=1;T(rc_reset(&f.rc)==RC_TRANSFER&&f.ri.boundary==RI_MRET_BOUNDARY&&f.mrets==1&&f.binds==3);T(f.ri.return_target.value==0x9008&&f.ri.return_target.known==UINT32_MAX);}
static void guards(void){
 ++groups;fresh();f.tail_present=0;T(rc_reset(&f.rc)==RC_HALT&&f.missing_at==0x6eaa4&&f.mrets==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.ml_effects==0&&f.sf_effects==0);
 ++groups;fresh();T(rc_reset(&f.rc)==RC_HALT&&f.missing_at==0x6eb2c&&f.mrets==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.sf_effects==0&&f.ml_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.unknown_mret=1;T(rc_reset(&f.rc)==RC_TRANSFER&&f.ri.return_target.known==0);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.sf_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.mret_override=0x900a;T(rc_reset(&f.rc)==RC_TRANSFER);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.sf_effects==0);
 ++groups;fresh();f.synthetic_missing=1;f.corrupt_code=1;T(rc_reset(&f.rc)==RC_HALT&&f.binds==1);T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.sf_effects==0);
}
static void pipeline(void){unsigned i;uint32_t wanted;
 ++groups;fresh();conditional();T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT);T(f.sf_calls==2&&f.sf_effects==11&&f.sf_writes==4&&f.main.iterations==2&&f.mmio==2);T(get(GP+108,4).value==32000000&&get(GP+382,1).value==4&&get(GP+380,2).value==4000);T(f.sf_trace[0].registers.sp.value==RAM+0xffe0&&f.sf_trace[0].registers.ra.value==0x9258&&f.sf_trace[0].registers.gp.value==GP&&f.sf_trace[0].registers.a[0].value==f.ri.a0.value&&f.sf_trace[0].registers.a[3].known==0xffff000f);T(f.sf_trace[7].pc==0x19740&&f.sf_trace[7].registers.ra.value==0x9260);for(i=0;i<f.trace_count;i++)T(f.trace[i].pc!=0x9012&&f.trace[i].pc!=0x9018);
 ++groups;fresh();conditional();f.middle=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT);T(get(GP+108,4).value==32000000&&get(RAM+0x506c,4).value==120000000&&get(RAM+0x517e,1).value==15&&get(RAM+0x517c,2).value==15000);T(f.main.r.gp.value==RAM+0x5000&&f.main.r.sp.value==RAM+0xffd0&&f.main.r.a[0].value==0x7654&&f.sf_trace[7].registers.sp.value==RAM+0xffd0);
 ++groups;fresh();conditional();f.clock_mode=2;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT);T(get(GP+108,4).value==288000000&&get(GP+382,1).value==36&&get(GP+380,2).value==36000);T(f.sf_trace[1].pc==0x18882&&f.sf_trace[2].pc==0x18884&&f.sf_trace[3].pc==0x188b4);
 ++groups;fresh();conditional();f.clock_mode=1;f.sf_replace=1;wanted=100u>>(get(GP+72,1).value&31);T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT);T(f.sf_trace[3].pc==0x18864&&f.sf_trace[4].pc==0x1886c&&get(GP+108,4).value==wanted&&get(GP+382,1).value==0&&get(GP+380,2).value==0);
 ++groups;fresh();conditional();f.sf_move_gp=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT);T(get(GP+108,4).value==32000000&&get(RAM+0x506c,4).value==77&&get(RAM+0x517e,1).value==0&&f.main.r.gp.value==RAM+0x5000);
}
static void stops(void){
 ++groups;fresh();conditional();f.sf_stop_pc=0x1886c;f.stop_flow=RI_HALT;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT);T(f.sf_calls==1&&f.sf_writes==1&&get(GP+108,4).value==32000000&&f.mmio==0&&f.main.r.sp.value==RAM+0xffe0);
 ++groups;fresh();conditional();f.sf_stop_pc=0x1975e;f.stop_flow=RI_TRANSFER;T(ml_main_from_resident(&f.main,&f.ri)==RI_TRANSFER);T(f.sf_calls==2&&get(GP+382,1).value==4&&get(GP+380,2).value==0&&f.sf_writes==3&&f.mmio==0);
 ++groups;fresh();conditional();f.sf.budget=2;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT);T(f.sf.boundary==SF_BUDGET&&f.main.boundary==ML_PROVIDER_STOP&&f.sf_effects==2&&f.sf_calls==1&&f.main.r.sp.value==RAM+0xffe0);
 ++groups;fresh();conditional();f.main.budget=2;T(ml_main_from_resident(&f.main,&f.ri)==RI_LIMIT&&f.main.boundary==ML_BUDGET&&f.sf_effects==0&&f.main.r.ra.value==0x9258);
 ++groups;fresh();conditional();f.sf.profile=SF_UNKNOWN_IMAGE;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.sf.boundary==SF_BINDING&&f.sf_effects==0);
 ++groups;fresh();conditional();f.sf_unknown=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.sf.boundary==SF_UNKNOWN_CONDITION&&f.sf_effects==1&&f.sf_writes==0);
 ++groups;fresh();conditional();f.sf_bad_ra=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_TRANSFER&&f.main.boundary==ML_OTHER_RETURN&&f.main.return_target.value==0x9998&&f.ml_calls==1);
 ++groups;fresh();conditional();f.sf_unknown_ra=1;T(ml_main_from_resident(&f.main,&f.ri)==RI_HALT&&f.main.boundary==ML_UNKNOWN_CONTROL&&f.ml_calls==1);
}
static void file(const char *p,uint8_t *b,size_t n){FILE *fd=fopen(p,"rb");T(fd);T(fread(b,1,n,fd)==n);T(fgetc(fd)==EOF);T(fclose(fd)==0);}
int main(int argc,char **argv){T(argc==4);file(argv[1],runtime,sizeof runtime);file(argv[2],primary,sizeof primary);file(argv[3],tail,sizeof tail);guards();pipeline();stops();printf("{\"passed\":true,\"groups\":%u,\"assertions\":%u,\"actual_SF_bridge\":true,\"strict_source_zero_SF\":true,\"shared_RAM_CSR\":true,\"target_execution\":false,\"physical\":false}\n",groups,checks);return 0;}
