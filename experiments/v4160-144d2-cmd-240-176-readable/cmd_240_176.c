/* Readable C for original v4.1.60 0x144D2.. (opcode 240) and 0x144F8.. (opcode 176) (image base 0x8000): two
 * second-level command handlers.
 *   opcode 240: requires val > 13. Validates the frame via 0x92F2(frame, 14); if valid, forwards the trailing payload
 *               to the event dispatcher 0x126A0(id, frame+14, (val-14) & 0xFFFF). Otherwise nothing.
 *   opcode 176: if frame[0] == 1, set_slot_flag(id, 1) (0x13BA6) then run the throttled refresh 0x13C4E; otherwise it
 *               goes to the far handler 0x14740.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*validate)(const void *p, uint32_t n);                       /* 0x92F2 */
    void (*event_dispatch)(uint32_t id, const void *payload, uint32_t len);/* 0x126A0 */
    void (*set_slot_flag)(uint32_t id, uint32_t val);                      /* 0x13BA6 */
    void (*refresh_throttle)(void);                                        /* 0x13C4E */
    void (*far_740)(void);                                                 /* 0x14740 */
} c3_env_t;

void cmd_op240(const c3_env_t *e, uint32_t id, const uint8_t *frame, uint32_t val) {
    if (val <= 13)
        return;
    if (e->validate(frame, 14) != 0)
        return;
    e->event_dispatch(id, frame + 14, (val - 14) & 0xFFFFu);
}

void cmd_op176(const c3_env_t *e, uint32_t id, const uint8_t *frame) {
    if (frame[0] == 1) {
        e->set_slot_flag(id, 1);
        e->refresh_throttle();
    } else {
        e->far_740();
    }
}
