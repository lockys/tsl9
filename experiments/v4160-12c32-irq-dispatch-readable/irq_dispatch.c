/* Readable C for original v4.1.60 0x12C32..0x12C50 (image base 0x8000): an interrupt handler that reads an incoming
 * packet and dispatches it. It ends with `mret` (return from machine-mode trap). Offline structural description only.
 *   0x18D78(0, &buf);                                   // read the packet into a local buffer
 *   0x12BC8(buf.half[0], &buf[11], buf[10], 0);         // dispatch: command, payload ptr, length, 0
 *   mret;
 * buf.half[0] is the 16-bit command/opcode, buf[10] the payload length, &buf[11] the payload start. */
#include <stdint.h>

typedef struct {
    void (*read_18d78)(uint32_t a1, void *dst);                          /* 0x18D78 */
    void (*dispatch_12bc8)(uint32_t cmd, const void *payload, uint32_t len, uint32_t a3); /* 0x12BC8 */
} irq_env_t;

void irq_dispatch_12c32(const irq_env_t *e) {
    uint8_t buf[24];
    e->read_18d78(0, buf);

    uint16_t cmd = (uint16_t)(buf[0] | (buf[1] << 8));
    e->dispatch_12bc8(cmd, &buf[11], buf[10], 0);
    /* mret */
}
