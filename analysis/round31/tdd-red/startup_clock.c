#include "startup_clock.h"
void sc_init(sc_machine*m,const sc_backend*io){m->io=io;m->flow=DA_RETURNED;m->boundary_va=m->boundary_address=m->needed_mask=m->reads=m->writes=m->hse_iterations=0;}
da_flow sc_run(sc_machine*m){m->flow=DA_HALT;return m->flow;}
