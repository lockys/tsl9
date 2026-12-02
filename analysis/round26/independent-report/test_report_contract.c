#include "dnd_actions.h"
#include <stdio.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
#define AUTH UINT32_C(0x2000c790)
#define FULL UINT32_MAX
typedef struct { unsigned kind,width;uint32_t target,site,need,value,known,a[4];unsigned count; } event;
static uint8_t memory[65536],knowledge[65536];
/* Index128 is a zero sentinel for a missing site, so failed expectations do
   not themselves read outside the independent test's event log. */
static event events[129];static unsigned event_count,groups,checks,failures;
static da_machine machine;static da_backend backend;
static uint32_t clock_raw,clock_known,stop_site,mutate_on_schedule;
static da_scalar scheduled,callee;static da_flow stop_flow;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL %d %s\n",__LINE__,#x);}}while(0)
static void put(uint32_t a,uint32_t v,unsigned n,uint32_t k){unsigned i;for(i=0;i<n;i++){memory[a-RAM+i]=(uint8_t)(v>>(8*i));knowledge[a-RAM+i]=(uint8_t)(k>>(8*i));}}
static uint32_t get(uint32_t a,unsigned n){uint32_t v=0;unsigned i;for(i=0;i<n;i++)v|=(uint32_t)memory[a-RAM+i]<<(8*i);return v;}
static event *add(unsigned kind,uint32_t target,uint32_t site){event *e=&events[event_count<128?event_count++:127];memset(e,0,sizeof(*e));e->kind=kind;e->target=target;e->site=site;return e;}
static da_flow read_common(uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar *out){
 unsigned i;event *e=add(1,a,site);e->width=n;e->need=need;out->value=out->known=0;
 if(site==stop_site)return stop_flow;
 if(a<RAM||n>4||a>RAM+65536-n)return DA_HALT;
 for(i=0;i<n;i++){out->value|=(uint32_t)memory[a-RAM+i]<<(8*i);out->known|=(uint32_t)knowledge[a-RAM+i]<<(8*i);}
 return (out->known&need)==need?DA_RETURNED:DA_HALT;
}
#if defined(DA_EFFECTS_API_VERSION) && DA_EFFECTS_API_VERSION >= 2
static da_flow read_cb(void *p,uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar *out){(void)p;return read_common(a,n,need,site,out);}
static da_flow write_cb(void *p,uint32_t a,uint32_t v,unsigned n,uint32_t k,uint32_t site){
#else
static da_flow read_cb(void *p,uint32_t a,unsigned n,uint32_t need,uint32_t site,uint32_t *out){da_scalar r;da_flow f;(void)p;f=read_common(a,n,need,site,&r);*out=r.value;return f;}
static da_flow write_cb(void *p,uint32_t a,uint32_t v,unsigned n,uint32_t site){uint32_t k=FULL;
#endif
 event *e=add(2,a,site);(void)p;e->width=n;e->value=v;e->known=k;
 if(site==stop_site)return stop_flow;if(a<RAM||n>4||a>RAM+65536-n)return DA_HALT;put(a,v,n,k);return DA_RETURNED;
}
#if defined(DA_EFFECTS_API_VERSION) && DA_EFFECTS_API_VERSION >= 2
static da_flow call_cb(void *p,da_kind kind,uint32_t target,uint32_t site,const da_scalar *a,unsigned n,da_scalar *out){
#else
static da_flow call_cb(void *p,da_kind kind,uint32_t target,uint32_t site,const uint32_t *a,unsigned n,da_scalar *out){
#endif
 unsigned i;event *e=add(kind==DA_ROM?3:4,target,site);(void)p;e->count=n;for(i=0;i<n&&i<4;i++){
#if defined(DA_EFFECTS_API_VERSION) && DA_EFFECTS_API_VERSION >= 2
 e->a[i]=a[i].value;CHECK(a[i].known==FULL);
#else
 e->a[i]=a[i];
#endif
 }out->value=out->known=0;
 if(site==stop_site)return stop_flow;
 if(kind==DA_ROM&&target==124){out->value=clock_raw;out->known=clock_known;return DA_RETURNED;}
 if(kind==DA_NATIVE&&target==0x13160){*out=callee;return DA_RETURNED;}
 return DA_HALT;
}
#if defined(DA_EFFECTS_API_VERSION) && DA_EFFECTS_API_VERSION >= 2
static da_flow schedule_cb(void *p,uint32_t cb,uint32_t delay,uint32_t site,da_scalar *out){
#else
static da_flow schedule_cb(void *p,uint32_t cb,uint32_t delay,uint32_t site){
#endif
 event *e=add(5,cb,site);(void)p;e->a[0]=delay;e->count=1;
 if(site==stop_site)return stop_flow;
 if(mutate_on_schedule&&site==0x13466){put(AUTH+2,65534,2,FULL);put(AUTH+6,19,2,FULL);put(AUTH+9,0,1,FULL);put(AUTH+8,0,1,0);}
#if defined(DA_EFFECTS_API_VERSION) && DA_EFFECTS_API_VERSION >= 2
 *out=scheduled;
#endif
 return DA_RETURNED;
}
static void fixture(void){
 memset(memory,0,sizeof(memory));memset(knowledge,255,sizeof(knowledge));memset(events,0,sizeof(events));event_count=0;
 put(AUTH+2,65534,2,FULL);put(AUTH+6,65534,2,FULL);clock_raw=64;clock_known=FULL;stop_site=0;stop_flow=DA_HALT;mutate_on_schedule=0;
 scheduled.value=0xf0e1d2c3;scheduled.known=0x0f00ff00;callee.value=0xdeadbeef;callee.known=0x3333cccc;
 backend.context=0;backend.read=read_cb;backend.write=write_cb;backend.call=call_cb;backend.schedule=schedule_cb;da_init(&machine,&backend);
}
static void slot(unsigned i,uint16_t handle,uint8_t mode,uint8_t auth){put(AUTH+4*i+2,handle,2,FULL);put(AUTH+4*i+5,mode,1,FULL);put(AUTH+4*i+4,auth,1,FULL);}
static unsigned matches(unsigned kind,uint32_t target){unsigned i,n=0;for(i=0;i<event_count;i++)if(events[i].kind==kind&&events[i].target==target)++n;return n;}
static unsigned site_index(uint32_t site){unsigned i;for(i=0;i<event_count;i++)if(events[i].site==site)return i;return 128;}
static void simple_pending_and_preservation(void){da_scalar out;++groups;fixture();
 CHECK(da_run(&machine,0x133fa,0x12345678,&out)==DA_RETURNED);CHECK(out.value==0&&out.known==FULL);CHECK(event_count==2);
 CHECK(events[0].target==AUTH+2&&events[1].target==AUTH+6);CHECK(matches(5,0x13156)==0);
 fixture();slot(0,7,2,3);knowledge[AUTH+6-RAM]=0;
 CHECK(da_run(&machine,0x133fa,0,&out)==DA_RETURNED);CHECK(out.value==1&&out.known==FULL);CHECK(get(AUTH,1)==1);
 CHECK(matches(5,0x13156)==1&&site_index(0x13466)==4);CHECK(events[4].a[0]==300);CHECK(matches(1,AUTH+6)==0);
 fixture();put(AUTH,77,1,FULL);CHECK(da_run(&machine,0x13156,0xfedcba98,&out)==DA_RETURNED);CHECK(get(AUTH,1)==0);CHECK(out.value==0xfedcba98&&out.known==FULL);CHECK(event_count==1&&events[0].site==0x1315a);
}
static void slot_prefix_and_sentinel(void){da_scalar out;++groups;fixture();slot(0,65534,3,3);put(AUTH+4,0,2,0);
 CHECK(da_run(&machine,0x133fa,0,&out)==DA_RETURNED);CHECK(event_count==2&&out.value==0);CHECK(matches(1,AUTH+5)==0&&matches(1,AUTH+4)==0);
 fixture();slot(0,65535,2,1);CHECK(da_run(&machine,0x133fa,0,&out)==DA_RETURNED);CHECK(out.value==1&&matches(5,0x13156)==1);
 fixture();slot(0,9,0,0);put(AUTH+4,0,1,0);slot(1,11,0,0);put(AUTH+8,0,1,0);clock_raw=64;
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_RETURNED);CHECK(matches(1,AUTH+4)==0&&matches(1,AUTH+8)==0);CHECK(matches(4,0x13160)==1);
 fixture();slot(0,9,0,0);knowledge[AUTH+6-RAM]=0;
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_HALT);CHECK(machine.boundary_va==0x13426&&machine.boundary_address==AUTH+6);CHECK(matches(3,124)==0);
 fixture();slot(0,9,2,0);slot(1,11,3,2);
 CHECK(da_run(&machine,0x133fa,0,&out)==DA_RETURNED);CHECK(out.value==1);CHECK(site_index(0x1343e)<site_index(0x13462));CHECK(get(AUTH+4,1)==0&&get(AUTH+8,1)==2);
}
static void scalar_schedule_returns(void){da_scalar out;++groups;fixture();slot(0,7,1,1);slot(1,8,0,0);
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_RETURNED);CHECK(out.value==scheduled.value&&out.known==scheduled.known);
 CHECK(matches(5,0x13156)==1&&matches(5,0x13160)==1&&matches(3,124)==0);CHECK(events[site_index(0x13bb2)].a[0]==100);
 fixture();slot(0,7,0,0);clock_raw=16;put(GP+344,0,4,FULL);
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_RETURNED);CHECK(out.value==scheduled.value&&out.known==scheduled.known);CHECK(matches(5,0x13160)==1&&get(GP+344,4)==0);CHECK(events[site_index(0x13bb2)].a[0]==35);
 fixture();slot(0,7,1,1);slot(1,8,0,0);scheduled.known=0;
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_RETURNED);CHECK(out.value==scheduled.value&&out.known==0);
 fixture();slot(0,7,1,1);scheduled.known=0;
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_RETURNED);CHECK(out.value==1&&out.known==FULL);CHECK(matches(5,0x13160)==0);
}
static void clock_words_and_minimal_input(void){static const uint32_t raw[]={0,1,15,16,55,56,0x19999999,0x1999999a,0x7fffffff,0x80000000,0xffffffff};da_scalar out;unsigned i;++groups;
 for(i=0;i<sizeof(raw)/sizeof(raw[0]);i++){fixture();clock_raw=raw[i];CHECK(da_run(&machine,0x81b0,0,&out)==DA_RETURNED);CHECK(out.value==(uint32_t)(raw[i]*UINT32_C(10))>>4);CHECK(out.known==FULL&&out.value<=0x0fffffff);CHECK(event_count==1&&events[0].kind==3&&events[0].target==124&&events[0].site==0x81ba&&events[0].count==0);}
 fixture();clock_raw=0xfedcba98;clock_known=0x7fffffff;
 CHECK(da_run(&machine,0x81b0,0,&out)==DA_RETURNED);CHECK(out.value==(uint32_t)(clock_raw*UINT32_C(10))>>4&&out.known==FULL);
 fixture();clock_known=0;CHECK(da_run(&machine,0x81b0,0,&out)==DA_HALT);CHECK(machine.boundary_va==0x81ba);
}
static void delay_boundary_wrap_and_direct_result(void){static const uint32_t delta[]={0,1,34,35,36,0xffffffff};unsigned i;da_scalar out;++groups;
 for(i=0;i<sizeof(delta)/sizeof(delta[0]);i++){fixture();slot(0,7,0,0);clock_raw=56;put(GP+344,35-delta[i],4,FULL);
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_RETURNED);
 if(delta[i]<=34){CHECK(matches(5,0x13160)==1&&matches(4,0x13160)==0);CHECK(out.value==scheduled.value&&out.known==scheduled.known);CHECK(get(GP+344,4)==35-delta[i]);}
 else{CHECK(matches(5,0x13160)==0&&matches(4,0x13160)==1);CHECK(get(GP+344,4)==35);CHECK(site_index(0x13bce)<site_index(0x13bd6));CHECK(out.value==callee.value&&out.known==callee.known);CHECK(events[site_index(0x13bd6)].count==1&&events[site_index(0x13bd6)].a[0]==0);}}
}
static void scheduler_mutation_reloads_slots(void){da_scalar out;++groups;fixture();slot(0,7,3,1);mutate_on_schedule=1;
 CHECK(da_run(&machine,0x13b5c,0,&out)==DA_RETURNED);CHECK(matches(5,0x13156)==1&&matches(5,0x13160)==1);
 CHECK(matches(1,AUTH+2)==2&&matches(1,AUTH+6)==1&&matches(1,AUTH+9)==1);CHECK(matches(1,AUTH+8)==0);CHECK(events[site_index(0x13bb2)].a[0]==100);
}
static void prefix_halt_transfer(void){da_scalar out;unsigned flow;++groups;
 for(flow=0;flow<2;flow++){fixture();slot(0,7,1,1);stop_site=0x13466;stop_flow=flow?DA_TRANSFER:DA_HALT;
 CHECK(da_run(&machine,0x13b5c,0,&out)==stop_flow);CHECK(get(AUTH,1)==1);CHECK(matches(5,0x13156)==1&&matches(1,AUTH+2)==1);CHECK(machine.boundary_va==0x13466);
 if(flow){unsigned before=event_count;CHECK(da_run(&machine,0x13156,0,&out)==DA_TRANSFER);CHECK(event_count==before&&get(AUTH,1)==1);}
 fixture();slot(0,7,0,0);clock_raw=56;stop_site=0x13bd6;stop_flow=flow?DA_TRANSFER:DA_HALT;
 CHECK(da_run(&machine,0x13b5c,0,&out)==stop_flow);CHECK(get(GP+344,4)==35);CHECK(machine.boundary_va==0x13bd6&&machine.boundary_address==0);CHECK(events[event_count-1].kind==4&&events[event_count-1].target==0x13160);
 fixture();slot(0,7,0,0);clock_raw=16;stop_site=0x13bb2;stop_flow=flow?DA_TRANSFER:DA_HALT;
 CHECK(da_run(&machine,0x13b5c,0,&out)==stop_flow);CHECK(get(GP+344,4)==0);CHECK(machine.boundary_va==0x13bb2);
 }
}
int main(void){simple_pending_and_preservation();slot_prefix_and_sentinel();scalar_schedule_returns();clock_words_and_minimal_input();delay_boundary_wrap_and_direct_result();scheduler_mutation_reloads_slots();prefix_halt_transfer();printf("INDEPENDENT_REPORT_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;}
