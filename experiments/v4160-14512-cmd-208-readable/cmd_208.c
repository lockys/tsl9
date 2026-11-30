/* Readable C for original v4.1.60 0x14512.. opcode-208 handler (image base 0x8000): a 5-way jump table on frame[0]
 * (values > 4 do nothing):
 *   0 -> set_slot_flag(id, 0) (0x13BA6), selector(0) (0x12AD0).
 *   1 -> set_slot_flag(id, 3), selector(2).
 *   2 -> handler block at 0x1454A.
 *   3 -> handler block at 0x1473E.
 *   4 -> handler block at 0x14748.
 * Cases 2/3/4 are reconstructed later. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*set_slot_flag)(uint32_t id, uint32_t val);  /* 0x13BA6 */
    void (*selector)(uint32_t a0);                     /* 0x12AD0 */
    void (*case2)(uint32_t id, const uint8_t *frame);  /* 0x1454A */
    void (*case3)(uint32_t id, const uint8_t *frame);  /* 0x1473E */
    void (*case4)(uint32_t id, const uint8_t *frame);  /* 0x14748 */
} c208_env_t;

void cmd_op208(const c208_env_t *e, uint32_t id, const uint8_t *frame) {
    switch (frame[0]) {
    case 0:
        e->set_slot_flag(id, 0);
        e->selector(0);
        break;
    case 1:
        e->set_slot_flag(id, 3);
        e->selector(2);
        break;
    case 2:
        e->case2(id, frame);
        break;
    case 3:
        e->case3(id, frame);
        break;
    case 4:
        e->case4(id, frame);
        break;
    default:
        break;   /* frame[0] > 4: no action */
    }
}
