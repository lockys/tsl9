#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "gatt_runtime.h"
#define GP UINT32_C(0x20004000)
#define BASE UINT32_C(0x20000000)
#define FULL UINT32_MAX
static unsigned checks,failures,groups;
#define CHECK(x) do{checks++;if(!(x)){failures++;printf("FAIL line %u: %s\n",(unsigned)__LINE__,#x);}}while(0)
typedef struct {
 uint8_t data[65536],mask[65536],scratch[84],scratch_known[84],dependency[8],dependency_known[8];
 uint8_t advertise,advertise_known;uint16_t mtu,mtu_known;
 gr_backend backend;gr_machine machine;const gr_gatt_binding *gatt;const br_role_binding *role;
 unsigned reads,writes,clock_calls,cccd,dispatch,registrations,role_calls,lifecycle,unexpected;
 int fresh_clock,alias_effect;da_flow cccd_flow,parameter_flow,registration_flow;
 const bt_source *expected_attribute,*expected_value;
 uint32_t expected_handle,expected_length,expected_offset;
} fixture;
static fixture f;
static void put(uint32_t a,uint32_t v,unsigned width){unsigned i;for(i=0;i<width;i++){f.data[a-BASE+i]=(uint8_t)(v>>(8*i));f.mask[a-BASE+i]=255;}}
static uint32_t get(uint32_t a,unsigned width){uint32_t v=0;unsigned i;for(i=0;i<width;i++)v|=(uint32_t)f.data[a-BASE+i]<<(8*i);return v;}
static da_flow rd(void*c,uint32_t a,unsigned w,uint32_t need,uint32_t site,da_scalar*out){fixture*p=(fixture*)c;unsigned i;(void)need;(void)site;p->reads++;if(a<BASE||a-BASE>65536u-w||w>4)return DA_HALT;out->value=out->known=0;for(i=0;i<w;i++){out->value|=(uint32_t)p->data[a-BASE+i]<<(8*i);out->known|=(uint32_t)p->mask[a-BASE+i]<<(8*i);}return DA_RETURNED;}
static da_flow wr(void*c,uint32_t a,uint32_t value,unsigned w,uint32_t known,uint32_t site){fixture*p=(fixture*)c;unsigned i;(void)site;p->writes++;if(a<BASE||w>4||a-BASE>65536u-w)return DA_HALT;for(i=0;i<w;i++){p->data[a-BASE+i]=(uint8_t)(value>>(8*i));p->mask[a-BASE+i]=(uint8_t)(known>>(8*i));}return DA_RETURNED;}
static da_flow core_call(void*c,da_kind kind,uint32_t target,uint32_t site,const da_scalar*args,unsigned n,da_scalar*out){fixture*p=(fixture*)c;(void)site;(void)args;CHECK(kind==DA_ROM&&target==124&&n==0);if(kind!=DA_ROM||target!=124){p->unexpected++;return DA_HALT;}p->clock_calls++;if(p->fresh_clock)put(GP+168,1000,4);out->value=1600;out->known=FULL;return DA_RETURNED;}
static da_flow generic_transport(void*c,const bt_request*r,bt_result*out){fixture*p=(fixture*)c;(void)r;(void)out;p->unexpected++;return DA_HALT;}
static da_flow generic_report(void*c,const rp_request*r,rp_result*out){fixture*p=(fixture*)c;(void)r;(void)out;p->unexpected++;return DA_HALT;}
static da_flow gatt_call(void*c,const gp_request*r,da_scalar*out){fixture*p=(fixture*)c;unsigned i;if(r->kind==GP_ROM&&r->target==324){
 p->cccd++;CHECK(r->callsite==0x8b6a&&r->argument_count==6);CHECK(r->arguments[0].value==p->expected_handle&&r->arguments[0].known==FULL);
 CHECK(r->arguments[3].value==p->expected_length&&r->arguments[3].known==FULL);CHECK(r->arguments[4].value==p->expected_offset&&r->arguments[4].known==FULL);CHECK(r->arguments[5].value==1&&r->arguments[5].known==FULL);
 CHECK(p->expected_attribute&&p->expected_value);
 if(p->expected_attribute&&p->expected_value){const bt_source*a=p->expected_attribute,*v=p->expected_value;
  CHECK(r->attribute.kind==a->kind&&r->attribute.address==a->address&&r->attribute.data==a->data&&r->attribute.known==a->known&&r->attribute.available==a->available);
  CHECK(r->payload.kind==v->kind&&r->payload.address==v->address&&r->payload.data==v->data&&r->payload.known==v->known&&r->payload.available==v->available);
  CHECK(r->arguments[1].known==(a->kind==BT_MAPPED?FULL:0)&&r->arguments[1].value==(a->kind==BT_MAPPED?a->address:0));CHECK(r->arguments[2].known==(v->kind==BT_MAPPED?FULL:0)&&r->arguments[2].value==(v->kind==BT_MAPPED?v->address:0));
  if(p->alias_effect){CHECK(r->payload.data==r->attribute.data+8);p->data[0xd108]=0x31;CHECK(r->payload.data[0]==0x31);}
 }
 for(i=0;i<6;i++)CHECK(i==1||i==2||r->arguments[i].known==FULL);
 out->value=0xa5;out->known=15;return p->cccd_flow;
 }if(r->kind==GP_NATIVE&&r->target==0x13e6a){p->dispatch++;out->value=0;out->known=0;return DA_HALT;}
 p->unexpected++;return DA_HALT;}
static da_flow registration(void*c,const gr_registration_request*r,const gr_gatt_binding*b,da_scalar*out){fixture*p=(fixture*)c;p->registrations++;
 CHECK(r->target==304&&r->callsite==0x8fa4&&r->argument_count==4);
 CHECK(r->arguments[0].value==GP&&r->arguments[0].known==FULL);CHECK(r->arguments[1].value==4&&r->arguments[1].known==FULL);CHECK(r->arguments[2].value==16&&r->arguments[2].known==FULL);CHECK(r->arguments[3].value==0&&r->arguments[3].known==0);
 CHECK(b==&p->machine.binding&&b->context==&p->machine&&b->original_table_va==0x19a94);CHECK(b->callbacks!=0);
 if(b->callbacks)CHECK(!b->callbacks->reserved0&&b->callbacks->write&&!b->callbacks->reserved2);
 p->gatt=b;out->value=0x19283746;out->known=FULL;return p->registration_flow;}
static da_flow role_start(void*c,const bt_request*r,const br_role_binding*b,bt_result*out){fixture*p=(fixture*)c;p->role_calls++;CHECK(r->target==420&&r->callsite==0x8a34);CHECK(r->arguments[2].known==0&&r->arguments[2].value==0);CHECK(b==&p->machine.role.binding&&b->original_table_va==0x19a78&&b->context==&p->machine.role);CHECK(b->callbacks!=0);if(b->callbacks)CHECK(b->callbacks->state_changed&&!b->callbacks->reserved&&b->callbacks->parameters_changed);p->role=b;out->scalar.value=0;out->scalar.known=0;out->memory_effects=0;return DA_RETURNED;}
static da_flow lifecycle(void*c,const bl_request*r,da_scalar*out){fixture*p=(fixture*)c;p->lifecycle++;CHECK(r->target==88&&r->callsite==0x87bc&&r->argument_count==3);CHECK(r->arguments[1].value==4&&r->arguments[2].value==4800);out->value=0x53;out->known=FULL;return p->parameter_flow;}
static void init(void){rp_storage a,b;bl_storage s;memset(&f,0,sizeof(f));memset(f.mask,255,sizeof(f.mask));f.cccd_flow=f.parameter_flow=f.registration_flow=DA_RETURNED;
 f.backend.role.runtime.core.context=&f;f.backend.role.runtime.core.read=rd;f.backend.role.runtime.core.write=wr;f.backend.role.runtime.core.call=core_call;f.backend.role.runtime.report_invoke=generic_report;f.backend.role.runtime.transport_invoke=generic_transport;f.backend.role.role_start=role_start;f.backend.role.lifecycle_invoke=lifecycle;f.backend.gatt_invoke=gatt_call;f.backend.register_attributes=registration;
 a.data=f.scratch;a.known=f.scratch_known;a.length=84;b.data=f.dependency;b.known=f.dependency_known;b.length=8;s.advertise=&f.advertise;s.advertise_known=&f.advertise_known;s.mtu=&f.mtu;s.mtu_known=&f.mtu_known;gr_init(&f.machine,&f.backend,a,b,s);
}
static bt_source source(uint8_t*p,uint8_t*m,uint32_t n){bt_source s;s.kind=BT_BORROWED;s.address=0;s.data=p;s.known=m;s.available=n;return s;}
static void attr_cccd(bt_source*a,bt_source*v){put(BASE+0xd100,2,1);put(BASE+0xd104,BASE+0xd000,4);put(BASE+0xd108,0,1);put(BASE+0xd000,0x2902,2);*a=source(f.data+0xd100,f.mask+0xd100,9);*v=source(0,0,0);f.expected_attribute=a;f.expected_value=v;f.expected_handle=0xabcdef07;f.expected_length=0x12345678;f.expected_offset=0x87654321;}
static da_flow write_cccd(const bt_source*a,const bt_source*v,da_scalar*out){return gr_write(&f.machine,f.expected_handle,a,v,f.expected_length,f.expected_offset,out);}
static int gatt_ready(void){CHECK(f.gatt&&f.gatt->callbacks&&f.gatt->callbacks->write);return f.gatt&&f.gatt->callbacks&&f.gatt->callbacks->write;}
static int role_ready(void){CHECK(f.role&&f.role->callbacks&&f.role->callbacks->parameters_changed);return f.role&&f.role->callbacks&&f.role->callbacks->parameters_changed;}
static void lazy_gates(void){bt_source a,v;da_scalar out={0,0};groups++;init();put(BASE+0xd108,0x20,1);a=source(f.data+0xd100,f.mask+0xd100,9);memset(f.mask+0xd100,0,8);v=source(0,0,0);CHECK(gr_write(&f.machine,FULL,&a,&v,FULL,FULL,&out)==DA_RETURNED);CHECK(out.value==8&&out.known==FULL);CHECK(f.reads==0&&f.writes==0&&f.clock_calls==0&&f.cccd==0&&f.dispatch==0);
 init();put(BASE+0xd100,3,1);a=source(f.data+0xd100,f.mask+0xd100,9);CHECK(gr_write(&f.machine,7,&a,&v,0x10000,9,&out)==DA_RETURNED);CHECK(out.value==0&&out.known==FULL);CHECK(!f.reads&&!f.writes&&!f.clock_calls&&!f.unexpected);
 init();attr_cccd(&a,&v);CHECK(write_cccd(&a,&v,&out)==DA_RETURNED);CHECK(out.value==0xa5&&out.known==15);CHECK(f.cccd==1&&!f.clock_calls&&!f.writes&&!f.unexpected);
}
static void aliases_and_mapped(void){bt_source a,v;da_scalar out={0,0};groups++;init();attr_cccd(&a,&v);v=source(f.data+0xd108,f.mask+0xd108,1);f.alias_effect=1;CHECK(write_cccd(&a,&v,&out)==DA_RETURNED);CHECK(f.cccd==1&&f.data[0xd108]==0x31&&!f.clock_calls&&!f.writes);
 init();attr_cccd(&a,&v);a.kind=BT_MAPPED;a.address=BASE+0xd100;a.data=0;a.known=0;a.available=0;v.kind=BT_MAPPED;v.address=BASE+0xe000;CHECK(write_cccd(&a,&v,&out)==DA_RETURNED);CHECK(f.cccd==1&&!f.clock_calls&&!f.writes&&!f.unexpected);
}
static void typed_registration(void){bt_source a,v;da_scalar out={0,0};unsigned before;groups++;init();CHECK(gr_register_attributes(&f.machine,&out)==DA_RETURNED);CHECK(out.value==0x19283746&&out.known==FULL);CHECK(f.registrations==1&&!f.reads&&!f.writes&&!f.unexpected);if(gatt_ready()){const gr_gatt_binding*saved=f.gatt;attr_cccd(&a,&v);CHECK(saved->callbacks->write(saved->context,f.expected_handle,&a,&v,f.expected_length,f.expected_offset,&out)==DA_RETURNED);CHECK(saved==f.gatt&&f.cccd==1);}
 init();f.registration_flow=DA_HALT;CHECK(gr_register_attributes(&f.machine,&out)==DA_HALT);CHECK(f.registrations==1&&!f.reads&&!f.writes&&!f.unexpected);before=f.registrations;f.backend.register_attributes=0;CHECK(gr_register_attributes(&f.machine,&out)==DA_HALT);CHECK(f.registrations==before);
}
static void shared_clock(void){bt_source a,v;da_scalar out={0,0};groups++;init();put(BASE+0xd100,2,1);put(BASE+0xd104,BASE+0xd000,4);put(BASE+0xd108,0,1);put(BASE+0xd10a,0x77,2);put(BASE+0xd000,0xabcd,2);put(BASE+0xd002,0xabcd,2);put(GP+36,BASE+0xd002,4);put(GP+42,0x77,2);put(GP+164,1,1);put(GP+168,0,4);f.fresh_clock=1;a=source(f.data+0xd100,f.mask+0xd100,12);v=source(0,0,0);CHECK(gr_write(&f.machine,0x76543210,&a,&v,0,0x900,&out)==DA_RETURNED);CHECK(f.clock_calls==1&&f.cccd==0&&f.dispatch==0&&!f.unexpected);CHECK(get(GP+168,4)==1000&&get(GP+164,1)==1);CHECK(out.value==0&&out.known==FULL);
}
static int capture_both(void){da_scalar out={0,0};CHECK(gr_register_attributes(&f.machine,&out)==DA_RETURNED);CHECK(gr_events(&f.machine,0xabcdef56,8,&out)==DA_RETURNED);CHECK(out.value==0&&out.known==FULL);return gatt_ready()&&role_ready();}
static void transfer_from_gatt(void){bt_source a,v;da_scalar out={0,0};unsigned r,w,l;groups++;init();if(!capture_both())return;attr_cccd(&a,&v);f.cccd_flow=DA_TRANSFER;CHECK(f.gatt->callbacks->write(f.gatt->context,f.expected_handle,&a,&v,f.expected_length,f.expected_offset,&out)==DA_TRANSFER);CHECK(f.machine.flow==DA_TRANSFER&&f.machine.gatt.flow==DA_TRANSFER&&f.machine.role.flow==DA_TRANSFER);r=f.reads;w=f.writes;l=f.lifecycle;CHECK(f.role->callbacks->parameters_changed(f.role->context,7,1,1,1,&out)==DA_TRANSFER);CHECK(f.reads==r&&f.writes==w&&f.lifecycle==l);CHECK(gr_register_attributes(&f.machine,&out)==DA_TRANSFER);CHECK(gr_events(&f.machine,1,8,&out)==DA_TRANSFER);CHECK(f.role_calls==1&&f.registrations==1&&!f.unexpected);}
static void transfer_from_role(void){bt_source a,v;da_scalar out={0,0};unsigned r,w,c;groups++;init();if(!capture_both())return;put(GP+158,7,2);put(GP+156,0x56,1);f.parameter_flow=DA_TRANSFER;CHECK(f.role->callbacks->parameters_changed(f.role->context,7,1,1,1,&out)==DA_TRANSFER);CHECK(f.lifecycle==1&&f.machine.role.flow==DA_TRANSFER);r=f.reads;w=f.writes;c=f.cccd;attr_cccd(&a,&v);CHECK(f.gatt->callbacks->write(f.gatt->context,f.expected_handle,&a,&v,f.expected_length,f.expected_offset,&out)==DA_TRANSFER);CHECK(f.machine.flow==DA_TRANSFER&&f.machine.gatt.flow==DA_TRANSFER&&f.machine.role.flow==DA_TRANSFER);CHECK(f.reads==r&&f.writes==w&&f.cccd==c&&!f.unexpected);CHECK(gr_write(&f.machine,1,&a,&v,0,0,&out)==DA_TRANSFER);}
int main(void){lazy_gates();aliases_and_mapped();typed_registration();shared_clock();transfer_from_gatt();transfer_from_role();printf("INDEPENDENT_GATT_BINDING_RESULT groups=%u checks=%u failures=%u\n",groups,checks,failures);return failures?1:0;}
