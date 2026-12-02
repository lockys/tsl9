/* Independent synthetic composition. No target CPU/device/UID packet. */
#include "reference_copy.h"
#include "boot_fp_bridge.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define RAM TF_RAM_BASE
#define B (RAM+0x8000u)
#define INPUT (RAM+0x90aau)
#define WPAYLOAD (RAM+0x9201u)
#define WSTAGE (RAM+0x9200u)
#define UID UINT32_C(0x1ffff7e8)
#define FLASH UINT32_C(0x08008000)
static unsigned checks,groups;
#define T(c) do{++checks;if(!(c)){fprintf(stderr,"line%d: %s\n",__LINE__,#c);exit(1);}}while(0)
typedef struct {
 tf_model memory;bc_model bc;ub_model ub;rp_model rp;fp_model fp;
 uint8_t symbolic[12],symbolic_known[12],flash[98304],flash_known[98304];
 uint32_t slot,mmio,mmio_known,ctrl,payload,stage,fp_source,fp_destination;
 unsigned phase,rp_calls,rp_effects,rp_reads,rp_writes,rp_restores,rp_returns;
 unsigned uid_calls,stage_calls,fp_calls,fp_effects,fp_stores,csr_clear,csr_set;
 unsigned replies,metadata,cancels,mode_reads,compare_reads,flash_reads,source_reads;
 unsigned halt_write,transfer_write,reject_unknown_restore,change_slot,unknown_slot,bad_normalized;
 unsigned mode_mutation,rp_live,fp_live,fp_stop,readback_mutation;
 uint32_t rp_read_address;bc_value rp_read_value;
 bc_request reply;
} fixture;
static fixture f;
static bc_value word(uint32_t x){bc_value v;v.value=x;v.known=UINT32_MAX;return v;}
static bc_value get(uint32_t a,unsigned n){
 bc_value v={0,0};unsigned i;for(i=0;i<n;i++){
  if(a+i>=RAM&&a+i-RAM<TF_RAM_SIZE){v.value|=(uint32_t)f.memory.ram[a+i-RAM]<<(8*i);v.known|=(uint32_t)f.memory.known[a+i-RAM]<<(8*i);}
  else if(a+i>=UID&&a+i-UID<12){v.value|=(uint32_t)f.symbolic[a+i-UID]<<(8*i);v.known|=(uint32_t)f.symbolic_known[a+i-UID]<<(8*i);}
  else {T(a+i>=FLASH&&a+i-FLASH<sizeof f.flash);v.value|=(uint32_t)f.flash[a+i-FLASH]<<(8*i);v.known|=(uint32_t)f.flash_known[a+i-FLASH]<<(8*i);}
 }return v;
}
static void put(uint32_t a,bc_value v,unsigned n){unsigned i;for(i=0;i<n;i++){
 if(a+i>=RAM&&a+i-RAM<TF_RAM_SIZE){f.memory.ram[a+i-RAM]=(uint8_t)(v.value>>(8*i));f.memory.known[a+i-RAM]=(uint8_t)(v.known>>(8*i));}
 else {T(a+i>=FLASH&&a+i-FLASH<sizeof f.flash);f.flash[a+i-FLASH]=(uint8_t)(v.value>>(8*i));f.flash_known[a+i-FLASH]=(uint8_t)(v.known>>(8*i));}
}}
static void change(uint32_t a,unsigned n,uint32_t bits){bc_value v=get(a,n);v.value^=bits;put(a,v,n);}
static bc_flow rp_effect(void *context,const rp_request *q,bc_value *out){
 (void)context;++f.rp_effects;*out=word(0);
 switch(q->kind){
 case RP_READ32:
  T(f.phase==0&&q->pc==0x20000336&&q->address.value==0x4002420c&&q->address.known==UINT32_MAX);
  ++f.rp_calls;out->value=f.mmio;out->known=f.mmio_known;f.phase=1;break;
 case RP_WRITE32:
  T(q->address.value==0x4002420c&&q->address.known==UINT32_MAX);
  if(q->pc==0x2000033a){T(f.phase==1&&q->data.value==0&&q->data.known==UINT32_MAX);f.phase=2;}
  else {T(q->pc==0x2000034e&&f.phase==3);if(f.reject_unknown_restore&&q->data.known!=UINT32_MAX)return BC_HALT;++f.rp_restores;f.phase=5;}
  f.mmio=q->data.value;f.mmio_known=q->data.known;break;
 case RP_FENCE_I:T(f.phase==2&&q->pc==0x2000033e);f.phase=3;break;
 case RP_READ8:
  T(f.phase==3&&q->pc==0x20000358&&q->address.known==UINT32_MAX);
  f.rp_read_address=q->address.value;f.rp_read_value=get(q->address.value,1);*out=f.rp_read_value;
  ++f.rp_reads;f.phase=4;break;
 case RP_WRITE8:
  T(f.phase==4&&q->pc==0x20000362&&q->address.known==UINT32_MAX);
  T((q->data.value&255)==f.rp_read_value.value&&(q->data.known&255)==f.rp_read_value.known);
  T(q->index>=1&&f.rp_read_address==f.rp.source.value+q->index-1);
  if(f.halt_write&&f.rp_writes+1==f.halt_write)return BC_HALT;
  if(f.transfer_write&&f.rp_writes+1==f.transfer_write)return BC_TRANSFER;
  put(q->address.value,q->data,1);++f.rp_writes;f.phase=3;
  if(f.rp_live&&q->index<f.rp.length.value)change(f.rp.source.value+q->index,1,0x5a);
  break;
 case RP_RETURN:
  T(f.phase==5&&q->pc==0x20000352&&q->target.value==(q->raw_target.value&~1u));
  ++f.rp_returns;f.phase=0;
  if(f.change_slot&&f.rp_calls==1)f.slot=0x20000334;
  if(f.mode_mutation&&f.rp_calls==1)put(INPUT,word(0),1);
  break;
 default:T(0);
 }return BC_RETURNED;
}
static bc_flow ub_effect(void *context,const ub_request *q,bc_value *out){
 (void)context;*out=word(0);
 if(q->kind==UB_RETURN)return BC_RETURNED;
 T(q->address.known==UINT32_MAX);
 if(q->kind==UB_WRITE32){put(q->address.value,q->data,4);return BC_RETURNED;}
 if(q->kind==UB_READ32&&q->address.value==0x4004c){out->value=f.slot;out->known=f.unknown_slot?0:UINT32_MAX;return BC_RETURNED;}
 T(q->kind==UB_READ8||q->kind==UB_READ32);if(q->pc==0x1c9c)++f.compare_reads;
 *out=get(q->address.value,q->kind==UB_READ8?1:4);return BC_RETURNED;
}
static bc_flow uid_copy(void *context,ub_model *m,const ub_request *q,bc_value *out){
 (void)context;T(m==&f.ub);++f.uid_calls;
 T(q->args[0].value==(q->pc==0x1c66?B-32:B-24));
 T(q->args[1].value==(q->pc==0x1c66?UID+4:UID)&&q->args[2].value==(q->pc==0x1c66?8u:6u));
 if(f.bad_normalized){ub_request bad=*q;bad.target.value+=2;return rp_uid_copy(&f.rp,m,&bad,out);}
 return rp_uid_copy(&f.rp,m,q,out);
}
static fp_flow fp_effect(void *context,fp_model *m,const fp_request *q,fp_scalar *out){
 (void)context;T(m==&f.fp);++f.fp_effects;out->value=0;out->known=UINT32_MAX;
 switch(q->kind){
 case FP_CSR_CLEAR:T(q->va==0x20f6&&q->address==0x800&&q->value==136);++f.csr_clear;if(f.fp_live)change(f.fp_source,4,UINT32_C(0xa5c37e19));break;
 case FP_CSR_SET:T(q->va==0x2118&&q->address==0x800&&q->value==136);++f.csr_set;break;
 case FP_READ_REGISTER:if(q->address==0x40022010)out->value=f.ctrl;else T(q->address==0x4002200c);break;
 case FP_WRITE_REGISTER:if(q->address==0x40022010)f.ctrl=q->value;break;
 case FP_WORD_STORE:{bc_value v=get(f.fp_source+q->offset,4);
  T(q->va==0x3078&&q->address==f.fp_destination+q->offset&&q->value==v.value&&q->known==v.known);
  if(f.fp_stop&&f.fp_stores+1==f.fp_stop)return FP_HALT;
  v.value=q->value;v.known=q->known;put(q->address,v,4);++f.fp_stores;
  if(f.fp_live&&q->offset+4<256)change(f.fp_source+q->offset+4,4,UINT32_C(0xa5c37e19));break;
 }
 case FP_SOURCE_READ:T(0);break;
 default:T(0);
 }return FP_RETURNED;
}
static bc_flow command(void *context,bc_model *m,const bc_request *q,bc_value *out){
 (void)context;T(m==&f.bc);*out=word(0);
 switch(q->kind){
 case BC_IDENTITY:return ub_identity_bridge(m,q,&f.ub,out);
 case BC_INDIRECT_COPY:
  T(q->pc==0x225e&&q->args[0].value==f.stage&&q->args[1].value==f.payload+2&&q->args[2].value==1024);++f.stage_calls;
  return rp_boot_copy(&f.rp,q,out);
 case BC_PROGRAM256:
  T(q->pc==0x2272&&q->args[0].value==FLASH+f.fp_calls*256&&q->args[1].value==f.stage+f.fp_calls*256);
  f.fp_source=q->args[1].value;f.fp_destination=q->args[0].value;++f.fp_calls;
  return bc_fp_program(q,&f.fp);
 case BC_READ8:case BC_READ32:
  T(q->args[0].known==UINT32_MAX);
  if(q->args[0].value==0x4004c){out->value=f.slot;out->known=f.unknown_slot?0:UINT32_MAX;break;}
  if(q->pc==0x2282){T(f.flash_reads==f.source_reads);++f.flash_reads;if(f.readback_mutation&&f.flash_reads==1)change(f.stage,4,1);}
  if(q->pc==0x2288){T(f.flash_reads==f.source_reads+1);++f.source_reads;}
  if(q->pc==0x22e2){++f.mode_reads;T(f.ub.result.value==0&&f.ub.sp.value==B&&f.rp_returns==2);}
  *out=get(q->args[0].value,q->kind==BC_READ8?1:4);break;
 case BC_WRITE8:case BC_WRITE32:put(q->args[0].value,q->args[1],q->kind==BC_WRITE8?1:4);break;
 case BC_CANCEL_STARTUP:++f.cancels;break;
 case BC_METADATA:++f.metadata;out->known=0;break;
 case BC_REPLY:++f.replies;f.reply=*q;break;
 default:T(0);
 }return BC_RETURNED;
}
static void init(void){
 unsigned i;bc_backend cb;ub_backend ub;rp_backend rp;fp_backend fp;
 memset(&f,0,sizeof f);f.slot=0x20000333;f.mmio=0x5a7e91c3;f.mmio_known=UINT32_MAX;
 cb.context=&f;cb.invoke=command;bc_init(&f.bc,&cb);f.bc.gp=word(TF_GP);f.bc.body_sp=word(B);
 ub.context=&f;ub.effect=ub_effect;ub.copy=uid_copy;ub_init(&f.ub,&ub);
 f.ub.s0=word(0x11111111);f.ub.s1=word(0x22222222);f.ub.s2=word(0x33333333);
 rp.context=&f;rp.effect=rp_effect;rp_init(&f.rp,RP_DEC2023_133D3705,&rp);
 fp.context=&f;fp.invoke=fp_effect;fp_init(&f.fp,&f.memory,FP_BOOT,&fp);
 for(i=0;i<12;i++){f.symbolic[i]=(uint8_t)(i*17+3);f.symbolic_known[i]=255;}
 put(INPUT,word(1),1);put(TF_GP+139,word(1),1);
 for(i=0;i<14;i++)put(INPUT+1+i,get(UID+(i<8?i+4:i-8),1),1);
}
static bc_flow uid(uint32_t c){return bc_dispatch(&f.bc,7,c,INPUT,15);}
static void uid_cases(void){
 ++groups;init();T(uid('S')==BC_RETURNED);T(f.uid_calls==2&&f.rp_calls==2&&f.rp_effects==38&&f.rp_writes==14&&f.rp_reads==14&&f.rp_restores==2&&f.rp_returns==2);
 T(f.compare_reads==14&&f.mode_reads==1&&f.metadata==1&&f.cancels==1&&f.replies==1&&f.ub.result.value==0&&f.bc.body_sp.value==B&&f.phase==0&&f.mmio==0x5a7e91c3);
 ++groups;init();put(INPUT+1,word(254),1);T(uid('U')==BC_RETURNED);T(f.rp_writes==14&&f.ub.result.value==1&&f.ub.compared==1&&f.replies==0&&get(TF_GP+139,1).value==0);
 ++groups;init();f.mode_mutation=1;T(uid('S')==BC_RETURNED);T(f.ub.result.value==0&&f.mode_reads==1&&get(INPUT,1).value==255&&get(TF_GP+139,1).value==0&&f.metadata==0&&f.replies==1);
 ++groups;init();f.halt_write=12;T(uid('S')==BC_HALT);T(f.rp_writes==11&&f.rp_restores==1&&f.rp_returns==1&&f.mmio==0&&f.ub.compared==0&&f.bc.body_sp.value==B-32&&f.replies==0);
 ++groups;init();f.transfer_write=12;T(uid('U')==BC_TRANSFER);T(f.rp_writes==11&&f.mmio==0&&f.bc.body_sp.value==B-32&&get(TF_GP+139,1).value==0&&f.replies==0);
 ++groups;init();f.rp.budget=8;T(uid('S')==BC_HALT);T(f.rp.boundary==RP_BUDGET&&f.rp_writes==2&&f.rp_reads==3&&f.mmio==0&&f.bc.body_sp.value==B-48&&f.replies==0);
 ++groups;init();f.change_slot=1;T(uid('S')==BC_HALT);T(f.uid_calls==2&&f.rp_calls==1&&f.rp_writes==8&&f.rp.boundary==RP_BINDING&&f.rp_returns==1&&f.mmio==0x5a7e91c3&&f.replies==0);
 ++groups;init();f.unknown_slot=1;T(uid('S')==BC_HALT);T(f.uid_calls==1&&f.rp_effects==0&&f.rp.boundary==RP_BINDING&&f.replies==0);
 ++groups;init();f.bad_normalized=1;T(uid('S')==BC_HALT);T(f.rp_effects==0&&f.rp.boundary==RP_BINDING&&f.replies==0);
 ++groups;init();f.mmio_known=0;T(uid('S')==BC_RETURNED);T(f.rp_writes==14&&f.mmio_known==0&&f.rp_restores==2&&f.replies==1); /* returned unknown restore remains unknown */
 ++groups;init();f.mmio_known=0;f.reject_unknown_restore=1;T(uid('S')==BC_HALT);T(f.rp_writes==8&&f.rp_restores==0&&f.mmio==0&&f.mmio_known==UINT32_MAX&&f.replies==0);
 ++groups;init();f.rp.profile=RP_PHYSICAL_UNKNOWN;T(uid('U')==BC_HALT);T(f.rp_effects==0&&f.rp.boundary==RP_BINDING&&get(TF_GP+139,1).value==0);
}
static void direct_cases(void){
 uint32_t a=RAM+0x5000;unsigned i;
 ++groups;init();for(i=0;i<5;i++)put(a+i,word('A'+i),1);
 T(rp_copy(&f.rp,word(a+1),word(a),word(4),word(0x1235))==BC_RETURNED);
 for(i=0;i<5;i++)T(get(a+i,1).value=='A');T(f.rp_writes==4&&f.rp_reads==4&&f.rp.return_target.value==0x1234&&f.rp.result.value==a+1&&f.mmio==0x5a7e91c3);
 ++groups;init();T(rp_copy(&f.rp,word(0),word(UID),word(8),word(0x1234))==BC_RETURNED);T(f.rp_effects==5&&f.rp_reads==0&&f.rp_writes==0&&f.rp_restores==1&&f.rp_returns==1);
 ++groups;init();T(rp_copy(&f.rp,word(a),word(UID),word(0),word(0x1234))==BC_RETURNED);T(f.rp_effects==5&&f.rp_reads==0&&f.rp_writes==0&&f.rp_restores==1);
}
static void winit(uint32_t payload){unsigned i;init();f.payload=payload;f.stage=(payload+2)&~3u;put(payload,word(0),2);for(i=0;i<1024;i++)put(payload+2+i,word((i*29+7)&255),1);}
static bc_flow w(void){return bc_dispatch(&f.bc,7,'W',f.payload,1026);}
static void w_cases(void){
 ++groups;winit(WPAYLOAD);T(w()==BC_RETURNED);T(f.stage_calls==1&&f.rp_calls==1&&f.rp_effects==2053&&f.rp_reads==1024&&f.rp_writes==1024&&f.rp_restores==1);
 T(f.fp_calls==4&&f.fp_effects==616&&f.fp_stores==256&&f.csr_clear==4&&f.csr_set==4&&f.flash_reads==256&&f.source_reads==256&&f.replies==1);
 T(!memcmp(f.flash,f.memory.ram+WSTAGE-RAM,1024)&&f.phase==0&&f.mmio==0x5a7e91c3);
 ++groups;winit(WPAYLOAD);f.rp_live=f.fp_live=1;T(w()==BC_RETURNED);T(f.rp_writes==1024&&f.fp_stores==256&&f.replies==1&&!memcmp(f.flash,f.memory.ram+WSTAGE-RAM,1024));
 ++groups;winit(WPAYLOAD);f.halt_write=5;T(w()==BC_HALT);T(f.rp_writes==4&&f.rp_restores==0&&f.mmio==0&&f.fp_calls==0&&f.replies==0);
 ++groups;winit(WPAYLOAD);f.transfer_write=8;T(w()==BC_TRANSFER);T(f.rp_writes==7&&f.mmio==0&&f.fp_calls==0&&f.replies==0);
 ++groups;winit(WPAYLOAD);f.fp_stop=68;T(w()==BC_HALT);T(f.rp_writes==1024&&f.rp_restores==1&&f.fp_calls==2&&f.fp_stores==67&&f.csr_clear==2&&f.csr_set==1&&f.flash_reads==0&&f.replies==0);
 ++groups;winit(WPAYLOAD);f.readback_mutation=1;T(w()==BC_RETURNED);T(f.fp_stores==256&&f.flash_reads==1&&f.source_reads==1&&f.replies==0);
 ++groups;winit(INPUT);T(w()==BC_RETURNED);T(f.stage_calls==0&&f.rp_effects==0&&f.fp_calls==4&&f.fp_stores==256&&f.replies==1); /* normal parser's aligned source */
 ++groups;winit(WPAYLOAD);put(WPAYLOAD+1,word(96),1);T(w()==BC_RETURNED);T(f.rp_effects==0&&f.fp_calls==0&&f.replies==0);
}
int main(void){uid_cases();direct_cases();w_cases();printf("{\"passed\":true,\"groups\":%u,\"assertions\":%u,\"UID_RP_bytes\":14,\"W_RP_bytes\":1024,\"W_FP_words\":256,\"target_execution\":false,\"hardware\":false,\"actual_UID_used\":false,\"UID_packet_created\":false}\n",groups,checks);return 0;}
