/* Readable C for original v4.1.60 0x10DCC..0x10EB2 (image base 0x8000): a scan over two record tables that decides
 * whether to emit a request through the provider table (0x40000), plus a small request builder. The record-structure
 * fields are named by offset; their meaning is not asserted. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p64)(const void *ptr, uint32_t zero, uint32_t n);      /* +64: returns 0 when the region looks free */
    void     (*p88)(uint32_t a0, uint32_t a1, uint32_t a2);           /* +88 (tail): emit request */
    uint32_t (*slot_find_free)(void);                                 /* 0x10D9A */
    void     (*send_13e98)(uint32_t a0, uint32_t a1, void *buf, uint32_t a3, uint32_t a4); /* 0x13E98 */
} cs_env_t;

typedef struct { uint16_t pad0; uint32_t key; } tbl1_rec_t;           /* 6 bytes, 42 entries at *(GP+88) */
#define TBL1_COUNT 42
#define TBL2_STRIDE 43
#define TBL2_COUNT 3

static uint32_t u32be_pair(const uint8_t *p) {    /* the field at +2 is read as two 16-bit halves recombined */
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* 0x10DCC: clear the 0x2000BFE1 flag, then emit a request unless the tables say a new connection slot is needed and
 * available. `busy` is RAM 0x2000BFE0, `handle` is RAM 0x2000BFD4. */
void conn_scan(const cs_env_t *e, uint8_t *flag_bfe1, uint8_t busy, const uint8_t *tbl1, const uint8_t *tbl2,
               uint8_t handle) {
    int table_nonzero = 0;
    *flag_bfe1 = 0;

    if (!busy) {
        for (int i = 0; i < TBL1_COUNT; i++) {
            if (u32be_pair(tbl1 + 6 * i + 2)) { table_nonzero = 1; break; }
        }
        if (!table_nonzero) {
            /* every table-1 entry is idle: try to claim a free connection slot and a free table-2 record */
            if (e->slot_find_free() > 2) return;               /* no free slot */
            for (int j = 0; j < TBL2_COUNT; j++) {
                if (e->p64(tbl2 + TBL2_STRIDE * j + 3, 0, 6) == 0) {
                    e->p88(handle, 2, 16);                     /* found a free record -> emit */
                    return;
                }
            }
            return;                                            /* no free record */
        }
    }
    e->p88(handle, 2, 16);                                     /* busy or an active table-1 entry -> emit */
}

/* 0x10E82: build a 6-field request carrying `tag`, clear RAM 0x2000BE88, and send via 0x13E98. */
void conn_request(const cs_env_t *e, uint8_t tag, uint16_t dest, uint8_t *clear_be88) {
    uint8_t buf[4];
    buf[0] = 6; buf[1] = 0;     /* 16-bit length field = 6 */
    buf[2] = tag;               /* original a0 stored at buf+2 */
    *clear_be88 = 0;
    e->send_13e98(dest, 240, buf, 3, 6);
}
