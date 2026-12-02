#include <stdint.h>
#include <stdio.h>
#include <string.h>
uint32_t model(uint32_t *, uint8_t *);

/* Data-flow formula for the same manual interpretation, not an ISA oracle. */
typedef struct { uint32_t r[32]; uint8_t m[57]; uint32_t pc; } expected_state;
static expected_state expected(const uint32_t *r, const uint8_t *source) {
    expected_state out;
    unsigned j;
    memcpy(out.r, r, sizeof out.r);
    memcpy(out.m, source, sizeof out.m);
    for (j=0; j<3; j++) {
        uint32_t lo=source[51+2*j], hi=source[52+2*j];
        uint32_t out16=lo | (hi * 256u);
        out.m[36+2*j]=(uint8_t)(out16 & 0xffu);
        out.m[37+2*j]=(uint8_t)((out16 & 0xff00u) / 256u);
    }
    out.r[11]=210u; out.r[12]=r[2]+36u; out.r[13]=8u;
    out.r[14]=source[55]; out.r[15]=source[55] | ((uint32_t)source[56] * 256u);
    out.pc=0x14736u;
    return out;
}
int main(void) {
    unsigned n, pair, i; uint8_t a[57]; uint32_t x[32], p; expected_state want;
    for (pair=0;pair<3;pair++) for(n=0;n<65536;n++) {
        for(i=0;i<57;i++) a[i]=(uint8_t)(i*37u+n*13u);
        a[51+2*pair]=(uint8_t)n; a[52+2*pair]=(uint8_t)(n>>8);
        for(i=0;i<32;i++) x[i]=0xdead0000u+i;
        x[0]=0; x[2]=(n&1u)?0xffffffc0u:0x20000000u;
        want=expected(x,a); /* Capture all expectations before model modifies inputs. */
        p=model(x,a);
        if(p!=want.pc || memcmp(x,want.r,sizeof x) || memcmp(a,want.m,sizeof a)) {
            fprintf(stderr,"failure pair=%u value=%u\n",pair,n); return 1;
        }
    }
    return 0;
}
