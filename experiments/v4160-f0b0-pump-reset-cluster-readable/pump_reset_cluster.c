/* Readable C for original v4.1.60 functions 0xF0B0 and 0xF0C6 (image base 0x8000).
 * Reset helpers for the notification-pump state region. Offline structural description only.
 *
 *   0xF0B0(): tail provider+72(0x2000BF84, 0, 12);   // zero the 12-byte pump counter block
 *   0xF0C6(): [0x2000BF96] = 0;
 */
#include <stdint.h>

#define PUMP_REGION ((void *)0x2000BF84u)

extern uint8_t g_stBF96;   /* [0x2000BF96] */

typedef struct {
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
} reset_env_t;

void pump_region_reset_f0b0(const reset_env_t *e) {
    e->fill_72(PUMP_REGION, 0, 12);   /* tail */
}

void clear_bf96_f0c6(void) {
    g_stBF96 = 0;
}
