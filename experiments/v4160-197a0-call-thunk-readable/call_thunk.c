/* Readable C for original v4.1.60 0x197A0..0x197B6 (image base 0x8000): a small argument-reordering thunk.
 * It takes three values (a0, a1, a2) plus a function pointer in a5, and tail-forwards them in a different order:
 * it calls fn(a2, a0, a1 << 2) and always returns 0. Incoming a3/a4 are ignored. Offline structural description only. */
#include <stdint.h>

/* fn is the pointer passed in register a5 */
uint32_t call_thunk_197a0(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4,
                          void (*fn)(uint32_t, uint32_t, uint32_t)) {
    (void)a3;
    (void)a4;
    fn(a2, a0, a1 << 2);
    return 0;
}
