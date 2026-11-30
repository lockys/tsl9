/* Readable C for original v4.1.60 function at 0xA204..0xA2E8 (image base 0x8000).
 * The connection command dispatcher. Driven by the conn-mode flag gp[172], a pending-command
 * counter gp[179], the connection role/state bits (conn[4]>>6, conn[9]&3), and latched flags
 * gp[174]/gp[178]/gp[180], it computes a command code and dispatches it (0xB6EA), or on the
 * gp[172] branch issues a fixed command via 0xD05C. Offline structural description only.
 *   conn = *(uint8_t**)(gp+84).
 */
#include <stdint.h>

extern uint8_t  g172, g174, g178, g179, g180;   /* gp[172],[174],[178],[179],[180] */
extern uint8_t *g_conn;                          /* *(uint8_t**)(gp+84) */

typedef struct {
    uint32_t (*status_8202)(void);        /* 0x8202 */
    uint32_t (*role_56)(void);            /* provider +56 */
    void (*cmd_d05c)(uint32_t a, uint32_t b, uint32_t c);   /* 0xD05C */
    void (*dispatch_b6ea)(uint32_t code);                   /* 0xB6EA */
} disp_env_t;

void conn_dispatch_a204(const disp_env_t *e, uint32_t a0) {
    if (g172 != 0) {
        if (a0 == 0) return;
        if (e->status_8202() == 0) return;
        e->cmd_d05c(3, 1, 0);             /* tail */
        return;
    }

    /* g172 == 0 */
    if (a0 == 0) {
        if (g179 == 0) return;
        g179 = (uint8_t)(g179 - 1);
        if (g179 != 0) return;
        g178 = (g178 == 0) ? 1 : 0;       /* toggle, then fall through to the code selection */
    } else {
        if (g179 != 0) return;
        g179 = (uint8_t)a0;

        uint8_t hi = (uint8_t)(g_conn[4] >> 6);
        if (hi == 2)      g180 = (g180 == 0) ? 1 : 0;
        else if (hi == 3) g180 = 3;
        else if (hi == 1) g180 = 1;
        else              g180 = 0;

        uint8_t lo = (uint8_t)(g_conn[9] & 3);
        if (lo == 3)      g178 = (uint8_t)(e->role_56() & 1);
        else if (lo == 1) g178 = 1;
        else if (lo == 0) g178 = 0;
        /* lo == 2: g178 unchanged */
    }

    /* code selection */
    if (g180 != 0) {
        uint32_t code;
        if (g180 == 3) code = (g178 != 0) ? 10u : 12u;
        else           code = (g178 != 0) ? 11u : 9u;
        e->dispatch_b6ea(code);           /* tail */
    } else {
        if (g174 != 0) return;
        e->dispatch_b6ea((g178 != 0) ? 3u : 1u);   /* tail */
    }
}
