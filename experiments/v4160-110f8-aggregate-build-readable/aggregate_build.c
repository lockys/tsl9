/* Readable C for original v4.1.60 0x110F8..0x11266 (image base 0x8000): build a 136-byte aggregate from the 3x43 table
 * at *(GP+92) and the 3x12 slot table at RAM 0x2000BFEC, patch two bytes of each of its three 43-byte records from the
 * matching slot, send it via 0x13E98 and free it. Plus the small wrapper at 0x11252. Fields named by offset; their
 * meaning is not asserted. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*alloc)(uint32_t n);                               /* +112 */
    void     (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: nonzero when the 6 bytes match */
    uint32_t (*p384)(uint16_t handle);                           /* +384 */
    void     (*p244)(uint16_t handle, void *buf, uint8_t hb);    /* +244 */
    void     (*free)(void *ptr);                                 /* +104 */
    void     (*p80)(uint8_t hb, uint32_t a1);                    /* +80 (tail) */
    void     (*send_13e98)(uint16_t dest, uint32_t a1, void *buf, uint32_t a3); /* 0x13E98 */
} ab_env_t;

typedef struct { uint8_t b0; uint8_t b1; uint16_t handle; uint8_t f4[6]; uint8_t counter; uint8_t b11; } slot_t;

enum { TBL_STRIDE = 43, TBL_COUNT = 3, FREE_HANDLE = 0xFFFE };

/* 0x110F8: `hb` is the byte RAM 0x2000BFD4, `src_byte` RAM 0x2000BFD8, `dest` RAM 0x2000BFDA. */
void aggregate_build(const ab_env_t *e, const slot_t *slots, const uint8_t *tbl, uint8_t hb, uint8_t src_byte,
                     uint16_t dest) {
    uint8_t *buf = (uint8_t *)e->alloc(136);
    if (!buf) return;

    buf[0] = 4;
    buf[1] = src_byte;
    buf[2] = 3;
    e->copy(buf + 3, tbl, 133);

    for (int k = 0; k < TBL_COUNT; k++) {
        uint8_t *rec = buf + TBL_STRIDE * k;
        rec[3] = 0x80;
        rec[4] = 0;
        for (int s = 0; s < TBL_COUNT; s++) {
            const slot_t *slot = &slots[s];
            if (slot->handle == FREE_HANDLE) continue;
            if (!e->p60(rec + 6, slot->f4, 6)) continue;
            if (e->p384(slot->handle) == 0) rec[3] = slot->b0;
            if (slot->counter > 9) {
                uint16_t tmp = tbl[TBL_STRIDE * k + 1];
                e->p244(slot->handle, &tmp, hb);
                rec[4] = slot->b1;
            }
            break;                      /* first matching slot only */
        }
    }

    e->send_13e98(dest, 240, buf, 136);
    e->free(buf);                       /* tail-ish */
}

/* 0x11252: tail call provider +80 with the byte at RAM 0x2000BFD4. */
void wrapper_11252(const ab_env_t *e, uint8_t hb) { e->p80(hb, 4); }
