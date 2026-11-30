/* Readable C for original v4.1.60 0x12F7E..0x1304E (image base 0x8000): build a 48-byte service descriptor at RAM
 * 0x2000C594 and hand off to the flash writer 0x12F48. It zeroes a 256-byte block, then for each descriptor word does a
 * read-modify-write (existing & mask) | const; because the block was just zeroed every word reduces to its constant, so
 * the descriptor is the fixed 12-word pattern below. It also writes a 0 at +48 and the 0x5A validity marker at +255,
 * then tail-calls 0x12F48 to copy and commit the block to flash. Offline structural description only. */
#include <stdint.h>

#define DESC ((volatile uint8_t *)0x2000C594u)

typedef struct {
    void (*fill)(void *dst, int val, uint32_t n);  /* provider +72 */
    void (*flash_12f48)(void);                     /* 0x12F48 (tail) */
} md_env_t;

static const uint32_t DESC_WORDS[12] = {
    0xFF000000u, 0x99800300u, 0x0000FF04u, 0x049AA023u, 0x030000FFu, 0xFF089B00u,
    0xA0230000u, 0x00FF089Cu, 0x9F000300u, 0xFF00FF0Cu, 0x0C9E9803u, 0x03FF00FFu,
};

void masked_desc_init_12f7e(const md_env_t *e) {
    e->fill((void *)DESC, 0, 256);

    volatile uint32_t *w = (volatile uint32_t *)DESC;
    for (int i = 0; i < 12; i++)
        w[i] = DESC_WORDS[i];   /* (0 & mask) | const == const on the zeroed block */
    DESC[48] = 0;
    DESC[255] = 0x5A;           /* validity marker */

    e->flash_12f48();   /* tail: copy 0x2000C594 and commit to flash */
}
