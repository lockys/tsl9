#include <stdint.h>

/* The preceding opaque bytes are kept separate from the typed 20-byte table. */
#ifndef PREFIX_SIZE
#define PREFIX_SIZE 4
#endif
#ifdef __cplusplus
extern "C" {
#endif
extern const uint8_t tsl9_opaque_prefix_1a6a0[PREFIX_SIZE];
__attribute__((used, aligned(1), section(".rodata.typed_prefix")))
const uint8_t tsl9_opaque_prefix_1a6a0[PREFIX_SIZE] = {0};
#if PREFIX_SIZE == 4
/* Compatibility witness: spans both adjacent diagnostic sections. */
__asm__(".globl tsl9_opaque_gap_0001a6a0\n"
        ".type tsl9_opaque_gap_0001a6a0,@object\n"
        ".set tsl9_opaque_gap_0001a6a0,tsl9_opaque_prefix_1a6a0\n"
        ".size tsl9_opaque_gap_0001a6a0,24\n");
#endif
#ifdef __cplusplus
}
#endif
