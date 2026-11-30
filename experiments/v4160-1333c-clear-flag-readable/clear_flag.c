/* Readable C for original v4.1.60 0x1333C..0x13344 (image base 0x8000): clears a single flag byte at RAM 0x2000C794
 * (the byte immediately after the 256-byte slot-E preset block at 0x2000C694) and returns. Offline structural
 * description only. */
#include <stdint.h>

#define FLAG 0x2000C794u

void clear_presets_dirty_flag(void) {
    *(volatile uint8_t *)FLAG = 0;
}
