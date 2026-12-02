#include "system_clock_query.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define Q(x) do { ++checks; if(!(x)){fprintf(stderr,"own line%d: %s\n",__LINE__,#x);exit(1);} } while(0)
static ri_value w(uint32_t v){ri_value r={v,UINT32_MAX};return r;}
typedef struct {sf_request log[32];unsigned n;ri_value first,mult,select,choose,extra,prescale,table,global;uint32_t writes[4];unsigned wn,changegp,clobber,stop_pc;ri_flow stop_flow;} fixture;
static fixture f;static sf_model m;
static ri_flow provider(void *ctx,sf_model *s,const sf_request *q,ri_value *out){
 (void)ctx;Q(f.n<32);f.log[f.n++]=*q;
 if(q->pc==f.stop_pc)return f.stop_flow;
 switch(q->pc){
 case 0x18838:*out=f.first;break;case 0x18882:*out=f.mult;break;case 0x18884:*out=f.select;break;
 case 0x188b4:*out=f.choose;break;case 0x188ce:*out=f.extra;break;case 0x1889e:*out=f.extra;break;
 case 0x18858:*out=f.prescale;break;case 0x18864:*out=f.table;break;
 case 0x1886c:*out=f.global;if(f.clobber)s->r.a[4]=w(2);break;
 case 0x19740:*out=f.global;break;
 case 0x18850:case 0x18872:case 0x19752:case 0x1975e:
  Q(f.wn<4);f.writes[f.wn++]=q->data.value;
  if(q->pc==0x18850&&f.changegp)s->r.gp=w(0x20005000);
  if(q->pc==0x19752&&f.clobber)s->r.a[5]=w(123);
  break;
 case 0x18876:case 0x19762:break;
 default:Q(0);
 }return RI_RETURNED;
}
static void fresh(void){sf_backend b;memset(&f,0,sizeof f);b.context=&f;b.effect=provider;sf_init(&m,SF_ID2966_0EE64183,&b);m.flow=RI_RETURNED;m.r.gp=w(0x20004000);m.r.sp=w(0x2000ff00);m.r.ra=w(0x9259);m.r.a[0]=w(0xabcdef01);f.first=w(0);f.mult=w(0);f.select=w(0);f.choose=w(0);f.extra=w(0);f.prescale=w(0);f.table=w(0);f.global=w(8000000);}
static unsigned at(uint32_t pc){unsigned i;for(i=0;i<f.n;i++)if(f.log[i].pc==pc)return i;Q(0);return 0;}
static void independent_reload(void){++groups;fresh();f.first=w(4);f.prescale=w(15<<4);f.table=w(33);f.global=w(0x80000000);Q(sf_query_18834(&m)==RI_RETURNED);Q(f.wn==2&&f.writes[0]==32000000&&f.writes[1]==0x40000000);Q(f.log[at(0x18864)].address.value==0x2000404f);Q(at(0x18850)<at(0x18858)&&at(0x18858)<at(0x18864)&&at(0x18864)<at(0x1886c));Q(m.r.a[0].value==0xabcdef01&&m.r.sp.value==0x2000ff00&&m.return_target.value==0x9258);}
static void pll_fresh(void){++groups;fresh();f.first=w(8);f.mult=w(15<<18);f.select=w(0x10000);f.choose=w(0xc00000);Q(sf_query_18834(&m)==RI_RETURNED);Q(f.writes[0]==288000000);Q(at(0x18882)<at(0x18884)&&at(0x18884)<at(0x188b4));fresh();f.first=w(8);f.mult=w(2<<18);f.select=w(0x10000);f.choose=w(0);f.extra=w(1<<17);Q(sf_query_18834(&m)==RI_RETURNED&&f.writes[0]==16000000);Q(at(0x188b4)<at(0x188ce));fresh();f.first=w(8);f.mult=w(0);f.select=w(0);f.extra=w(16);Q(sf_query_18834(&m)==RI_RETURNED&&f.writes[0]==16000000);Q(f.log[at(0x1889e)].address.value==0x40023800);}
static void live_environment(void){++groups;fresh();f.changegp=1;f.table=w(1);f.global=w(256);f.clobber=1;Q(sf_query_18834(&m)==RI_RETURNED);Q(f.log[at(0x18850)].address.value==0x2000406c);Q(f.log[at(0x18864)].address.value==0x20005040);Q(f.log[at(0x1886c)].address.value==0x2000506c);Q(f.log[at(0x18872)].address.value==0x2000506c&&f.writes[1]==64);Q(f.log[at(0x1886c)].registers.a[4].value==1&&m.r.a[4].value==2);}
static void partial_conditions(void){unsigned i;++groups;fresh();f.first.value=4;f.first.known=4;Q(sf_query_18834(&m)==RI_HALT&&m.boundary_pc==0x1883e&&f.n==1&&f.wn==0);fresh();f.first.value=0;f.first.known=12;Q(sf_query_18834(&m)==RI_RETURNED&&f.writes[0]==8000000);fresh();f.first=w(8);f.mult.value=0;f.mult.known=UINT32_MAX^((uint32_t)3<<18);f.select=w(0);f.extra=w(0);Q(sf_query_18834(&m)==RI_RETURNED);for(i=2;i<=5;i++)Q(!((f.log[at(0x18850)].data.value^(i*4000000))&f.log[at(0x18850)].data.known));fresh();f.table.value=0;f.table.known=UINT32_MAX^1u;f.global=w(256);Q(sf_query_18834(&m)==RI_RETURNED);Q(!((m.r.a[5].value^128)&m.r.a[5].known)&&!((m.r.a[5].value^256)&m.r.a[5].known));}
static void derive_width_and_live(void){++groups;fresh();f.global=w(UINT32_MAX);Q(sf_derive_1973c(&m)==RI_RETURNED);Q(f.wn==2&&f.writes[0]==24&&f.writes[1]==24000);Q(f.log[at(0x19752)].kind==SF_WRITE8&&f.log[at(0x19752)].address.value==0x2000417e);Q(f.log[at(0x1975e)].kind==SF_WRITE16&&f.log[at(0x1975e)].address.value==0x2000417c);Q(m.r.sp.value==0x2000ff00&&m.r.a[0].value==0xabcdef01);fresh();f.global=w(8000000);f.clobber=1;Q(sf_derive_1973c(&m)==RI_RETURNED&&f.writes[0]==1&&f.writes[1]==(123000u&65535u));}
static void prefixes(void){++groups;fresh();m.budget=2;Q(sf_query_18834(&m)==RI_LIMIT&&m.boundary_pc==0x18858&&f.n==2&&f.wn==1);Q(m.r.a[5].value==0x40021000);fresh();f.stop_pc=0x18864;f.stop_flow=RI_TRANSFER;Q(sf_query_18834(&m)==RI_TRANSFER&&f.wn==1&&f.n==4);fresh();f.stop_pc=0x18850;f.stop_flow=RI_HALT;Q(sf_query_18834(&m)==RI_HALT&&f.n==2&&f.wn==0);fresh();m.profile=SF_UNKNOWN_IMAGE;Q(sf_query_18834(&m)==RI_HALT&&f.n==0&&m.boundary==SF_BINDING);}
static void bridge(void){ml_model c;ml_request q;ml_call_result out;++groups;fresh();memset(&c,0,sizeof c);memset(&q,0,sizeof q);memset(&out,0,sizeof out);c.profile=ML_ID2966_0EE64183;c.flow=RI_RETURNED;c.r=m.r;c.r.ra=w(0x9258);q.pc=0x9254;q.kind=ML_CALL;q.target=w(0x18834);q.raw_target.value=0x18834;q.raw_target.known=UINT32_MAX^1u;q.continuation=w(0x9258);Q(sf_ml_init_call(&m,&c,&q,&out)==RI_RETURNED&&out.returned_to.value==0x9258);Q(c.r.a[0].value==0xabcdef01&&c.r.sp.value==0x2000ff00);fresh();q.pc=0x9258;Q(sf_ml_init_call(&m,&c,&q,&out)==RI_HALT&&m.boundary==SF_BINDING&&f.n==0);}
int main(void){independent_reload();pll_fresh();live_environment();partial_conditions();derive_width_and_live();prefixes();bridge();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true}\n",groups,checks);return 0;}
