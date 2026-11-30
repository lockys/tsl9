/* Readable C for original v4.1.60 0x13084..0x130D4 (image base 0x8000): loads a small fixed preset into the 256-byte
 * block at RAM 0x2000C694, then tail-calls the snapshot-and-transmit at 0x13052 (which sends the block via 0x9C0A to
 * 0x8077600). The block is fill-zeroed first, so the and/or idiom on word 0 reduces to a constant. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);         /* +72 */
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} p4_env_t;

#define BLOCK  0x2000C694u
#define TARGET 0x8077600u

void preset4_init_transmit(const p4_env_t *e, uint8_t *block /* 0x2000C694 */) {
    e->fill(block, 0, 256);
    block[255] = 90;
    *(uint32_t *)(block + 0) = 0x00FF0800u;   /* lw;andi 512(=0);or 0x00ff0800 */
    *(uint16_t *)(block + 4) = 0x60FFu;       /* sh */
    block[6] = 20;                            /* sb */

    /* tail-call 0x13052: snapshot the block and transmit */
    {
        uint8_t buf[256];
        e->copy(buf, block, 256);
        e->transmit_9c0a(TARGET, buf);
    }
}
