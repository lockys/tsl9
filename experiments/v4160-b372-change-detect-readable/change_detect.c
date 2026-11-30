/* Readable C for original v4.1.60 0xB372..0xB38E and 0xB390..0xB3D8 (image base 0x8000): two change-detection frame
 * processors. Each extracts field(s) from the frame, compares them against a stored copy, and if anything changed
 * updates the stored copy and triggers the throttled refresh 0x13C4E; otherwise it returns.
 *   0xB372 (type 818): watches frame[8] against the stored byte at RAM 0x2000BEF4.
 *   0xB390 (type 524): watches A = ((frame[4]&7)<<8)|frame[3] and B = ((frame[8]&3)<<8)|frame[7] against the stored
 *     halfwords at 0x2000BEF8 and 0x2000BEFA.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*refresh_throttle)(void);   /* 0x13C4E */
} cd_env_t;

/* store8 points at RAM 0x2000BEF4 */
void change_detect_b372(const cd_env_t *e, const uint8_t *frame, uint8_t *store8) {
    if (frame[8] == *store8)
        return;
    *store8 = frame[8];
    e->refresh_throttle();
}

/* storeA/storeB point at RAM 0x2000BEF8 / 0x2000BEFA (halfwords) */
void change_detect_b390(const cd_env_t *e, const uint8_t *frame, uint16_t *storeA, uint16_t *storeB) {
    uint16_t a = (uint16_t)(((frame[4] & 7) << 8) | frame[3]);
    uint16_t b = (uint16_t)(((frame[8] & 3) << 8) | frame[7]);
    if (a == *storeA && b == *storeB)
        return;
    *storeA = a;
    *storeB = b;
    e->refresh_throttle();
}
