/* Readable C for original v4.1.60 functions 0x95BC, 0x960E and 0x973C (image base 0x8000).
 * Offline structural description only.
 *
 * Three more parameter-profile builders in the same family as 0x9508/0x954E/0x96A2: each
 * allocates a buffer via 0x9410, stores it in the shared profile pointer slot 0x2000BECC,
 * fills a fixed halfword table, and tail-calls the post-init hook 0x93AA. Null allocation
 * returns early.
 *
 *   0x95BC(): p = alloc_9410(4); [0x2000BECC] = p; if (!p) return; fill 10 halfwords; tail 0x93AA.
 *   0x960E(): p = alloc_9410(3); [0x2000BECC] = p; if (!p) return; fill  7 halfwords; tail 0x93AA.
 *   0x973C(): p = alloc_9410(4); [0x2000BECC] = p; if (!p) return; fill 10 halfwords; tail 0x93AA.
 */
#include <stdint.h>

#define PROFILE_PTR (*(volatile uint32_t *)0x2000BECCu)

extern uint16_t *alloc_9410(uint32_t size);
extern void      hook_93aa(void);

static const uint16_t TBL_95BC[10] = {
    /* 0 */ 870, /* 2 */ 110, /* 4 */ 0, /* 6 */ 980, /* 8 */ 110,
    /* 10 */ 0, /* 12 */ 870, /* 14 */ 110, /* 16 */ 0, /* 18 */ 0,
};
static const uint16_t TBL_960E[7] = {
    /* 0 */ 1165, /* 2 */ 130, /* 4 */ 0, /* 6 */ 1465, /* 8 */ 150, /* 10 */ 0, /* 12 */ 0,
};
static const uint16_t TBL_973C[10] = {
    /* 0 */ 1165, /* 2 */ 450, /* 4 */ 255, /* 6 */ 1165, /* 8 */ 255,
    /* 10 */ 150, /* 12 */ 1165, /* 14 */ 255, /* 16 */ 0, /* 18 */ 0,
};

static void build(uint16_t *p, const uint16_t *tbl, unsigned n) {
    PROFILE_PTR = (uint32_t)p;
    if (!p) return;
    for (unsigned i = 0; i < n; i++) p[i] = tbl[i];
    hook_93aa();
}

void param_profile_95bc(void) { build(alloc_9410(4), TBL_95BC, 10); }
void param_profile_960e(void) { build(alloc_9410(3), TBL_960E, 7); }
void param_profile_973c(void) { build(alloc_9410(4), TBL_973C, 10); }
