#include "gatt_runtime.h"
void gr_init(gr_machine*m,const gr_backend*io,rp_storage a,rp_storage b,bl_storage c){(void)a;(void)b;(void)c;m->io=io;m->flow=DA_RETURNED;m->binding.callbacks=0;m->binding.context=0;m->binding.original_table_va=0;}
da_flow gr_write(gr_machine*m,uint32_t h,const bt_source*a,const bt_source*v,uint32_t n,uint32_t f,da_scalar*out){(void)h;(void)a;(void)v;(void)n;(void)f;(void)out;return m->flow=DA_HALT;}
da_flow gr_register_attributes(gr_machine*m,da_scalar*out){(void)out;return m->flow=DA_HALT;}
da_flow gr_run_pair(gr_machine*m,uint32_t e,uint32_t a,uint32_t b,da_scalar*out){(void)e;(void)a;(void)b;(void)out;return m->flow=DA_HALT;}
da_flow gr_events(gr_machine*m,uint32_t a,uint32_t b,da_scalar*out){(void)a;(void)b;(void)out;return m->flow=DA_HALT;}
da_flow gr_build(gr_machine*m,uint32_t a,uint32_t b,const bt_source*s,uint32_t n,da_scalar*out){(void)a;(void)b;(void)s;(void)n;(void)out;return m->flow=DA_HALT;}
da_flow gr_state(gr_machine*m,uint32_t a,const bt_source*s,da_scalar*out){(void)a;(void)s;(void)out;return m->flow=DA_HALT;}
da_flow gr_parameters(gr_machine*m,uint32_t a,uint32_t b,uint32_t c,uint32_t d,da_scalar*out){(void)a;(void)b;(void)c;(void)d;(void)out;return m->flow=DA_HALT;}
da_flow gr_registration(gr_machine*m,uint32_t a,uint32_t b,da_scalar*out){(void)a;(void)b;(void)out;return m->flow=DA_HALT;}
