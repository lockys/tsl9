/* Readable C for original v4.1.60 function at 0xD7D4..0xD80E (image base 0x8000).
 * Builds a slot-8 notification packet, folds a status bit into buf[3] from the argument, and (when
 * the slot carries a payload) sends it twice via 0x12A08. Offline structural description only.
 *
 *   0xD7D4(flag):
 *     slot_copy_82a8(1, 8, buf);
 *     if (buf[2] == 0) return;
 *     buf[3] = buf[3] | ((flag == 0) ? 2 : 1);
 *     send_12a08(buf);
 *     send_12a08(buf);
 */
#include <stdint.h>

typedef struct {
    void (*slot_copy_82a8)(uint32_t dir, uint32_t idx, void *buf);   /* 0x82A8 */
    void (*send_12a08)(const void *buf);                            /* 0x12A08 */
} env_t;

void notify_send_twice_d7d4(const env_t *e, uint32_t flag) {
    uint8_t buf[12];
    e->slot_copy_82a8(1, 8, buf);
    if (buf[2] == 0u) {
        return;
    }
    buf[3] = (uint8_t)(buf[3] | ((flag == 0u) ? 2u : 1u));
    e->send_12a08(buf);
    e->send_12a08(buf);
}
