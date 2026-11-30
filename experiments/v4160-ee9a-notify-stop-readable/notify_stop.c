/* Readable C for original v4.1.60 function at 0xEE9A..0xEEDE (image base 0x8000).
 * Stops the notification pulse pump: if the pump is active it cancels the pump timer 0xEE30, resets
 * the pulse index/count word at 0x2000BF84, forces the sequence bit at 0x2000BF8C, and sends one
 * final notification (0xEDF2). Returns 1 if it was active, 0 otherwise. Offline structural only.
 *
 *   0xEE9A():
 *     if (*active_ptr_bd50() == 0) return 0;
 *     *active_ptr_bd50() = 0;
 *     [0x2000BF84] = 0;                 // clear pulse index + count (one 32-bit word)
 *     timer_cancel_90b0(&0xEE30);       // cancel the pump
 *     [0x2000BF8C] = 1;                 // force the sequence bit
 *     send_edf2();                      // final notification
 *     return 1;
 */
#include <stdint.h>

extern uint32_t g_pulse_word;   /* [0x2000BF84] (index+count) */
extern uint8_t  g_seqBF8C;      /* [0x2000BF8C] */
extern void     notify_pump_ee30(void);   /* 0xEE30 (cancel target) */

typedef struct {
    uint8_t *(*active_ptr_bd50)(void);              /* 0xBD50 -> &[0x2000BF10] */
    void     (*timer_cancel_90b0)(void (*cb)(void));/* 0x90B0 */
    void     (*send_edf2)(void);                    /* 0xEDF2 */
} stop_env_t;

uint32_t notify_stop_ee9a(const stop_env_t *e) {
    uint8_t *active = e->active_ptr_bd50();
    if (*active == 0) {
        return 0;
    }
    *active = 0;
    g_pulse_word = 0;
    e->timer_cancel_90b0(&notify_pump_ee30);
    g_seqBF8C = 1;
    e->send_edf2();
    return 1;
}
