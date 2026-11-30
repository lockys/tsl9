/* Readable C for original v4.1.60 function at 0x8C82..0x8E16 (image base 0x8000).
 * The connection / advertising event handler. The second argument is a bitmask of pending events;
 * the routine services the lowest set bit among bits 0..5, performs that event's action sequence,
 * and returns the mask with that one bit cleared (callers loop until it returns 0). Offline
 * structural description only. handle = first argument.
 */
#include <stdint.h>
#include <stddef.h>

#define FREE 0xFFFEu

extern uint8_t  g_seq140;    /* gp[140] rolling sequence counter */
extern uint8_t  g_val145;    /* gp[145] */
extern uint8_t  g_sel146;    /* gp[146] selector */
extern uint16_t g_adv_key;   /* gp[150] */
extern uint16_t g_scan_key;  /* gp[154] */
extern const uint8_t g_beacon13[13];   /* rodata at 0x19DEC */

typedef struct {
    void (*set_372)(uint32_t opcode, uint32_t len, const void *data);   /* provider +372 */
    void (*timer_340)(uint32_t which, uint32_t ticks);                  /* provider +340 */
    void (*post_88)(uint32_t handle, uint32_t ev, uint32_t arg);        /* provider +88  */
    void (*cmd_8b6e)(uint32_t flag);                                    /* 0x8B6E */
} evt_env_t;

uint32_t conn_event_handler_8c82(const evt_env_t *e, uint32_t handle, uint32_t events) {
    if (events & 1u) {
        e->cmd_8b6e(0);
        e->post_88(handle, 2, 2);
        return events ^ 1u;
    }
    if (events & 2u) {
        uint8_t rec[26] = {
            0x02, 0x01, 0x06, 0x10, 0xFF, 0x54, 0x45,
            g_seq140, g_val145, 0xBF, 0xAA,
            0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
            0x05, 0x09, 0x54, 0x53, 0x4C, 0x39,
        };
        g_seq140 = (uint8_t)(g_seq140 + 1);
        e->set_372(774, 26, rec);
        e->timer_340(3, 40);
        e->timer_340(4, 40);
        e->post_88(handle, 4, 2);
        return events ^ 2u;
    }
    if (events & 4u) {
        e->cmd_8b6e(1);
        e->post_88(handle, 8, (g_sel146 == 0) ? 800u : 3200u);
        return events ^ 4u;
    }
    if (events & 8u) {
        e->cmd_8b6e(0);
        e->post_88(handle, 16, 2);
        return events ^ 8u;
    }
    if (events & 16u) {
        e->set_372(774, 13, g_beacon13);
        e->timer_340(3, 160);
        e->timer_340(4, 160);
        e->post_88(handle, 32, 2);
        return events ^ 16u;
    }
    if (events & 32u) {
        if (g_adv_key == FREE || g_scan_key == FREE) {
            e->cmd_8b6e(1);
        }
        return events ^ 32u;
    }
    return 0;
}
