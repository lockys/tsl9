/* Readable C for original v4.1.60 0x12E54..0x12E84 (image base 0x8000): snapshots the 256-byte block at RAM
 * 0x2000C494 into a local buffer and hands it to the transmit routine 0x9C0A targeting 0x8077900. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} st_env_t;

#define BLOCK  0x2000C494u
#define TARGET 0x8077900u

void snapshot_transmit(const st_env_t *e) {
    uint8_t buf[256];
    e->copy(buf, (const void *)BLOCK, 256);
    e->transmit_9c0a(TARGET, buf);
}
