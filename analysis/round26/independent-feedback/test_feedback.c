#include "dnd_actions.h"
#include <stdio.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
#define CFG UINT32_C(0x20005000)
#define ALT UINT32_C(0x20005100)
#define HEAP UINT32_C(0x20009000)
#define PAT UINT32_C(0x2000bebc)
#define FULL UINT32_MAX
typedef struct {unsigned op;da_kind kind;uint32_t a,v,k,site;unsigned n,argc;da_scalar args[3];} event;
static unsigned groups,checks,failures,used,fail_index;
static int fail_transfer,mutate_alloc_cfg;
static uint8_t ram[65536],known[65536],initial_ram[65536],initial_known[65536],expect_ram[65536],expect_known[65536];
static event events[512],golden[512];
static da_machine machine;static da_backend io;
static da_scalar allocation,mmio_value;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line=%d %s\n",__LINE__,#x);}}while(0)
static uint32_t mask(unsigned n){return n==4?FULL:((UINT32_C(1)<<(n*8))-1);}
static void putk(uint32_t a,uint32_t v,uint32_t k,unsigned n){unsigned i;for(i=0;i<n;i++){ram[a-RAM+i]=(uint8_t)(v>>(i*8));known[a-RAM+i]=(uint8_t)(k>>(i*8));}}
static void put(uint32_t a,uint32_t v,unsigned n){putk(a,v,FULL,n);}
static uint32_t get(uint32_t a,unsigned n){unsigned i;uint32_t v=0;for(i=0;i<n;i++)v|=(uint32_t)ram[a-RAM+i]<<(i*8);return v;}
static uint32_t getk(uint32_t a,unsigned n){unsigned i;uint32_t v=0;for(i=0;i<n;i++)v|=(uint32_t)known[a-RAM+i]<<(i*8);return v;}
static event *record(unsigned op,uint32_t a,unsigned n,uint32_t v,uint32_t k,uint32_t site){
 event *e;if(used>=512)return NULL;e=&events[used++];memset(e,0,sizeof(*e));e->op=op;e->a=a;e->n=n;e->v=v&mask(n);e->k=k&mask(n);e->site=site;return e;
}
static da_flow stop(void){return used==fail_index?(fail_transfer?DA_TRANSFER:DA_HALT):DA_RETURNED;}
static int span(uint32_t a,unsigned n){return n&&n<=4&&a>=RAM&&a<=RAM+65536-n;}
static da_flow read_ram(void *ctx,uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar *out){
 uint32_t k,v;(void)ctx;if(!span(a,n))return DA_HALT;k=getk(a,n);v=get(a,n);if(!record(1,a,n,v,k,site))return DA_HALT;if(stop()!=DA_RETURNED)return stop();out->value=v;out->known=k|~mask(n);return (k&need)==need?DA_RETURNED:DA_HALT;
}
static da_flow write_ram(void *ctx,uint32_t a,uint32_t v,unsigned n,uint32_t k,uint32_t site){
 (void)ctx;if(!record(2,a,n,v,k,site))return DA_HALT;if(stop()!=DA_RETURNED)return stop();if(!span(a,n))return DA_HALT;putk(a,v,k,n);return DA_RETURNED;
}
static da_flow call(void *ctx,da_kind kind,uint32_t target,uint32_t site,const da_scalar *args,unsigned n,da_scalar *out){
 unsigned i;event *e;(void)ctx;e=record(3,target,4,0,0,site);if(!e)return DA_HALT;e->kind=kind;e->argc=n;for(i=0;i<n&&i<3;i++)e->args[i]=args[i];if(stop()!=DA_RETURNED)return stop();out->value=out->known=0;
 if(kind==DA_ROM){
  CHECK(n==1);if(target==104)return DA_RETURNED;
  if(target==112){*out=allocation;if(mutate_alloc_cfg){put(GP+84,ALT,4);put(ALT+2,1,1);}return DA_RETURNED;}
 }else if(kind==DA_MMIO_READ){CHECK(n==1&&args[0].value==16&&args[0].known==FULL);*out=mmio_value;return DA_RETURNED;}
 else if(kind==DA_MMIO_WRITE){CHECK(n==2&&args[1].value==16&&args[1].known==FULL);return DA_RETURNED;}
 return DA_HALT;
}
static da_flow schedule(void *ctx,uint32_t cb,uint32_t delay,uint32_t site,da_scalar *out){(void)ctx;(void)cb;(void)delay;(void)site;out->value=out->known=0;return DA_HALT;}
static void fixture(void){
 memset(ram,0xa5,sizeof(ram));memset(known,255,sizeof(known));memset(events,0,sizeof(events));used=fail_index=0;fail_transfer=mutate_alloc_cfg=0;
 allocation.value=HEAP;allocation.known=FULL;mmio_value.value=0xb7b6;mmio_value.known=FULL;
 put(GP+84,CFG,4);put(CFG+2,1,1);put(PAT+4,0,1);put(PAT+16,0,4);put(PAT+12,0x12345678,4);
 io.context=NULL;io.read=read_ram;io.write=write_ram;io.call=call;io.schedule=schedule;da_init(&machine,&io);
}
static da_flow run(uint32_t entry,uint32_t raw,da_scalar *out){return da_run(&machine,entry,raw,out);}
static event *at_site(uint32_t site){unsigned i;for(i=0;i<used;i++)if(events[i].site==site)return &events[i];return NULL;}
static unsigned op_count(unsigned op){unsigned i,n=0;for(i=0;i<used;i++)n+=events[i].op==op;return n;}
static unsigned call_count(da_kind kind){unsigned i,n=0;for(i=0;i<used;i++)n+=events[i].op==3&&events[i].kind==kind;return n;}
static void raw_vectors(void){
 static const uint32_t v[]={0,1,2,19,20,255,256,65536,FULL};unsigned i,j;da_scalar out;++groups;
 for(i=0;i<sizeof(v)/sizeof(v[0]);i++){
  uint32_t raw=v[i],terminal=raw<=19?raw*6:6,tail=raw<=19?terminal+2:8;event *e;fixture();
  CHECK(run(0x9432,raw,&out)==DA_RETURNED);CHECK(out.value==HEAP&&out.known==FULL);CHECK(get(PAT+16,4)==HEAP);
  e=at_site(0x9430);CHECK(e!=NULL);if(e)CHECK(e->kind==DA_ROM&&e->a==112&&e->argc==1&&e->args[0].value==(raw<=19?(raw+1)*6:12)&&e->args[0].known==FULL);
  if(raw<=19){for(j=0;j<raw;j++){CHECK(get(HEAP+j*6,2)==3000);CHECK(get(HEAP+j*6+2,2)==40);CHECK(get(HEAP+j*6+4,2)==80);}CHECK(get(HEAP+terminal,2)==0);}
  else{CHECK(get(HEAP,2)==3000);CHECK(get(HEAP+2,2)==(raw&65535));CHECK(get(HEAP+4,2)==0);CHECK(get(HEAP+6,2)==0);}
  for(j=tail;j<(raw<=19?(raw+1)*6:12);j++)CHECK(get(HEAP+j,1)==0xa5);
  CHECK(get(PAT,4)==0&&get(PAT+5,1)==0&&get(PAT+6,1)==0);
  CHECK(call_count(DA_NATIVE)==0&&call_count(DA_MMIO_READ)==1&&call_count(DA_MMIO_WRITE)==2);
 }
}
static void allocation_and_null(void){
 da_scalar out;event *e;++groups;fixture();allocation.value=0;putk(GP+84,0,0,4);
 CHECK(run(0x9432,1,&out)==DA_RETURNED);CHECK(out.value==0&&out.known==FULL);CHECK(get(PAT+16,4)==0);CHECK(op_count(2)==1&&call_count(DA_MMIO_READ)==0&&call_count(DA_MMIO_WRITE)==0);CHECK(at_site(0x938c)==NULL);
 fixture();allocation.value=0x1234;allocation.known=0x00ff00ff;
 CHECK(run(0x93ee,UINT32_C(0x80000001),&out)==DA_RETURNED);CHECK(out.value==allocation.value&&out.known==allocation.known);e=at_site(0x9430);CHECK(e&&e->args[0].value==6&&e->args[0].known==FULL);CHECK(get(PAT+16,4)==0);CHECK(op_count(2)==0);
 fixture();put(PAT+16,HEAP+0x100,4);
 CHECK(run(0x93ee,3,&out)==DA_RETURNED);CHECK(out.value==HEAP);CHECK(get(PAT+16,4)==0&&get(PAT+12,4)==0);
 e=at_site(0x9408);CHECK(e&&e->args[0].value==HEAP+0x100&&e->args[0].known==FULL);CHECK(at_site(0x93d2)&&at_site(0x93d6)&&at_site(0x93da)&&at_site(0x93e8));
 fixture();putk(PAT+16,0x1000,0x1000,4);CHECK(run(0x93ee,3,&out)==DA_RETURNED);e=at_site(0x9408);CHECK(e&&e->args[0].value==0x1000&&e->args[0].known==0x1000);
 fixture();putk(PAT+16,0,0,4);CHECK(run(0x93ee,3,&out)==DA_HALT);CHECK(machine.boundary_va==0x9400&&call_count(DA_ROM)==0);
}
static void start_stop_masks(void){
 da_scalar out;event *e;++groups;fixture();put(CFG+2,0,1);put(PAT+4,0,1);
 CHECK(run(0x9388,0x12345678,&out)==DA_RETURNED);CHECK(out.value==0x12345678&&out.known==FULL);CHECK(used==3&&op_count(2)==0);
 fixture();putk(CFG+2,0,0,1);putk(PAT+4,1,1,1);mmio_value.value=0xffff;mmio_value.known=0;
 CHECK(run(0x9388,77,&out)==DA_RETURNED);CHECK(at_site(0x938e)&&at_site(0x9396));e=at_site(0x93c6);CHECK(e&&e->args[0].value==65535&&(e->args[0].known&65535)==1);
 fixture();putk(CFG+2,1,1,1);putk(PAT+4,0,0,1);CHECK(run(0x9388,77,&out)==DA_RETURNED);
 fixture();putk(CFG+2,0,0,1);put(PAT+4,0,1);CHECK(run(0x9388,77,&out)==DA_HALT);CHECK(machine.boundary_va==0x939c&&used==3);
 fixture();mmio_value.value=0x12345679;mmio_value.known=0;CHECK(run(0x93cc,99,&out)==DA_RETURNED);CHECK(out.value==99&&out.known==FULL);e=at_site(0x93e8);CHECK(e&&e->args[0].value==0x5678&&(e->args[0].known&65535)==1);
 e=at_site(0x93d2);CHECK(e&&e->args[0].value==65535&&(e->args[0].known&65535)==65535);CHECK(used==4);
 fixture();mutate_alloc_cfg=1;put(CFG+2,0,1);put(PAT+4,0,1);CHECK(run(0x9432,1,&out)==DA_RETURNED);CHECK(get(GP+84,4)==ALT&&at_site(0x938e)&&at_site(0x938e)->a==ALT+2&&at_site(0x93c6));
}
static void partial_allocation(void){
 static const uint32_t raw[]={0,1,20};static const uint32_t site[]={0x9478,0x9488,0x94b0};unsigned i;da_scalar out;++groups;
 for(i=0;i<3;i++){
  fixture();allocation.value=0;allocation.known=0;CHECK(run(0x9432,raw[i],&out)==DA_HALT);CHECK(machine.boundary_va==(raw[i]<=19?0x9458u:0x94a8u));CHECK(get(PAT+16,4)==0&&getk(PAT+16,4)==0);CHECK(at_site(raw[i]<=19?0x9454:0x94a4)!=NULL);
  fixture();allocation.value=0x1000;allocation.known=0x1000;CHECK(run(0x9432,raw[i],&out)==DA_HALT);CHECK(machine.boundary_va==site[i]);CHECK(get(PAT+16,4)==0x1000&&getk(PAT+16,4)==0x1000);CHECK(op_count(2)==1);
 }
}
static void prefix_failures(void){
 static const uint32_t sites[]={0x93fc,0x9408,0x940e,0x9416,0x93d2,0x93d6,0x93da,0x93e8,0x9430,0x9454,0x9488,0x948c,0x9490,0x9478,0x938c,0x938e,0x9396,0x93a2,0x93aa,0x93b2,0x93ba,0x93be,0x93c6};
 unsigned length,i,j,t;da_scalar out;uint32_t expected_site;++groups;
 fixture();put(PAT+16,HEAP+0x100,4);memcpy(initial_ram,ram,sizeof(ram));memcpy(initial_known,known,sizeof(known));
 CHECK(run(0x9432,1,&out)==DA_RETURNED);length=used;memcpy(golden,events,sizeof(events));CHECK(length==sizeof(sites)/sizeof(sites[0]));for(i=0;i<length&&i<sizeof(sites)/sizeof(sites[0]);i++)CHECK(events[i].site==sites[i]);
 for(t=0;t<2;t++)for(i=1;i<=length;i++){
  fixture();put(PAT+16,HEAP+0x100,4);fail_index=i;fail_transfer=(int)t;
  CHECK(run(0x9432,1,&out)==(t?DA_TRANSFER:DA_HALT));CHECK(used==i);expected_site=golden[i-1].site;CHECK(machine.boundary_va==expected_site);CHECK(memcmp(events,golden,i*sizeof(event))==0);
  memcpy(expect_ram,initial_ram,sizeof(ram));memcpy(expect_known,initial_known,sizeof(known));
  for(j=0;j+1<i;j++)if(golden[j].op==2){unsigned k;for(k=0;k<golden[j].n;k++){expect_ram[golden[j].a-RAM+k]=(uint8_t)(golden[j].v>>(k*8));expect_known[golden[j].a-RAM+k]=(uint8_t)(golden[j].k>>(k*8));}}
  CHECK(memcmp(ram,expect_ram,sizeof(ram))==0);CHECK(memcmp(known,expect_known,sizeof(known))==0);
  if(t){unsigned before=used;CHECK(run(0x9432,1,&out)==DA_TRANSFER&&used==before);}
 }
}
int main(void){
 volatile unsigned api=DA_EFFECTS_API_VERSION;CHECK(api==2);CHECK(da_recognizes(0x9432)&&da_recognizes(0x93ee)&&da_recognizes(0x9388)&&da_recognizes(0x93cc));
 raw_vectors();allocation_and_null();start_stop_masks();partial_allocation();prefix_failures();
 printf("INDEPENDENT_FEEDBACK_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;
}

