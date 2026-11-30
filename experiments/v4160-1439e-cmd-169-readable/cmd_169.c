/* Readable C for original v4.1.60 0x1439E.. opcode-169 handler (image base 0x8000):
 *   - val <= 25            -> reply send_byte(id, 169, 2).
 *   - val > 25 and frame[18..21] != record[12..15] (active record *(gp+84)) -> reply send_byte(id, 169, 0).
 *   - val > 25 and the 4 bytes match -> copy frame[22..25] into record[12..15], transmit (0x13138), remove the slot
 *     (slot_table_op(id, 0) at 0x13E0E), reply send_byte(id, 169, 1), and schedule 0x8E18 after 100 ticks (0x9124).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void *(*copy)(void *dst, const void *src, uint32_t n);                        /* +76 */
    void (*transmit)(void);                                                       /* 0x13138 */
    void (*slot_table_op)(uint32_t id, uint32_t op);                              /* 0x13E0E */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);                /* 0x13F66 */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3); /* 0x9124 */
    void (*cb_100)(void);                                                         /* 0x8E18 */
} c169_env_t;

void cmd_op169(const c169_env_t *e, uint32_t id, const uint8_t *frame, uint32_t val, uint8_t *record) {
    if (val <= 25) {
        e->send_byte(id, 169, 2);
        return;
    }
    for (int i = 0; i < 4; i++) {
        if (frame[18 + i] != record[12 + i]) {
            e->send_byte(id, 169, 0);
            return;
        }
    }
    e->copy(record + 12, frame + 22, 4);   /* frame[22..25] -> record[12..15] */
    e->transmit();
    e->slot_table_op(id, 0);               /* remove the slot */
    e->send_byte(id, 169, 1);
    e->schedule(e->cb_100, 0, 100, 0);
}
