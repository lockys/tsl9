/* Readable C for original v4.1.60 0x12F7A.. (image base 0x8000): loads a fixed preset into the 256-byte block at RAM
 * 0x2000C594, then snapshots and transmits it via 0x9C0A targeting 0x8077700. The original builds the words with
 * and/or idioms over the freshly-zeroed block, so they reduce to the constants below. Offline structural description
 * only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);         /* +72 */
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} p3_env_t;

#define BLOCK  0x2000C594u
#define TARGET 0x8077700u

void preset3_init_transmit(const p3_env_t *e, uint8_t *block /* 0x2000C594 */) {
    static const uint32_t WORDS[12] = {
        0xFF000000u, 0x99800300u, 0x0000FF04u, 0x049AA023u,
        0x030000FFu, 0xFF089B00u, 0xA0230000u, 0x00FF089Cu,
        0x9F000300u, 0xFF00FF0Cu, 0x0C9E9803u, 0x03FF00FFu,
    };
    e->fill(block, 0, 256);
    for (int i = 0; i < 12; i++)
        *(uint32_t *)(block + 4 * i) = WORDS[i];
    block[255] = 90;

    {
        uint8_t buf[256];
        e->copy(buf, block, 256);
        e->transmit_9c0a(TARGET, buf);
    }
}
