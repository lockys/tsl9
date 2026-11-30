/* Readable C for original v4.1.60 0x143EA..0x14444 (image base 0x8000): the opcode-175 handler of the command
 * dispatcher's second level. It only proceeds when the value argument is 2. It registers the follow-up 0x13F88 via
 * 0x90B0, parses a big-endian 16-bit value from frame[0..1], and compares it against 0x9334(). If they match it
 * releases via 0x9EF0(), and if the active record (*(gp+84)) has record[4] bit 3 set it clears that bit and transmits
 * via 0x13138, then calls 0x820C(0). In all cases (once val==2) it replies with send_byte(id, 175, match?1:0)
 * (0x13F66). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*register_cb)(void (*fn)(void));                         /* 0x90B0, fn = 0x13F88 */
    uint32_t (*query)(void);                                       /* 0x9334 */
    void (*release)(void);                                         /* 0x9EF0 */
    void (*transmit)(void);                                        /* 0x13138 */
    void (*post)(uint32_t a0);                                     /* 0x820C */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val); /* 0x13F66 */
    void (*followup)(void);                                        /* 0x13F88 */
} c175_env_t;

void cmd_op175(const c175_env_t *e, uint32_t id, const uint8_t *frame, uint32_t val, uint8_t *record) {
    if (val != 2)
        return;

    e->register_cb(e->followup);

    uint16_t want = (uint16_t)((frame[0] << 8) | frame[1]);   /* big-endian */
    uint32_t got = e->query();
    int match = (got == want);

    if (match) {
        e->release();
        if ((record[4] & 8) != 0) {
            record[4] = (uint8_t)(record[4] & ~8);
            e->transmit();
        }
        e->post(0);
    }
    e->send_byte(id, 175, (uint8_t)(match ? 1 : 0));
}
