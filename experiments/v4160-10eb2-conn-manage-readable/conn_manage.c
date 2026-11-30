/* Readable C for original v4.1.60 0x10EB2..0x110F8 (image base 0x8000): the connection-record manager. It walks the
 * "current record" at RAM 0x2000BFDC, the 3-entry x 43-byte table at *(GP+92) and the 3-entry x 12-byte slot table at
 * RAM 0x2000BFEC, and dispatches parameter updates / record creation through the provider table at 0x40000 and the
 * helpers conn_cleanup (0x10D60), conn_request (0x10E82) and conn_param_apply (0x10C7A). Record fields are named by
 * offset; their meaning is not asserted. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: nonzero when the 6 bytes match */
    uint32_t (*p64)(const void *a, uint32_t z, uint32_t n);      /* +64: slot selector */
    void     (*p76)(void *dst, const void *src, uint32_t n);     /* +76: copy */
    void     (*p88)(uint32_t a0, uint32_t a1, uint32_t a2);      /* +88 */
    void     (*p92)(uint32_t a0, uint32_t a1);                   /* +92 */
    void     (*misc_130d6)(void);                                /* 0x130D6 */
    void     (*conn_cleanup)(void);                              /* 0x10D60 */
    void     (*conn_request)(uint32_t a0);                       /* 0x10E82 */
    void     (*conn_param_apply)(uint16_t handle, uint8_t val);  /* 0x10C7A */
    void     (*timer_start)(uint32_t cb, uint32_t rep, uint32_t iv, uint32_t arg); /* 0x9124 */
} cm_env_t;

typedef struct { uint16_t pad0; uint16_t handle; uint8_t f4[6]; uint8_t counter; uint8_t pad11; } slot_t;  /* 12 bytes */

enum { TBL_STRIDE = 43, TBL_COUNT = 3, TIMER_CB = 0x960E };

/* `cur` is *(0x2000BFDC) or NULL; `index` (0..2) picks the slot; `flag` is the second argument. */
void conn_manage(const cm_env_t *e, uint8_t *cur, slot_t *slots, uint8_t *tbl, uint32_t index, uint32_t flag,
                 uint8_t handle_byte) {
    slot_t *slot = &slots[index];

    if (!cur) {
        /* 0x11074: no current record -> for the slot, find a table record matching slot->f4 and push one of its
         * non-zero parameter bytes (indexed by slot->counter, which advances past zero entries). */
        for (int j = 0; j < TBL_COUNT; j++) {
            uint8_t *rec = tbl + TBL_STRIDE * j;
            if (!e->p60(rec + 3, slot->f4, 6)) continue;
            while (slot->counter <= 9) {
                uint8_t c = slot->counter;
                slot->counter = (uint8_t)(c + 1u);
                if (rec[c + 33]) { e->conn_param_apply(slot->handle, rec[c + 33]); return; }
            }
            return;
        }
        return;
    }

    e->p88(handle_byte, 16, 0x1F40);
    if (!flag && cur[35]) {
        /* clear the pending byte for the current sub-index (only when flag == 0 and sub-index != 0) */
        cur[cur[35] + 36] = 0;
    }

    if (cur[35] < cur[36]) {
        /* 0x11034: still streaming this record's parameters -> push the next one and advance. */
        e->conn_param_apply(slot->handle, cur[cur[35] + 37]);
        cur[35]++;
        return;
    }

    /* cur[35] >= cur[36]: this record is complete. If it is already known, skip creation. */
    for (int j = 0; j < TBL_COUNT; j++) {
        uint8_t *rec = tbl + TBL_STRIDE * j;
        if (e->p60(cur + 1, rec + 3, 6)) goto finish;                   /* already present */
    }
    {
        /* create a new table record: pick one with p64 (first non-zero, else record 0), then fill it. */
        int sel = 0;
        for (int j = 0; j < TBL_COUNT; j++) {
            if (e->p64(tbl + TBL_STRIDE * j + 3, 0, 6)) { sel = j; break; }
        }
        {
            uint8_t *rec = tbl + TBL_STRIDE * sel;
            rec[2] = cur[0];
            rec[1] = cur[34];
            e->p76(rec + 3, cur + 1, 6);
            e->p76(rec + 9, cur + 7, 24);
            e->p76(rec + 33, cur + 37, 10);
            e->misc_130d6();
            e->p92(handle_byte, 16);
            slot->counter = 10;
        }
    }
finish:
    e->conn_cleanup();
    e->conn_request(1);
    e->timer_start(TIMER_CB, 0, 100, 0);                                /* tail call */
}
