/* Readable C for original v4.1.60 0x12828.. (image base 0x8000): the record-update body reached from event-dispatch
 * case 6 on a matched table record. It pushes an attribute, clears the matched 43-byte record, then walks the 3-entry
 * slot table and notifies (provider +380) every active slot whose key matches the packet, before clearing the busy
 * flag, re-scanning and requesting with code 4. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*set_attr)(uint32_t attr, uint32_t len, const void *buf);      /* +360 */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);                     /* +72 */
    void     (*misc_130d6)(void);                                            /* 0x130D6 */
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);               /* +60: nonzero when the 6 bytes match */
    void     (*p380)(uint16_t handle);                                       /* +380 */
    void     (*table_scan)(void);                                            /* 0x10DCC */
    void     (*conn_request)(uint32_t code);                                 /* 0x10E82 */
} ru_env_t;

typedef struct { uint16_t pad0; uint16_t handle; uint8_t key[6]; uint8_t rest[2]; } slot_t;   /* 12 bytes */

enum { FREE_MARK = 0xFFFE, SLOT_COUNT = 3 };

void record_update(const ru_env_t *e, uint8_t *packet, uint8_t *rec, slot_t *slots, uint8_t *flag_bfe0) {
    e->set_attr(1047, 7, packet + 1);
    e->fill(rec, 0, 43);
    e->misc_130d6();

    for (int i = 0; i < SLOT_COUNT; i++) {
        if (slots[i].handle == FREE_MARK) continue;
        if (e->p60(slots[i].key, packet + 2, 6)) e->p380(slots[i].handle);
    }

    *flag_bfe0 = 0;
    e->table_scan();
    e->conn_request(4);
}
