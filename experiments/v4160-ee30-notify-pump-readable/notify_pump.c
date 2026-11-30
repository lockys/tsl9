/* Readable C for original v4.1.60 function at 0xEE30..0xEE98 (image base 0x8000).
 * The notification pulse pump: it sends one notification (0xEDF2), then either finishes the pulse
 * sequence (when the index reaches the count) or re-schedules itself with a table-driven inter-pulse
 * delay. The pulse index counter lives at 0x2000BF84, the pulse count at 0x2000BF86, and a pointer
 * to the uint16 delay table at 0x2000BF88. Offline structural description only.
 *
 *   0xEE30():
 *     send_edf2();
 *     A = [0x2000BF84];  B = [0x2000BF86];
 *     if (A >= B) { [0x2000BF86] = 0; *bd50_ptr() = 0; }    // sequence complete
 *     else { delay = ((uint16*)[0x2000BF88])[A]; scheduler_add_9124(&0xEE30, 0, delay, 0); }
 *     [0x2000BF84] = (uint16)(A + 1);                       // advance the pulse index
 */
#include <stdint.h>

extern uint16_t  g_pulse_idx;    /* [0x2000BF84] */
extern uint16_t  g_pulse_cnt;    /* [0x2000BF86] */
extern uint16_t *g_delay_tbl;    /* [0x2000BF88] -> uint16 delay table */

typedef struct {
    void     (*send_edf2)(void);                          /* 0xEDF2 */
    uint8_t *(*active_ptr_bd50)(void);                    /* 0xBD50 -> &[0x2000BF10] */
    void     (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} pump_env_t;

void notify_pump_ee30(const pump_env_t *e) {
    e->send_edf2();

    uint16_t A = g_pulse_idx;
    uint16_t B = g_pulse_cnt;
    if (A >= B) {
        g_pulse_cnt = 0;
        *e->active_ptr_bd50() = 0;                          /* clear the active flag */
    } else {
        uint16_t delay = g_delay_tbl[A];
        e->scheduler_add_9124((void (*)(void))&notify_pump_ee30, 0, delay, 0);
    }
    g_pulse_idx = (uint16_t)(A + 1);
}
