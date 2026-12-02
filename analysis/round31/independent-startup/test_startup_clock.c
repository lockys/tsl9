/* Independent SC fixture derived from 93 original Runtime instructions. */
#include "startup_clock.h"
#include <stdio.h>
#include <string.h>
#define FULL UINT32_MAX
#define BIT17 UINT32_C(0x20000)
#define BIT25 UINT32_C(0x2000000)
typedef struct {uint32_t address,value,known,site;int write;} event;
typedef struct {
 sc_machine machine;sc_backend io;uint32_t reg[3],known[3];event events[5000];
 unsigned events_count,reads,writes,poll,fresh,pll,sw;
 unsigned hse_after,pll_after,switch_after,wait_limit,fail_event;
 uint32_t generic_known,hse_known,fresh_known,pll_known,switch_known;
 int fresh_ready;da_flow fail;
} fixture;
static fixture f;static event baseline[5000];static unsigned checks,failures,groups;
#define CHECK(x) do{++checks;if(!(x)){++failures;if(failures<16)printf("FAIL line %u\n",(unsigned)__LINE__);}}while(0)
static unsigned index_of(uint32_t a){return (a-SC_CONTROL)/4;}
static unsigned push(uint32_t a,uint32_t v,uint32_t k,uint32_t site,int write){
 unsigned n=f.events_count++;if(n<5000){f.events[n].address=a;f.events[n].value=v;f.events[n].known=k;f.events[n].site=site;f.events[n].write=write;}return n+1;
}
static da_flow read_value(void*p,uint32_t a,unsigned width,uint32_t need,uint32_t site,da_scalar*out){
 unsigned idx=index_of(a);uint32_t value;uint32_t known;(void)p;CHECK(width==4&&need==0&&idx<3);++f.reads;
 value=f.reg[idx];known=f.generic_known;
 if(site==0x184f6){++f.poll;value=(value&~BIT17)|((f.hse_after&&f.poll>=f.hse_after)?BIT17:0);known=f.hse_known;}
 if(site==0x18510){++f.fresh;value=(value&~BIT17)|(f.fresh_ready?BIT17:0);known=f.fresh_known;}
 if(site==0x1852a)value=UINT32_C(0x11223344);
 if(site==0x18534)value=UINT32_C(0x55667788);
 if(site==0x1855a){++f.pll;value=(value&~BIT25)|((f.pll_after&&f.pll>=f.pll_after)?BIT25:0);known=f.pll_known;}
 if(site==0x18578){++f.sw;value=(value&~UINT32_C(12))|((f.switch_after&&f.sw>=f.switch_after)?8:0);known=f.switch_known;}
 out->value=value;out->known=known;
 if(push(a,value,known,site,0)==f.fail_event)return f.fail;
 if(f.wait_limit&&((site==0x1855a&&f.pll>f.wait_limit)||(site==0x18578&&f.sw>f.wait_limit)))return DA_HALT;
 return DA_RETURNED;
}
static da_flow write_value(void*p,uint32_t a,uint32_t v,unsigned width,uint32_t known,uint32_t site){
 unsigned idx=index_of(a);(void)p;CHECK(width==4&&idx<3);++f.writes;
 if(push(a,v,known,site,1)==f.fail_event)return f.fail;f.reg[idx]=v;f.known[idx]=known;return DA_RETURNED;
}
static void init(void){
 memset(&f,0,sizeof(f));f.generic_known=FULL;f.hse_known=BIT17;f.fresh_known=BIT17;f.pll_known=BIT25;f.switch_known=12;
 f.hse_after=f.pll_after=f.switch_after=1;f.fresh_ready=1;f.fail=DA_HALT;
 f.io.context=&f;f.io.read=read_value;f.io.write=write_value;sc_init(&f.machine,&f.io);
}
static void exact_order(void){
 static const uint32_t sites[33]={
 0x184a2,0x184ae,0x184b0,0x184b8,0x184ba,0x184c4,0x184c6,0x184d0,0x184d2,0x184dc,0x184e2,0x184e8,0x184ee,
 0x184f6,0x18510,0x1852a,0x18532,0x18534,0x18536,0x18538,0x1853e,0x18540,0x18544,0x18546,0x1854e,0x18550,0x18558,
 0x1855a,0x18564,0x1856c,0x1856e,0x18574,0x18578};
 unsigned i;init();++groups;CHECK(sc_run(&f.machine)==DA_RETURNED&&f.events_count==33&&f.reads==18&&f.writes==15);
 CHECK(f.machine.hse_iterations==1&&f.fresh==1&&f.pll==1&&f.sw==1);
 for(i=0;i<33;i++)CHECK(f.events[i].site==sites[i]);
 CHECK(f.events[16].write&&f.events[16].value==UINT32_C(0x11223344)&&f.events[18].write&&f.events[18].value==UINT32_C(0x55667788));
 CHECK(f.reg[0]==UINT32_C(0x1010001)&&f.reg[1]==UINT32_C(0x5569778a)&&f.reg[2]==UINT32_C(0x9f0000));
 memcpy(baseline,f.events,sizeof(baseline));
}
static void timeout_and_fresh(void){
 init();++groups;f.hse_after=0;CHECK(sc_run(&f.machine)==DA_RETURNED&&f.poll==4096&&f.fresh==1&&f.machine.hse_iterations==4096&&f.pll==1&&f.sw==1);
 init();f.fresh_ready=0;CHECK(sc_run(&f.machine)==DA_RETURNED&&f.poll==1&&f.fresh==1&&f.reads==8&&f.writes==7&&f.pll==0&&f.sw==0&&f.events_count==15);
 init();f.hse_after=4096;f.fresh_ready=0;CHECK(sc_run(&f.machine)==DA_RETURNED&&f.poll==4096&&f.fresh==1&&f.writes==7&&f.pll==0);
 init();f.hse_after=4097;f.fresh_ready=0;CHECK(sc_run(&f.machine)==DA_RETURNED&&f.poll==4096&&f.machine.hse_iterations==4096&&f.writes==7);
}
static void masks(void){
 init();++groups;f.generic_known=0;CHECK(sc_run(&f.machine)==DA_RETURNED);
 CHECK(f.events[1].known==1&&f.events[3].known==~UINT32_C(0xf8ff0000));
 CHECK(f.events[5].known==~UINT32_C(0xfef6ffff)&&f.events[7].known==~UINT32_C(0xfffbffff));
 CHECK(f.events[16].known==0&&f.events[18].known==0);
 CHECK(f.events[20].known==UINT32_C(0x400)&&f.events[22].known==~UINT32_C(0xffc0ffff)&&f.events[24].known==UINT32_C(0x290000));
 init();f.hse_known=0;CHECK(sc_run(&f.machine)==DA_HALT&&f.machine.boundary_va==0x18504&&f.machine.needed_mask==BIT17&&f.machine.hse_iterations==1&&f.events_count==14&&f.fresh==0);
 init();f.fresh_known=0;CHECK(sc_run(&f.machine)==DA_HALT&&f.machine.boundary_va==0x18516&&f.machine.needed_mask==BIT17&&f.events_count==15);
 init();f.pll_known=0;CHECK(sc_run(&f.machine)==DA_HALT&&f.machine.boundary_va==0x18560&&f.machine.needed_mask==BIT25&&f.writes==13);
 init();f.switch_known=8;CHECK(sc_run(&f.machine)==DA_HALT&&f.machine.boundary_va==0x1857c&&f.machine.needed_mask==12&&f.writes==15);
}
static void finite_waits(void){
 init();++groups;f.wait_limit=3;f.pll_after=0;CHECK(sc_run(&f.machine)==DA_HALT&&f.pll==4&&f.machine.boundary_va==0x1855a&&f.machine.needed_mask==0&&f.sw==0&&f.writes==13);
 init();f.wait_limit=3;f.switch_after=0;CHECK(sc_run(&f.machine)==DA_HALT&&f.sw==4&&f.machine.boundary_va==0x18578&&f.writes==15);
 init();f.wait_limit=3;f.switch_after=0;f.switch_known=8;CHECK(sc_run(&f.machine)==DA_HALT&&f.sw==4&&f.machine.boundary_va==0x18578);
}
static void prefix_stops(void){
 static const unsigned cut[7]={1,13,16,18,29,31,33};
 unsigned mode,k,i,j;uint32_t expected[3],expected_known[3];++groups;
 for(mode=0;mode<2;mode++)for(k=0;k<7;k++){
  init();f.fail_event=cut[k];f.fail=mode?DA_TRANSFER:DA_HALT;memset(expected,0,sizeof(expected));memset(expected_known,0,sizeof(expected_known));
  for(i=0;i+1<cut[k];i++)if(baseline[i].write){j=index_of(baseline[i].address);expected[j]=baseline[i].value;expected_known[j]=baseline[i].known;}
  CHECK(sc_run(&f.machine)==f.fail&&f.events_count==cut[k]);
  CHECK(f.machine.boundary_va==baseline[cut[k]-1].site&&f.machine.boundary_address==baseline[cut[k]-1].address&&f.machine.needed_mask==0);
  CHECK(memcmp(expected,f.reg,sizeof(expected))==0&&memcmp(expected_known,f.known,sizeof(expected_known))==0);
  if(mode){unsigned events=f.events_count;CHECK(sc_run(&f.machine)==DA_TRANSFER&&f.events_count==events);}
 }
}
int main(void){
 exact_order();timeout_and_fresh();masks();finite_waits();prefix_stops();
 printf("INDEPENDENT_STARTUP_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;
}
