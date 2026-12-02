/* Independent instruction-derived R27 tests; synthetic data only. */
#include "report_packet.h"
#include <stdio.h>
#include <string.h>

#define U(x) UINT32_C(x)
#define FULL UINT32_MAX
static unsigned checks,failures,groups;
#define CHECK(x) do { ++checks; if(!(x)){++failures;if(failures<=12)printf("FAIL line %u\n",(unsigned)__LINE__);} } while(0)
typedef struct {
 rp_machine machine;uint8_t scratch[84],known[84],dependency[8],depknown[8];
 uint8_t sent[2][76],sentknown[2][76];uint16_t handles[2];
 unsigned invokes,replies,reads,prefix_calls,identity_calls,fixed_calls;
 unsigned fail_invoke,zero_calls,bad_zero,copy_partial,prefix_partial,live,split17,raw,unclaimed;
 unsigned read17,fail_reply,flow_transfer;
 uint32_t fail_read_site,unknown_address,unknown_mask,timer_raw,timer_known;
 uint32_t config0,config1,copy_source[2][2],site[32],target[32],length[32];
 uint32_t first_handle,second_handle,second_filter,second_auth,auth0,handle_reload;
} fixture;

static da_flow failflow(const fixture *f){return f->flow_transfer?DA_TRANSFER:DA_HALT;}
static da_flow read_memory(void *context,uint32_t address,unsigned width,uint32_t needed,uint32_t site,da_scalar *out){
 fixture *f=(fixture*)context;uint32_t value=0,mask=width==4?FULL:((U(1)<<(width*8))-1);(void)needed;++f->reads;
 if(f->fail_read_site==site)return failflow(f);
 if(address==U(0x2000c792))value=site==0x133ae&&f->handle_reload?f->handle_reload:f->first_handle;
 else if(address==U(0x2000c796))value=f->second_handle;
 else if(address==U(0x2000c795))value=0;
 else if(address==U(0x2000c799))value=f->second_filter;
 else if(address==U(0x2000c794))value=f->auth0;
 else if(address==U(0x2000c798))value=f->second_auth;
 else if(address==U(0x20004054)){
  value=f->config0;if(f->live&&(site==0x13330||site==0x1339a))value=f->config1;
 }
 else if(address==f->config0+4)value=f->live?8:0;
 else if(address==f->config1+4)value=0;
 else if(address>=U(0x200040c1)&&address<=U(0x200040c3))value=0;
 else if(address==U(0x2000416d))value=9;
 else if(address==U(0x2000bfb1))value=0x3f;
 else if(address==U(0x2000c91c)){
  ++f->read17;value=f->split17?(f->read17&1?1:2):0;
 }
 else if(f->raw){
  if(address==U(0x20004116))value=0x7e;
  else if(address==U(0x200040c4))value=0x3d;
  else if(address==U(0x20004117))value=0x1a;
  else if(address==U(0x20004164))value=0x0b;
  else if(address==U(0x2000bf12))value=3;
  else if(address==U(0x2000bf26))value=1;
  else if(address==U(0x2000416c))value=0x82;
  else if(address==U(0x2000bf99))value=0x7c;
  else if(address==U(0x2000bf9e))value=0x31;
  else if(address==U(0x2000bf9b))value=0x1c;
  else if(address==U(0x2000bfa0))value=0x0b;
  else if(address==U(0x2000bee0))value=5;
  else if(address==U(0x20004115))value=3;
 }
 if(address==f->unknown_address)mask=f->unknown_mask;
 out->value=value;out->known=mask;return DA_RETURNED;
}
static da_flow invoke(void *context,const rp_request *request,rp_result *out){
 fixture *f=(fixture*)context;unsigned n=f->invokes++,i;uint32_t base=0;
 CHECK(n<32);if(n<32){f->site[n]=request->callsite;f->target[n]=request->target;f->length[n]=request->buffer_length;}
 out->scalar.value=0;out->scalar.known=0;out->memory_effects=0;
 if(f->fail_invoke&&f->invokes==f->fail_invoke)return failflow(f);
 if(request->target==96){
  CHECK(request->callsite==0x16f36&&request->argument_count==2);
  CHECK(request->arguments[0].value==9&&request->arguments[0].known==FULL);
  CHECK(request->arguments[1].value==1&&request->arguments[1].known==FULL);
  CHECK(request->buffer==0&&request->buffer_length==0);
  out->scalar.value=f->timer_raw;out->scalar.known=f->timer_known;return DA_RETURNED;
 }
 CHECK(request->target==72||request->target==76);
 CHECK(request->argument_count==3&&request->arguments[0].value==0&&request->arguments[0].known==0);
 CHECK(request->arguments[1].known==FULL&&request->arguments[2].known==FULL);
 CHECK(request->arguments[2].value==request->buffer_length&&request->buffer_known!=0&&request->buffer!=0);
 if(f->unclaimed&&f->invokes==f->unclaimed)return DA_RETURNED;
 out->memory_effects=1;
 if(request->target==72){
  ++f->zero_calls;CHECK(request->arguments[1].value==0);
  for(i=0;i<request->buffer_length;i++){request->buffer[i]=0;request->buffer_known[i]=255;}
  if(f->bad_zero==f->zero_calls){request->buffer[0]=1;request->buffer_known[0]=f->bad_zero==1?255:0;}
  return DA_RETURNED;
 }
 if(request->callsite==0x9db4){
  ++f->prefix_calls;CHECK(request->buffer==f->dependency&&request->buffer_known==f->depknown&&request->buffer_length==8);
  CHECK(request->arguments[1].value==U(0x08077b00));base=0x21;
 }
 else if(request->callsite==0x92b4){++f->identity_calls;CHECK(request->arguments[1].value==U(0x1ffff7ec)&&request->buffer_length==8);base=1;}
 else if(request->callsite==0x92ce){++f->identity_calls;CHECK(request->arguments[1].value==U(0x1ffff7e8)&&request->buffer_length==6);base=0x31;}
 else if(request->callsite==0x131cc){++f->fixed_calls;CHECK(request->arguments[1].value==U(0x2000bf44)&&request->buffer_length==19);base=0x60;}
 else if(request->callsite==0x13398||request->callsite==0x133aa){
  unsigned j=request->callsite==0x13398?0:1;CHECK(f->replies<2);f->copy_source[f->replies][j]=request->arguments[1].value;
  CHECK(request->buffer_length==16);base=j?0xa0:0x80;
 }
 else CHECK(0);
 for(i=0;i<request->buffer_length;i++){
  request->buffer[i]=(uint8_t)(base+i);request->buffer_known[i]=255;
  if(request->callsite==0x9db4&&f->prefix_partial&&i>=2)request->buffer_known[i]=0;
 }
 if(request->callsite==0x92b4&&f->copy_partial)request->buffer_known[0]=0x7f;
 return DA_RETURNED;
}
static da_flow reply(void *context,const rp_reply *request){
 fixture *f=(fixture*)context;unsigned i,n=f->replies++;
 CHECK(n<2);CHECK(request->callsite==0x133bc&&request->wrapper_va==0x8cfa);
 CHECK(request->command==0xa0&&request->length==76);
 CHECK(request->data==f->scratch+8&&request->known==f->known+8);
 if(n<2){f->handles[n]=request->handle;for(i=0;i<76;i++){f->sent[n][i]=request->data[i];f->sentknown[n][i]=request->known[i];}}
 if(f->live&&n==0){f->second_handle=0xbeef;f->second_auth=0;if(f->live==2)f->second_filter=1;}
 if(f->fail_reply&&f->replies==f->fail_reply)return failflow(f);
 return DA_RETURNED;
}
static void init(fixture *f){
 rp_backend backend;rp_storage scratch,dependency;memset(f,0,sizeof(*f));
 f->config0=U(0x20005000);f->config1=U(0x20006000);f->first_handle=0x1234;f->second_handle=0x5678;f->auth0=f->second_auth=1;
 f->timer_raw=0x12345;f->timer_known=0x7ffff;
 memset(f->scratch,0xcc,sizeof(f->scratch));memset(f->known,0xcc,sizeof(f->known));
 backend.context=f;backend.read=read_memory;backend.invoke=invoke;backend.reply=reply;
 scratch.data=f->scratch;scratch.known=f->known;scratch.length=84;
 dependency.data=f->dependency;dependency.known=f->depknown;dependency.length=8;
 rp_init(&f->machine,&backend,scratch,dependency);
}
static unsigned timerlow(const fixture *f){return (unsigned)((((f->timer_raw*U(10))>>4)+50)&0xffff);}
static void baseline(void){
 fixture f;unsigned i;init(&f);++groups;CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED);
 CHECK(f.replies==2&&f.invokes==11&&f.machine.replies==2&&f.machine.calls==11);
 CHECK(f.handles[0]==0x1234&&f.handles[1]==0x5678);
 CHECK(f.prefix_calls==1&&f.identity_calls==2&&f.fixed_calls==1);
 CHECK(f.site[0]==0x9db4&&f.site[1]==0x1319a&&f.site[2]==0x92b4&&f.site[3]==0x92ce&&f.site[4]==0x131cc);
 CHECK(f.sent[0][0]==0&&f.sent[0][1]==0x21&&f.sent[0][2]==0x22&&f.sent[0][3]==1);
 CHECK(f.sent[0][18]==0&&f.sent[0][19]==0&&f.sent[0][22]==63&&f.sent[0][23]==7);
 CHECK((unsigned)(f.sent[0][20]|(f.sent[0][21]<<8))==timerlow(&f));
 CHECK(f.sent[0][75]==0&&f.sent[1][75]==0);
 for(i=0;i<76;i++)CHECK(f.sentknown[0][i]==255&&f.sentknown[1][i]==255);
}
static void shared_frame(void){
 fixture f;unsigned i;init(&f);f.second_auth=0;++groups;
 CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==2);
 for(i=20;i<24;i++)CHECK(f.sent[1][i]==f.sent[0][i]);
 CHECK(f.sent[1][3]==1&&f.sent[1][18]==0&&f.sent[1][19]==0);
 for(i=24;i<40;i++)CHECK(f.sent[1][i]==0);
 for(i=59;i<75;i++)CHECK(f.sent[1][i]==0);
 for(i=4;i<18;i++)CHECK(f.sent[1][i]==f.sent[0][i]);
 for(i=40;i<59;i++)CHECK(f.sent[1][i]==f.sent[0][i]);
 init(&f);f.auth0=0;f.second_auth=0;CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED);
 for(i=20;i<24;i++)CHECK(f.sent[0][i]==0&&f.sent[1][i]==0);
}
static void live_reads(void){
 fixture f;init(&f);f.live=1;f.handle_reload=0x1357;++groups;
 CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==2);
 CHECK(f.handles[0]==0x1357&&f.handles[1]==0xbeef);
 CHECK((f.sent[0][19]&128)!=0); /* gate false; caller's new CFG bit3 clear */
 CHECK(f.copy_source[0][0]==f.config0&&f.copy_source[0][1]==f.config1+96);
 CHECK(f.sent[1][3]==1&&f.zero_calls==3); /* reply0 made slot1 unauth */
 CHECK(f.prefix_calls==1&&f.fixed_calls==1);
 init(&f);f.live=2;CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==1);
}
static void duplicate_getter(void){
 fixture f;init(&f);f.split17=1;++groups;CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED);
 CHECK(f.read17==4&&f.sent[0][18]==24&&f.sent[1][18]==24);
}
static void raw_masks(void){
 fixture f;unsigned expected;init(&f);f.raw=1;++groups;
 CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED);
 expected=(1u|(0x7eu<<1)|(0x3du<<2)|(0x1au<<3)|(0x0bu<<4))&255;
 CHECK(f.sent[0][3]==expected);
 CHECK(f.sent[0][18]==(uint8_t)((3u<<6)|(1u<<7)));
 expected=(0x82u|(0x7cu<<1)|(0x31u<<2)|(0x1cu<<3)|(0x0bu<<4)|(5u<<5)|(3u<<6))&255;
 CHECK(f.sent[0][19]==expected);
 init(&f);f.unknown_address=U(0x2000bf12);f.unknown_mask=3;
 CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED); /* C1F6 consumes only low2 */
 init(&f);f.unknown_address=U(0x2000bf12);f.unknown_mask=1;
 CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.replies==0);
 init(&f);f.unknown_address=U(0x2000bed1);f.unknown_mask=1;
 CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.replies==0); /* bool compares entire raw byte */
}
static void partial_known(void){
 fixture f;init(&f);f.prefix_partial=1;f.copy_partial=1;++groups;
 CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==2);
 CHECK(f.sentknown[0][1]==255&&f.sentknown[0][2]==255);
 CHECK(f.sentknown[0][4]==0x7f&&f.sentknown[1][4]==0x7f);
 CHECK(f.known[2]==0&&f.known[7]==0); /* unused saved prefix bits stay unknown */
 init(&f);f.timer_known=0x7fffe;
 CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.machine.boundary_va==0x16f36&&f.replies==0);
}
static void consumed_mask_matrix(void){
 static const uint32_t rows[][2]={
  {U(0x20004116),0x7f},{U(0x200040c4),0x3f},{U(0x20004117),0x1f},{U(0x20004164),0x0f},
  {U(0x2000bed1),0xff},{U(0x2000bf58),0xffff},{U(0x2000bf5b),0xff},{U(0x2000c91c),3},
  {U(0x2000beef),0xff},{U(0x2000bf12),3},{U(0x2000bf26),1},{U(0x2000416c),0xff},
  {U(0x2000bf99),0x7f},{U(0x2000bf9e),0x3f},{U(0x2000bf9b),0x1f},{U(0x2000bfa0),0x0f},
  {U(0x2000bee0),7},{U(0x20004115),3},{U(0x2000bfb1),0x3f},{U(0x20005004),8},
  {U(0x200040c1),0xff},{U(0x200040c2),0xff},{U(0x200040c3),0xff},{U(0x2000416d),0xff},
  {U(0x20004054),FULL}
 };
 fixture f;unsigned i;++groups;
 for(i=0;i<sizeof(rows)/sizeof(rows[0]);i++){
  init(&f);f.unknown_address=rows[i][0];f.unknown_mask=rows[i][1];
  CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==2);
  init(&f);f.unknown_address=rows[i][0];f.unknown_mask=rows[i][1]&(rows[i][1]-1);
  CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.replies==0);
 }
}
static void slot_filters(void){
 fixture f;init(&f);f.second_handle=0xfffe;++groups;
 CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==1);
 init(&f);f.first_handle=f.second_handle=0xfffe;
 CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==0&&f.invokes==5);
 CHECK(f.prefix_calls==1&&f.identity_calls==2&&f.fixed_calls==1);
 init(&f);f.second_filter=1;CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==1);
 init(&f);f.auth0=0;f.second_auth=1;CHECK(rp_run_a0(&f.machine,0)==DA_RETURNED&&f.replies==2);
 CHECK(f.sent[0][20]==0&&f.sent[0][21]==0&&f.sent[0][22]==0&&f.sent[0][23]==0);
 CHECK(f.sent[1][22]==63&&f.sent[1][23]==7);
}
static void bad_zero(void){
 fixture f;init(&f);f.bad_zero=1;++groups;
 CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.machine.boundary_va==0x1319a&&f.replies==0&&f.invokes==2);
 init(&f);f.second_auth=0;f.bad_zero=2;
 CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.machine.boundary_va==0x133ea&&f.replies==1);
 init(&f);f.unclaimed=1;
 CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.machine.boundary_va==0x9db4&&f.replies==0&&f.invokes==1);
 init(&f);f.unclaimed=3;
 CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.machine.boundary_va==0x92b4&&f.replies==0&&f.invokes==3);
}
static void effects_stop(void){
 fixture f;unsigned i,mode;++groups;
 for(mode=0;mode<2;mode++)for(i=1;i<=11;i++){
  init(&f);f.fail_invoke=i;f.flow_transfer=mode;
  CHECK(rp_run_a0(&f.machine,0)==(mode?DA_TRANSFER:DA_HALT));
  CHECK(f.invokes==i&&f.machine.calls==i);
  CHECK(f.replies==(i<=8?0u:1u));
  if(mode){unsigned calls=f.invokes;CHECK(rp_run_a0(&f.machine,0)==DA_TRANSFER&&f.invokes==calls);}
 }
 for(mode=0;mode<2;mode++)for(i=1;i<=2;i++){
  init(&f);f.fail_reply=i;f.flow_transfer=mode;
  CHECK(rp_run_a0(&f.machine,0)==(mode?DA_TRANSFER:DA_HALT));CHECK(f.replies==i);
 }
 init(&f);f.fail_read_site=0x1339a;CHECK(rp_run_a0(&f.machine,0)==DA_HALT&&f.replies==0);
 CHECK(f.copy_source[0][0]==f.config0&&f.copy_source[0][1]==0);
 init(&f);f.fail_read_site=0x1339a;f.flow_transfer=1;
 CHECK(rp_run_a0(&f.machine,0)==DA_TRANSFER&&f.replies==0);
 {unsigned calls=f.invokes;CHECK(rp_run_a0(&f.machine,0)==DA_TRANSFER&&f.invokes==calls);}
}
int main(void){
 baseline();shared_frame();live_reads();duplicate_getter();raw_masks();partial_known();consumed_mask_matrix();slot_filters();bad_zero();effects_stop();
 printf("INDEPENDENT_PACKET_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;
}
