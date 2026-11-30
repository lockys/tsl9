/* Readable C for original v4.1.60 0x13052..0x13082 (image base 0x8000): snapshots the 256-byte block at RAM
 * 0x2000C694 into a local buffer and hands it to the transmit routine 0x9C0A targeting 0x8077600. Structurally this
 * is the same snapshot-and-send shape as 0x12E54, only with a different source block and transmit target. Offline
 * structural description only. */
#include <stdint.h>

typedef struct {
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} st2_env_t;

#define BLOCK  0x2000C694u
#define TARGET 0x8077600u

void snapshot2_transmit(const st2_env_t *e) {
    uint8_t buf[256];
    e->copy(buf, (const void *)BLOCK, 256);
    e->transmit_9c0a(TARGET, buf);
}
