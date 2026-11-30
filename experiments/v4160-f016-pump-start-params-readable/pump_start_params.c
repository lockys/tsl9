/* Readable C for original v4.1.60 functions 0xF016 and 0xEF6C (image base 0x8000).
 * Offline structural description only.
 *
 *   0xEF6C(): return (uint8)[0x2000BF8C];     // read the pulse sequence bit
 *
 *   0xF016(p0, p1): start the 0xEEE0 pulse variant with two stashed parameters.
 *     [0x2000BF8D] = p1;
 *     stop_ee9a();                            // stop any running pump
 *     [0x2000BF8E] = p0;
 *     *bd46_ptr() = 1;                        // mark active ([0x2000BF11] = 1)
 *     tail scheduler_add_9124(&0xEEE0, 0, 20, 0);
 */
#include <stdint.h>

extern uint8_t g_seqBF8C;    /* [0x2000BF8C] */
extern uint8_t g_pBE8D;      /* [0x2000BF8D] */
extern uint8_t g_pBE8E;      /* [0x2000BF8E] */
extern void    pump_variant_eee0(void);   /* 0xEEE0 */

typedef struct {
    uint32_t (*stop_ee9a)(void);                  /* 0xEE9A */
    uint8_t *(*active2_ptr_bd46)(void);           /* 0xBD46 -> &[0x2000BF11] */
    void     (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} start2_env_t;

uint32_t get_seq_ef6c(void) {
    return g_seqBF8C;
}

void pump_start_params_f016(const start2_env_t *e, uint32_t p0, uint32_t p1) {
    g_pBE8D = (uint8_t)p1;
    e->stop_ee9a();
    g_pBE8E = (uint8_t)p0;
    *e->active2_ptr_bd46() = 1;
    e->scheduler_add_9124(&pump_variant_eee0, 0, 20, 0);   /* tail */
}
