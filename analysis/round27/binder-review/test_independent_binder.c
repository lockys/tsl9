#include "dnd_report.h"
#include <stdio.h>
#include <string.h>
#define BASE UINT32_C(0x20000000)
#define GP UINT32_C(0x20004000)
#define FULL UINT32_MAX
typedef struct {
 unsigned magic;dr_machine machine;dr_backend io;
 uint8_t ram[65536],mask[65536],scratch[RP_SCRATCH_BYTES],scratch_mask[RP_SCRATCH_BYTES];
 uint8_t dep[RP_DEPENDENCY_BYTES],dep_mask[RP_DEPENDENCY_BYTES],copied[RP_FRAME_BYTES],copied_mask[RP_FRAME_BYTES];
 unsigned reads,writes,primitives,replies,core_calls,schedules,forbidden;
 uint32_t stop_site,scheduled_cb,scheduled_delay;da_flow stop_flow,reply_flow;
 int no_effects,unknown_clock,metadata_partial,expect_prefix;
} fixture;
static fixture f;static unsigned groups,checks,failures;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line=%d %s\n",__LINE__,#x);}}while(0)
static int valid(uint32_t a,unsigned n){return a>=BASE&&n<=4&&a-BASE<=65536u-n;}
static void poke(uint32_t a,uint32_t x,unsigned n){unsigned i;CHECK(valid(a,n));for(i=0;i<n;i++){f.ram[a-BASE+i]=(uint8_t)(x>>(8*i));f.mask[a-BASE+i]=255;}}
static uint32_t peek(uint32_t a,unsigned n){unsigned i;uint32_t x=0;for(i=0;i<n;i++)x|=(uint32_t)f.ram[a-BASE+i]<<(8*i);return x;}
static fixture *context(void *p){CHECK(p==&f);CHECK(((fixture*)p)->magic==0x52455632u);return (fixture*)p;}
static da_flow read_value(void *p,uint32_t a,unsigned n,uint32_t need,uint32_t site,da_scalar *out){
 fixture *q=context(p);unsigned i;(void)need;++q->reads;out->value=out->known=0;
 if(site==q->stop_site)return q->stop_flow;if(!valid(a,n))return DA_HALT;
 for(i=0;i<n;i++){out->value|=(uint32_t)q->ram[a-BASE+i]<<(8*i);out->known|=(uint32_t)q->mask[a-BASE+i]<<(8*i);}return DA_RETURNED;
}
static da_flow write_value(void *p,uint32_t a,uint32_t v,unsigned n,uint32_t known,uint32_t site){
 fixture *q=context(p);unsigned i;++q->writes;if(site==q->stop_site)return q->stop_flow;if(!valid(a,n))return DA_HALT;
 for(i=0;i<n;i++){q->ram[a-BASE+i]=(uint8_t)(v>>(8*i));q->mask[a-BASE+i]=(uint8_t)(known>>(8*i));}return DA_RETURNED;
}
static da_flow core_call(void *p,da_kind kind,uint32_t target,uint32_t site,const da_scalar *args,unsigned n,da_scalar *out){
 fixture *q=context(p);(void)site;++q->core_calls;
 if(kind==DA_NATIVE){++q->forbidden;return DA_HALT;}
 CHECK(kind==DA_ROM);out->value=out->known=0;
 if(target==124){CHECK(n==0);out->value=1600;out->known=q->unknown_clock?0:FULL;return DA_RETURNED;}
 if(target==80){CHECK(n==2&&args[0].value==9&&args[1].value==1);out->value=0x13579bdf;out->known=0x00ff00ff;return DA_RETURNED;}
 return DA_HALT;
}
static da_flow schedule(void *p,uint32_t cb,uint32_t delay,uint32_t site,da_scalar *out){
 fixture *q=context(p);CHECK(site==0x13bb2);++q->schedules;q->scheduled_cb=cb;q->scheduled_delay=delay;
 out->value=0xa5c30102;out->known=0xf0ff0f00;return DA_RETURNED;
}
static da_flow invoke(void *p,const rp_request *r,rp_result *out){
 fixture *q=context(p);uint32_t i;++q->primitives;
 out->scalar.value=0xfeedface;out->scalar.known=FULL;out->memory_effects=0;
 if(r->target==96){CHECK(r->argument_count==2&&r->arguments[0].value==9&&r->arguments[1].value==1);out->scalar.value=64;return DA_RETURNED;}
 CHECK(r->target==72||r->target==76);CHECK(r->argument_count==3);CHECK(r->arguments[0].value==0&&r->arguments[0].known==0);
 CHECK(r->arguments[1].known==FULL&&r->arguments[2].known==FULL);CHECK(r->arguments[2].value==r->buffer_length);CHECK(r->buffer&&r->buffer_known);
 CHECK(r->buffer_length<=RP_SCRATCH_BYTES);
 if(r->callsite==q->stop_site){r->buffer[0]=0xa5;r->buffer_known[0]=0xf0;return q->stop_flow;}
 if(q->no_effects)return DA_RETURNED;
 for(i=0;i<r->buffer_length;i++){
  uint32_t a=r->arguments[1].value+i;
  r->buffer[i]=0;r->buffer_known[i]=255;
  if(r->target==76&&a>=BASE&&a-BASE<65536u){r->buffer[i]=q->ram[a-BASE];r->buffer_known[i]=q->mask[a-BASE];}
  if(r->callsite==0x9db4){r->buffer[i]=(uint8_t)(0x20u+i);r->buffer_known[i]=q->metadata_partial?15:255;}
 }
 out->memory_effects=1;return DA_RETURNED;
}
static da_flow reply(void *p,const rp_reply *r){
 fixture *q=context(p);++q->replies;CHECK(r->callsite==0x133bc&&r->wrapper_va==0x8cfa);CHECK(r->handle==7&&r->command==0xa0&&r->length==76);
 CHECK(r->data==q->scratch+RP_FRAME_OFFSET&&r->known==q->scratch_mask+RP_FRAME_OFFSET);
 CHECK(r->data[0]==0&&r->data[1]==0x20&&r->data[2]==0x21&&r->data[3]==1);
 if(q->expect_prefix)CHECK(peek(GP+344,4)==1000);
 memcpy(q->copied,r->data,r->length);memcpy(q->copied_mask,r->known,r->length);
 return q->reply_flow;
}
static void fresh(void){
 rp_storage a,b;memset(&f,0,sizeof(f));f.magic=0x52455632u;memset(f.mask,255,sizeof(f.mask));
 f.stop_flow=DA_HALT;f.reply_flow=DA_RETURNED;f.io.core.context=&f;f.io.core.read=read_value;f.io.core.write=write_value;f.io.core.call=core_call;f.io.core.schedule=schedule;
 f.io.report_invoke=invoke;f.io.report_reply=reply;poke(0x2000c792,7,2);poke(0x2000c796,65534,2);poke(GP+365,9,1);poke(GP+84,0x2000c298,4);
 a.data=f.scratch;a.known=f.scratch_mask;a.length=RP_SCRATCH_BYTES;b.data=f.dep;b.known=f.dep_mask;b.length=RP_DEPENDENCY_BYTES;
 dr_init(&f.machine,&f.io,a,b);
}
static void group(const char *s){++groups;printf("GROUP %s\n",s);}
static void direct_and_chain(void){
 da_scalar out={77,FULL};group("actual direct and DA report calls bind locally with borrowed real buffers");fresh();
 CHECK(dr_run_pair(&f.machine,0x13160,0xabcdef00,123,&out)==DA_RETURNED);CHECK(out.value==0&&out.known==0);
 CHECK(f.replies==1&&f.forbidden==0&&f.core_calls==0&&f.machine.packet_invoked==1);
 CHECK(f.copied_mask[1]==255);CHECK(f.machine.packet.scratch.data==f.scratch);
 fresh();f.expect_prefix=1;out.value=77;out.known=FULL;
 CHECK(dr_run_pair(&f.machine,0x13b5c,123,456,&out)==DA_RETURNED);
 CHECK(out.value==0&&out.known==0&&f.replies==1&&f.core_calls==1&&f.forbidden==0);
 CHECK(peek(GP+344,4)==1000&&f.machine.packet_invoked);
}
static void passthrough(void){
 da_scalar out;group("external scalar metadata and deferred report schedule stay intact");fresh();poke(GP+364,1,1);
 CHECK(dr_run_pair(&f.machine,0x17024,0,0,&out)==DA_RETURNED);CHECK(out.value==0x13579bdf&&out.known==0x00ff00ff);
 CHECK(f.core_calls==1&&!f.machine.packet_invoked&&!f.primitives);
 fresh();poke(GP+344,995,4);
 CHECK(dr_run_pair(&f.machine,0x13b5c,0,0,&out)==DA_RETURNED);CHECK(out.value==0xa5c30102&&out.known==0xf0ff0f00);
 CHECK(f.schedules==1&&f.scheduled_cb==0x13160&&f.scheduled_delay==35&&!f.primitives&&!f.forbidden);
}
static void partial_halt(void){
 da_scalar out;group("RP deeper HALT preserves core write and partial OUT buffer without fallback");fresh();f.stop_site=0x1319a;f.expect_prefix=1;
 CHECK(dr_run_pair(&f.machine,0x13b5c,0,0,&out)==DA_HALT);
 CHECK(peek(GP+344,4)==1000);CHECK(f.scratch[8]==0xa5&&f.scratch_mask[8]==0xf0);
 CHECK(f.machine.boundary_va==0x1319a&&f.machine.boundary_address==72&&f.machine.needed_mask==0);
 CHECK(f.machine.core.boundary_va==0x13bd6&&f.machine.core.boundary_address==0);
 CHECK(out.known==0&&!f.replies&&!f.forbidden&&f.primitives==2);
 f.stop_site=0;f.expect_prefix=0;CHECK(dr_run_pair(&f.machine,0x13160,0,0,&out)==DA_RETURNED);
 CHECK(f.replies==1&&f.machine.boundary_va==0&&f.machine.needed_mask==0);
}
static void transfers(void){
 da_scalar out;unsigned before;group("partial copy and reply TRANSFER are sticky and stop the suffix");fresh();f.stop_site=0x9db4;f.stop_flow=DA_TRANSFER;
 CHECK(dr_run_pair(&f.machine,0x13b5c,0,0,&out)==DA_TRANSFER);
 CHECK(peek(GP+344,4)==1000&&f.dep[0]==0xa5&&f.dep_mask[0]==0xf0);
 CHECK(f.machine.boundary_va==0x9db4&&f.machine.boundary_address==76&&!f.replies&&!f.forbidden);
 before=f.reads+f.writes+f.primitives+f.core_calls;CHECK(dr_run_pair(&f.machine,0x13160,0,0,&out)==DA_TRANSFER);
 CHECK(before==f.reads+f.writes+f.primitives+f.core_calls);
 fresh();f.reply_flow=DA_TRANSFER;CHECK(dr_run_pair(&f.machine,0x13160,0,0,&out)==DA_TRANSFER);
 CHECK(f.replies==1&&f.machine.boundary_va==0x133bc&&f.machine.boundary_address==0x8cfa);
}
static void unclosed_effects(void){
 da_scalar out;group("missing invoke reply and effects flag are never implicit success");fresh();f.no_effects=1;
 CHECK(dr_run_pair(&f.machine,0x13b5c,0,0,&out)==DA_HALT);CHECK(f.machine.boundary_va==0x9db4&&f.machine.boundary_address==76);
 CHECK(peek(GP+344,4)==1000&&!f.replies&&out.known==0);
 fresh();f.io.report_invoke=0;CHECK(dr_run_pair(&f.machine,0x13160,0,0,&out)==DA_HALT);
 CHECK(f.machine.boundary_va==0x9db4&&!f.primitives&&!f.forbidden);
 fresh();f.io.report_reply=0;CHECK(dr_run_pair(&f.machine,0x13160,0,0,&out)==DA_HALT);
 CHECK(f.machine.boundary_va==0x133bc&&f.machine.boundary_address==0x8cfa&&!f.replies&&!f.forbidden);
}
static void unknown_read(void){
 da_scalar out;group("unknown source masks propagate to the exact required read boundary");fresh();f.mask[0xc792]=0;
 CHECK(dr_run_pair(&f.machine,0x13160,0,0,&out)==DA_HALT);
 CHECK(f.machine.boundary_va==0x131e6&&f.machine.boundary_address==0x2000c792&&f.machine.needed_mask==65535);
 CHECK(f.scratch[9]==0x20&&f.scratch_mask[9]==255&&!f.replies);
 fresh();f.unknown_clock=1;CHECK(dr_run_pair(&f.machine,0x13b5c,0,0,&out)==DA_HALT);
 CHECK(f.machine.boundary_va==0x81ba&&!f.machine.packet_invoked&&!f.primitives&&!f.replies&&out.known==0);
}
static void bounded_storage(void){
 da_scalar out;rp_storage a,b;group("bounded caller-owned storage fails before packet effects");fresh();
 a.data=f.scratch;a.known=f.scratch_mask;a.length=RP_SCRATCH_BYTES-1;
 b.data=f.dep;b.known=f.dep_mask;b.length=RP_DEPENDENCY_BYTES;
 dr_init(&f.machine,&f.io,a,b);CHECK(dr_run_pair(&f.machine,0x13b5c,0,0,&out)==DA_HALT);
 CHECK(peek(GP+344,4)==1000&&f.machine.boundary_va==0x13160&&f.machine.boundary_address==0&&!f.primitives&&!f.replies);
}
static void partial_metadata(void){
 da_scalar out;group("copy scalar poison does not become a function return or erase payload unknown bits");fresh();f.metadata_partial=1;
 CHECK(dr_run_pair(&f.machine,0x13160,0,0,&out)==DA_RETURNED);CHECK(out.value==0&&out.known==0);
 CHECK(f.replies==1&&f.copied_mask[1]==15&&f.copied_mask[2]==15);
}
static void authorized_fields(void){
 da_scalar out;group("authorized branch reads shared RAM and uses explicit ROM96 provider");fresh();poke(0x2000c794,1,1);poke(0x2000c29c,8,1);
 CHECK(dr_run_pair(&f.machine,0x13b5c,0,0,&out)==DA_RETURNED);CHECK(f.replies==1&&f.forbidden==0&&out.known==0);
 CHECK(f.copied[19]==0&&f.copied[20]==90&&f.copied[21]==0);
}
int main(void){
 direct_and_chain();passthrough();partial_halt();transfers();unclosed_effects();unknown_read();bounded_storage();partial_metadata();authorized_fields();
 printf("INDEPENDENT_BINDER_RESULT groups=%u checks=%u failures=%u original_executed=no hardware=no\n",groups,checks,failures);return failures?1:0;
}
