/* Synthetic host RAM / symbolic source bytes only. No UID packet or device. */
#include "uid_helper.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define B (RAM+0x8000u)
#define INPUT (RAM+0x90aau)
#define ALT (RAM+0x9300u)
#define GP (RAM+0x4000u)
#define UID UINT32_C(0x1ffff7e8)
static unsigned checks,groups;
#define T(c) do{++checks;if(!(c)){fprintf(stderr,"line%d: %s\n",__LINE__,#c);exit(1);}}while(0)
typedef struct {
 uint8_t ram[65536],known[65536],symbolic[12],symbolic_known[12];
 bc_model bc;ub_model ub;
 unsigned copies,returns,mode_reads,active_writes,replies,cancels,metadata,read_input,read_expected;
 unsigned halt_tail,transfer_tail,mode_mutation,pointer_mutation,wrong_builder_return,wrong_command_return,unknown_slot;
 uint32_t slot;ub_request events[250];unsigned count;
 bc_request reply;
} fixture;
static fixture f;
static bc_value word(uint32_t n){bc_value v;v.value=n;v.known=UINT32_MAX;return v;}
static bc_value get(uint32_t a,unsigned n){
 bc_value v={0,0};unsigned i;for(i=0;i<n;i++){
  if(a+i>=RAM&&a+i-RAM<65536){v.value|=(uint32_t)f.ram[a+i-RAM]<<(8*i);v.known|=(uint32_t)f.known[a+i-RAM]<<(8*i);}
  else {T(a+i>=UID&&a+i-UID<12);v.value|=(uint32_t)f.symbolic[a+i-UID]<<(8*i);v.known|=(uint32_t)f.symbolic_known[a+i-UID]<<(8*i);}
 }return v;
}
static void put(uint32_t a,bc_value v,unsigned n){unsigned i;T(a>=RAM&&a-RAM<=65536-n);for(i=0;i<n;i++){f.ram[a+i-RAM]=(uint8_t)(v.value>>(8*i));f.known[a+i-RAM]=(uint8_t)(v.known>>(8*i));}}
static void log_event(const ub_request *q){T(f.count<250);f.events[f.count++]=*q;}
static bc_flow effect(void *context,const ub_request *q,bc_value *out){
 (void)context;log_event(q);*out=word(0);
 if(q->kind==UB_RETURN){++f.returns;return BC_RETURNED;}
 T(q->address.known==UINT32_MAX);
 if(q->kind==UB_WRITE32){put(q->address.value,q->data,4);return BC_RETURNED;}
 if(q->kind==UB_READ32&&q->address.value==0x4004c){out->value=f.slot;out->known=f.unknown_slot?0:UINT32_MAX;return BC_RETURNED;}
 T(q->kind==UB_READ8||q->kind==UB_READ32);
 if(q->pc==0x1c9c){T(f.read_input==f.read_expected);++f.read_input;}
 if(q->pc==0x1ca4){T(f.read_input==f.read_expected+1);++f.read_expected;}
 *out=get(q->address.value,q->kind==UB_READ8?1:4);return BC_RETURNED;
}
static bc_flow copy_bytes(void *context,ub_model *m,const ub_request *q,bc_value *out){
 unsigned i,n;(void)context;T(m==&f.ub);log_event(q);++f.copies;
 T(q->argc==3&&q->slot.value==0x4004c&&q->slot.known==UINT32_MAX);
 if(f.unknown_slot){T(q->target.known!=UINT32_MAX);return BC_HALT;}
 T(q->raw_target.known==UINT32_MAX&&q->target.value==(q->raw_target.value&~1u));
 T(q->args[0].known==UINT32_MAX&&q->args[1].known==UINT32_MAX&&q->args[2].known==UINT32_MAX);
 if(f.copies==1){
  T(q->pc==0x1c66&&!q->tail&&q->args[0].value==B-32&&q->args[1].value==UID+4&&q->args[2].value==8);
  T(m->sp.value==B-48&&m->ra.value==0x1c68&&q->continuation.value==0x1c68);
  T(q->raw_target.value==0x6001);f.slot=0x7001; /* second slot load must be fresh */
  if(f.wrong_builder_return)put(B-36,word(0x1c96),4); /* builder's saved RA: D+12 */
  if(f.wrong_command_return)put(B-4,word(0x1234),4); /* comparator C+28 */
  if(f.mode_mutation)put(INPUT,word(0),1);
  if(f.pointer_mutation){put(B+8,word(ALT),4);put(B+12,word(18),4);put(ALT,word(1),1);}
 }else{
  T(f.copies==2&&q->pc==0x1c80&&q->tail&&q->args[0].value==B-24&&q->args[1].value==UID&&q->args[2].value==6);
  T(m->sp.value==B-32&&q->continuation.value==(f.wrong_builder_return?0x1c96u:0x1c94u));
  T(q->raw_target.value==0x7001);
 }
 n=q->args[2].value;
 for(i=0;i<n;i++){
  if(f.copies==2&&i==3){if(f.halt_tail)return BC_HALT;if(f.transfer_tail)return BC_TRANSFER;}
  put(q->args[0].value+i,get(q->args[1].value+i,1),1);
 }
 out->value=UINT32_C(0xdeadbeef);out->known=UINT32_MAX; /* never the local comparison result */
 return BC_RETURNED;
}
static bc_flow command(void *context,bc_model *m,const bc_request *q,bc_value *out){
 (void)context;T(m==&f.bc);*out=word(0);
 switch(q->kind){
 case BC_IDENTITY:return ub_identity_bridge(m,q,&f.ub,out);
 case BC_READ8:case BC_READ32:
  T(q->args[0].known==UINT32_MAX);*out=get(q->args[0].value,q->kind==BC_READ8?1:4);
  if(q->pc==0x22e2){++f.mode_reads;T(f.ub.result.value==0&&f.ub.flow==BC_RETURNED&&f.ub.sp.value==B);}
  break;
 case BC_WRITE8:case BC_WRITE32:
  T(q->args[0].known==UINT32_MAX);put(q->args[0].value,q->args[1],q->kind==BC_WRITE8?1:4);
  if(q->args[0].value==GP+139)++f.active_writes;
  break;
 case BC_CANCEL_STARTUP:++f.cancels;T(q->target.value==0x250e);break;
 case BC_METADATA:++f.metadata;T(q->target.value==0x2184&&q->args[0].value==2);out->known=0;break;
 case BC_REPLY:++f.replies;f.reply=*q;break;
 default:T(0);
 }return BC_RETURNED;
}
static void init(void){
 unsigned i;bc_backend cb;ub_backend ub;memset(&f,0,sizeof f);f.slot=0x6001;
 for(i=0;i<12;i++){f.symbolic[i]=(uint8_t)(i*17+3);f.symbolic_known[i]=255;}
 cb.context=&f;cb.invoke=command;bc_init(&f.bc,&cb);f.bc.gp=word(GP);f.bc.body_sp=word(B);
 ub.context=&f;ub.effect=effect;ub.copy=copy_bytes;ub_init(&f.ub,&ub);
 f.ub.s0=word(0x11111111);f.ub.s1=word(0x22222222);f.ub.s2=word(0x33333333);
 put(INPUT,word(1),1);put(GP+139,word(1),1);
 for(i=0;i<14;i++)put(INPUT+1+i,get(UID+(i<8?i+4:i-8),1),1);
}
static bc_flow dispatch(uint32_t cmd,uint32_t n){return bc_dispatch(&f.bc,7,cmd,INPUT,n);}
static void happy(void){
 ++groups;init();T(dispatch('S',15)==BC_RETURNED);
 T(f.copies==2&&f.ub.copy_attempts==2&&f.ub.compared==14&&f.read_input==14&&f.read_expected==14&&f.returns==1);
 T(f.ub.result.value==0&&f.ub.result.known==UINT32_MAX&&f.bc.body_sp.value==B&&f.ub.ra.value==0x22dc);
 T(f.ub.s0.value==0x11111111&&f.ub.s1.value==0x22222222&&f.ub.s2.value==0x33333333);
 T(f.mode_reads==1&&get(GP+139,1).value==1&&f.cancels==1&&f.metadata==1&&f.replies==1);
 T(f.reply.args[1].value=='S'&&f.reply.args[2].value==INPUT&&f.reply.args[3].value==15);
 T(get(B-32+12,1).value==get(B-32,1).value&&get(B-32+13,1).value==get(B-32+1,1).value);
 ++groups;init();T(dispatch('U',15)==BC_RETURNED);T(f.copies==2&&f.ub.compared==14&&f.replies==1&&get(GP+139,1).value==0);T(f.reply.target.value==0x2aba&&f.ub.ra.value==0x22ae);
 ++groups;init();T(dispatch('S',271)==BC_RETURNED);T(f.copies==2&&f.ub.compared==14&&f.reply.args[3].value==271); /* original low8 length */
}
static void fresh_and_mismatch(void){
 ++groups;init();put(INPUT+1,word(254),1);T(dispatch('U',15)==BC_RETURNED);T(f.copies==2&&f.ub.result.value==1&&f.ub.compared==1&&f.replies==0&&get(GP+139,1).value==0);
 ++groups;init();f.mode_mutation=1;T(dispatch('S',15)==BC_RETURNED);T(f.ub.result.value==0&&f.mode_reads==1&&get(INPUT,1).value==255&&get(GP+139,1).value==0&&f.metadata==0&&f.replies==1);
 ++groups;init();f.pointer_mutation=1;T(dispatch('S',15)==BC_RETURNED);T(f.reply.args[2].value==ALT&&f.reply.args[3].value==18&&f.cancels==1&&f.metadata==1);
 ++groups;init();T(dispatch('S',14)==BC_RETURNED);T(f.copies==0&&f.ub.compared==0&&f.ub.sp.value==B&&f.ub.last_request.pc==0x1cc2&&f.mode_reads==0&&get(INPUT,1).value==255);
 ++groups;init();f.symbolic_known[4]=0;T(dispatch('S',15)==BC_HALT);T(f.ub.boundary==UB_UNKNOWN_CONDITION&&f.ub.boundary_pc==0x1ca8&&f.ub.compared==1&&f.mode_reads==0&&f.replies==0);
}
static void nonreturn(void){
 unsigned i,c;
 ++groups;init();f.halt_tail=1;T(dispatch('S',15)==BC_HALT);T(f.copies==2&&f.ub.compared==0&&f.ub.sp.value==B-32&&f.bc.body_sp.value==B-32&&f.bc.boundary_pc==0x22da);
 for(i=0;i<8;i++)T(get(B-32+i,1).value==get(UID+4+i,1).value);
 for(i=0;i<3;i++)T(get(B-24+i,1).value==get(UID+i,1).value);
 T(f.mode_reads==0&&f.replies==0&&f.metadata==0);c=f.count;T(dispatch('S',15)==BC_HALT&&f.count==c);
 ++groups;init();f.transfer_tail=1;T(dispatch('U',15)==BC_TRANSFER);T(f.bc.body_sp.value==B-32&&f.ub.compared==0&&f.replies==0&&get(GP+139,1).value==0);
 ++groups;init();f.wrong_builder_return=1;T(dispatch('S',15)==BC_TRANSFER);T(f.ub.boundary==UB_CONTROL_TRANSFER&&f.ub.compared==0&&f.ub.return_target.value==0x1c96&&f.bc.body_sp.value==B-32&&f.replies==0);
 ++groups;init();f.wrong_command_return=1;T(dispatch('S',15)==BC_TRANSFER);T(f.ub.compared==14&&f.ub.return_target.value==0x1234&&f.bc.body_sp.value==B&&f.replies==0&&f.mode_reads==0);
 ++groups;init();f.unknown_slot=1;T(dispatch('S',15)==BC_HALT);T(f.copies==1&&f.ub.copy_attempts==1&&f.ub.compared==0&&f.bc.body_sp.value==B-48&&f.replies==0);
}
int main(void){happy();fresh_and_mismatch();nonreturn();printf("{\"passed\":true,\"groups\":%u,\"assertions\":%u,\"full_helper_composed\":true,\"target_execution\":false,\"hardware\":false,\"actual_UID_used\":false,\"UID_packet_created\":false}\n",groups,checks);return 0;}
