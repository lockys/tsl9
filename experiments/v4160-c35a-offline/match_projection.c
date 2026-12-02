/* Synthetic RV32 projection of 90cc..910e; no firmware code is executed. */
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
/* mem reports an attempted access, atomically performs successful writes, and
   returns nonzero on fault. provider returns 0 for non-return, 1 for return;
   next_pc is explicit even for a wrong return. step records executed PCs. */
typedef int (*match_mem)(void *, uint32_t, uint32_t, unsigned, int, uint32_t *);
typedef int (*match_provider)(void *, uint32_t, uint32_t *, uint32_t *);
typedef void (*match_step)(void *, uint32_t);

typedef struct {
    uint32_t r[32];
    uint32_t pc;
    void *context;
    match_mem mem;
    match_provider provider;
    match_step step;
} match_state;

#define STEP(p) do { s->pc=(p); if (s->step) s->step(s->context,(p)); } while (0)
#define READ(p,a,n,d) do { uint32_t v=0; STEP(p); if (s->mem(s->context,(p),(a),(n),0,&v)) return 1; (d)=v; } while (0)
#define ZERO(p,a) do { uint32_t v=0; STEP(p); if (s->mem(s->context,(p),(a),4,1,&v)) return 1; } while (0)

/* return 0: boundary, 1: memory fault, 2: provider did not return,
   3: provider returned to another PC.  r0 is hardwired at entry. */
int match_projection(match_state *s) {
    uint32_t *r=s->r, next;
    int returned;
    r[0]=0;
    STEP(0x90cc); r[15]=12;
    STEP(0x90ce); r[15]=r[8]*r[15];
    STEP(0x90d2); r[15]+=r[9];
    READ(0x90d4,r[15]+8,4,r[10]);
    STEP(0x90d6);
    if (r[10]) {
        STEP(0x90d8); r[15]=0x40000;
        READ(0x90dc,r[15]+104,4,r[15]);
        STEP(0x90de); next=r[15]&~(uint32_t)1; r[1]=0x90e0;
        s->pc=next;
        returned=s->provider(s->context,next,r,&next);
        r[0]=0; s->pc=next;
        if (!returned) return 2;
        if (next!=0x90e0) return 3;
    }
    STEP(0x90e0); r[15]=12;
    STEP(0x90e2); r[15]=r[8]*r[15];
    STEP(0x90e6); r[11]=1;
    STEP(0x90e8); r[11]<<=(r[8]&31);
    READ(0x90ec,r[2]+8,4,r[8]);
    READ(0x90ee,r[2]+12,4,r[1]);
    STEP(0x90f0); r[11]<<=16;
    READ(0x90f2,r[3]+166,1,r[10]);
    STEP(0x90f6); r[11]>>=16;
    STEP(0x90f8); r[9]+=r[15];
    STEP(0x90fa); r[15]=0x40000;
    ZERO(0x90fe,r[9]+4);
    ZERO(0x9102,r[9]+8);
    READ(0x9106,r[15]+92,4,r[6]);
    READ(0x910a,r[2]+4,4,r[9]);
    STEP(0x910c); r[2]+=16;
    s->pc=0x910e;
    return 0;
}
#ifdef __cplusplus
}
#endif
