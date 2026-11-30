/* Readable C for original v4.1.60 0x1273E.. (image base 0x8000): the connection-event dispatch (0x126A0) sub-type 4
 * body. After cleanup it only proceeds when (val-1) == 31; it then scans the 3x43 table at *(GP+92) for a used record
 * (provider +64) and, if one exists, claims a free connection slot (0x10D9A) to run the slot setup at 0x12782, else
 * requests with code 6; when no used record exists it requests with code 5. The 0x12782 slot-setup path is a separate
 * batch. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*conn_cleanup)(void);                      /* 0x10D60 */
    uint32_t (*p64)(const void *a, uint32_t z, uint32_t n);  /* +64: nonzero when the record is in use */
    uint32_t (*slot_find_free)(void);                    /* 0x10D9A */
    void     (*conn_request)(uint32_t code);             /* 0x10E82 (tail) */
    void     (*slot_setup)(uint8_t *packet, uint32_t val16);  /* 0x12782 */
} c4_env_t;

enum { TBL_STRIDE = 43, TBL_COUNT = 3 };

void evt_case4(const c4_env_t *e, uint8_t *packet, uint8_t *tbl, uint32_t val, uint8_t *flag_bfd8) {
    e->conn_cleanup();
    *flag_bfd8 = 0;
    if ((uint8_t)(val - 1u) != 31) return;

    for (int j = 0; j < TBL_COUNT; j++) {
        if (e->p64(tbl + TBL_STRIDE * j + 3, 0, 6)) {       /* a used record -> try to add another connection */
            if (e->slot_find_free() > 2) {
                e->conn_request(6);                         /* no free slot */
            } else {
                e->slot_setup(packet, (uint32_t)((val - 1) & 0xFFFF));
            }
            return;
        }
    }
    e->conn_request(5);                                     /* no used record */
}
