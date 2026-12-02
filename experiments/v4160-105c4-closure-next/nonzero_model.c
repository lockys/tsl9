/* Bounded semantic transcription, not recovered source. Caller checks image and
 * byte-4 entry; RAM is one shared byte-addressed map. write8 must reject absent
 * and ROM addresses. Returns at 0x9124 before its first instruction. */
#include <stdint.h>
typedef int (*write8_fn)(void *, uint32_t, uint8_t);
int nonzero_model(uint32_t r[32], void *ram, write8_fn write8) {
    if (r[0] != 0 || r[1] != 0x10848 || r[8] != 1 || r[10] != 1) return -1;
    r[10] = 0;                       /* 1084c */
    r[1] = 0x10852;                 /* 1084e */
    r[15] = 2;                      /* 820c */
    /* 820e: unsigned 2 < a0 is false */
    r[15] = r[3] + 192u;           /* 8212 */
    r[15] += r[10];                /* 8216 */
    if (write8(ram, r[15] + 1u, 0)) return -1; /* 8218 */
    /* 821c returns to 10852; memory is not snapshotted */
    r[13] = 0;
    r[12] = 2000;
    r[11] = 0;
    r[10] = 0x1085a;
    r[10] -= 154u;
    r[1] = 0x10866;                /* 10862, next PC 9124 */
    return 0;
}
