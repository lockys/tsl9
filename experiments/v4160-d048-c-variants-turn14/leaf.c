#include <stdint.h>
#ifdef __cplusplus
extern "C"
#endif
unsigned leaf(void)
{
#ifdef NEGATIVE
    const uintptr_t address = (uintptr_t)0x2000bf46u;
#else
    const uintptr_t address = (uintptr_t)0x2000bf45u;
#endif
#if VARIANT == 1
    return *(volatile const uint8_t *)address;
#elif VARIANT == 2
    volatile const uint8_t *const p = (volatile const uint8_t *)address;
    const uint8_t value = *p;
    return (unsigned)value;
#elif VARIANT == 3
    return (unsigned)(*(volatile const uint8_t *)address | 0u);
#else
#error Choose a variant
#endif
}
