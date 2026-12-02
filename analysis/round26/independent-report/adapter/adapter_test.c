#include "ram_bridge.h"
#include <stdio.h>
#include <string.h>
#define FULL UINT32_MAX
#define PTR UINT32_C(0x20005000)
#define AUTH UINT32_C(0x2000c790)
static ta_model ta;static tf_model ram;static gh_model helper;static gh_backend io;
static uint8_t image[76800];static gh_request gh_log[65];static cr_request cr_log[65];
static unsigned gh_count,cr_count,groups,checks,failures,schedule_count,fallback_count;
static uint32_t pointer_value,pointer_known,stop_site,clock_raw,last_callback,last_delay;
static gb_flow stop_flow;static gb_scalar schedule_out;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL %d %s\n",__LINE__,#x);}}while(0)
static void put(tf_model*m,uint32_t a,uint32_t v,unsigned n,uint32_t k){unsigned i;for(i=0;i<n;i++){m->ram[a-TF_RAM_BASE+i]=(uint8_t)(v>>(i*8));m->known[a-TF_RAM_BASE+i]=(uint8_t)(k>>(i*8));}}
static uint32_t get(const tf_model*m,uint32_t a,unsigned n,int known){unsigned i;uint32_t v=0;for(i=0;i<n;i++)v|=(uint32_t)(known?m->known[a-TF_RAM_BASE+i]:m->ram[a-TF_RAM_BASE+i])<<(i*8);return v;}
static gb_flow gh_primitive(void*p,gh_model*m,const gh_request*r,gb_scalar*out){(void)p;(void)m;if(gh_count<64)gh_log[gh_count++]=*r;out->value=out->known=0;
 if(r->callsite==stop_site)return stop_flow;
 if(r->kind==GH_ROM&&r->target==112){out->value=pointer_value;out->known=pointer_known;return GB_RETURNED;}
 if(r->kind==GH_ROM&&r->target==124){out->value=clock_raw;out->known=FULL;return GB_RETURNED;}
 if(r->kind==GH_ROM&&r->target==104)return GB_RETURNED;
 if(r->kind==GH_MMIO_READ){out->value=0xa5a4;out->known=0x00f0;return GB_RETURNED;}
 if(r->kind==GH_MMIO_WRITE)return GB_RETURNED;
 return GB_HALT;
}
static gb_flow gh_schedule(void*p,gh_model*m,uint32_t callback,uint32_t mode,uint32_t delay,uint32_t argument,gb_scalar*out){(void)p;(void)m;CHECK(mode==0&&argument==0);++schedule_count;last_callback=callback;last_delay=delay;*out=schedule_out;return stop_site==0x9102?stop_flow:GB_RETURNED;}
static gb_flow fallback(void*p,gh_model*m,const gh_request*r,gb_scalar*out){(void)p;(void)m;(void)r;(void)out;++fallback_count;return GB_RETURNED;}
static cr_flow cr_primitive(void*p,cr_model*m,const cr_request*q,cr_result*out){(void)p;(void)m;if(cr_count<64)cr_log[cr_count++]=*q;memset(out,0,sizeof(*out));
 if(q->va==stop_site)return stop_flow==GB_TRANSFER?CR_TRANSFER:CR_HALT;
 if(q->operation==CR_ALLOC){out->value=pointer_value;out->known=pointer_known;return CR_RETURNED;}
 if(q->operation==CR_FREE)return CR_RETURNED;
 if(q->operation==CR_MMIO_READ){out->value=0xa5a4;out->known=0x00f0;return CR_RETURNED;}
 if(q->operation==CR_MMIO_WRITE){out->memory_effects=1;return CR_RETURNED;}
 return CR_HALT;
}
static void fixture(void){memset(&ram,0,sizeof(ram));memset(ram.known,255,sizeof(ram.known));memset(&io,0,sizeof(io));memset(gh_log,0,sizeof(gh_log));memset(cr_log,0,sizeof(cr_log));
 put(&ram,0x20004054,0x2000c298,4,FULL);put(&ram,0x2000c29a,1,1,FULL);put(&ram,AUTH+2,65534,2,FULL);put(&ram,AUTH+6,65534,2,FULL);
 gh_count=cr_count=schedule_count=fallback_count=0;stop_site=0;stop_flow=GB_HALT;pointer_value=PTR;pointer_known=FULL;clock_raw=56;last_callback=last_delay=0;schedule_out.value=0xfedcba98;schedule_out.known=0x00ff33cc;
 io.invoke=gh_primitive;io.schedule=gh_schedule;gh_init(&helper,&ram,&io);
}
static void ta_fixture(void){cr_backend r;gh_backend h;fixture();ta_init(&ta,TC_RUNTIME,image,sizeof(image),0,0,0);memset(ta.memory.ram,0,sizeof(ta.memory.ram));memset(ta.memory.known,255,sizeof(ta.memory.known));
 put(&ta.memory,0x20004054,0x2000c298,4,FULL);put(&ta.memory,0x2000c29a,1,1,FULL);
 memset(&r,0,sizeof(r));r.invoke=cr_primitive;ta_set_receive_backend(&ta,&r);memset(&h,0,sizeof(h));h.invoke=fallback;ta_set_helper_backend(&ta,&h);
}
static void partial_pointer_is_stored_before_halt(void){gb_scalar out;++groups;fixture();pointer_value=PTR;pointer_known=0xffff0000;
 CHECK(gh_dispatch(&helper,0x9432,2,&out)==GB_HALT);CHECK(helper.boundary_va==0x9488&&helper.boundary_address==0x2000becc);
 CHECK(get(&ram,0x2000becc,4,0)==PTR&&get(&ram,0x2000becc,4,1)==0xffff0000);CHECK(gh_count==1&&gh_log[0].kind==GH_ROM&&gh_log[0].target==112&&gh_log[0].arguments[0]==18&&gh_log[0].known[0]==FULL);
 fixture();pointer_value=0;pointer_known=0;
 CHECK(gh_dispatch(&helper,0x9432,2,&out)==GB_HALT);CHECK(helper.boundary_va==0x9458);CHECK(get(&ram,0x2000becc,4,0)==0&&get(&ram,0x2000becc,4,1)==0);CHECK(gh_count==1);
}
static void gh_mmio_preserves_partial_bits(void){gb_scalar out;++groups;fixture();
 CHECK(gh_dispatch(&helper,0x9432,2,&out)==GB_RETURNED);CHECK(out.value==PTR&&out.known==FULL);CHECK(gh_count==4);
 CHECK(gh_log[1].kind==GH_MMIO_WRITE&&gh_log[1].target==0x40000424&&gh_log[1].width==2&&gh_log[1].known[0]==65535);
 CHECK(gh_log[2].kind==GH_MMIO_READ&&gh_log[2].target==0x40000400&&gh_log[2].width==2&&gh_log[2].argument_count==0);
 CHECK(gh_log[3].kind==GH_MMIO_WRITE&&gh_log[3].target==0x40000400&&gh_log[3].width==2&&gh_log[3].arguments[0]==0xa5a5&&gh_log[3].known[0]==0x00f1);
 CHECK(get(&ram,PTR,2,0)==3000&&get(&ram,PTR+2,2,0)==40&&get(&ram,PTR+4,2,0)==80&&get(&ram,PTR+12,2,0)==0);
 fixture();CHECK(gh_dispatch(&helper,0x93cc,0x12345678,&out)==GB_RETURNED);CHECK(out.value==0x12345678&&out.known==FULL);CHECK(gh_count==4);
 CHECK(gh_log[3].kind==GH_MMIO_WRITE&&gh_log[3].target==0x40000400&&gh_log[3].arguments[0]==0xa5a4&&gh_log[3].known[0]==0x00f1);
}
static void report_partial_and_transfer(void){gb_scalar out;++groups;fixture();put(&ram,AUTH+2,7,2,FULL);put(&ram,AUTH+4,1,1,FULL);put(&ram,AUTH+5,1,1,FULL);put(&ram,AUTH+6,8,2,FULL);put(&ram,AUTH+9,0,1,FULL);
 CHECK(gh_dispatch(&helper,0x13b5c,0,&out)==GB_RETURNED);CHECK(schedule_count==2&&last_callback==0x13160&&last_delay==100);CHECK(out.value==schedule_out.value&&out.known==schedule_out.known);CHECK(get(&ram,AUTH,1,0)==1&&gh_count==0);
 fixture();put(&ram,AUTH+2,7,2,FULL);put(&ram,AUTH+5,0,1,FULL);stop_site=0x13bd6;stop_flow=GB_TRANSFER;
 CHECK(gh_dispatch(&helper,0x13b5c,0,&out)==GB_TRANSFER);CHECK(helper.boundary_va==0x13bd6&&helper.boundary_address==0);CHECK(get(&ram,0x20004158,4,0)==35);
 CHECK(gh_count==2&&gh_log[1].kind==GH_NATIVE&&gh_log[1].target==0x13160&&gh_log[1].arguments[0]==0&&gh_log[1].known[0]==FULL);
 CHECK(gh_dispatch(&helper,0x13156,0,&out)==GB_TRANSFER);CHECK(gh_count==2);
}
static void ta_pure_primitive_mapping(void){gb_scalar out;++groups;ta_fixture();
 CHECK(gh_dispatch(&ta.helpers,0x9432,2,&out)==GB_RETURNED);CHECK(cr_count==4&&fallback_count==0&&ta.receive.operations==0);
 CHECK(cr_log[0].operation==CR_ALLOC&&cr_log[0].va==0x9430&&cr_log[0].slot==112&&cr_log[0].target==0x40070&&cr_log[0].count==1&&cr_log[0].arguments[0]==18&&cr_log[0].argument_known[0]==FULL);
 CHECK(cr_log[1].operation==CR_MMIO_WRITE&&cr_log[1].va==0x93ba&&cr_log[1].target==0x40000424&&cr_log[1].width==16&&cr_log[1].count==0&&cr_log[1].value==0&&cr_log[1].known==65535);
 CHECK(cr_log[2].operation==CR_MMIO_READ&&cr_log[2].va==0x93be&&cr_log[2].target==0x40000400&&cr_log[2].width==16&&cr_log[2].count==0);
 CHECK(cr_log[3].operation==CR_MMIO_WRITE&&cr_log[3].va==0x93c6&&cr_log[3].target==0x40000400&&cr_log[3].width==16&&cr_log[3].count==0&&cr_log[3].value==0xa5a5&&cr_log[3].known==0x00f1);
 CHECK(get(&ta.memory,PTR+6,2,0)==3000&&get(&ta.memory,PTR+12,2,0)==0);CHECK(out.value==PTR&&out.known==FULL);CHECK(ta.receive.flow==CR_RETURNED&&ta.receive.dispatch_calls==0&&ta.receive.last_request.target==0);
}
static void ta_free_partial_scalar_and_stopping(void){gb_scalar out;unsigned i;++groups;
 for(i=0;i<2;i++){ta_fixture();put(&ta.memory,0x2000becc,PTR,4,0x20000000);put(&ta.memory,0x2000bec8,0x12345678,4,FULL);stop_site=0x9408;stop_flow=i?GB_TRANSFER:GB_HALT;
 CHECK(gh_dispatch(&ta.helpers,0x9432,2,&out)==stop_flow);CHECK(cr_count==1&&fallback_count==0&&ta.receive.operations==0);
 CHECK(cr_log[0].operation==CR_FREE&&cr_log[0].va==0x9408&&cr_log[0].slot==104&&cr_log[0].target==0x40068&&cr_log[0].count==1&&cr_log[0].arguments[0]==PTR&&cr_log[0].argument_known[0]==0x20000000);
 CHECK(get(&ta.memory,0x2000becc,4,0)==PTR&&get(&ta.memory,0x2000becc,4,1)==0x20000000&&get(&ta.memory,0x2000bec8,4,0)==0x12345678);CHECK(ta.helpers.boundary_va==0x9408&&ta.helpers.boundary_address==0);
 if(i){CHECK(gh_dispatch(&ta.helpers,0x9432,0,&out)==GB_TRANSFER);CHECK(cr_count==1&&fallback_count==0);}}
}
static void ta_mmio_failure_does_not_fallback(void){gb_scalar out;unsigned i;++groups;
 for(i=0;i<2;i++){ta_fixture();stop_site=0x93be;stop_flow=i?GB_TRANSFER:GB_HALT;
 CHECK(gh_dispatch(&ta.helpers,0x9432,2,&out)==stop_flow);CHECK(cr_count==3&&fallback_count==0&&ta.receive.operations==0);
 CHECK(get(&ta.memory,0x2000becc,4,0)==PTR&&get(&ta.memory,PTR,2,0)==3000&&get(&ta.memory,0x2000bec2,1,0)==0);
 CHECK(ta.helpers.boundary_va==0x93be&&ta.helpers.boundary_address==0x40000400);CHECK(cr_log[2].operation==CR_MMIO_READ);
 }
}
int main(int argc,char**argv){FILE*f;if(argc!=2)return 2;f=fopen(argv[1],"rb");if(!f||fread(image,1,sizeof(image),f)!=sizeof(image)){if(f)fclose(f);return 2;}fclose(f);partial_pointer_is_stored_before_halt();gh_mmio_preserves_partial_bits();report_partial_and_transfer();ta_pure_primitive_mapping();ta_free_partial_scalar_and_stopping();ta_mmio_failure_does_not_fallback();printf("INDEPENDENT_ADAPTER_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;}
