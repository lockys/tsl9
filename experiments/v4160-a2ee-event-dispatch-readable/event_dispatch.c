/* Readable C for original v4.1.60 function at 0xA2EE..0xA37A (image base 0x8000).
 * The BLE event dispatcher. It reads a state selector (0x829E); for the non-"1" state it forwards
 * to 0x10816; for state 1 it reads the connection role (0x81DE) and, per role bits, runs the
 * connection command dispatcher (0xA204) and/or arms a periodic-poll timer (callback 0x9F74) when
 * the link is ready. Offline structural description only.  conn = *(uint8_t**)(gp+84).
 */
#include <stdint.h>

extern uint8_t  g175, g176;    /* gp[175], gp[176] */
extern uint8_t *g_conn;        /* *(uint8_t**)(gp+84) */

extern void     set_flag175_clear_9f74(void);   /* 0x9F74 (scheduler callback) */

typedef struct {
    uint32_t (*state_829e)(void);                 /* 0x829E */
    uint32_t (*role_81de)(void);                  /* 0x81DE */
    void     (*conn_dispatch_a204)(uint32_t a);   /* 0xA204 */
    uint32_t (*ready_821e)(uint32_t which);       /* 0x821E */
    void     (*forward_10816)(uint32_t a);        /* 0x10816 */
    void     (*scheduler_add_9124)(void (*cb)(void), uint32_t flag, uint32_t delay, uint32_t ctx);
} evt_env_t;

void event_dispatch_a2ee(const evt_env_t *e, uint32_t s0) {
    uint32_t state = e->state_829e();
    if (state != 1u) {
        e->forward_10816(s0);            /* tail */
        return;
    }

    uint32_t role = e->role_81de();
    if (role & 1u) {
        e->conn_dispatch_a204(s0);
    }
    if (role & 2u) {
        if (e->ready_821e(2) != 0u && s0 != 0u && (g_conn[3] & 15u) != 15u) {
            g176 = (uint8_t)((g176 + 1) & 3);
            g175 = 1;
            e->scheduler_add_9124(&set_flag175_clear_9f74, 0, s0 * 1000u, 0);   /* tail */
        }
    }
}
