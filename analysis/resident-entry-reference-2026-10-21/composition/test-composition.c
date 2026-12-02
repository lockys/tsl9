/* Synthetic host effects, not candidate/original instruction execution. */
#include "reset_entry_bridge.h"
#include "reference_copy.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define RAM UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
#define MAIN_BASE UINT32_C(0x40000)
#define TAIL_BASE UINT32_C(0x6eaa4)
static unsigned checks,groups;
#define T(c) do{++checks;if(!(c)){fprintf(stderr,"line%d: %s\n",__LINE__,#c);exit(1);}}while(0)
static uint8_t original[76800],primary[191078],tail[136];
typedef struct {
 uint8_t ram[65536],known[65536];rc_model reset;ri_model entry;rp_model copy;
 ri_value mepc,mstatus,csr804,mtvec,bc0;
 unsigned tail_present,synthetic_missing,missing_reads,clock_calls,handoffs,mrets,binds,returns;
 unsigned effects,seed_stores,stack_stores,fresh_ra_reads,unknown_word_stores,zero_overwrites;
 unsigned halt_seed,transfer_seed,corrupt_copy,unknown_copy,corrupt_zero,wrong_ra,unknown_ra;
 unsigned clock_transfer,mret_transfer,late_mepc,late_unknown_mepc,copy_effects;
 uint32_t missing_address,handoff_mepc,mmio,mmio_known;
} fixture;
static fixture f;
static ri_value word(uint32_t v){ri_value x;x.value=v;x.known=UINT32_MAX;return x;}
static ri_value rget(uint32_t a,unsigned n){ri_value v={0,0};unsigned i;T(a>=RAM&&a-RAM<=65536-n);for(i=0;i<n;i++){v.value|=(uint32_t)f.ram[a+i-RAM]<<(8*i);v.known|=(uint32_t)f.known[a+i-RAM]<<(8*i);}return v;}
static void rput(uint32_t a,ri_value v,unsigned n){unsigned i;T(a>=RAM&&a-RAM<=65536-n);for(i=0;i<n;i++){f.ram[a+i-RAM]=(uint8_t)(v.value>>(8*i));f.known[a+i-RAM]=(uint8_t)(v.known>>(8*i));}}
static ri_value raw_word(const uint8_t *b,uint32_t at){ri_value v=word(0);unsigned i;for(i=0;i<4;i++)v.value|=(uint32_t)b[at+i]<<(8*i);return v;}
static ri_flow entry_effect(void *context,const ri_request *q,ri_value *out){
 (void)context;++f.effects;*out=word(0);
 if(q->kind==RI_MRET){
  T(q->pc==0x6debe&&q->stage==RI_FINAL);++f.mrets;
  T(f.entry.gp.value==GP&&f.entry.sp.value==RAM+0x10000&&f.entry.ra.value==0x6debe);
  *out=f.mepc;return f.mret_transfer?RI_TRANSFER:RI_RETURNED;
 }
 if(q->kind==RI_RETURN){++f.returns;T(q->target.value==(q->raw_target.value&~1u));return RI_RETURNED;}
 T(q->kind==RI_READ32||q->kind==RI_WRITE32);T(q->address.known==UINT32_MAX);
 if(q->kind==RI_READ32){
  uint32_t a=q->address.value;
  if(a>=RAM&&a-RAM<=65532){
   if(q->pc==0x6de72){
    ++f.fresh_ra_reads;T(a==RAM+0xfffc);
    if(f.wrong_ra)rput(a,word(0x1235),4);
    if(f.unknown_ra){ri_value v={0,0};rput(a,v,4);}
    if(f.corrupt_zero)f.ram[0x22]^=1;
   }
   *out=rget(a,4);return RI_RETURNED;
  }
  if(a>=MAIN_BASE&&a-MAIN_BASE<=sizeof primary-4){*out=raw_word(primary,a-MAIN_BASE);return RI_RETURNED;}
  if(f.tail_present&&a>=TAIL_BASE&&a-TAIL_BASE<=sizeof tail-4){*out=raw_word(tail,a-TAIL_BASE);return RI_RETURNED;}
  ++f.missing_reads;f.missing_address=a;
  if(f.synthetic_missing&&a==0x6eb2c){out->value=0xbadc0de;out->known=0;return RI_RETURNED;}
  return RI_HALT;
 }
 if(q->stage==RI_SEED){
  if(f.halt_seed&&f.seed_stores+1==f.halt_seed)return RI_HALT;
  if(f.transfer_seed&&f.seed_stores+1==f.transfer_seed)return RI_TRANSFER;
  ++f.seed_stores;
 }
 if(q->pc==0x6de12){++f.stack_stores;T(q->address.value==RAM+0xfffc&&q->data.value==0x6debe&&q->data.known==UINT32_MAX);}
 if(q->stage==RI_COPY2&&q->address.value==RAM+0x2ef8){T(f.synthetic_missing&&q->data.known==0);++f.unknown_word_stores;}
 if(q->stage==RI_ZERO&&q->address.value==RAM+0x2ef8){T(f.unknown_word_stores==1&&rget(q->address.value,4).known==0);++f.zero_overwrites;}
 rput(q->address.value,q->data,4);
 if(q->stage==RI_SEED&&q->address.value==RAM+0x3c){if(f.corrupt_copy)f.ram[0x10]^=1;if(f.unknown_copy)f.known[0x10]=0;}
 if(q->stage==RI_ZERO&&q->address.value==RAM+0x2ef8){
  if(f.late_mepc)f.mepc=word(0x12340000);
  if(f.late_unknown_mepc){f.mepc.value=0;f.mepc.known=0;}
 }
 return RI_RETURNED;
}
static ri_flow bind_code(void *context,const ri_request *q){
 uint32_t a,source;unsigned n,i;(void)context;++f.binds;
 if(q->kind==RI_BIND_COPY){T(q->target.value==RAM+0x10);a=0x10;source=0x280;n=18;}
 else {T(q->kind==RI_BIND_ZERO&&q->target.value==RAM+0x22);a=0x22;source=0x292;n=30;}
 T(q->target.known==UINT32_MAX);
 /* Host identity attestation, deliberately not an original RI_READ event. */
 for(i=0;i<n;i++)if(f.known[a+i]!=255||f.ram[a+i]!=primary[source+i])return RI_HALT;
 return RI_RETURNED;
}
static rc_flow reset_effect(void *context,const rc_request *q,rc_scalar *out){
 (void)context;out->value=out->known=0;
 switch(q->kind){
 case RC_READ32:{ri_value v;T(q->pc==0x186ce&&q->address>=0x1ab60&&q->address<=0x1abdc);v=raw_word(original,q->address-0x8000);out->value=v.value;out->known=v.known;break;}
 case RC_WRITE32:{ri_value v;v.value=q->value;v.known=q->known;T(q->address>=GP&&q->address<=RAM+0xc954);rput(q->address,v,4);break;}
 case RC_CSR_SET:T(q->csr==0x300&&q->value==0x1888);f.mstatus.value|=q->value;f.mstatus.known|=q->value;break;
 case RC_CSR_WRITE:{ri_value v;v.value=q->value;v.known=q->known;
  if(q->csr==0xbc0)f.bc0=v;else if(q->csr==0x804)f.csr804=v;else if(q->csr==0x305)f.mtvec=v;else {T(q->csr==0x341);f.mepc=v;}break;}
 case RC_CLOCK:
  T(q->pc==0x18720&&q->target==0x1874a);++f.clock_calls;
  /* Explicit synthetic callee, no physical clock or register ABI inference. */
  f.mepc=word(0xdead0000);rput(RAM+0xfffc,word(0xaaaa5555),4);
  if(f.clock_transfer)return RC_TRANSFER;break;
 case RC_HANDOFF:T(q->pc==0x18730&&q->target==0x40000);++f.handoffs;f.handoff_mepc=f.mepc.value;return ri_reset_handoff(&f.entry,q,out);
 default:T(0);
 }return RC_RETURNED;
}
static bc_flow copy_effect(void *context,const rp_request *q,bc_value *out){
 ri_value v;(void)context;++f.copy_effects;out->value=0;out->known=UINT32_MAX;
 switch(q->kind){
 case RP_READ32:T(q->address.value==0x4002420c);out->value=f.mmio;out->known=f.mmio_known;break;
 case RP_WRITE32:T(q->address.value==0x4002420c);f.mmio=q->data.value;f.mmio_known=q->data.known;break;
 case RP_FENCE_I:case RP_RETURN:break;
 case RP_READ8:v=rget(q->address.value,1);out->value=v.value;out->known=v.known;break;
 case RP_WRITE8:v.value=q->data.value;v.known=q->data.known;rput(q->address.value,v,1);break;
 default:T(0);
 }return BC_RETURNED;
}
static void init(void){rc_backend rb;ri_backend ib;rp_backend pb;memset(&f,0,sizeof f);f.tail_present=1;
 rb.context=&f;rb.invoke=reset_effect;rc_init(&f.reset,&rb);ib.context=&f;ib.effect=entry_effect;ib.bind=bind_code;ri_init(&f.entry,RI_DEC2023_133D3705,&ib);
 pb.context=&f;pb.effect=copy_effect;rp_init(&f.copy,RP_DEC2023_133D3705,&pb);
 f.mstatus.value=0xa5004001;f.mstatus.known=0xfffffffe;f.mepc.value=0;f.mepc.known=0;f.mmio=0x537a91c6;f.mmio_known=UINT32_MAX;
}
static void strict_sources(void){
 ++groups;init();f.tail_present=0;T(rc_reset(&f.reset)==RC_HALT);T(f.missing_reads==1&&f.missing_address==0x6eaa4&&f.entry.seed_words==12&&f.entry.first_words==2957&&f.entry.second_words==0&&f.entry.zero_words==0&&f.mrets==0);
 T(f.entry.stage==RI_COPY2&&f.entry.flow==RI_HALT&&f.reset.boundary==RC_PROVIDER_UNKNOWN&&f.entry.sp.value==RAM+0xfff0);
 ++groups;init();T(rc_reset(&f.reset)==RC_HALT);T(f.missing_reads==1&&f.missing_address==0x6eb2c&&f.entry.second_words==34&&f.entry.zero_words==0&&f.mrets==0&&f.fresh_ra_reads==0);
 T(f.handoff_mepc==0x9008&&f.clock_calls==1&&f.handoffs==1&&f.entry.first_words==2957&&f.entry.bindings==2&&rget(RAM+0xfffc,4).value==0x6debe);
}
static void successful_condition(void){
 unsigned i;++groups;init();f.synthetic_missing=1;T(rc_reset(&f.reset)==RC_TRANSFER);
 T(f.reset.boundary==RC_ROM_BOUNDARY&&f.entry.flow==RI_TRANSFER&&f.entry.boundary==RI_MRET_BOUNDARY&&f.mrets==1);
 T(f.entry.seed_words==12&&f.entry.first_words==2957&&f.entry.second_words==35&&f.entry.zero_words==456&&f.entry.bindings==3&&f.binds==3&&f.returns==3);
 T(f.entry.gp.value==GP&&f.entry.sp.value==RAM+0x10000&&f.entry.ra.value==0x6debe&&f.fresh_ra_reads==1&&f.stack_stores==1);
 T(f.missing_reads==1&&f.missing_address==0x6eb2c&&f.unknown_word_stores==1&&f.zero_overwrites==1&&f.entry.return_target.value==0x9008&&f.entry.return_target.known==UINT32_MAX);
 T(f.mstatus.value==(0xa5004001u|0x1888u)&&f.mstatus.known==(0xfffffffeu|0x1888u));T(f.bc0.value==31&&f.csr804.value==3&&f.mtvec.value==0x803b);
 T(rget(RAM,4).value==0x200007d0&&rget(RAM+4,4).value==0x2000251c&&rget(RAM+8,4).value==0x20002e34);
 for(i=0;i<128;i++)T(f.ram[0x4000+i]==original[0x12b60+i]&&f.known[0x4000+i]==255);
 for(i=0x4080;i<0xc958;i++)T(f.ram[i]==0&&f.known[i]==255);
 for(i=0x2ef8;i<0x3618;i++)T(f.ram[i]==0&&f.known[i]==255);
 for(i=0;i<58;i++)T(f.ram[0x332+i]==primary[0x5a2+i]&&f.known[0x332+i]==255);
 T(!memcmp(f.ram+0x2e70,tail,4));
 /* Separate explicit host-selected RP call AFTER observing MRET; no runtime
  * instruction/callback path is inferred. Installed58B identity checked above. */
 for(i=0;i<5;i++)rput(RAM+0xa000+i,word('A'+i),1);
 {bc_value d,s,n,ra;d.value=RAM+0xa001;d.known=UINT32_MAX;s.value=RAM+0xa000;s.known=UINT32_MAX;n.value=4;n.known=UINT32_MAX;ra.value=0x1235;ra.known=UINT32_MAX;T(rp_copy(&f.copy,d,s,n,ra)==BC_RETURNED);}
 for(i=0;i<5;i++)T(f.ram[0xa000+i]=='A');T(f.copy.stores_returned==4&&f.mmio==0x537a91c6&&f.copy.return_target.value==0x1234&&f.copy_effects==13);
}
static void identity_and_control(void){
 ++groups;init();f.synthetic_missing=1;f.corrupt_copy=1;T(rc_reset(&f.reset)==RC_HALT);T(f.binds==1&&f.entry.first_words==0&&f.entry.zero_words==0&&f.mrets==0);
 ++groups;init();f.synthetic_missing=1;f.unknown_copy=1;T(rc_reset(&f.reset)==RC_HALT);T(f.binds==1&&f.entry.first_words==0&&f.mrets==0);
 ++groups;init();f.synthetic_missing=1;f.corrupt_zero=1;T(rc_reset(&f.reset)==RC_HALT);T(f.binds==3&&f.entry.zero_words==0&&f.fresh_ra_reads==1&&f.entry.sp.value==RAM+0x10000&&f.mrets==0);
 ++groups;init();f.synthetic_missing=1;f.wrong_ra=1;T(rc_reset(&f.reset)==RC_TRANSFER);T(f.entry.boundary==RI_OTHER_RETURN&&f.entry.return_target.value==0x1234&&f.entry.zero_words==456&&f.mrets==0);
 ++groups;init();f.synthetic_missing=1;f.unknown_ra=1;T(rc_reset(&f.reset)==RC_HALT);T(f.entry.boundary==RI_UNKNOWN_CONTROL&&f.entry.zero_words==456&&f.mrets==0);
 ++groups;init();f.synthetic_missing=1;f.late_mepc=1;T(rc_reset(&f.reset)==RC_TRANSFER);T(f.handoff_mepc==0x9008&&f.entry.return_target.value==0x12340000&&f.mrets==1);
 ++groups;init();f.synthetic_missing=1;f.late_unknown_mepc=1;T(rc_reset(&f.reset)==RC_TRANSFER);T(f.entry.return_target.known==0&&f.mrets==1&&f.entry.boundary==RI_MRET_BOUNDARY);
 ++groups;init();f.synthetic_missing=1;f.mret_transfer=1;T(rc_reset(&f.reset)==RC_TRANSFER);T(f.mrets==1&&f.entry.boundary==RI_MRET_BOUNDARY&&f.entry.return_target.value==0x9008);
}
static void prefixes(void){
 ++groups;init();f.reset.max_operations=8828;T(rc_reset(&f.reset)==RC_OBSERVATION_LIMIT);T(f.reset.boundary==RC_BUDGET&&f.reset.operations==8828&&f.reset.copied_words==32&&f.reset.zero_words==8758&&f.clock_calls==1&&f.mepc.value==0x9008&&f.handoffs==0&&f.effects==0);
 ++groups;init();f.entry.budget=5;T(rc_reset(&f.reset)==RC_HALT);T(f.entry.flow==RI_LIMIT&&f.entry.boundary==RI_BUDGET&&f.entry.seed_words==2&&f.effects==5&&f.mrets==0&&f.reset.boundary==RC_PROVIDER_UNKNOWN);
 ++groups;init();f.halt_seed=3;T(rc_reset(&f.reset)==RC_HALT);T(f.entry.flow==RI_HALT&&f.entry.seed_words==2&&f.mrets==0&&f.binds==0);
 ++groups;init();f.transfer_seed=3;T(rc_reset(&f.reset)==RC_TRANSFER);T(f.entry.flow==RI_TRANSFER&&f.entry.boundary==RI_PROVIDER_TRANSFER&&f.entry.seed_words==2&&f.mrets==0);
 ++groups;init();f.clock_transfer=1;T(rc_reset(&f.reset)==RC_TRANSFER);T(f.reset.boundary==RC_CALLEE_TRANSFER&&f.handoffs==0&&f.effects==0);
 ++groups;init();f.entry.profile=RI_UNKNOWN_PROFILE;T(rc_reset(&f.reset)==RC_HALT);T(f.entry.boundary==RI_PROFILE&&f.effects==0&&f.mrets==0);
}
static void file(const char *name,uint8_t *out,size_t n){FILE *p=fopen(name,"rb");T(p);T(fread(out,1,n,p)==n);T(fgetc(p)==EOF);T(fclose(p)==0);}
int main(int argc,char **argv){T(argc==4);file(argv[1],original,sizeof original);file(argv[2],primary,sizeof primary);file(argv[3],tail,sizeof tail);strict_sources();successful_condition();identity_and_control();prefixes();printf("{\"passed\":true,\"groups\":%u,\"assertions\":%u,\"strict_missing_word_halts\":true,\"synthetic_missing_word_separate\":true,\"RP_installed_body_bytes\":58,\"target_execution\":false,\"physical\":false,\"native_UND_closed\":false}\n",groups,checks);return 0;}
