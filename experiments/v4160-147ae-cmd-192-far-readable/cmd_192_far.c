/* Readable C for original v4.1.60 0x147AE.. and 0x147C6.. (image base 0x8000): the frame[0]==0 and frame[0]==1 far
 * branches of the opcode-192 handler.
 *   0x147AE (frame[0]==0): set_slot_flag(id, 0) (0x13BA6), then 0x820C(0), then 0x1074C(0).
 *   0x147C6 (frame[0]==1): set_slot_flag(id, 2) (0x13BA6), then 0x12A6E(0), 0x12A6E(1), 0x12A6E(2).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*set_slot_flag)(uint32_t id, uint32_t val);  /* 0x13BA6 */
    void (*act_820c)(uint32_t a0);                     /* 0x820C */
    void (*act_1074c)(uint32_t a0);                    /* 0x1074C */
    void (*act_12a6e)(uint32_t a0);                    /* 0x12A6E */
} c192_env_t;

void cmd_op192_frame0(const c192_env_t *e, uint32_t id) {
    e->set_slot_flag(id, 0);
    e->act_820c(0);
    e->act_1074c(0);
}

void cmd_op192_frame1(const c192_env_t *e, uint32_t id) {
    e->set_slot_flag(id, 2);
    e->act_12a6e(0);
    e->act_12a6e(1);
    e->act_12a6e(2);
}
