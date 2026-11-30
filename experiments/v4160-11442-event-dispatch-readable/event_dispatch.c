/* Readable C for original v4.1.60 0x11442..0x11544 (image base 0x8000): a bit-priority dispatcher and a store-and-scan
 * helper, both feeding the connection-table scan at 0x11356. RAM state bytes named by address. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void     (*table_scan)(uint32_t mode);                       /* 0x11356 */
    void     (*p13cdc)(void *ptr, uint32_t n);                   /* 0x13CDC */
    void     (*p88)(uint32_t a0, uint32_t a1, uint32_t a2);      /* +88 */
} ev_env_t;

typedef struct {            /* RAM 0x2000BFC8.. (addresses referenced below) */
    uint8_t  hb;            /* 0x2000BFC8 */
    uint8_t  bfc9;          /* 0x2000BFC9 */
    uint8_t  pad[2];
    uint32_t bfcc;          /* 0x2000BFCC */
    uint16_t bfd0;          /* 0x2000BFD0 */
    uint8_t  bfd2;          /* 0x2000BFD2 */
    uint8_t  bfd3;          /* 0x2000BFD3 */
} ev_state_t;

#define BFCC_REGION 0x2000BFCCu   /* pointer passed to 0x13CDC in two of the branches */

/* 0x11442: act on the highest-priority set bit of `bits` (2 > 1 > 16 > 8 > 4). Returns `bits` with that bit cleared
 * (or 0 if none of those bits are set). `a0` is forwarded only by the bit-8 branch. */
uint32_t event_dispatch(const ev_env_t *e, ev_state_t *s, uint32_t a0, uint32_t bits) {
    if (bits & 2) {
        e->table_scan(1);
        s->bfd3 = 0;
        return bits ^ 2u;
    }
    if (bits & 1) {
        e->table_scan(0);
        return bits ^ 1u;
    }
    if (bits & 16) {
        e->p13cdc((void *)BFCC_REGION, 7);
        return bits ^ 16u;
    }
    if (bits & 8) {
        e->p13cdc((void *)BFCC_REGION, 6);
        e->p88(a0, 4, 2);
        return bits ^ 8u;
    }
    if (bits & 4) {
        s->bfc9 = 0;
        s->bfd3 = 0;
        return bits ^ 4u;
    }
    return 0;
}

/* 0x114E2: when `a0` is non-zero, latch (a0, a1, a2) into the staging area and set the flag; either way run the
 * mode-0 scan and emit a request through +88. */
void event_store(const ev_env_t *e, ev_state_t *s, uint32_t a0, uint16_t a1, uint8_t a2) {
    if (a0) {
        s->bfd3 = 1;
        s->bfcc = a0;
        s->bfd0 = a1;
        s->bfd2 = a2;
        e->table_scan(0);
    }
    e->p88(s->hb, 2, 480);                               /* tail call */
}
