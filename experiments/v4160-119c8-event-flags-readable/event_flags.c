/* Readable C for original v4.1.60 0x119C8 (image base 0x8000), the a1-sign-non-negative entry path: a bit-priority
 * flag dispatcher. (The sign-negative path of the same function is a large packet parser left to later batches.)
 * It acts on the highest-priority set bit of `flags` (2 > 4 > 8 > 16 > 1) and returns `flags` with that bit cleared,
 * or 0 if none of those bits are set. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p436)(uint32_t a0, uint32_t a1, uint32_t a2);  /* +436 */
    void     (*p88)(uint32_t a0, uint32_t a1, uint32_t a2);   /* +88 */
    void     (*p92)(uint32_t a0, uint32_t a1);                /* +92 */
    void     (*p412)(uint32_t a0, uint32_t a1);               /* +412 */
    void     (*p444)(uint32_t a0, uint32_t a1, uint8_t a2, void *a3); /* +444 */
    void     (*p380)(uint32_t handle);                        /* +380 */
    void     (*p432)(uint32_t a0, const void *s1, const void *s2);    /* +432 */
    void     (*conn_cleanup)(void);                           /* 0x10D60 */
    void     (*conn_request)(uint32_t a0);                    /* 0x10E82 */
    void     (*timer_start)(uint32_t cb, uint32_t rep, uint32_t iv, uint32_t arg); /* 0x9124 */
    void     (*table_scan)(void);                             /* 0x10DCC */
} ef_env_t;

#define BFE2 0x2000BFE2u
#define BFE3 0x2000BFE3u
#define ROM_S1 0x1A668u
#define ROM_S2 0x1A674u
enum { RETRACK_CB = 0x9508 };

/* `a0` is the original first argument; `cur` = *(0x2000BFDC); `flag_bfe1` = 0x2000BFE1; `bfe2` = *(0x2000BFE2). */
uint32_t conn_event_flags(const ef_env_t *e, uint32_t a0, uint32_t flags, uint32_t cur, uint8_t flag_bfe1,
                          uint8_t bfe2, uint8_t *flag_bfe0) {
    if (flags & 2) {
        if (e->p436(3, 1, 0)) e->p88(a0, 2, 1600);
        else                  e->p92(a0, 2);
        return flags ^ 2u;
    }
    if (flags & 4) {
        e->p412(a0, flags);
        return flags ^ 4u;
    }
    if (flags & 8) {
        if (flag_bfe1) e->p444(1, 0, bfe2, (void *)BFE3);
        return flags ^ 8u;
    }
    if (flags & 16) {
        e->p380(0xFFFF);
        if (cur) {
            e->conn_cleanup();
            e->conn_request(3);
            e->timer_start(RETRACK_CB, 0, 100, 0);
        }
        *flag_bfe0 = 0;
        e->table_scan();
        return flags ^ 16u;
    }
    if (flags & 1) {
        e->p432(a0, (const void *)ROM_S1, (const void *)ROM_S2);
        return flags ^ 1u;
    }
    return 0;
}
