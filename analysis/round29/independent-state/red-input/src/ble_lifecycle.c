#include "ble_lifecycle.h"
/* Compilable API-only RED stub. */
void bl_init(bl_machine*m,const bl_backend*io,bl_storage s){m->io=io;m->storage.advertise=s.advertise;m->storage.advertise_known=s.advertise_known;m->storage.mtu=s.mtu;m->storage.mtu_known=s.mtu_known;m->flow=DA_RETURNED;m->boundary_va=m->boundary_address=m->needed_mask=m->calls=m->reads=m->writes=0;}
static da_flow stub(bl_machine*m,da_scalar*out){if(out){out->value=out->known=0;}m->flow=DA_HALT;return m->flow;}
da_flow bl_advertise(bl_machine*m,uint32_t v,da_scalar*out){(void)v;return stub(m,out);}
da_flow bl_registration(bl_machine*m,uint32_t h,uint32_t mode,da_scalar*out){(void)h;(void)mode;return stub(m,out);}
da_flow bl_state(bl_machine*m,uint32_t state,const bt_source*s,da_scalar*out){(void)state;(void)s;return stub(m,out);}
da_flow bl_parameters(bl_machine*m,uint32_t h,uint32_t interval,uint32_t latency,uint32_t timeout,da_scalar*out){(void)h;(void)interval;(void)latency;(void)timeout;return stub(m,out);}
