#include <stdint.h>
#include "model.h"
void flow(uint8_t frame[60], uint32_t sp, uint32_t slot, struct result *r) {
    unsigned i;
    for (i=0;i<4;i++) frame[52+i]=frame[39+i];
    for (i=0;i<4;i++) frame[56+i]=frame[43+i];
    r->a0=sp+36u;
    r->a1=0x2000c1f4u;
    r->a2=12u;
    r->ra=0x145e6u;
    r->next_pc=slot & ~1u;
}
