/* Readable C for original v4.1.60 function at 0xC7AA..0xC7E8 (image base 0x8000).
 * Latches a notification state byte at 0x2000BF26; when it is cleared (a0 == 0) it runs a pending
 * handler (0xFAF8) and, if the connection permits (conn[1] & 4), copies slot 8 into a buffer and
 * sends it (0x12A08) when the slot carries a payload. Offline structural description only.
 * conn = *(uint8_t**)(gp+84).
 *
 *   0xC7AA(a0):
 *     [0x2000BF26] = a0;
 *     if (a0 != 0) return;
 *     sub_faf8();
 *     if ((conn[1] & 4) == 0) return;
 *     slot_copy_82a8(1, 8, buf);
 *     if (buf[2] != 0) send_12a08(buf);
 */
#include <stdint.h>

extern uint8_t  g_bf26;    /* [0x2000BF26] */
extern uint8_t *g_conn;    /* *(uint8_t**)(gp+84) */

typedef struct {
    void (*sub_faf8)(void);                                       /* 0xFAF8 */
    void (*slot_copy_82a8)(uint32_t dir, uint32_t idx, void *buf); /* 0x82A8 */
    void (*send_12a08)(const void *buf);                          /* 0x12A08 */
} sender_env_t;

void notify_sender_c7aa(const sender_env_t *e, uint32_t a0) {
    g_bf26 = (uint8_t)a0;
    if (a0 != 0u) {
        return;
    }
    e->sub_faf8();
    if ((g_conn[1] & 4u) == 0u) {
        return;
    }
    uint8_t buf[12];
    e->slot_copy_82a8(1, 8, buf);
    if (buf[2] != 0u) {
        e->send_12a08(buf);
    }
}
