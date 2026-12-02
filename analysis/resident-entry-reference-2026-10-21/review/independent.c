#include "resident_entry.h"
#include "reset_entry_bridge.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define Q(x) do{++checks;if(!(x)){fprintf(stderr,"own line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static ri_value w(uint32_t v){ri_value x;x.value=v;x.known=UINT32_MAX;return x;}
static unsigned char main_bytes[191078],tail_bytes[136];
typedef struct{
 ri_value ram[16384],mepc;unsigned synthetic_last,main_only,bind_fail,mutate_ra,zero_binds,mrets,reads,writes,returns,missing;
 uint32_t fail_pc,fail_address;ri_flow fail_flow,mret_flow;ri_value replacement_ra;ri_request last;
} fixture;
static fixture f;static ri_model m;
static ri_value *ram(uint32_t a){Q(a>=0x20000000&&a<=0x2000fffc&&(a&3)==0);return &f.ram[(a-0x20000000)/4];}
static uint32_t le(const unsigned char *b){return (uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);}
static ri_flow effect(void *ctx,const ri_request *q,ri_value *out){(void)ctx;f.last=*q;
 if(f.fail_pc==q->pc&&(!f.fail_address||f.fail_address==q->address.value))return f.fail_flow;
 if(q->kind==RI_READ32){f.reads++;Q(q->address.known==UINT32_MAX);
  if(q->address.value>=0x20000000)*out=*ram(q->address.value);
  else if(q->address.value>=0x40000&&q->address.value<=0x6ea62)*out=w(le(main_bytes+q->address.value-0x40000));
  else if(!f.main_only&&q->address.value>=0x6eaa4&&q->address.value<=0x6eb28)*out=w(le(tail_bytes+q->address.value-0x6eaa4));
  else if(f.synthetic_last&&q->address.value==0x6eb2c)*out=w(0x55aa55aa);
  else {f.missing++;return RI_HALT;}
 }else if(q->kind==RI_WRITE32){f.writes++;Q(q->address.known==UINT32_MAX);
  if(q->pc==0x6deae)Q(m.a0.value==0x40280+4*m.seed_words&&m.a1.value==0x20000010+4*m.seed_words);
  if(q->pc==0x2000001c)Q(m.a1.value==q->address.value+4&&m.a0.value==((q->stage==RI_COPY1?0x402b0u:0x6eaa4u)+4*((q->stage==RI_COPY1?m.first_words:m.second_words)+1)));
  *ram(q->address.value)=q->data;
  if(f.mutate_ra&&q->stage==RI_COPY1)*ram(0x2000fffc)=f.replacement_ra;
  if(q->stage==RI_ZERO&&q->address.value==0x20003614)f.mepc=w(0x87654320); /* synthetic fresh CSR bank changes late */
 }else if(q->kind==RI_RETURN){f.returns++;Q(q->target.value==(q->raw_target.value&~1u));}
 else if(q->kind==RI_MRET){f.mrets++;*out=f.mepc;return f.mret_flow;}
 else Q(0);return RI_RETURNED;
}
static ri_flow bind(void *ctx,const ri_request *q){uint32_t i,start,size,source;(void)ctx;
 if(f.bind_fail)return RI_HALT;
 if(q->kind==RI_BIND_COPY){Q(q->target.value==0x20000010&&q->argc==3);start=0x20000010;size=18;source=0x40280;}
 else {Q(q->kind==RI_BIND_ZERO&&q->target.value==0x20000022);start=0x20000022;size=30;source=0x40292;f.zero_binds++;Q(m.sp.value==0x20010000);}
 /* HOST identity check of installed synthetic bytes, not modeled original READs. */
 for(i=0;i<size;i++){ri_value x=*ram((start+i)&~3u);unsigned shift=((start+i)&3u)*8;Q(((x.known>>shift)&255)==255&&((x.value>>shift)&255)==main_bytes[source-0x40000+i]);}
 return RI_RETURNED;
}
static void fresh(void){ri_backend b;memset(&f,0,sizeof f);f.mepc=w(0x11223344);f.mret_flow=RI_RETURNED;b.context=&f;b.effect=effect;b.bind=bind;ri_init(&m,RI_DEC2023_133D3705,&b);}
static void strict_files(void){groups++;fresh();Q(ri_enter(&m)==RI_HALT);Q(f.missing==1&&f.last.address.value==0x6eb2c&&m.second_words==34&&m.first_words==2957&&m.seed_words==12);Q(m.a0.value==0x6eb2c&&m.a1.value==0x20002ef8&&m.zero_words==0&&f.zero_binds==0&&f.mrets==0&&m.sp.value==0x2000fff0);Q(ram(0x20002ef8)->known==0&&f.returns==1);
 fresh();f.main_only=1;Q(ri_enter(&m)==RI_HALT&&f.last.address.value==0x6eaa4&&m.second_words==0&&f.mrets==0);
}
static void store_order(void){groups++;fresh();f.fail_pc=0x6deae;f.fail_flow=RI_TRANSFER;Q(ri_enter(&m)==RI_TRANSFER&&m.seed_words==0&&m.a0.value==0x40280&&m.a1.value==0x20000010);
 fresh();f.fail_pc=0x2000001c;f.fail_address=0x20000040;f.fail_flow=RI_HALT;Q(ri_enter(&m)==RI_HALT);Q(m.first_words==0&&m.a0.value==0x402b4&&m.a1.value==0x20000044&&m.ra.value==0x6de52&&m.zero_words==0);
}
static void binding_boundaries(void){groups++;fresh();f.bind_fail=1;Q(ri_enter(&m)==RI_HALT&&m.seed_words==12&&m.first_words==0&&m.ra.value==0x6de52&&m.last_request.kind==RI_BIND_COPY);
 fresh();m.backend.bind=NULL;Q(ri_enter(&m)==RI_HALT&&m.boundary==RI_MISSING_PROVIDER&&m.last_request.kind==RI_BIND_COPY&&m.first_words==0);
 fresh();m.profile=RI_UNKNOWN_PROFILE;Q(ri_enter(&m)==RI_HALT&&m.operations==0&&f.reads==0&&f.writes==0);
}
static void full_synthetic_and_fresh_mret(void){groups++;fresh();f.synthetic_last=1;Q(ri_enter(&m)==RI_TRANSFER&&m.boundary==RI_MRET_BOUNDARY);Q(f.mrets==1&&f.last.kind==RI_MRET&&m.return_target.value==0x87654320);Q(m.first_words==2957&&m.second_words==35&&m.zero_words==456&&m.a5.value==0x20003618);Q(m.sp.value==0x20010000&&m.ra.value==0x6debe&&ram(0x20002ef8)->value==0&&ram(0x20003614)->value==0);
}
static void saved_ra(void){groups++;fresh();f.synthetic_last=1;f.mutate_ra=1;f.replacement_ra=w(0x1235);Q(ri_enter(&m)==RI_TRANSFER&&m.boundary==RI_OTHER_RETURN&&m.return_target.value==0x1234);Q(m.zero_words==456&&f.mrets==0&&m.sp.value==0x20010000&&m.ra.value==0x1235);
 fresh();f.synthetic_last=1;f.mutate_ra=1;f.replacement_ra.value=0x6debf;f.replacement_ra.known=0xfffffffe;Q(ri_enter(&m)==RI_TRANSFER&&f.mrets==1&&m.boundary==RI_MRET_BOUNDARY);
 fresh();f.synthetic_last=1;f.mutate_ra=1;f.replacement_ra.value=0x6debe;f.replacement_ra.known=0xfffffffd;Q(ri_enter(&m)==RI_HALT&&m.boundary==RI_UNKNOWN_CONTROL&&m.zero_words==456&&f.mrets==0);
}
static void mret_outcomes(void){groups++;fresh();f.synthetic_last=1;f.mret_flow=RI_TRANSFER;Q(ri_enter(&m)==RI_TRANSFER&&m.boundary==RI_MRET_BOUNDARY&&m.return_target.value==0x87654320);
 fresh();f.synthetic_last=1;f.fail_pc=0x6debe;f.fail_flow=RI_HALT;Q(ri_enter(&m)==RI_HALT&&m.zero_words==456&&m.last_request.kind==RI_MRET&&m.stage==RI_FINAL);
 fresh();f.synthetic_last=1;f.fail_pc=0x20000038;f.fail_address=0x20003614;f.fail_flow=RI_TRANSFER;Q(ri_enter(&m)==RI_TRANSFER&&m.zero_words==455&&m.a5.value==0x20003614&&f.mrets==0);
}
static void unknown_mret_and_budget(void){unsigned old;groups++;fresh();f.synthetic_last=1;f.mret_flow=RI_RETURNED;
 /* Do not let the late synthetic CSR mutation run; stop it by selecting unknown on MRET in a separate provider below. */
 m.budget=0;Q(ri_enter(&m)==RI_LIMIT&&m.boundary==RI_BUDGET&&m.gp.value==0x20004000&&m.sp.value==0x20010000&&m.a0.value==0x40280&&f.reads==0);
 old=f.reads;Q(ri_enter(&m)==RI_LIMIT&&f.reads==old);ri_new_activation(&m);Q(m.operations==0&&f.reads==old&&m.sp.value==0x20010000);
}
static ri_flow unknown_mret_effect(void *ctx,const ri_request *q,ri_value *out){if(q->kind==RI_MRET){f.mrets++;out->value=0;out->known=0;return RI_RETURNED;}return effect(ctx,q,out);}
static void bridge(void){rc_request q;rc_scalar out;groups++;fresh();f.synthetic_last=1;m.backend.effect=unknown_mret_effect;memset(&q,0,sizeof q);q.kind=RC_HANDOFF;q.pc=0x18730;q.target=0x40000;out.value=99;out.known=UINT32_MAX;
 Q(ri_reset_handoff(&m,&q,&out)==RC_TRANSFER&&out.known==0&&m.boundary==RI_MRET_BOUNDARY&&f.mrets==1);Q(m.flow==RI_TRANSFER);
 fresh();m.budget=0;out.value=99;Q(ri_reset_handoff(&m,&q,&out)==RC_OBSERVATION_LIMIT&&out.value==99);
 fresh();q.pc=0x1872e;Q(ri_reset_handoff(&m,&q,&out)==RC_HALT&&m.operations==0);fresh();q.pc=0x18730;Q(ri_reset_handoff(&m,&q,&out)==RC_HALT&&m.second_words==34&&m.zero_words==0);
}
static void files(const char *a,const char *b){FILE *p;size_t n;Q(fopen_s(&p,a,"rb")==0&&p!=NULL);n=fread(main_bytes,1,sizeof main_bytes,p);Q(n==sizeof main_bytes&&fgetc(p)==EOF);Q(fclose(p)==0);Q(fopen_s(&p,b,"rb")==0&&p!=NULL);n=fread(tail_bytes,1,sizeof tail_bytes,p);Q(n==sizeof tail_bytes&&fgetc(p)==EOF);Q(fclose(p)==0);}
int main(int argc,char **argv){Q(argc==3);files(argv[1],argv[2]);strict_files();store_order();binding_boundaries();full_synthetic_and_fresh_mret();saved_ra();mret_outcomes();unknown_mret_and_budget();bridge();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true,\"strict_captured_inputs\":2}\n",groups,checks);return 0;}
