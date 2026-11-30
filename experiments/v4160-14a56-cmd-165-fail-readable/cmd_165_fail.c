/* Readable C for original v4.1.60 0x14A56.. (opcode 165) and 0x14A24.. (shared command-fail tail) (image base
 * 0x8000):
 *   opcode 165 (0x14A56): validate the frame via 0x92F2(frame, val & 0xFF); if valid, schedule two callbacks via
 *     0x9124 (0x8E18 after 100 ticks, 0x99E8 after 200 ticks) and reply send_byte(id, 165, 1) (0x13F66).
 *   command_fail (0x14A24): the shared failure tail used by several handlers -- call 0x94EE(0x9508, 0, 1), then reply
 *     send_byte_189(id, 0) (0x13F7E, channel 189).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*validate)(const void *p, uint32_t n);                             /* 0x92F2 */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3); /* 0x9124 */
    void (*cb_100)(void);                                                        /* 0x8E18 */
    void (*cb_200)(void);                                                        /* 0x99E8 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);               /* 0x13F66 */
    void (*finish_94ee)(void *fn, uint32_t a1, uint32_t a2);                     /* 0x94EE */
    void *fn_950c;                                                               /* 0x9508 */
    void (*send_byte_189)(uint32_t id, uint8_t val);                             /* 0x13F7E */
} c5_env_t;

void cmd_op165(const c5_env_t *e, uint32_t id, const uint8_t *frame, uint32_t val) {
    if (e->validate(frame, val & 0xFF) != 0)
        return;
    e->schedule(e->cb_100, 0, 100, 0);
    e->schedule(e->cb_200, 0, 200, 0);
    e->send_byte(id, 165, 1);
}

void command_fail(const c5_env_t *e, uint32_t id) {
    e->finish_94ee(e->fn_950c, 0, 1);
    e->send_byte_189(id, 0);
}
