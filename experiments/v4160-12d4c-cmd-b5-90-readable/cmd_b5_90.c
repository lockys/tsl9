/* Readable C for original v4.1.60 0x12D4C..0x12D76 (image base 0x8000): the RX-consumer handler for a type-1
 * "04 B5 62 5A" record. When byte 6 is 85 it echoes the record back via frame_send (0x12A08) with byte 6 set to 86 and
 * byte 11 cleared. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*frame_send)(const uint8_t *frame);               /* 0x12A08 */
} cn_env_t;

void cmd_byte5_90(const cn_env_t *e, const uint8_t *buf) {
    if (buf[6] != 85) return;
    {
        uint8_t out[12];
        e->copy(out, buf, 12);
        out[6] = 86;
        out[11] = 0;
        e->frame_send(out);
    }
}
