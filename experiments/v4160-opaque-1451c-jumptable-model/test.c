#include "model.h"
#include <stdio.h>
#include <string.h>
#include "original.h"
static int check(unsigned i, unsigned n, const uint8_t t[20]) {
    uint32_t r[32], before[32], word, expected, pc;
    unsigned j;
    for (j=0;j<32;j++) r[j]=0x9e3779b9u*(j+1u) ^ n;
    r[15]=i; memcpy(before,r,sizeof r);
    word=0; for (j=4;j>0;j--) word=word*256u+t[4u*i+j-1u];
    expected=(uint32_t)((uint64_t)word+UINT64_C(0x1a6a4));
    pc=continuation(r,t);
    for (j=0;j<32;j++) {
        uint32_t want=j==14?0x1a6a4u:j==15?expected:before[j];
        if (r[j]!=want) { fprintf(stderr,"register %u index %u sample %u\n",j,i,n); return 1; }
    }
    if(pc!=(expected & UINT32_C(0xfffffffe))) { fprintf(stderr,"pc index %u sample %u\n",i,n); return 1; }
    return 0;
}
int main(void) {
    static const uint32_t targets[5]={0x1452e,0x1453e,0x1454a,0x1473e,0x14748};
    unsigned i,n,j; uint8_t t[20];
    for(i=0;i<5;i++) {
        uint32_t r[32]={0}; r[15]=i;
        if(continuation(r,original)!=targets[i] || check(i,65536,original)) { fprintf(stderr,"original index %u\n",i); return 1; }
    }
    for(n=0;n<65536;n++) for(i=0;i<5;i++) {
        for(j=0;j<5;j++) {
            uint32_t v=(uint32_t)(n*0x9e3779b9u + j*0x10203041u + (n<<16));
            t[j*4]=(uint8_t)v; t[j*4+1]=(uint8_t)(v>>8); t[j*4+2]=(uint8_t)(v>>16); t[j*4+3]=(uint8_t)(v>>24);
        }
        if(check(i,n,t)) return 1;
    }
    puts("original and 327680 synthetic cases passed"); return 0;
}
