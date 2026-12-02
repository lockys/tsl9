#include "model.h"
#include <stdio.h>
#include <string.h>
static uint32_t state=0x6734ac19u;
static uint32_t next(void) { state^=state<<13; state^=state>>17; state^=state<<5; return state; }
static int check(const uint8_t *input, uint32_t sp) {
#ifdef __cplusplus
    alignas(uint32_t) uint8_t frame[60];
#else
    _Alignas(uint32_t) uint8_t frame[60];
#endif
    uint8_t expected[60]; struct outcome r; uint32_t y=0;
    memcpy(frame,input,60); memcpy(expected,input,60);
    for(unsigned i=0;i<8;i++) expected[52+i]=input[39+i];
    for(unsigned i=0;i<4;i++) y|=(uint32_t)input[43+i]<<(8*i);
    pack_frame(frame,sp,&r);
    for (unsigned i=0;i<60;i++) if (frame[i]!=expected[i]) { fprintf(stderr,"frame mismatch at %u\n",i); return 0; }
    return r.a0==1 && r.a1==5 && r.a2==sp+36u && r.a4==((uint32_t)input[46]<<24) && r.a5==y;
}
int main(void) {
    uint8_t f[60];
    for(unsigned i=0;i<65536;i++) { for(unsigned j=0;j<60;j++) f[j]=(uint8_t)next(); if(!check(f,next())) return 1; }
    for(unsigned i=0;i<8;i++) for(unsigned j=0;j<256;j++) { for(unsigned k=0;k<60;k++) f[k]=(uint8_t)(k*37u+11u); f[39+i]=(uint8_t)j; if(!check(f,0xfffffff0u)) return 1; }
    puts("67584 cases passed"); return 0;
}
