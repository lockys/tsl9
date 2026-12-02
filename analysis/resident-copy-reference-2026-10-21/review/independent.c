#include "reference_copy.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define Q(x) do{++checks;if(!(x)){fprintf(stderr,"own line%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static bc_value w(uint32_t x){bc_value v;v.value=x;v.known=UINT32_MAX;return v;}
typedef struct{uint32_t a;bc_value v;} cell;
typedef struct{
 cell bytes[256];unsigned used,n,stop_pc,apply,ubcalls;bc_flow stop_flow;bc_value mmio;rp_request log[64];
} fixture;
static fixture f;static rp_model r;static ub_model u;
static cell *at(uint32_t a){unsigned i;for(i=0;i<f.used;i++)if(f.bytes[i].a==a)return &f.bytes[i];Q(f.used<256);f.bytes[f.used].a=a;f.bytes[f.used].v=w(0);return &f.bytes[f.used++];}
static void put(uint32_t a,bc_value v,unsigned width){unsigned i;for(i=0;i<width;i++){at(a+i)->v.value=(v.value>>(i*8))&255;at(a+i)->v.known=(v.known>>(i*8))&255;}}
static bc_value get(uint32_t a,unsigned width){unsigned i;bc_value v={0,0};for(i=0;i<width;i++){v.value|=at(a+i)->v.value<<(i*8);v.known|=at(a+i)->v.known<<(i*8);}return v;}
static bc_flow effect(void *ctx,const rp_request *q,bc_value *out){bc_flow flow=BC_RETURNED;(void)ctx;Q(f.n<64);f.log[f.n++]=*q;
 if(f.stop_pc==q->pc){flow=f.stop_flow;if(!f.apply)return flow;}
 if(q->kind==RP_READ32){Q(q->address.value==0x4002420c);*out=f.mmio;}
 else if(q->kind==RP_WRITE32){Q(q->address.value==0x4002420c);f.mmio=q->data;}
 else if(q->kind==RP_READ8){if(q->address.known!=UINT32_MAX)return BC_HALT;*out=get(q->address.value,1);}
 else if(q->kind==RP_WRITE8){if(q->address.known!=UINT32_MAX)return BC_HALT;put(q->address.value,q->data,1);}
 else Q(q->kind==RP_FENCE_I||q->kind==RP_RETURN);
 return flow;
}
static void setup(void){rp_backend b;unsigned i;memset(&f,0,sizeof f);f.mmio.value=0xdeadbeef;f.mmio.known=0x00ff00ff;b.context=&f;b.effect=effect;rp_init(&r,RP_DEC2023_133D3705,&b);for(i=0;i<12;i++)put(0x1ffff7e8+i,w(0xe8+i),1);}
static void guards(void){bc_value unknown={0,0};unsigned i;groups++;
 for(i=0;i<3;i++){setup();Q(rp_copy(&r,w(i==0?0:1),i==1?w(0):i==0?unknown:w(2),i==2?w(0):unknown,w(7))==BC_RETURNED);Q(f.n==5&&f.log[0].kind==RP_READ32&&f.log[1].data.value==0&&f.log[2].kind==RP_FENCE_I&&f.log[3].kind==RP_WRITE32&&f.log[4].kind==RP_RETURN);
  Q(f.mmio.value==0xdeadbeef&&f.mmio.known==0x00ff00ff&&r.index_set==(unsigned)(i==2));Q(r.result.value==(i==0?0u:1u)&&r.return_target.value==6);}
}
static void overlap(void){unsigned i;groups++;setup();for(i=0;i<5;i++)put(0x1000+i,w(i+2),1);Q(rp_copy(&r,w(0x1001),w(0x1000),w(4),w(4))==BC_RETURNED);for(i=0;i<5;i++)Q(get(0x1000+i,1).value==2);
 setup();for(i=0;i<5;i++)put(0x1000+i,w(i+2),1);Q(rp_copy(&r,w(0x1000),w(0x1001),w(4),w(4))==BC_RETURNED);for(i=0;i<4;i++)Q(get(0x1000+i,1).value==i+3);
}
static void stops(void){unsigned n;groups++;setup();put(0x1000,w(0x51),1);f.stop_pc=0x20000362;f.apply=1;f.stop_flow=BC_TRANSFER;
 Q(rp_copy(&r,w(0x2000),w(0x1000),w(2),w(4))==BC_TRANSFER);Q(get(0x2000,1).value==0x51&&r.index==1&&r.stores_returned==0&&f.mmio.value==0&&f.n==5);n=f.n;Q(rp_copy(&r,w(0),w(0),w(0),w(0))==BC_TRANSFER&&f.n==n);
 setup();r.budget=4;Q(rp_copy(&r,w(0x2000),w(0x1000),w(2),w(4))==BC_HALT);Q(f.n==4&&r.index==1&&r.stores_returned==0&&r.last_request.pc==0x20000362&&f.mmio.value==0);
 setup();f.stop_pc=0x2000033e;f.stop_flow=BC_HALT;Q(rp_copy(&r,w(0),w(0),w(0),w(0))==BC_HALT&&f.n==3&&f.mmio.value==0);
}
static void knowledge(void){bc_value unknown={0,0},n={1,1},byte={0xa,0xf};groups++;setup();Q(rp_copy(&r,unknown,w(0),w(0),w(0))==BC_HALT&&r.boundary==RP_CONDITION_UNKNOWN&&r.boundary_pc==0x20000342&&f.n==3&&f.mmio.value==0);
 setup();put(0x1000,byte,1);Q(rp_copy(&r,w(0x2000),w(0x1000),n,w(0))==BC_HALT);Q(r.boundary_pc==0x20000366&&r.stores_returned==1&&f.log[4].data.known==0xffffff0fu&&get(0x2000,1).known==15&&f.mmio.value==0);
}
static void long_and_wrap(void){groups++;setup();r.budget=7;Q(rp_copy(&r,w(0x1000),w(0x2000),w(65536),w(4))==BC_HALT);Q(f.n==7&&r.index==2&&r.stores_returned==2&&r.boundary_pc==0x20000358&&f.mmio.value==0);
 setup();put(UINT32_MAX,w(0x51),1);put(0,w(0x52),1);Q(rp_copy(&r,w(UINT32_MAX),w(UINT32_MAX),w(2),w(4))==BC_RETURNED);Q(f.log[5].address.value==0&&f.log[6].address.value==0&&f.log[6].index==2);Q(get(UINT32_MAX,1).value==0x51&&get(0,1).value==0x52);
}
static void returns(void){bc_value ra={0x3333,0xfffffffe};groups++;setup();Q(rp_copy(&r,w(0),w(0),w(0),ra)==BC_RETURNED);Q(f.log[4].raw_target.known==0xfffffffeu&&f.log[4].target.known==UINT32_MAX&&r.return_target.value==0x3332);
 setup();f.stop_pc=0x20000352;f.stop_flow=BC_HALT;Q(rp_copy(&r,w(0),w(0),w(0),w(0))==BC_HALT&&f.n==5&&f.mmio.value==0xdeadbeef);
 setup();f.stop_pc=0x2000034e;f.stop_flow=BC_TRANSFER;Q(rp_copy(&r,w(0),w(0),w(0),w(0))==BC_TRANSFER&&f.n==4&&f.mmio.value==0);
}
static bc_flow ub_effect(void *ctx,const ub_request *q,bc_value *out){(void)ctx;f.ubcalls++;if(q->kind==UB_RETURN)return BC_RETURNED;if(q->address.known!=UINT32_MAX)return BC_HALT;
 if(q->pc==0x1c52||q->pc==0x1c6e)*out=w(0x20000333);
 else if(q->kind==UB_WRITE32)put(q->address.value,q->data,4);
 else *out=get(q->address.value,q->kind==UB_READ8?1u:4u);return BC_RETURNED;
}
static bc_flow ub_copy(void *ctx,ub_model *caller,const ub_request *q,bc_value *out){(void)ctx;return rp_uid_copy(&r,caller,q,out);}
static void init_uid(void){ub_backend b;b.context=&f;b.effect=ub_effect;b.copy=ub_copy;ub_init(&u,&b);u.sp=w(0x2000);u.ra=w(0x2223);u.s0=w(0x11111111);u.s1=w(0x22222222);u.s2=w(0x33333333);}
static void uid_alias(void){groups++;setup();init_uid();Q(ub_build(&u,w(0x1ffc))==BC_RETURNED);Q(u.return_target.value==0xefeeedec&&u.sp.value==0x2000&&u.s0.value==0x11111111&&u.s1.value==0x22222222&&u.s2.value==0x33333333);
 Q(get(0x1ffc,4).value==0xefeeedec&&get(0x2004,1).value==0xe8&&get(0x2009,1).value==0xed);Q(r.return_target.value==0xefeeedec&&f.mmio.value==0xdeadbeef);
}
static void uid_partial_stop(void){groups++;setup();init_uid();f.stop_pc=0x20000362;f.stop_flow=BC_HALT;f.apply=1;Q(ub_build(&u,w(0x1ffc))==BC_HALT);Q(u.sp.value==0x1ff0&&u.ra.value==0x1c68&&u.s0.value==0x1ffff000&&u.s1.value==0x40000&&u.s2.value==0x1ffc);Q(get(0x1ffc,1).value==0xec&&f.mmio.value==0&&r.index==1&&r.stores_returned==0&&f.ubcalls==5);
}
static void bindings(void){bc_request q;bc_value out,unknown={0,0};ub_request uq;groups++;setup();memset(&q,0,sizeof q);q.kind=BC_INDIRECT_COPY;q.pc=0x225e;q.argc=3;q.raw_target.value=0x20000333;q.raw_target.known=0xfffffffe;q.target=w(0x20000332);q.args[0]=w(0);q.args[1]=q.args[2]=unknown;
 Q(rp_boot_copy(&r,&q,&out)==BC_RETURNED&&out.value==0&&f.log[4].raw_target.value==0x2260);setup();q.pc=0x225c;Q(rp_boot_copy(&r,&q,&out)==BC_HALT&&f.n==0&&r.boundary==RP_BINDING);
 setup();r.profile=RP_PHYSICAL_UNKNOWN;q.pc=0x225e;Q(rp_boot_copy(&r,&q,&out)==BC_HALT&&f.n==0);setup();init_uid();memset(&uq,0,sizeof uq);uq.kind=UB_COPY;uq.argc=3;uq.pc=0x1c66;uq.raw_target=w(0x20000332);uq.target=w(0x20000332);uq.continuation=w(0x9999);Q(rp_uid_copy(&r,&u,&uq,&out)==BC_HALT&&f.n==0);
}
int main(void){guards();overlap();stops();knowledge();long_and_wrap();returns();uid_alias();uid_partial_stop();bindings();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true}\n",groups,checks);return 0;}
