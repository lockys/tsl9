/* Readable C for original v4.1.60 0x10C36..0x10D9A (image base 0x8000): small helpers around a 3-entry slot table
 * (RAM 0x2000BFEC, 12-byte records with a 16-bit handle at +2) and a TLV scan. The three "provider" wrappers call
 * through the function table at 0x40000 (known slots: +76 copy, +104 free). Offline structural description only. */
#include <stdint.h>

typedef struct {                /* function table at RAM 0x40000, called indirectly */
    uint32_t (*p296)(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4); /* +296 get/alloc packet */
    void     (*copy)(void *dst, const void *src, uint32_t n);                          /* +76 */
    uint32_t (*p268)(uint32_t a0, void *buf, uint32_t n);                              /* +268 */
    void     (*p300)(void *buf, uint32_t n);                                           /* +300 */
    uint32_t (*p56)(void);                                                             /* +56 */
    void     (*p368)(uint32_t a0, uint32_t a1, uint32_t a2);                           /* +368 (tail) */
    void     (*p380)(uint32_t handle);                                                 /* +380 */
    void     (*free)(void *ptr);                                                       /* +104 */
} prov_t;

typedef struct { uint8_t data; uint8_t pad; uint16_t handle; uint8_t rest[8]; } slot_rec_t;   /* 12 bytes */

/* 0x10C36: store `val` into the record whose handle matches `key` (three records at 0x2000BFEC). */
void slot_store(slot_rec_t *slots, uint16_t key, uint8_t val) {
    uint32_t idx;
    if (slots[0].handle == key) idx = 0;
    else if (slots[1].handle == key) idx = 1;
    else if (slots[2].handle == key) idx = 2;
    else return;
    slots[idx].data = val;
}

/* 0x10D9A: index (0..2) of the first record whose handle == 0xFFFE (free marker), else 3. */
uint32_t slot_find_free(const slot_rec_t *slots) {
    if (slots[0].handle == 0xFFFE) return 0;
    if (slots[1].handle == 0xFFFE) return 1;
    if (slots[2].handle == 0xFFFE) return 2;
    return 3;
}

/* 0x10CE0: scan a TLV buffer for a record with tag `tag`. Each record is [len][tag][value x (len-1)] and records
 * advance by len+1 bytes. On a match write the value pointer and value length and return 0; otherwise return 1. */
typedef struct { uint8_t pad12[12]; uint8_t total; uint8_t pad[3]; uint8_t *buf; } tlv_obj_t;   /* +12 total, +16 buf */

uint32_t tlv_find(const tlv_obj_t *o, uint8_t tag, uint8_t **out_val, uint8_t *out_len) {
    uint8_t *buf = o->buf;
    uint8_t total = o->total;
    uint8_t off = 0;
    *out_val = 0;
    *out_len = 0;
    while (off < total) {
        uint8_t len = buf[off];
        if (len == 0) return 1;
        if ((int32_t)total < (int32_t)(off + len)) return 1;    /* record overruns the buffer */
        if (buf[off + 1] == tag) {
            *out_val = buf + off + 2;
            *out_len = (uint8_t)(len - 1);
            return 0;
        }
        off = (uint8_t)(off + len + 1u);
    }
    return 1;
}

/* 0x10C7A: build an 18-byte control buffer and push it through the provider calls (handle param in `h`). */
void conn_param_apply(const prov_t *pv, uint32_t h, uint16_t val) {
    uint16_t buf[9];            /* mirrors the 18-byte stack frame */
    uint32_t pkt;
    buf[1] = 1;
    buf[2] = val;
    buf[3] = 2;
    buf[6] = 0;
    pkt = pv->p296(h, 18, 2, 0, 0);
    if (!pkt) return;
    buf[4] = (uint16_t)pkt; buf[5] = (uint16_t)(pkt >> 16);      /* result stored at offset 8 */
    pv->copy((void *)pkt, &buf[1], 2);
    if (!pv->p268(h, &buf[2], 0 /* *0x2000BFD4 */)) return;
    pv->p300(&buf[2], 18);
}

/* 0x10D30: provider[368](cb, 0, random % 1000000). */
void schedule_jitter(const prov_t *pv, uint32_t unused, uint32_t cb) {
    uint32_t r = pv->p56();
    (void)unused;
    pv->p368(cb, 0, r % 1000000u);                              /* tail call */
}

/* 0x10D60: if the pointer at RAM 0x2000BFDC is set, notify its handle, free it and clear it. */
void conn_cleanup(const prov_t *pv, void **slot_ptr, const uint16_t *handle_field) {
    if (!*slot_ptr) return;
    pv->p380(*handle_field);                                    /* handle at offset 32 of the record */
    pv->free(*slot_ptr);
    *slot_ptr = 0;
}
