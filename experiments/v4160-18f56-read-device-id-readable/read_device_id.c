/* Readable C for original v4.1.60 function at 0x18F56..0x18F86 (image base 0x8000).
 * Reads a 6-byte (48-bit) device identifier from the chip's factory information region at
 * 0x1FFFF7E8 / 0x1FFFF7EC and copies it, little-endian, into the caller's 6-byte buffer.
 * (On this RISC-V part the factory info page holds a unique per-chip id; the firmware uses these
 *  six bytes as the device address.) Offline structural description only.
 *
 *   0x18F56(out):
 *     w = [0x1FFFF7E8];                    // first 4 bytes
 *     out[0]=w; out[1]=w>>8; out[2]=w>>16; out[3]=w>>24;
 *     w = [0x1FFFF7EC];                    // low 2 bytes of the next word
 *     out[4]=w; out[5]=w>>8;
 */
#include <stdint.h>

#define INFO_LO ((volatile uint32_t *)0x1FFFF7E8u)
#define INFO_HI ((volatile uint32_t *)0x1FFFF7ECu)

void read_device_id_18f56(uint8_t *out) {
    uint32_t w = *INFO_LO;
    out[0] = (uint8_t)(w);
    out[1] = (uint8_t)(w >> 8);
    out[2] = (uint8_t)(w >> 16);
    out[3] = (uint8_t)(w >> 24);

    w = *INFO_HI;
    out[4] = (uint8_t)(w);
    out[5] = (uint8_t)(w >> 8);
}
