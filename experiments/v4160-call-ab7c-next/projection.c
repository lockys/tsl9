/* Finite RV32 projection; callbacks address synthetic bytes, not host RAM. */
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*read_byte)(void *, uint32_t);
typedef void (*write_byte)(void *, uint32_t, uint32_t);
typedef void (*event_fn)(void *, uint32_t, uint32_t, uint32_t, uint32_t);
static uint32_t load(void *c, read_byte rd, event_fn ev, uint32_t a, uint32_t n) {
    uint32_t v=0, i;
    for (i=0;i<n;i++) v |= (rd(c,a+i)&255u) << (8u*i);
    ev(c,0u,a,n,v); return v;
}
static void store(void *c, write_byte wr, event_fn ev, uint32_t a, uint32_t n, uint32_t v) {
    uint32_t i;
    for (i=0;i<n;i++) wr(c,a+i,(v>>(8u*i))&255u);
    ev(c,1u,a,n,n==1u ? v&255u : v);
}
/* stop[0]=PC, stop[1]=target, stop[2]=1 call / 2 ret */
#ifdef _WIN32
__declspec(dllexport)
#endif
void projection(uint32_t *r, void *c, read_byte rd, write_byte wr, event_fn ev, uint32_t *stop) {
    r[2] -= 16u; /* ab7c */
    store(c,wr,ev,r[2]+4u,4u,r[9]); /* ab7e */
    store(c,wr,ev,r[2]+12u,4u,r[1]); /* ab80 */
    store(c,wr,ev,r[2]+8u,4u,r[8]); /* ab82 */
    r[9]=0x2000bb84u; /* ab84 AUIPC */
    r[9]=load(c,rd,ev,r[9]+868u,1u); /* ab88 */
    if (r[9]==r[10]) { /* ab8c -> abc0 */
        r[10]=0u; /* abc0 */
        goto restore; /* abc2 */
    }
    r[8]=r[10]; /* ab90 */
    r[1]=0xab96u; /* ab92 JAL 8202 */
    r[10]=0x2000c202u; /* 8202 AUIPC */
    r[10]=load(c,rd,ev,r[10]-801u,1u); /* 8206 LBU */
    if ((r[1]&~1u)!=0xab96u) { stop[0]=r[1]&~1u; stop[1]=stop[0]; stop[2]=3u; return; } /* 820a ret */
    if (r[10]!=0u) { /* ab96 */
        r[10]=150u; /* ab98 */
        if (r[8]<r[9]) goto call; /* ab9c */
        if (r[9]<r[8]) { /* aba0 */
            r[10]=151u; /* aba4 */
            goto call;
        }
    }
    r[15]=0x2000bbacu; /* abac AUIPC */
    store(c,wr,ev,r[15]+828u,1u,r[8]); /* abb0 */
    r[10]=1u; /* abb4 */
restore:
    r[1]=load(c,rd,ev,r[2]+12u,4u); /* abb6 */
    r[8]=load(c,rd,ev,r[2]+8u,4u); /* abb8 */
    r[9]=load(c,rd,ev,r[2]+4u,4u); /* abba */
    r[2]+=16u; /* abbc */
    stop[0]=0xabbeu; stop[1]=r[1]&~1u; stop[2]=2u; return; /* abbe pre-ret */
call:
    stop[0]=0xaba8u; stop[1]=0x167a6u; stop[2]=1u; /* pre-JAL */
}
#ifdef __cplusplus
}
#endif
