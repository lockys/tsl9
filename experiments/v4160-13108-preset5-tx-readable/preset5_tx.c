/* Readable C for original v4.1.60 0x13108..0x13136 and its tail target 0x130D6..0x13106 (image base 0x8000): clears
 * the first 133 bytes of the block at RAM 0x2000C40C, sets block[132]=90, then tail-calls the snapshot-and-transmit at
 * 0x130D6, which copies those 133 bytes into a local buffer and sends them via 0x9C0A to 0x8077500. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);         /* +72 */
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} p5_env_t;

#define BLOCK  0x2000C40Cu
#define TARGET 0x8077500u
#define LEN    133u

void preset5_init_transmit(const p5_env_t *e, uint8_t *block /* 0x2000C40C */) {
    e->fill(block, 0, LEN);
    block[132] = 90;

    /* tail-call 0x130D6: snapshot the first 133 bytes and transmit */
    {
        uint8_t buf[LEN];
        e->copy(buf, block, LEN);
        e->transmit_9c0a(TARGET, buf);
    }
}
