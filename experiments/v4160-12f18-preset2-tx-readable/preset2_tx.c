/* Readable C for original v4.1.60 0x12F18..0x12F78 (image base 0x8000): clears the 256-byte block at RAM 0x2000C30C,
 * sets its last byte to 90, then snapshots and transmits it via 0x9C0A targeting 0x8077800. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);         /* +72 */
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} p2_env_t;

#define BLOCK  0x2000C30Cu
#define TARGET 0x8077800u

void preset2_init_transmit(const p2_env_t *e, uint8_t *block /* 0x2000C30C */) {
    e->fill(block, 0, 256);
    block[255] = 90;

    {
        uint8_t buf[256];
        e->copy(buf, block, 256);
        e->transmit_9c0a(TARGET, buf);
    }
}
