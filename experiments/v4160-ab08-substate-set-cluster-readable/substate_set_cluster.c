/* Readable C for original v4.1.60 functions 0xAB08, 0xAB5E, 0xAB68 and 0xAB72
 * (image base 0x8000). Offline structural description only.
 *
 * 0xAB08 is a generic "set a connection sub-state" helper with notify-once and a timeout
 * timer. 0x167A6 is the event-dispatch entry; 0x9124 arms a scheduler timer; 0x90B0 cancels
 * one. 0xAB5E/0xAB68/0xAB72 are plain status-byte getters.
 *
 *   0xAB08(flag_ptr, state_ptr, new_state, event_code, timer_cb):
 *     if (*state_ptr == new_state) return;           // no change -> nothing to do
 *     if (new_state != 0) {
 *         if (*flag_ptr == 0) {                       // notify only on the first entry
 *             *flag_ptr = 1;
 *             dispatch_167a6(event_code);
 *         }
 *         sched_cancel_90b0(timer_cb);                // turning on -> drop the timeout
 *     } else {
 *         sched_add_9124(timer_cb, 0, 1000, 0);       // turning off -> arm 1000-tick timeout
 *     }
 *     *state_ptr = new_state;
 *
 *   0xAB5E(): return (uint8)[0x2000BEE9];
 *   0xAB68(): return (uint8)[0x2000BEE8];
 *   0xAB72(): return (uint8)[0x2000BEE7];
 */
#include <stdint.h>

extern void dispatch_167a6(uint32_t code);
extern void sched_add_9124(void (*cb)(void), uint32_t flag, uint32_t delay, void *ctx);
extern void sched_cancel_90b0(void (*cb)(void));

extern uint8_t g_bee7;   /* [0x2000BEE7] */
extern uint8_t g_bee8;   /* [0x2000BEE8] */
extern uint8_t g_bee9;   /* [0x2000BEE9] */

void substate_set_ab08(uint8_t *flag_ptr, uint8_t *state_ptr, uint32_t new_state,
                       uint32_t event_code, void (*timer_cb)(void)) {
    if (*state_ptr == (uint8_t)new_state) return;
    if (new_state != 0u) {
        if (*flag_ptr == 0u) {
            *flag_ptr = 1u;
            dispatch_167a6(event_code);
        }
        sched_cancel_90b0(timer_cb);
    } else {
        sched_add_9124(timer_cb, 0u, 1000u, 0);
    }
    *state_ptr = (uint8_t)new_state;
}

uint32_t get_bee9_ab5e(void) { return g_bee9; }
uint32_t get_bee8_ab68(void) { return g_bee8; }
uint32_t get_bee7_ab72(void) { return g_bee7; }
