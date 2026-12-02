#include <stdint.h>

#ifdef __cplusplus
extern "C"
#endif
unsigned leaf(void)
{
#ifdef NEGATIVE
    return *(volatile const uint8_t *)(uintptr_t)0x2000bf46u;
#else
    return *(volatile const uint8_t *)(uintptr_t)0x2000bf45u;
#endif
}
