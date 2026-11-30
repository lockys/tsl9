/* Readable C for original v4.1.60 0x14446.. (opcode 186) and 0x1448E.. (opcode 192) (image base 0x8000): two
 * second-level command handlers that branch on the first frame byte.
 *   opcode 186: requires val==1 (else far handler 0x14B50). Then by frame[0]: 1 -> far 0x14B3A; 2 -> svc_control(1,0)
 *               (0x1264E) then arm_message2(id) (0x136D0); otherwise nothing.
 *   opcode 192: requires val==1 (else far handler 0x147E4). Then by frame[0]: 1 -> far 0x147C6; 0 -> far 0x147AE;
 *               2 -> set_slot_flag(id,2) (0x13BA6) then selector(0),selector(1),selector(2) (0x12AA0); otherwise none.
 * Far targets are reconstructed later. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*far_b50)(void);  void (*far_b3a)(void);        /* opcode 186 far targets */
    void (*svc_control)(uint32_t a0, uint32_t a1);        /* 0x1264E */
    void (*arm_message2)(uint32_t id);                    /* 0x136D0 */
    void (*far_7e4)(void);  void (*far_7c6)(void);  void (*far_7ae)(void);  /* opcode 192 far targets */
    void (*set_slot_flag)(uint32_t id, uint32_t val);     /* 0x13BA6 */
    void (*selector)(uint32_t a0);                        /* 0x12AA0 */
} c2_env_t;

void cmd_op186(const c2_env_t *e, uint32_t id, const uint8_t *frame, uint32_t val) {
    if (val != 1) { e->far_b50(); return; }
    if (frame[0] == 1) { e->far_b3a(); return; }
    if (frame[0] == 2) {
        e->svc_control(1, 0);
        e->arm_message2(id);
    }
}

void cmd_op192(const c2_env_t *e, uint32_t id, const uint8_t *frame, uint32_t val) {
    if (val != 1) { e->far_7e4(); return; }
    if (frame[0] == 1) { e->far_7c6(); return; }
    if (frame[0] == 0) { e->far_7ae(); return; }
    if (frame[0] == 2) {
        e->set_slot_flag(id, 2);
        e->selector(0);
        e->selector(1);
        e->selector(2);
    }
}
