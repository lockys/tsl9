/* Readable C for original v4.1.60 function at 0xEF76..0xF014 (image base 0x8000).
 * Starts the notification pulse pump in a given mode: it first stops any running pump (0xEE9A); if
 * one was running it just returns. Otherwise it records the mode, selects a per-mode flash delay
 * table and pulse count, resets the pump counters, and schedules the pump 0xEE30 to start in 20
 * units. Offline structural description only.
 *
 * Mode -> flag = mode+1:
 *   flag 1 -> table 0x1A430, count 17
 *   flag 2 -> table 0x1A454, count 17
 *   flag 3 -> table 0x1A478, count 53
 *   else   -> return (no pump)
 */
#include <stdint.h>

extern uint16_t *g_delay_tbl;   /* [0x2000BF88] */
extern uint16_t  g_pulse_cnt;   /* [0x2000BF86] */
extern uint16_t  g_pulse_idx;   /* [0x2000BF84] */
extern uint8_t   g_seqBF8C;     /* [0x2000BF8C] */
extern void      notify_pump_ee30(void);   /* 0xEE30 */

typedef struct {
    uint32_t (*stop_ee9a)(void);                   /* 0xEE9A */
    uint8_t *(*active_ptr_bd50)(void);             /* 0xBD50 -> &[0x2000BF10] */
    void     (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} start_env_t;

void pump_start_mode_ef76(const start_env_t *e, uint32_t mode) {
    if (e->stop_ee9a() != 0) {
        return;                          /* a pump was already running: it is now stopped */
    }
    uint8_t flag = (uint8_t)(mode + 1);
    *e->active_ptr_bd50() = flag;

    uint16_t count;
    if (flag == 1) {
        g_delay_tbl = (uint16_t *)0x1A430u; count = 17;
    } else if (flag == 2) {
        g_delay_tbl = (uint16_t *)0x1A454u; count = 17;
    } else if (flag == 3) {
        g_delay_tbl = (uint16_t *)0x1A478u; count = 53;
    } else {
        return;                          /* unsupported mode */
    }

    g_pulse_cnt = count;
    g_pulse_idx = 0;
    g_seqBF8C = 0;
    e->scheduler_add_9124(&notify_pump_ee30, 0, 20, 0);   /* tail */
}
