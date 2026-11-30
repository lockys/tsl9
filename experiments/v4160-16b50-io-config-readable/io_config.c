/* Readable C for original v4.1.60 0x16B50..0x16B7A (image base 0x8000): builds a small local buffer
 * {0x20, 0x24, _, _, 0xFF, 0xE0, 0x00, 0x00} (halfword 0x2420 at offset 0, word 0x0000E0FF at offset 4), then calls
 * io_write_block (0x168DE) with the selector byte buf[idx] and the 4-byte payload at offset 4 ({0xFF,0xE0,0x00,0x00}).
 * In practice called with idx 0 (selector 0x20) and idx 1 (selector 0x24). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*io_write_block_168de)(uint32_t which, uint32_t sel, const void *payload, uint32_t len);  /* 0x168DE */
} cf_env_t;

void io_config_16b50(const cf_env_t *e, uint32_t which, uint32_t idx) {
    uint8_t buf[8] = { 0x20, 0x24, 0, 0, 0xFF, 0xE0, 0x00, 0x00 };
    e->io_write_block_168de(which, buf[idx & 7], &buf[4], 4);
}
