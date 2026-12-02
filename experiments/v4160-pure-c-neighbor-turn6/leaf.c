#include <stdint.h>
#ifdef __cplusplus
extern "C"
#endif
__attribute__((used,noinline,section(".leaf")))
uint32_t leaf(void) {
#ifdef NEGATIVE
    return *(volatile const uint16_t *)(uintptr_t)0x2000bf64u;
#else
    return *(volatile const uint16_t *)(uintptr_t)0x2000bf62u;
#endif
}
