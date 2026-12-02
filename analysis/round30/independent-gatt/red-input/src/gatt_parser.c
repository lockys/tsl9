#include "gatt_parser.h"
void gp_init(gp_machine*m,const gp_backend*io){m->io=io;m->flow=DA_RETURNED;m->boundary_va=m->boundary_address=m->needed_mask=m->reads=m->writes=m->calls=m->bytes=m->dispatches=0;}
da_flow gp_write(gp_machine*m,uint32_t h,const bt_source*a,const bt_source*v,uint32_t n,uint32_t fifth,da_scalar*out){(void)h;(void)a;(void)v;(void)n;(void)fifth;if(out){out->value=out->known=0;}m->flow=DA_HALT;return m->flow;}
