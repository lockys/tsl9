/* Readable C for original v4.1.60 functions 0xC35A / 0xC364 / 0xC3AC (image base 0x8000).
 * Offline structural description only.
 *
 *   0xC35A()  : return (uint8)[0x2000BF12];
 *   0xC364()  : multi-pump cleanup:
 *     if ([0x2000BF10] != 0) pump_start_mode_ef76(0);   // restart the EE30 pulse pump
 *     if ([0x2000BF12] != 0) sub_bd6e(0);
 *     if ([0x2000BF13] != 0) [0x2000BF13] = 0;
 *   0xC3AC()  : [0x2000BF0E] = 50; tail profile_apply_9454(1);   // load a tone profile
 */
#include <stdint.h>

extern uint8_t g_bf0e, g_bf10, g_bf12, g_bf13;   /* pump/notify state bytes */

typedef struct {
    void (*pump_start_mode_ef76)(uint32_t mode);   /* 0xEF76 */
    void (*sub_bd6e)(uint32_t a);                  /* 0xBD6E */
    void (*profile_apply_9454)(uint32_t a);        /* 0x9454 */
} cleanup_env_t;

uint32_t get_bf12_c35a(void) { return g_bf12; }

void pump_cleanup_c364(const cleanup_env_t *e) {
    if (g_bf10 != 0u) e->pump_start_mode_ef76(0);
    if (g_bf12 != 0u) e->sub_bd6e(0);
    if (g_bf13 != 0u) g_bf13 = 0;
}

void tone_profile_c3ac(const cleanup_env_t *e) {
    g_bf0e = 50;
    e->profile_apply_9454(1);   /* tail */
}
