/* Readable C for original v4.1.60 functions 0xB0BA, 0xB0D0 and 0xB0FC (image base 0x8000).
 * Offline structural description only.
 *
 * A config-slot block at gp+192 (handle byte at gp+192, three slot counters at gp+193..195)
 * plus a provider registration. 0xB0FC initializes the slots and registers a characteristic
 * whose value callback is 0xB0D0.
 *
 *   provider[+72](buf, 0, n) : read entry, provider[+128](cb) : register (returns handle),
 *   provider[+556](handle, 1, 1600) : start/notify (tail)
 *
 *   0xB0BA(): tail provider_read(0x2000BEE0, 0, 12);
 *   0xB0D0(a0, flag):
 *     if (!(flag & 1)) return 0;
 *     for (i = 1..3) if (slot[i] <= 2) slot[i]++;    // bump gp+193..195
 *     return flag ^ 1;
 *   0xB0FC():
 *     provider_read(&gp192[0], 0, 4);
 *     gp192[1] = 3; gp192[2] = 3; gp192[3] = 3;
 *     h = provider_register(&0xB0D0);
 *     gp192[0] = h;
 *     tail provider_start(h, 1, 1600);
 */
#include <stdint.h>

typedef uint32_t (*provread)(void *buf, uint32_t a1, uint32_t a2);
typedef uint32_t (*provreg)(uint32_t (*cb)(uint32_t, uint32_t));
typedef uint32_t (*provstart)(uint32_t handle, uint32_t a1, uint32_t a2);

#define PROV_72  (*(provread  *)0x40048u)
#define PROV_128 (*(provreg   *)0x40080u)
#define PROV_556 (*(provstart *)0x4022Cu)

extern uint8_t g_gp192[4];   /* [gp+192]=handle, [gp+193..195]=slot counters */

uint32_t provider_read12_b0ba(void) {
    return PROV_72((void *)0x2000BEE0u, 0u, 12u);
}

uint32_t cfg_value_cb_b0d0(uint32_t a0, uint32_t flag) {
    (void)a0;
    if (!(flag & 1u)) return 0;
    for (int i = 1; i <= 3; i++) {
        if (g_gp192[i] <= 2u) g_gp192[i]++;
    }
    return flag ^ 1u;
}

uint32_t cfg_register_b0fc(void) {
    PROV_72(&g_gp192[0], 0u, 4u);
    g_gp192[1] = 3; g_gp192[2] = 3; g_gp192[3] = 3;
    uint32_t h = PROV_128(&cfg_value_cb_b0d0);
    g_gp192[0] = (uint8_t)h;
    return PROV_556(h, 1u, 1600u);
}
