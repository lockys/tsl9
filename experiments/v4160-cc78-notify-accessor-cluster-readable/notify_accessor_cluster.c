/* Readable C for original v4.1.60 functions 0xCC78 / 0xCC82 / 0xCC8C (image base 0x8000).
 * A notification-stream state byte at 0x2000BF25 with a setter/getter, and the stream stop/notify
 * handler. Offline structural description only.
 *
 *   0xCC78(v): [0x2000BF25] = v;
 *   0xCC82() : return (uint8)[0x2000BF25];
 *   0xCC8C(a0, a1):
 *     [0x2000BF29] = 0;
 *     sub_c7aa();
 *     if (a0 == 0) [0x2000BF25] = 0;
 *     if (a1 != 0) sub_9792(a0);
 *     tail deferred_13d48(0);
 */
#include <stdint.h>

extern uint8_t g_bf25;   /* [0x2000BF25] */
extern uint8_t g_bf29;   /* [0x2000BF29] */

typedef struct {
    void (*sub_c7aa)(void);               /* 0xC7AA */
    void (*sub_9792)(uint32_t v);         /* 0x9792 */
    void (*deferred_13d48)(uint32_t z);   /* 0x13D48 */
} notify_env_t;

void stream_state_set_cc78(uint32_t v) { g_bf25 = (uint8_t)v; }
uint32_t stream_state_get_cc82(void) { return g_bf25; }

void stream_stop_cc8c(const notify_env_t *e, uint32_t a0, uint32_t a1) {
    g_bf29 = 0;
    e->sub_c7aa();
    if (a0 == 0u) {
        g_bf25 = 0;
    }
    if (a1 != 0u) {
        e->sub_9792(a0);
    }
    e->deferred_13d48(0);   /* tail */
}
