/* Readable C for original v4.1.60 function at 0xA38E..0xA3CA (image base 0x8000).
 * A boolean decision helper that combines a small counter (gp[357]) with the results of two
 * status queries (0x8202 and 0xABF2) and returns a 1-bit verdict. It is used on the connection
 * retry / accept path (callers at 0xA3FA etc.). Offline structural description only.
 *
 *   0xA38E():
 *     n  = (uint8)gp[357] - 1;         // decremented counter, kept as a byte
 *     sA = status_8202();              // first status query
 *     n &= 0xFF;
 *     if ((uint8)n > 1) {              // counter still high
 *         return (sA != 0) ? 0 : 1;    // busy unless sA clear
 *     }
 *     sB = status_abf2();              // second status query
 *     if (sB != 0) {
 *         return (sA != 0) ? (sA & 1) : 1;
 *     }
 *     return sA & 1;
 */
#include <stdint.h>

typedef struct {
    uint32_t (*status_8202)(void);   /* 0x8202 */
    uint32_t (*status_abf2)(void);   /* 0xABF2 */
    uint8_t   counter_357;           /* gp[357] */
} retry_env_t;

uint32_t retry_decision_a38e(const retry_env_t *e) {
    uint32_t n = (uint32_t)(uint8_t)(e->counter_357 - 1);
    uint32_t sA = e->status_8202();
    n &= 0xFFu;

    if (n > 1u) {
        return (sA != 0u) ? 0u : 1u;
    }

    uint32_t sB = e->status_abf2();
    if (sB != 0u) {
        return (sA != 0u) ? (sA & 1u) : 1u;
    }
    return sA & 1u;
}
