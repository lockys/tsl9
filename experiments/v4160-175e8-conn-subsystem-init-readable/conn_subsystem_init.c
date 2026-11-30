/* Readable C for original v4.1.60 0x175E8..0x17664 (image base 0x8000): the connection-subsystem init. It:
 *   1. zeroes the 268-byte state block at RAM 0x2000C7A0 (provider +72 fill);
 *   2. registers the flag dispatcher 0x17476 via provider +128, caching the returned id byte at [0x2000C7A0];
 *   3. zeroes a 32-byte local descriptor (provider +72), fills in a few fields, and registers it via provider +452:
 *        desc.half[0] = 0x2501; desc.word[8] = 0x8E89BED6; desc.word[12] = 0x555555;
 *        desc.word[16] = &0x174EE (parse handler); desc.byte[25] = 4;   (all other bytes 0)
 * The dispatcher (0x17476) and parse-handler (0x174EE) addresses are PC-relative. Offline structural description only. */
#include <stdint.h>

/* 32-byte descriptor registered via provider +452 */
typedef struct {
    uint16_t kind;        /* +0  = 0x2501 */
    uint8_t  pad2[6];     /* +2  zero */
    uint32_t uuid_lo;     /* +8  = 0x8E89BED6 */
    uint32_t uuid_hi;     /* +12 = 0x555555 */
    void    *parse_fn;    /* +16 = &0x174EE */
    uint32_t pad20;       /* +20 zero */
    uint8_t  pad24;       /* +24 zero */
    uint8_t  flags;       /* +25 = 4 */
    uint8_t  pad26[6];    /* +26 zero */
} conn_desc_t;

typedef struct {
    void (*prov72)(void *dst, int val, uint32_t n);   /* provider +72 (fill) */
    uint32_t (*prov128)(void *handler);               /* provider +128 (register) */
    void (*prov452)(const conn_desc_t *d);            /* provider +452 (register descriptor) */
    void *dispatch_17476;                             /* &0x17476 */
    void *parse_174ee;                                /* &0x174EE */
    uint8_t *state_c7a0;                              /* &[0x2000C7A0] state block */
} ci_env_t;

void conn_subsystem_init_175e8(const ci_env_t *e) {
    e->prov72(e->state_c7a0, 0, 268);
    *e->state_c7a0 = (uint8_t)e->prov128(e->dispatch_17476);

    conn_desc_t d;
    e->prov72(&d, 0, 32);
    d.kind = 0x2501;
    d.uuid_lo = 0x8E89BED6u;
    d.uuid_hi = 0x555555u;
    d.parse_fn = e->parse_174ee;
    d.flags = 4;
    e->prov452(&d);
}
