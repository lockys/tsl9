/* Readable C for original v4.1.60 0x1400C..0x14052 (image base 0x8000): a reset handler. Rebuilds all six preset
 * blocks (0x1330A), schedules two follow-up callbacks via 0x9124 -- 0x8E18 after 100 ticks and 0x99E8 after 200 ticks
 * -- then tail-calls send_byte (0x13F66) to send the single byte 1 on the caller-supplied id/channel. Offline
 * structural description only. */
#include <stdint.h>

typedef struct {
    void (*rebuild_all_presets)(void);                                             /* 0x1330A */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3);   /* 0x9124 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);                 /* 0x13F66 (tail) */
    void (*cb_100)(void);                                                          /* 0x8E18 */
    void (*cb_200)(void);                                                          /* 0x99E8 */
} rh_env_t;

void reset_handler(const rh_env_t *e, uint32_t id, uint32_t channel) {
    e->rebuild_all_presets();
    e->schedule(e->cb_100, 0, 100, 0);
    e->schedule(e->cb_200, 0, 200, 0);
    e->send_byte(id, channel, 1);    /* tail call 0x13F66 */
}
