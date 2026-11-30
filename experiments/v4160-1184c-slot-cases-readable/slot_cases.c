/* Readable C for original v4.1.60 0x1184C.. and 0x11948.. (image base 0x8000): frame-type 5 and 6 handlers from the
 * 0x11544 dispatcher. Type 5 claims/updates a connection slot from the frame; type 6 releases the slot whose handle
 * matches the frame. Both end by clearing/scanning the record table. Fields named by offset; their meaning is not
 * asserted. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*p92)(uint8_t hb, uint32_t a1);                                 /* +92 */
    void     (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);                    /* +88 */
    void     (*p76)(void *dst, const void *src, uint32_t n);                  /* +76 copy */
    void     (*p72)(void *dst, uint32_t v, uint32_t n);                       /* +72 fill */
    void     (*p232)(uint16_t handle, uint32_t a1, uint32_t a2, uint8_t hb);  /* +232 */
    void     (*p380)(uint16_t handle);                                        /* +380 */
    uint32_t (*slot_find_free)(void);                                         /* 0x10D9A */
    void     (*aggregate_build)(void);                                        /* 0x110F8 */
    void     (*conn_manage)(uint32_t idx, uint32_t flag);                     /* 0x10EB2 */
    void     (*conn_cleanup)(void);                                           /* 0x10D60 */
    void     (*conn_request)(uint32_t a0);                                    /* 0x10E82 */
    void     (*timer_start)(uint32_t cb, uint32_t rep, uint32_t iv, uint32_t arg); /* 0x9124 */
    void     (*table_scan)(void);                                             /* 0x10DCC */
} sc_env_t;

typedef struct { uint16_t lo; uint16_t handle; uint8_t f4[6]; uint8_t counter; uint8_t b11; } slot_t;

enum { FREE_MARK = 0xFFFE0080u, RETRACK_CB = 0x9508 };

/* 0x1184C (type 5): `cur` = *(0x2000BFDC), `hb` = 0x2000BFD4. */
void slot_case5(const sc_env_t *e, slot_t *slots, const uint8_t *frame, uint8_t *cur_present16, uint32_t cur,
                uint8_t hb) {
    uint16_t fh = (uint16_t)(frame[10] | (frame[11] << 8));
    e->p92(hb, 16);
    if (frame[1] == 0) {
        uint32_t free = e->slot_find_free();
        if (free > 2) {
            e->p380(fh);
        } else {
            slot_t *slot = &slots[free];
            slot->handle = fh;
            e->p76(slot->f4, frame + 4, 6);
            if (cur) *(uint16_t *)cur_present16 = fh;        /* cur[32] = frame handle */
            e->aggregate_build();
            if (cur) {
                e->p88(hb, 16, 0x1F40);
                e->p232(slot->handle, 1, 0xFFFF, hb);
            } else {
                slot->counter = 0;
                e->conn_manage(free, 1);
            }
        }
    } else if (cur) {
        e->conn_cleanup();
        e->conn_request(2);
        e->timer_start(RETRACK_CB, 0, 100, 0);
    }
    /* common tail (0x11886): clear the busy flag and rescan */
    /* *0x2000BFE0 = 0 is done by the caller-side state; here we just rescan */
    e->table_scan();
}

/* 0x11948 (type 6): release the slot whose handle matches frame[4..5]. */
void slot_case6(const sc_env_t *e, slot_t *slots, const uint8_t *frame, uint32_t cur) {
    uint16_t fh = (uint16_t)(frame[4] | (frame[5] << 8));
    int idx;
    if (slots[0].handle == fh) idx = 0;
    else if (slots[1].handle == fh) idx = 1;
    else if (slots[2].handle == fh) idx = 2;
    else return;
    {
        slot_t *slot = &slots[idx];
        slot->lo = 0x0080;
        slot->handle = 0xFFFE;          /* 0xFFFE0080 written as one word -> handle becomes the free marker */
        slot->counter = 0;
        e->p72(slot->f4, 0, 6);
        if (cur) { e->conn_cleanup(); e->conn_request(2); }
        else       e->aggregate_build();
    }
    e->table_scan();                    /* 0x1188E */
}
