/* Readable C for original v4.1.60 function at 0xED36..0xEDA4 (image base 0x8000).
 * A notification-enable handler (CCCD-style). It latches the requested flag at gp[264]; on a 0<->1
 * transition (and only if the link permits, conn[8] & 64) it records the state via 0xBD5A, builds a
 * 12-byte packet from slot 9 with the state folded into bit 2 of buf[3], and sends it via 0x12A08
 * when the slot carries a payload. Offline structural description only. conn = *(uint8_t**)(gp+84).
 *
 *   0xED36(sub):
 *     if ((conn[8] & 64) == 0) return;
 *     if (gp[264] == sub) return;                 // no change
 *     if ((gp[264]==1 && sub==0) || (gp[264]==0 && sub==1)) {   // 0<->1 transition
 *         set_state_bd5a(sub != 0 ? 1 : 0);
 *         slot_copy_82a8(1, 9, buf);
 *         buf[3] = (buf[3] & ~4) | ((sub & 1) << 2);
 *         if (buf[2] != 0) send_12a08(buf);
 *     }
 *     gp[264] = sub;
 */
#include <stdint.h>

extern uint8_t  g264;      /* gp[264] */
extern uint8_t *g_conn;    /* *(uint8_t**)(gp+84) */

typedef struct {
    void (*set_state_bd5a)(uint32_t v);                            /* 0xBD5A */
    void (*slot_copy_82a8)(uint32_t dir, uint32_t idx, void *buf); /* 0x82A8 */
    void (*send_12a08)(const void *buf);                           /* 0x12A08 */
} notify_env_t;

void notify_enable_ed36(const notify_env_t *e, uint32_t sub) {
    if ((g_conn[8] & 64u) == 0u) {
        return;
    }
    if (g264 == (uint8_t)sub) {
        return;
    }
    if ((g264 == 1u && sub == 0u) || (g264 == 0u && sub == 1u)) {
        e->set_state_bd5a(sub != 0u ? 1u : 0u);
        uint8_t buf[12];
        e->slot_copy_82a8(1, 9, buf);
        buf[3] = (uint8_t)((buf[3] & ~4u) | ((sub & 1u) << 2));
        if (buf[2] != 0u) {
            e->send_12a08(buf);
        }
    }
    g264 = (uint8_t)sub;
}
