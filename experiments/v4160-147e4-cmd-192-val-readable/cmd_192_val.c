/* Readable C for original v4.1.60 0x147E4.. (image base 0x8000): the val != 1 branch of the opcode-192 handler. It
 * requires frame[0] == 255 and frame[1] == 255 (otherwise it goes to the far handler 0x1491A). Then set_slot_flag(id,
 * 2) (0x13BA6) and 0x1070A(), and dispatch on the 16-bit field frame[2..3]:
 *   0x0000 -> 0x12A6E(0), 0x12AA0(1), 0x12AA0(2), reply send_byte(id, 188, 1).
 *   0x1000 -> 0x12A6E(1), 0x12AA0(0), 0x12AA0(2), reply send_byte(id, 188, 1).
 *   0x2000 -> 0x12A6E(2), 0x12AA0(0), 0x12AA0(1), reply send_byte(id, 188, 1).
 *   other  -> the general frame-builder block at 0x14848 (reconstructed later).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*set_slot_flag)(uint32_t id, uint32_t val);  /* 0x13BA6 */
    void (*act_1070a)(void);                           /* 0x1070A */
    void (*sel_12a6e)(uint32_t a0);                    /* 0x12A6E */
    void (*sel_12aa0)(uint32_t a0);                    /* 0x12AA0 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);  /* 0x13F66 */
    void (*far_1491a)(void);                           /* 0x1491A */
    void (*general_14848)(void);                       /* 0x14848 */
} c192v_env_t;

void cmd_op192_val(const c192v_env_t *e, uint32_t id, const uint8_t *frame) {
    if (frame[0] != 255 || frame[1] != 255) {
        e->far_1491a();
        return;
    }
    e->set_slot_flag(id, 2);
    e->act_1070a();

    uint16_t f23 = (uint16_t)(frame[2] | (frame[3] << 8));
    switch (f23) {
    case 0x0000:
        e->sel_12a6e(0); e->sel_12aa0(1); e->sel_12aa0(2);
        e->send_byte(id, 188, 1);
        return;
    case 0x1000:
        e->sel_12a6e(1); e->sel_12aa0(0); e->sel_12aa0(2);
        e->send_byte(id, 188, 1);
        return;
    case 0x2000:
        e->sel_12a6e(2); e->sel_12aa0(0); e->sel_12aa0(1);
        e->send_byte(id, 188, 1);
        return;
    default:
        e->general_14848();
        return;
    }
}
