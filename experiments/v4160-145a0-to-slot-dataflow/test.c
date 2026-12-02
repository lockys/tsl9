#include "model.h"
#include <stdio.h>
#include <string.h>
static uint32_t state=0x9e3779b9u;
static uint32_t rnd(void) { state^=state<<13; state^=state>>17; state^=state<<5; return state; }
int main(void) {
    unsigned n,i; uint8_t f[60], expected[60]; struct result r;
    for(n=0;n<65536;n++) {
        uint32_t sp=rnd(), slot=rnd();
        if(n==0) { sp=0xfffffff0u; slot=0xffffffffu; }
        if(n==1) { sp=0; slot=0; }
        for(i=0;i<60;i++) f[i]=(uint8_t)rnd();
        memcpy(expected,f,60); memcpy(expected+52,expected+39,8);
        flow(f,sp,slot,&r);
        if(memcmp(f,expected,60) || r.a0!=(uint32_t)(sp+36u) || r.a1!=0x2000c1f4u || r.a2!=12u || r.ra!=0x145e6u || r.next_pc!=(slot & 0xfffffffeu)) {
            fputs("mismatch\n",stderr); return 1;
        }
    }
    puts("65536 cases passed"); return 0;
}
