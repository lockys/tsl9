/* Readable C for original v4.1.60 second-level command handlers (image base 0x8000):
 *   opcode 161 (0x149C2): call 0x17344((frame[0] != 0) ? 1 : 0, 1).
 *   opcode 166 (0x149D4): if frame[0] != 0 call 0xA664(), else call 0xA6AA().
 *   opcode 167 (0x149EA): call 0x163AC(id, 167, frame[0]).
 *   opcode 162 (0x149FC): if frame[0] is in 1..5, call 0xB6F4(frame[0]); always reply send_byte(id, 162, frame[0]).
 *   opcode 164 (0x14A40): if 0x92F2(frame, val & 0xFF) == 0, run reset_handler(id, 164) (0x1400C).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*act_17344)(uint32_t a0, uint32_t a1);                    /* 0x17344 */
    void (*act_a664)(void);                                         /* 0xA664 */
    void (*act_a6aa)(void);                                         /* 0xA6AA */
    void (*act_163ac)(uint32_t id, uint32_t channel, uint32_t v);   /* 0x163AC */
    void (*act_b6f4)(uint32_t a0);                                  /* 0xB6F4 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);  /* 0x13F66 */
    uint32_t (*validate)(const void *p, uint32_t n);               /* 0x92F2 */
    void (*reset_handler)(uint32_t id, uint32_t arg);              /* 0x1400C */
} cm_env_t;

void cmd_op161(const cm_env_t *e, const uint8_t *frame) {
    e->act_17344(frame[0] != 0 ? 1u : 0u, 1);
}

void cmd_op166(const cm_env_t *e, const uint8_t *frame) {
    if (frame[0] != 0)
        e->act_a664();
    else
        e->act_a6aa();
}

void cmd_op167(const cm_env_t *e, uint32_t id, const uint8_t *frame) {
    e->act_163ac(id, 167, frame[0]);
}

void cmd_op162(const cm_env_t *e, uint32_t id, const uint8_t *frame) {
    if ((uint8_t)(frame[0] - 1) <= 4)        /* frame[0] in 1..5 */
        e->act_b6f4(frame[0]);
    e->send_byte(id, 162, frame[0]);
}

void cmd_op164(const cm_env_t *e, uint32_t id, const uint8_t *frame, uint32_t val) {
    if (e->validate(frame, val & 0xFF) == 0)
        e->reset_handler(id, 164);
}
