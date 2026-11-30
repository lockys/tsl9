/* Readable C for original v4.1.60 0x16896..0x168DC (image base 0x8000): a polled MMIO byte-transfer primitive over the
 * peripheral at 0x40013000 (status halfword at +8, data halfword at +12). It waits (up to 255 polls) for the TX-ready
 * bit (status & 2); when ready it writes the byte to the data register, then waits (up to 255 polls) for the RX-ready
 * bit (status & 1) and returns the received data register low byte. A timeout in either phase returns 0. Offline
 * structural description only (neutral polled-register transfer).
 */
#include <stdint.h>

#define STATUS ((volatile uint16_t *)0x40013008u)
#define DATA   ((volatile uint16_t *)0x4001300Cu)

uint32_t io_byte_16896(uint16_t byte) {
    for (int i = 255; i > 0; i--) {
        if (*STATUS & 2) {                 /* TX ready */
            *DATA = byte;
            for (int j = 255; j > 0; j--) {
                if (*STATUS & 1)           /* RX ready */
                    return (uint32_t)(*DATA & 0xFF);
            }
            return 0;                      /* RX timeout */
        }
    }
    return 0;                              /* TX timeout */
}
