/* Readable C for original v4.1.60 0x09A24..0x09A40 (image base 0x8000): submit a block-transfer descriptor. It builds
 * a 12-byte descriptor on the stack and hands it to the block engine 0x18F88. This is the "0x9A24" fill/transfer helper
 * used throughout the init code (e.g. 0x9A24(0x40010C00, 256, 24)). Offline structural description only.
 *   desc = { .half[0] = (uint16)val, .half[1] = 0, .word[1] = 3, .word[2] = len };
 *   0x18F88(dst, &desc, len);
 * desc.word[1] = 3 is the fixed operation code; val is a 16-bit parameter; len is the byte count. */
#include <stdint.h>

typedef struct {
    uint16_t param;   /* +0  = val (16-bit) */
    uint16_t zero;    /* +2  = 0 */
    uint32_t op;      /* +4  = 3 */
    uint32_t len;     /* +8  = len */
} block_desc_t;

typedef struct {
    void (*submit_18f88)(void *dst, const block_desc_t *desc, uint32_t len);  /* 0x18F88 */
} bd_env_t;

void block_desc_submit_09a24(const bd_env_t *e, void *dst, uint32_t val, uint32_t len) {
    block_desc_t desc;
    desc.param = (uint16_t)val;
    desc.zero = 0;
    desc.op = 3;
    desc.len = len;
    e->submit_18f88(dst, &desc, len);
}
