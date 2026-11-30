/* Readable C for original v4.1.60 functions 0xA37C and 0xA2EA (image base 0x8000).
 * Two thin wrappers around the connection state machine. Offline structural description only.
 *
 *   0xA37C(): tail provider+72(&gp[172], 0, 5);   // zero the 5-byte conn-mode state at gp[172]
 *   0xA2EA(): tail conn_dispatch_a204(1);
 */
#include <stdint.h>

extern uint8_t g_connstate172;   /* gp[172] (5-byte region) */

typedef struct {
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
} wrap_env_t;

extern void conn_dispatch_a204(uint32_t arg);   /* 0xA204 */

void conn_state_clear_a37c(const wrap_env_t *e) {
    e->fill_72(&g_connstate172, 0, 5);   /* tail */
}

void conn_dispatch_one_a2ea(void) {
    conn_dispatch_a204(1);               /* tail */
}
