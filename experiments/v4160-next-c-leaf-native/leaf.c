#include <stdint.h>

/* Section/visibility attributes are compiler extensions, not ISO C. */
__attribute__((used, noinline, section(".leaf")))
uint32_t leaf(uint32_t value)
{
#ifdef NEGATIVE
    *(volatile uint32_t *)(uintptr_t)0x40022008u = value;
#else
    *(volatile uint32_t *)(uintptr_t)0x4002200cu = value;
#endif
    return value;
}
