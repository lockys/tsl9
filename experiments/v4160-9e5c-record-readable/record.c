/* Readable C for original v4.1.60 0x9E5C..0xA054 (image base 0x8000): the persistent 8-byte device record, a watchdog
 * setup, and small flag/timer helpers. Offline structural description only.
 *
 * The record lives at flash 0x08077B00 (first 8 bytes of a 256-byte block that is rewritten whole): byte 1 = 16 (format),
 * u16 at bytes 2..3 = tag, byte 4 = status. Writes go through flash_write256 (0x9C0A). */
#include <stdint.h>

#define RECORD_ADDR 0x08077B00u

typedef struct {
    void     (*copy)(void *dst, const void *src, uint32_t n);             /* *(0x4004C) */
    void     (*flash_write256)(uint32_t addr, const uint8_t *src);        /* 0x9C0A */
    void     (*tag_check)(void);                                          /* 0x937E: recompute GP+167 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
    void     (*r17320)(void);                                             /* tail target of 0x9FB2 */
    uint32_t (*cond_8202)(void);                                          /* 0x8202: byte flag */
    void     (*park)(uint32_t a);                                         /* 0x99E8 */
} rec_env_t;

typedef struct { uint8_t b[8]; } record_t;

/* 0x9E5C: write the 8-byte record (the rest of the 256-byte block is unspecified stack data). */
void record_write(const rec_env_t *e, const record_t *r) {
    uint8_t block[256];
    e->copy(block, r, 8);
    e->flash_write256(RECORD_ADDR, block);
}

/* 0x9E84: read the 8 bytes (returned as two words). */
record_t record_read(const rec_env_t *e, const uint8_t *flash) {
    record_t r; e->copy(&r, flash, 8); return r;
}

/* 0x9EA6: set status byte 4 to `v`, up to 5 read/verify/write attempts; 0 on success, 1 if still different. */
uint32_t record_set_status(const rec_env_t *e, const uint8_t *flash_live, uint8_t v) {
    for (int tries = 5; tries; ) {
        record_t r = record_read(e, flash_live);
        if (r.b[4] == v) return 0;
        tries--;
        r.b[4] = v;
        record_write(e, &r);
    }
    return 1;
}

/* 0x9EE0: record_set_status(1) then park(0). */
/* 0x9EF0: store `tag` into bytes 2..3 and refresh the tag-check flag. */
void record_set_tag(const rec_env_t *e, const uint8_t *flash_live, uint16_t tag) {
    record_t r = record_read(e, flash_live);
    r.b[2] = (uint8_t)tag; r.b[3] = (uint8_t)(tag >> 8);
    record_write(e, &r);
    e->tag_check();
}

/* 0x9F12: clear the session flag (GP+169) and normalise the record: byte 1 = 16, byte 4 = 0 (rewritten only if needed). */
void record_normalise(const rec_env_t *e, const uint8_t *flash_live, uint8_t *session) {
    *session = 0;
    record_t r = record_read(e, flash_live);
    if (r.b[1] != 16 || r.b[4] != 0) { r.b[1] = 16; r.b[4] = 0; record_write(e, &r); }
    e->tag_check();
}

/* 0x9F4C: independent-watchdog style sequence on 0x40003000: key 0x5555, prescaler 3, reload 1500, reload key 0xAAAA, start 0xCCCC. */
void watchdog_start(volatile uint32_t *w) {
    w[0] = 0x5555u; w[1] = 3u; w[2] = 1500u; w[0] = 0xAAAAu; w[0] = 0xCCCCu;
}

/* ---- small flag/timer helpers (GP-relative bytes: 172 = out_flag, 173 = hold, 174 = pending) ---- */
typedef struct { uint8_t out_flag, hold, pending; uint8_t cfg8_bit4; uint8_t b354; } flags_t;

void clear_175(uint8_t *gp175) { *gp175 = 0; }                                       /* 0x9F74 */

void flag_update(const rec_env_t *e, flags_t *f) {                                    /* 0x9F7A */
    if (!f->cfg8_bit4) { f->out_flag = 0; return; }
    f->out_flag = (uint8_t)((e->cond_8202() ? (f->b354 ^ 1u) : 0u) & 1u);
}
void pending_flush(const rec_env_t *e, flags_t *f) {                                  /* 0x9FB2 */
    if (f->pending) { f->pending = 0; e->r17320(); }
}
uint8_t flag_get(const flags_t *f) { return f->out_flag; }                            /* 0x9FC2 */
void flag_reset_arm(const rec_env_t *e, flags_t *f) {                                 /* 0x9FC8 */
    f->out_flag = 0;
    if (!f->cfg8_bit4) return;
    if (e->cond_8202() && f->b354 == 0) e->timer_start(0x9F7Au, 0, 10000u, 0);
}
void hold_step(const rec_env_t *e, flags_t *f, uint32_t level) {                      /* 0xA00C */
    if (level > 24u) { if (!f->hold) flag_reset_arm(e, f); }
    else if (f->hold) f->hold--;
}
void hold_rearm(const rec_env_t *e, flags_t *f) { f->hold = 25; flag_update(e, f); }  /* 0xA024 */
void pending_arm(const rec_env_t *e, flags_t *f) {                                    /* 0xA02E */
    f->pending = 1;
    e->timer_start(0x9FB2u, 0, 5000u, 0);
}
void pending_retry(const rec_env_t *e, flags_t *f) { if (f->pending) pending_arm(e, f); }  /* 0xA04A */
