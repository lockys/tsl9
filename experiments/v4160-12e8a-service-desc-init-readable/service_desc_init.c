/* Readable C for original v4.1.60 0x12E8A..0x12EE2 (image base 0x8000): initialise a service descriptor block. It
 * zeroes a 256-byte block at RAM 0x2000C494, writes a fixed 5-word descriptor (a 128-bit+ UUID-like value) and a
 * validity marker (0x5A) at offset 255, then tail-calls 0x12E54 to register it. Offline structural description only. */
#include <stdint.h>

#define DESC ((volatile uint8_t *)0x2000C494u)

typedef struct {
    void (*fill)(void *dst, int val, uint32_t n);  /* provider +72 */
    void (*register_12e54)(void);                  /* 0x12E54 (tail) */
} sd_env_t;

/* the fixed descriptor words written at 0x2000C494 + {0,4,8,12,16} */
static const uint32_t DESC_WORDS[5] = {
    0xB431402u, 0xD450C44u, 0x2B0C2C0Au, 0x5F1F501Eu, 0x2A211E20u,
};

void service_desc_init_12e8a(const sd_env_t *e) {
    e->fill((void *)DESC, 0, 256);

    volatile uint32_t *w = (volatile uint32_t *)DESC;
    w[0] = DESC_WORDS[0];
    w[1] = DESC_WORDS[1];
    w[2] = DESC_WORDS[2];
    w[3] = DESC_WORDS[3];
    w[4] = DESC_WORDS[4];
    DESC[255] = 0x5A;   /* validity marker (90) */

    e->register_12e54();   /* tail call */
}
