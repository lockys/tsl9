#include <stdint.h>

#ifdef __cplusplus
extern "C"
#endif
uint32_t candidate_cd44(void)
{
    return *(volatile uint8_t *)(uintptr_t)UINT32_C(0x2000bf26);
}
