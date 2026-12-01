/* Readable C for original v4.1.60 functions 0xB176, 0x9792 and 0xB1B0 (image base 0x8000).
 * Offline structural description only.
 *
 * 0xB176 dispatches on the probe result 0xD052: when the probe reports state 1 it records the
 * mode into [gp+196]/[gp+197] and primes the active profile (via 0x9792 -> 0x9454), otherwise
 * it builds the fallback parameter profile (0x9508); either way it hands off to the deferred
 * work entry 0x13D48. 0x9792 selects a profile code (250 vs 2) for 0x9454. 0xB1B0 reads the
 * recorded mode byte [gp+196].
 *
 *   0xD052() probe, 0xF666() reset-hook, 0x9454(code) profile-select, 0x9508() fallback
 *   profile builder, 0x13D48(a0) deferred work (tail).
 *
 *   0x9792(on): tail 0x9454(on ? 250 : 2);
 *
 *   0xB176(mode):
 *     if (probe_d052() == 1) {
 *         [gp+196] = mode; [gp+197] = mode;
 *         if (mode == 0) reset_f666();
 *         profile_select_9792(mode);
 *     } else {
 *         fallback_9508();
 *     }
 *     tail 0x13D48(0);
 *
 *   0xB1B0(): return [gp+196];
 */
#include <stdint.h>

extern uint8_t  g_gp196;   /* [gp+196] */
extern uint8_t  g_gp197;   /* [gp+197] */
extern uint32_t probe_d052(void);
extern void     reset_f666(void);
extern void     profile_select_9454(uint32_t code);
extern void     fallback_9508(void);
extern void     deferred_13d48(uint32_t a0);

void profile_select_9792(uint32_t on) {
    profile_select_9454(on ? 250u : 2u);
}

void probe_profile_dispatch_b176(uint32_t mode) {
    if (probe_d052() == 1u) {
        g_gp196 = (uint8_t)mode;
        g_gp197 = (uint8_t)mode;
        if (mode == 0u) {
            reset_f666();
        }
        profile_select_9792(mode);
    } else {
        fallback_9508();
    }
    deferred_13d48(0);
}

uint32_t get_gp196_b1b0(void) {
    return g_gp196;
}
