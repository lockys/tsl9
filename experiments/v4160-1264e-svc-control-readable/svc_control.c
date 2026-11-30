/* Readable C for original v4.1.60 0x1264E and 0x12660 (image base 0x8000): two small service-control helpers around
 * the record-table scan (0x10DCC) and the event staging area. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*table_scan)(void);                            /* 0x10DCC */
    void (*wrapper_11252)(void);                         /* 0x11252 */
    void (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);   /* +88 */
} sc_env_t;

/* 0x1264E: set the busy flag (RAM 0x2000BFE0) and either rescan (a0 != 0) or ping the wrapper. */
void svc_set_busy(const sc_env_t *e, uint32_t a0, uint8_t busy, uint8_t *flag_bfe0) {
    *flag_bfe0 = busy;
    if (a0) e->table_scan();            /* tail call */
    else    e->wrapper_11252();         /* tail call */
}

/* 0x12660: mark busy, rescan, flag 0x2000BFC9, clear 0x2000BFD3, then emit via +88. */
void svc_reset(const sc_env_t *e, uint8_t *flag_bfe0, uint8_t *stage_bfc8) {
    *flag_bfe0 = 1;
    e->table_scan();
    stage_bfc8[1] = 1;                  /* 0x2000BFC9 */
    stage_bfc8[11] = 0;                 /* 0x2000BFD3 */
    e->p88(stage_bfc8[0], 4, 0x7D00);   /* tail call */
}
