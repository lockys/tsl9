/* Readable C for original v4.1.60 functions 0x954E and 0x96A2 (image base 0x8000).
 * Offline structural description only.
 *
 * Two parameter-profile builders. Each allocates a buffer via 0x9410, stores it in the shared
 * profile pointer slot 0x2000BECC (the same slot used by 0x9508), fills a fixed table of
 * halfword constants, and tail-calls the post-init hook 0x93AA. They are alternative profiles
 * selected for different operating modes; a null allocation returns early.
 *
 *   0x9410(size) : allocator (buffer pointer or 0)
 *   0x93AA()     : post-init hook (tail)
 *
 *   0x954E(): p = alloc_9410(6); [0x2000BECC] = p; if (!p) return; fill 16 halfwords; tail 0x93AA.
 *   0x96A2(): p = alloc_9410(8); [0x2000BECC] = p; if (!p) return; fill 22 halfwords; tail 0x93AA.
 */
#include <stdint.h>

#define PROFILE_PTR (*(volatile uint32_t *)0x2000BECCu)

extern uint16_t *alloc_9410(uint32_t size);
extern void      hook_93aa(void);

/* halfword tables indexed by byte-offset/2 */
static const uint16_t TBL_954E[16] = {
    /*  0 */ 870, /*  2 */ 100, /*  4 */   0, /*  6 */ 730,
    /*  8 */ 100, /* 10 */   0, /* 12 */ 580, /* 14 */ 100,
    /* 16 */ 100, /* 18 */ 580, /* 20 */ 100, /* 22 */ 100,
    /* 24 */ 580, /* 26 */ 100, /* 28 */   0, /* 30 */   0,
};

static const uint16_t TBL_96A2[22] = {
    /*  0 */ 523, /*  2 */  50, /*  4 */   0, /*  6 */ 587,
    /*  8 */  50, /* 10 */   0, /* 12 */ 659, /* 14 */  50,
    /* 16 */   0, /* 18 */ 698, /* 20 */  50, /* 22 */   0,
    /* 24 */ 784, /* 26 */  50, /* 28 */   0, /* 30 */ 880,
    /* 32 */  50, /* 34 */   0, /* 36 */ 988, /* 38 */ 100,
    /* 40 */   0, /* 42 */   0,
};

void param_profile_954e(void) {
    uint16_t *p = alloc_9410(6);
    PROFILE_PTR = (uint32_t)p;
    if (!p) return;
    for (unsigned i = 0; i < 16; i++) p[i] = TBL_954E[i];
    hook_93aa();
}

void param_profile_96a2(void) {
    uint16_t *p = alloc_9410(8);
    PROFILE_PTR = (uint32_t)p;
    if (!p) return;
    for (unsigned i = 0; i < 22; i++) p[i] = TBL_96A2[i];
    hook_93aa();
}
