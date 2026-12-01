/* Readable C for original v4.1.60 functions 0xD0EE, 0xD104, 0xD14A, 0xD190, 0xD196 and 0xD1A8
 * (image base 0x8000). Offline structural description only.
 *
 * A 4-byte "last seen" snapshot block at [gp+232..235] with two change detectors (reading
 * different record offsets), two provider-table reads that refill it, and two pointer getters.
 *
 *   provider[+72](buf, 0, n) : read entry (tail), 0x13C4E() : change-notify (tail)
 *
 *   0xD0EE(): tail provider_read(0x2000BF38, 0, 16);
 *   0xD104(rec): if snapshot != {rec[3],rec[4],rec[5],rec[6]} update + tail 0x13C4E; else return.
 *   0xD14A(rec): if snapshot != {rec[3],rec[5],rec[7],rec[9]} update + tail 0x13C4E; else return.
 *   0xD190(): return &[gp+232];
 *   0xD196(): tail provider_read(&[gp+232], 0, 4);
 *   0xD1A8(): return (void*)0x2000BF48;
 */
#include <stdint.h>

typedef uint32_t (*provfn3)(void *buf, uint32_t a1, uint32_t a2);
#define PROV_SLOT72 (*(provfn3 *)0x40048u)   /* 0x40000 + 72 : read entry */

extern uint8_t g_snap[4];   /* [gp+232..235] */
extern uint32_t notify_13c4e(void);

uint32_t provider_read16_d0ee(void) {
    return PROV_SLOT72((void *)0x2000BF38u, 0u, 16u);
}

static uint32_t detect(uint8_t a, uint8_t b, uint8_t c, uint8_t d) {
    if (g_snap[0] == a && g_snap[1] == b && g_snap[2] == c && g_snap[3] == d) {
        return 0;                       /* unchanged */
    }
    g_snap[0] = a; g_snap[1] = b; g_snap[2] = c; g_snap[3] = d;
    return notify_13c4e();              /* tail */
}

uint32_t change_detect_0346_d104(const uint8_t *rec) {
    return detect(rec[3], rec[4], rec[5], rec[6]);
}

uint32_t change_detect_0357_d14a(const uint8_t *rec) {
    return detect(rec[3], rec[5], rec[7], rec[9]);
}

uint8_t *snapshot_ptr_d190(void) {
    return g_snap;
}

uint32_t provider_read4_d196(void) {
    return PROV_SLOT72(g_snap, 0u, 4u);
}

void *buf_ptr_d1a8(void) {
    return (void *)0x2000BF48u;
}
