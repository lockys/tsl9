/* Readable C for original v4.1.60 0x1787C..0x178F6 (image base 0x8000): append a 7-byte record to a ring buffer and
 * conditionally arm the retry. The ring control block lives at RAM 0x2000C8AC:
 *   byte[1] = write index (mod 16);  byte[2] = count/state (also the decision byte);  records start at byte[3]
 *   (7 bytes per slot, 16 slots).
 * Logic (state read once up front):
 *   state = ctrl[2];
 *   if (state <= 15) {                                   // room left
 *       idx = ctrl[1];
 *       provider+76(&ctrl[3 + 7*idx], record, 7);        // store the record
 *       ctrl[1] = (idx + 1) & 15;                        // advance write index
 *       ctrl[2] = state + 1;                             // bump count
 *   }
 *   if (state == 0) tail-call 0x17666(255);              // first record: arm the retry
 *   else return;
 * Offline structural description only. */
#include <stdint.h>

#define CTRL ((volatile uint8_t *)0x2000C8ACu)

typedef struct {
    void *(*copy)(void *dst, const void *src, uint32_t n);  /* provider +76 */
    void (*arm_17666)(uint32_t a0);                         /* 0x17666 (tail) */
} ra_env_t;

void ring_append_1787c(const ra_env_t *e, const void *record) {
    uint8_t state = CTRL[2];

    if (state <= 15) {
        uint8_t idx = CTRL[1];
        e->copy((void *)&CTRL[3 + 7 * idx], record, 7);
        CTRL[1] = (uint8_t)((idx + 1) & 15);
        CTRL[2] = (uint8_t)(state + 1);
    }

    if (state == 0)
        e->arm_17666(255);   /* tail call: first record armed the retry */
}
