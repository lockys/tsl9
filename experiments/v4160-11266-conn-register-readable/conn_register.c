/* Readable C for original v4.1.60 0x11266..0x11356 (image base 0x8000): register an incoming 6-byte key unless it is
 * already known. Checks the current record at RAM 0x2000BFDC, then the 3x12 slot table at RAM 0x2000BFEC, then the
 * 3x43 table at *(GP+92). On a fresh key it records it in the staging area at RAM 0x2000BFE0.. and pings the wrapper
 * (0x11252). Fields named by offset; their meaning is not asserted. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: nonzero when the 6 bytes match */
    void     (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    uint32_t (*slot_find_free)(void);                            /* 0x10D9A */
    void     (*wrapper_11252)(void);                             /* 0x11252 */
} cr_env_t;

typedef struct { uint16_t pad0; uint16_t handle; uint8_t key[6]; uint8_t rest[2]; } slot_t;    /* 12 bytes */

typedef struct { uint8_t pad0; uint8_t tag; uint8_t dst; uint8_t key[6]; } stage_t;            /* RAM 0x2000BFE0 */

enum { SLOT_COUNT = 3, TBL_STRIDE = 43, TBL_COUNT = 3, FREE_HANDLE = 0xFFFE };

static void do_register(const cr_env_t *e, stage_t *stage, uint8_t tag, const uint8_t *key) {
    stage->tag = 1;             /* 0x2000BFE1 = 1 */
    stage->dst = tag;           /* 0x2000BFE2 = arg */
    e->copy(stage->key, key, 6);/* 0x2000BFE3.. */
    stage->pad0 = 0;            /* 0x2000BFE0 = 0 */
    e->wrapper_11252();         /* tail call */
}

/* 0x11266: `cur` is *(0x2000BFDC) or NULL. `tag` = arg0, `key` = arg1. */
void conn_register(const cr_env_t *e, uint8_t *cur, const slot_t *slots, const uint8_t *tbl, stage_t *stage,
                   uint8_t tag, const uint8_t *key) {
    if (cur) {
        if (e->p60(cur + 1, key, 6)) do_register(e, stage, tag, key);
        return;
    }
    if (e->slot_find_free() > 2) return;                 /* no free slot: give up */

    for (int s = 0; s < SLOT_COUNT; s++) {
        if (slots[s].handle == FREE_HANDLE) continue;
        if (e->p60(slots[s].key, key, 6)) return;        /* an active slot already owns this key */
    }
    for (int j = 0; j < TBL_COUNT; j++) {
        if (e->p60(tbl + TBL_STRIDE * j + 3, key, 6)) {
            do_register(e, stage, tag, key);
            return;
        }
    }
}
