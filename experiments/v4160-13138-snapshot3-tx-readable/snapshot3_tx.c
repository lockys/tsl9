/* Readable C for original v4.1.60 0x13138..0x13168 (image base 0x8000): snapshots the first 112 bytes of the block at
 * RAM 0x2000C29C into a local buffer and hands it to the transmit routine 0x9C0A targeting 0x8077A00. Same
 * snapshot-and-send shape as 0x12E54 / 0x13052, with length 112 and its own source block and target. Offline
 * structural description only. */
#include <stdint.h>

typedef struct {
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} st3_env_t;

#define BLOCK  0x2000C29Cu
#define TARGET 0x8077A00u
#define LEN    112u

void snapshot3_transmit(const st3_env_t *e) {
    uint8_t buf[LEN];
    e->copy(buf, (const void *)BLOCK, LEN);
    e->transmit_9c0a(TARGET, buf);
}
