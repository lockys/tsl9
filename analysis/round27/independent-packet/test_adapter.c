/* Independent GD/RP adapter ownership and flow checks; synthetic RAM only. */
#include "general_deep.h"
#include <stdio.h>
#include <string.h>
#define A(x) (TF_RAM_BASE+UINT32_C(x))
static tf_model memory;
static gd_model model;
static gd_backend backend;
static unsigned groups,checks,failures,calls,replies;
static uint32_t timer_known,stop_site;
static gb_flow stop_flow;
static int partial_prefix,partial_copy,bad_zero;
static uint8_t sent[76],sent_known[76];
#define CHECK(x) do{++checks;if(!(x)){++failures;if(failures<=12)printf("FAIL line %u\n",(unsigned)__LINE__);}}while(0)
static void put(uint32_t address,uint32_t value,unsigned n){
 unsigned i;for(i=0;i<n;i++){memory.ram[address-TF_RAM_BASE+i]=(uint8_t)(value>>(8*i));memory.known[address-TF_RAM_BASE+i]=255;}
}
static gb_flow invoke(void *context,gd_model *m,const gd_request *request,gb_scalar *out){
 uint8_t *expected_data=0,*expected_known=0;unsigned i,n;(void)context;++calls;
 CHECK(m==&model&&m->memory==&memory&&m->calls==calls);
 CHECK(request->kind==GD_ROM);out->value=out->known=0;
 if(request->target==96){
  CHECK(request->callsite==0x16f36&&request->argument_count==2&&request->arguments[0]==9&&request->arguments[1]==1);
  CHECK(request->buffer==0&&request->buffer_length==0);
  out->value=0x12345;out->known=timer_known;
  return request->callsite==stop_site?stop_flow:GB_RETURNED;
 }
 CHECK(request->target==72||request->target==76);
 CHECK(request->known[0]==0&&request->arguments[0]==0&&request->argument_count==3);
 CHECK(request->known[1]==UINT32_MAX&&request->known[2]==UINT32_MAX&&request->arguments[2]==request->buffer_length);
 switch(request->callsite){
  case 0x9db4:expected_data=model.dependency_out;expected_known=model.dependency_known;break;
  case 0x1319a:expected_data=model.stack+8;expected_known=model.known+8;break;
  case 0x92b4:expected_data=model.stack+12;expected_known=model.known+12;break;
  case 0x92ce:expected_data=model.stack+20;expected_known=model.known+20;break;
  case 0x131cc:expected_data=model.stack+48;expected_known=model.known+48;break;
  case 0x13398:case 0x133ea:expected_data=model.stack+32;expected_known=model.known+32;break;
  case 0x133aa:case 0x133f6:expected_data=model.stack+67;expected_known=model.known+67;break;
  /* Legacy B0 smoke uses its unchanged 33-byte scratch and two bounded copies. */
  case 0x135fa:expected_data=model.stack;expected_known=model.known;break;
  case 0x1373a:expected_data=model.stack+8;expected_known=model.known+8;break;
  case 0x137fc:expected_data=model.stack+18;expected_known=model.known+18;break;
  default:CHECK(0);break;
 }
 CHECK(request->buffer==expected_data&&request->buffer_known==expected_known);
 CHECK(m->last_request.buffer==expected_data&&m->last_request.buffer_known==expected_known);
 n=(unsigned)request->buffer_length;
 if(request->callsite==stop_site)n=partial_copy?3u:0u;
 for(i=0;i<n;i++){
  uint32_t source=request->arguments[1]+i;
  if(request->target==72){request->buffer[i]=0;request->buffer_known[i]=255;}
  else if(source>=TF_RAM_BASE&&source<TF_RAM_BASE+TF_RAM_SIZE){request->buffer[i]=memory.ram[source-TF_RAM_BASE];request->buffer_known[i]=memory.known[source-TF_RAM_BASE];}
  else{request->buffer[i]=(uint8_t)(0x14+i);request->buffer_known[i]=partial_prefix&&request->callsite==0x9db4&&i>=2?0:255;}
 }
 if(bad_zero&&request->target==72){request->buffer[0]=1;request->buffer_known[0]=255;}
 return request->callsite==stop_site?stop_flow:GB_RETURNED;
}
static gb_flow reply(void *context,gd_model *m,const gb_reply_request *request){
 unsigned i;(void)context;++replies;CHECK(m==&model&&m->memory==&memory&&m->replies==replies);
 CHECK(request->wrapper_va==0x8cfa&&request->source_address==0&&request->handle==0x2233&&request->command==0xa0);
 CHECK(request->data==m->stack+8&&request->known==m->known+8);
 CHECK(request->length==76&&request->bounded==1&&request->available==76);
 for(i=0;i<76;i++){sent[i]=request->data[i];sent_known[i]=request->known[i];}
 return stop_site==0x133bc?stop_flow:GB_RETURNED;
}
static void init(void){
 unsigned i;memset(&memory,0,sizeof(memory));memset(memory.known,255,sizeof(memory.known));memset(&backend,0,sizeof(backend));
 backend.invoke=invoke;backend.reply=reply;gd_init(&model,&memory,&backend);
 calls=replies=0;timer_known=0x7ffff;stop_site=0;stop_flow=GB_HALT;partial_prefix=partial_copy=bad_zero=0;
 memset(sent,0,sizeof(sent));memset(sent_known,0,sizeof(sent_known));
 put(A(0x4054),A(0x5000),4);put(A(0xc792),0x2233,2);put(A(0xc794),1,1);put(A(0xc795),0,1);put(A(0xc796),0xfffe,2);put(A(0x416d),9,1);
 for(i=0;i<16;i++){put(A(0x5000)+i,0x80+i,1);put(A(0x5060)+i,0xa0+i,1);}put(A(0x5004),0,1);
 for(i=0;i<19;i++)put(A(0xbf44)+i,0x60+i,1);
}
static void aliases_and_counts(void){
 unsigned i;init();++groups;CHECK(gd_dispatch(&model,0x13160,0)==GB_RETURNED);
 CHECK(model.frame_offset==8&&model.frame_length==76&&model.recognized==1);
 CHECK(calls==8&&replies==1&&model.calls==8&&model.replies==1);
 CHECK(model.last_request.callsite==0x133aa&&model.last_request.buffer==model.stack+67&&model.last_request.buffer_known==model.known+67);
 CHECK(model.last_request.arguments[1]==A(0x5060)&&model.last_request.buffer_length==16);
 CHECK(sent[0]==0&&sent[1]==0x14&&sent[2]==0x15);
 CHECK((unsigned)(sent[20]|(sent[21]<<8))==((((UINT32_C(0x12345)*10)>>4)+50)&0xffff));
 for(i=0;i<76;i++)CHECK(sent_known[i]==255);
}
static void known_masks(void){
 init();partial_prefix=1;memory.known[0xbf44]=0x7f;++groups;
 CHECK(gd_dispatch(&model,0x13160,0)==GB_RETURNED);
 CHECK(sent_known[1]==255&&sent_known[2]==255&&model.known[2]==0&&model.known[7]==0);
 CHECK(sent_known[40]==0x7f&&sent_known[39]==255&&sent_known[41]==255);
 CHECK(calls==model.calls&&replies==model.replies);
}
static void scalar_and_ram_boundaries(void){
 init();timer_known=0x3ffff;++groups;
 CHECK(gd_dispatch(&model,0x13160,0)==GB_HALT);
 CHECK(model.boundary_va==0x16f36&&model.boundary_address==96&&model.needed_mask==0x7ffff);
 CHECK(calls==6&&model.calls==6&&replies==0&&model.replies==0&&model.stack[11]==1);
 init();memory.known[0x4164]=0;
 CHECK(gd_dispatch(&model,0x13160,0)==GB_HALT);
 CHECK(model.boundary_va==0x13232&&model.boundary_address==A(0x4164)&&model.needed_mask==15);
 CHECK(calls==5&&model.calls==5&&replies==0&&model.stack[11]==1);
}
static void effect_prefix_stops(void){
 unsigned i;uint8_t snapshot[84],known_snapshot[84];init();stop_site=0x13398;partial_copy=1;++groups;
 CHECK(gd_dispatch(&model,0x13160,0)==GB_HALT);
 CHECK(model.boundary_va==0x13398&&model.boundary_address==76&&model.needed_mask==0);
 CHECK(calls==7&&model.calls==7&&replies==0&&model.replies==0);
 for(i=0;i<3;i++)CHECK(model.stack[32+i]==0x80+i&&model.known[32+i]==255);
 CHECK(model.stack[35]==0&&model.known[35]==255&&model.stack[48]==0x60&&model.stack[9]==0x14);
 CHECK(model.last_request.buffer==model.stack+32);
 init();stop_site=0x13398;partial_copy=1;stop_flow=GB_TRANSFER;
 CHECK(gd_dispatch(&model,0x13160,0)==GB_TRANSFER);
 CHECK(model.boundary_va==0x13398&&model.boundary_address==76&&model.calls==7&&model.replies==0);
 memcpy(snapshot,model.stack,84);memcpy(known_snapshot,model.known,84);
 CHECK(gd_dispatch(&model,0x13160,0)==GB_TRANSFER&&calls==7&&replies==0);
 CHECK(memcmp(snapshot,model.stack,84)==0&&memcmp(known_snapshot,model.known,84)==0);
}
static void reply_and_zero_boundaries(void){
 init();stop_site=0x133bc;stop_flow=GB_TRANSFER;++groups;
 CHECK(gd_dispatch(&model,0x13160,0)==GB_TRANSFER);
 CHECK(model.boundary_va==0x133bc&&model.boundary_address==0x8cfa&&calls==8&&model.calls==8&&replies==1&&model.replies==1);
 CHECK(model.stack[32]==0x80&&model.stack[67]==0xa0);
 init();bad_zero=1;CHECK(gd_dispatch(&model,0x13160,0)==GB_HALT);
 CHECK(model.boundary_va==0x1319a&&model.boundary_address==72&&model.needed_mask==255&&calls==2&&model.calls==2&&replies==0);
}
static void legacy_b0_no_connection(void){
 init();put(A(0xc792),0xfffe,2);++groups;
 CHECK(gd_dispatch(&model,0x135d4,0)==GB_RETURNED);
 CHECK(model.frame_offset==0&&model.frame_length==33&&model.calls==3&&calls==3&&replies==0&&model.replies==0);
}
int main(void){
 aliases_and_counts();known_masks();scalar_and_ram_boundaries();effect_prefix_stops();reply_and_zero_boundaries();legacy_b0_no_connection();
 printf("INDEPENDENT_PACKET_ADAPTER_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;
}
