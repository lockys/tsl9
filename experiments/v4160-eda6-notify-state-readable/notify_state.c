/* Readable C for original v4.1.60 function at 0xEDA6..0xEDF0 (image base 0x8000).
 * A notification-subscription state handler: it latches the requested subscription flag at gp[266]
 * and, when the connection permits (conn[8] & 32) and the state actually changes, enables or
 * disables the notification stream via 0xCC78 (with 0xCC82 as a readiness query on enable).
 * Offline structural description only.  conn = *(uint8_t**)(gp+84).
 *
 *   0xEDA6(sub):
 *     if (gp[266] == sub) return;        // no change
 *     gp[266] = sub;
 *     if ((conn[8] & 32) == 0) return;   // feature not permitted on this link
 *     if (sub != 0) {
 *         gp[265] = (query_cc82() ^ 1) & 0xFF;
 *         if (gp[265] == 0) return;
 *         tail stream_cc78(1);           // enable
 *     } else {
 *         if (gp[265] != 0) tail stream_cc78(0);   // disable
 *     }
 */
#include <stdint.h>

extern uint8_t  g266, g265;   /* gp[266], gp[265] */
extern uint8_t *g_conn;       /* *(uint8_t**)(gp+84) */

typedef struct {
    uint32_t (*query_cc82)(void);          /* 0xCC82 */
    void     (*stream_cc78)(uint32_t on);  /* 0xCC78 */
} notify_env_t;

void notify_state_eda6(const notify_env_t *e, uint32_t sub) {
    if (g266 == (uint8_t)sub) {
        return;
    }
    g266 = (uint8_t)sub;
    if ((g_conn[8] & 32u) == 0u) {
        return;
    }
    if (sub != 0u) {
        g265 = (uint8_t)((e->query_cc82() ^ 1u) & 0xFFu);
        if (g265 == 0u) {
            return;
        }
        e->stream_cc78(1);    /* tail: enable */
    } else {
        if (g265 != 0u) {
            e->stream_cc78(0);  /* tail: disable */
        }
    }
}
