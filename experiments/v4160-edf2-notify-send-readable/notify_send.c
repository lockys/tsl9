/* Readable C for original v4.1.60 function at 0xEDF2..0xEE2E (image base 0x8000).
 * Builds and sends a 12-byte notification packet: it copies slot 9 into a stack buffer, toggles a
 * persistent 1-bit sequence flag at 0x2000BF8C and folds it into bit 2 of buffer[3], then sends the
 * buffer via 0x12A08. Offline structural description only.
 *
 *   0xEDF2():
 *     slot_copy_82a8(1, 9, buf);                  // buf[0..11] = slot 9
 *     seq = ([0x2000BF8C] ^= 1) & 1;              // toggle persistent sequence bit
 *     buf[3] = (buf[3] & ~4) | (seq << 2);        // fold seq into bit 2
 *     send_12a08(buf);
 */
#include <stdint.h>

extern uint8_t g_seqBF8C;   /* [0x2000BF8C] */

typedef struct {
    void (*slot_copy_82a8)(uint32_t dir, uint32_t idx, void *buf);   /* 0x82A8 */
    void (*send_12a08)(const void *buf);                             /* 0x12A08 */
} send_env_t;

void notify_send_edf2(const send_env_t *e) {
    uint8_t buf[12];
    e->slot_copy_82a8(1, 9, buf);

    g_seqBF8C = (uint8_t)(g_seqBF8C ^ 1u);
    uint32_t seq = g_seqBF8C & 1u;
    buf[3] = (uint8_t)((buf[3] & ~4u) | (seq << 2));

    e->send_12a08(buf);
}
