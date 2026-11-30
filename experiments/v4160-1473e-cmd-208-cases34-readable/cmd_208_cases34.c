/* Readable C for original v4.1.60 0x1473E.. (opcode-208 case 3) and 0x14748.. (case 4) (image base 0x8000):
 *   case 3 (0x1473E): set_slot_flag(id, 4) (0x13BA6).
 *   case 4 (0x14748): set_slot_flag(id, 3); then, only if the pending flag table[0] (0x2000C794) is clear, build and
 *     send a status frame (the builder at 0x1475C, reconstructed later); if the flag is set, do nothing more.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*set_slot_flag)(uint32_t id, uint32_t val);  /* 0x13BA6 */
    void (*build_and_send)(void);                      /* 0x1475C */
} c208b_env_t;

void cmd_op208_case3(const c208b_env_t *e, uint32_t id) {
    e->set_slot_flag(id, 4);
}

void cmd_op208_case4(const c208b_env_t *e, uint32_t id, const uint8_t *pending_flag) {
    e->set_slot_flag(id, 3);
    if (*pending_flag != 0)
        return;
    e->build_and_send();
}
