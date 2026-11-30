/* Readable C for original v4.1.60 function at 0xF14A..0xF1C0 (image base 0x8000).
 * A dual-field connection state-change handler. It checks two 1-bit connection fields
 * (conn[3]&1 and (conn[9]>>5)&1); on a change of the first it runs the notify path (0xE20C when it
 * clears, then 0x17BC4 and an 0x167A6 event code 82/83); on a change of the second it just latches
 * the new value into two state bytes. Offline structural description only.
 *
 *   0xF14A(conn):
 *     f1 = conn[3] & 1;
 *     if ([0x2000BF95] != f1) {
 *         [0x2000BF95] = f1;
 *         if (f1 == 0) sub_e20c();
 *         sub_17bc4(f1);
 *         dispatch_167a6(f1 == 0 ? 83 : 82);
 *     }
 *     f2 = (conn[9] >> 5) & 1;
 *     if ([0x2000BF93] != f2) { [0x2000BF93] = f2; [0x2000BF94] = f2; }
 */
#include <stdint.h>

extern uint8_t g_f1state;   /* [0x2000BF95] */
extern uint8_t g_f2state;   /* [0x2000BF93] */
extern uint8_t g_f2copy;    /* [0x2000BF94] */

typedef struct {
    void (*sub_e20c)(void);                /* 0xE20C */
    void (*sub_17bc4)(uint32_t a);         /* 0x17BC4 */
    void (*dispatch_167a6)(uint32_t code); /* 0x167A6 */
} dual_env_t;

void dual_field_change_f14a(const dual_env_t *e, const uint8_t *conn) {
    uint32_t f1 = conn[3] & 1u;
    if (g_f1state != (uint8_t)f1) {
        g_f1state = (uint8_t)f1;
        if (f1 == 0u) {
            e->sub_e20c();
        }
        e->sub_17bc4(f1);
        e->dispatch_167a6((f1 == 0u) ? 83u : 82u);
    }

    uint32_t f2 = (conn[9] >> 5) & 1u;
    if (g_f2state != (uint8_t)f2) {
        g_f2state = (uint8_t)f2;
        g_f2copy = (uint8_t)f2;
    }
}
