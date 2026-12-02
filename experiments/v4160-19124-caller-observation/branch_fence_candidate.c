/* Research-only candidate: compiler fence is intentional, not device proof. */
#include <stdint.h>
#ifdef __cplusplus
extern "C"
#endif
__attribute__((used, noinline)) uint32_t trial_19124(uint32_t mask, uint32_t enable)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x40021018u;
    if (enable) {
        __atomic_signal_fence(__ATOMIC_ACQUIRE);
        uint32_t value = *reg | mask;
        *reg = value;
        return value;
    } else {
        uint32_t value = *reg & ~mask;
        *reg = value;
        return value;
    }
}
