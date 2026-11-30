/* Readable C for original v4.1.60 0x16CC4..0x16DA8 (image base 0x8000): submits a configuration for `which` (must be 1
 * or 2, else returns). It zero-fills a 12-byte buffer and copies up to 12 bytes of the caller's source into it, sends
 * a few fixed I/O sequences, then for each of 6 halfwords of the buffer builds a 4-byte record {v>>3, (v<<5)&0xFF, 0,
 * 0} (v = halfword & 0x7FF) and sends it with a fixed selector (0x00,0x04,0x08,0x10,0x14,0x18) via io_write_block
 * (0x168DE), and finishes with send_poll(which, 0) (0x169DC) and 0x16858(which, arg4). Offline structural description
 * only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);                       /* +72 */
    void *(*copy)(void *dst, const void *src, uint32_t n);                 /* +76 */
    uint32_t (*send_poll_169dc)(uint32_t which, uint32_t want);            /* 0x169DC */
    void (*io2_16a30)(uint32_t which, uint32_t a1, uint32_t a2);           /* 0x16A30 */
    void (*io_write_block_168de)(uint32_t which, uint32_t sel, const void *rec, uint32_t len);  /* 0x168DE */
    void (*finish_16858)(uint32_t which, uint32_t arg4);                   /* 0x16858 */
} sc_env_t;

void submit_config_16cc4(const sc_env_t *e, uint32_t which, const uint8_t *src, uint32_t len, uint32_t arg4) {
    if ((uint8_t)(which - 1) > 1)
        return;

    uint8_t buf[12];
    e->fill(buf, 0, 12);
    e->copy(buf, src, len <= 12 ? (len & 0xff) : 12);

    e->send_poll_169dc(which, 128);
    e->io2_16a30(which, 96, 32);
    e->io2_16a30(which, 112, 32);

    static const uint8_t SEL[6] = { 0x00, 0x04, 0x08, 0x10, 0x14, 0x18 };
    for (int i = 0; i < 6; i++) {
        uint32_t v = (buf[i * 2] | (buf[i * 2 + 1] << 8)) & 0x7FFu;
        uint8_t rec[4] = { (uint8_t)(v >> 3), (uint8_t)(v << 5), 0, 0 };
        e->io_write_block_168de(which, SEL[i], rec, 4);
    }

    e->send_poll_169dc(which, 0);
    e->finish_16858(which, arg4);
}
