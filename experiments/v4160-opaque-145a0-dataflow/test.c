#include "model.h"
#include <stdio.h>
#include <string.h>
static uint32_t rng=0x6734ac19u;
static uint32_t next(void) { rng^=rng<<13; rng^=rng>>17; rng^=rng<<5; return rng; }
static int check(const uint8_t *input, uint32_t sp) {
    uint8_t frame[60], expected[60]; struct outcome r;
    uint32_t y=0; unsigned i;
    memcpy(frame,input,60); memcpy(expected,input,60);
    for(i=0;i<8;i++) expected[52+i]=input[39+i];
    for(i=0;i<4;i++) y+=(uint32_t)input[43+i]<<(8*i);
    pack_frame(frame,sp,&r);
    if(memcmp(frame,expected,60)||r.a0!=1||r.a1!=5||r.a2!=sp+36u||r.a4!=((uint32_t)input[46]<<24)||r.a5!=y) return 0;
    return 1;
}
int main(void) {
    uint8_t f[60]; unsigned i,j,k;
    for(i=0;i<65536;i++) { for(j=0;j<60;j++) f[j]=(uint8_t)next(); if(!check(f,next())) { fputs("mismatch\n",stderr); return 1; } }
    for(i=0;i<8;i++) for(j=0;j<256;j++) { for(k=0;k<60;k++) f[k]=(uint8_t)(k*37u+11u); f[39+i]=(uint8_t)j; if(!check(f,0xfffffff0u)) { fputs("mismatch\n",stderr); return 1; } }
    puts("67584 cases passed"); return 0;
}
