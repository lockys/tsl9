/* Readable C for original v4.1.60 0x1499A.. (opcode 193) and 0x149B0.. (opcode 187) (image base 0x8000): two small
 * second-level command handlers.
 *   opcode 193: read a 4-byte status value from 0x14CC8() and copy_and_send(id, 193, &value, 4) (0x13B4C).
 *   opcode 187: call 0x155D0(frame[0]) for its side effect, then reply send_byte(id, 187, 1) (0x13F66).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*status4)(void);                                       /* 0x14CC8 */
    void (*copy_and_send)(uint32_t id, uint32_t channel, const void *src, uint32_t len);  /* 0x13B4C */
    void (*action_155d0)(uint32_t a0);                               /* 0x155D0 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);   /* 0x13F66 */
} c4_env_t;

void cmd_op193(const c4_env_t *e, uint32_t id) {
    uint32_t value = e->status4();
    e->copy_and_send(id, 193, &value, 4);
}

void cmd_op187(const c4_env_t *e, uint32_t id, const uint8_t *frame) {
    e->action_155d0(frame[0]);
    e->send_byte(id, 187, 1);
}
