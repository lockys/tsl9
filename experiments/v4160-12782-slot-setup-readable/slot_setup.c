/* Readable C for original v4.1.60 0x12782.. (image base 0x8000): the new-connection record setup reached from the
 * event-dispatch case 4 free-slot path. It pushes an attribute, allocates a 48-byte record, fills it from the packet,
 * requests with code 0, sets the 0x2000BFE0 flag and tail-calls the scan. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void      (*set_attr)(uint32_t attr, uint32_t len, const void *buf);     /* +360 */
    uint8_t * (*alloc)(uint32_t n);                                          /* +112 */
    void      (*fill)(void *dst, uint32_t v, uint32_t n);                    /* +72 */
    void      (*copy)(void *dst, const void *src, uint32_t n);               /* +76 */
    void      (*conn_request)(uint32_t code);                                /* 0x10E82 */
    void      (*table_scan)(void);                                           /* 0x10DCC */
} ss_env_t;

enum { FREE_MARK = 0xFFFE };

/* `packet` = a1 (the inbound packet), `cur_slot` = RAM 0x2000BFDC (the current record pointer), `flag_bfe0` = 0x2000BFE0. */
void slot_setup(const ss_env_t *e, uint8_t *packet, uint8_t **cur_slot, uint8_t *flag_bfe0) {
    uint8_t *rec;
    e->set_attr(1047, 7, packet + 1);
    rec = e->alloc(48);
    *cur_slot = rec;
    if (!rec) return;
    e->fill(rec, 0, 48);
    *(uint16_t *)(rec + 32) = (uint16_t)FREE_MARK;
    rec[0] = packet[1];
    e->copy(rec + 1, packet + 2, 6);
    e->copy(rec + 7, packet + 8, 24);
    e->conn_request(0);
    *flag_bfe0 = 1;
    e->table_scan();            /* tail call */
}
