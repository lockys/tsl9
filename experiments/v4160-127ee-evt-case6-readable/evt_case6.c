/* Readable C for original v4.1.60 0x127EE.. (image base 0x8000): the connection-event dispatch (0x126A0) sub-type 6
 * body. After cleanup it only proceeds when (val-1) == 7; it then scans the 3x43 table at *(GP+92) for a record whose
 * bytes +3.. match packet[2..] (provider +60), and on a match runs the record-update body at 0x12828 (separate batch).
 * No match returns. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*conn_cleanup)(void);                              /* 0x10D60 */
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: nonzero when the 6 bytes match */
    void     (*update_record)(uint8_t *packet, uint8_t *record); /* 0x12828 */
} c6_env_t;

enum { TBL_STRIDE = 43, TBL_COUNT = 3 };

void evt_case6(const c6_env_t *e, uint8_t *packet, uint8_t *tbl, uint32_t val, uint8_t *flag_bfd8) {
    e->conn_cleanup();
    *flag_bfd8 = 0;
    if ((uint8_t)(val - 1u) != 7) return;

    for (int j = 0; j < TBL_COUNT; j++) {
        uint8_t *rec = tbl + TBL_STRIDE * j;
        if (e->p60(rec + 3, packet + 2, 6)) {       /* this record matches the packet's key */
            e->update_record(packet, rec);
            return;
        }
    }
    /* no matching record: nothing to update */
}
