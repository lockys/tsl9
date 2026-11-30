/* Readable C for original v4.1.60 0x12E86..0x12F16 (image base 0x8000): loads a fixed preset into the 256-byte block
 * at RAM 0x2000C494 (five constant words at offset 0 plus byte 255 = 90, rest zero), then snapshots the block and
 * transmits it via 0x9C0A targeting 0x8077900. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);         /* +72 */
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} pt_env_t;

#define BLOCK  0x2000C494u
#define TARGET 0x8077900u

void preset_init_transmit(const pt_env_t *e, uint8_t *block /* 0x2000C494 */) {
    e->fill(block, 0, 256);
    *(uint32_t *)(block + 0)  = 0x0B431402u;
    *(uint32_t *)(block + 4)  = 0x0D450C44u;
    *(uint32_t *)(block + 8)  = 0x2B0C2C0Au;
    *(uint32_t *)(block + 12) = 0x5F1F501Eu;
    *(uint32_t *)(block + 16) = 0x2A211E20u;
    block[255] = 90;

    {
        uint8_t buf[256];
        e->copy(buf, block, 256);
        e->transmit_9c0a(TARGET, buf);
    }
}
