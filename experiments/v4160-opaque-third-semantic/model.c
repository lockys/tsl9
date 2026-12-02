#include <stdint.h>

/* Outputs represent distinct registers: valid, writable, distinct uint32_t objects.
   Invalid NULL/equal pointers return 0 without writing; 0 is not a continuation. */
uint32_t select_pc(uint16_t input, uint32_t *a4, uint32_t *a5) {
    if (!a4 || !a5 || a4 == a5) return 0;
    *a5 = input;
    *a4 = 0x1000u;
    if (*a5 == *a4) return 0x1482eu;
    *a4 = 0x2000u;
    if (*a5 == *a4) return 0x14838u;
    if (*a5 != 0) return 0x14848u;
    return 0x14812u;
}
