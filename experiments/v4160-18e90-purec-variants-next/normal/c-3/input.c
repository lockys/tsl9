#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define REG (*(volatile uint32_t *)(uintptr_t)0x4002200cu)
uint32_t candidate_18e90_direct(uint32_t v) {
#if CASE == 1
    REG = v; return v;
#elif CASE == 2
    uint32_t t = v; REG = t; return t;
#elif CASE == 3
    const uint32_t t = v; REG = t; return v;
#elif CASE == 4
    volatile uint32_t t = v; REG = t; return v;
#elif CASE == 5
    volatile uint32_t t = v; REG = v; return t;
#elif CASE == 6
    volatile uint32_t * volatile p = (volatile uint32_t *)(uintptr_t)0x4002200cu; *p = v; return v;
#elif CASE == 7
    uintptr_t a = (uintptr_t)0x4002200cu; *(volatile uint32_t *)a = v; return v;
#elif CASE == 8
    uintptr_t a = (uintptr_t)0x40022000u; a += 12u; *(volatile uint32_t *)a = v; return v;
#elif CASE == 9
    uint32_t t = v ^ UINT32_C(0xffffffff); REG = ~t; return v;
#elif CASE == 10
    uint32_t t = v + UINT32_C(1); REG = t - UINT32_C(1); return v;
#elif CASE == 11
    uint32_t t = v & UINT32_C(0xffff); REG = t | (v & UINT32_C(0xffff0000)); return v;
#elif CASE == 12
    uint32_t t = (v << 1) | (v >> 31); REG = (t >> 1) | (t << 31); return v;
#elif CASE == 13
    REG = v; return v + UINT32_C(0);
#elif CASE == 14
    REG = v; return (v ^ UINT32_C(0xffffffff)) ^ UINT32_C(0xffffffff);
#elif CASE == 15
    return (REG = v);
#elif CASE == 16
    REG = v; return REG;
#elif CASE == 17
    if (v & UINT32_C(1)) { REG = v; } else { REG = v; } return v;
#elif CASE == 18
    uint32_t t; if (v) t = v; else t = 0; REG = t; return v;
#elif CASE == 19
    uint32_t t = v; REG = v; t += UINT32_C(1); return t - UINT32_C(1);
#elif CASE == 20
    volatile uint32_t t = v; REG = t; return t;
#elif CASE == 21
    const volatile uint32_t *p = (const volatile uint32_t *)(uintptr_t)0x4002200cu; (void)*p; REG = v; return v;
#elif CASE == 22
    volatile uint32_t *p = (volatile uint32_t *)(uintptr_t)0x4002200cu; *p = v; return *p;
#elif CASE == 23
    REG = v; return v ? v : UINT32_C(0);
#elif CASE == 24
    uint32_t t = (v & UINT32_C(0xffff)) | (v & UINT32_C(0xffff0000)); REG = t; return t;
#elif CASE == 25
    struct local { uint32_t x; } t = {v}; REG = t.x; return t.x;
#elif CASE == 26
    volatile uint32_t t = (uint32_t)(uintptr_t)0x4002200cu; *(volatile uint32_t *)(uintptr_t)t = v; return v;
#elif CASE == 27
    uint32_t t = v - UINT32_C(1); REG = t + UINT32_C(1); return v;
#elif CASE == 28
    uint32_t t = v; REG = t; return (uint32_t)(uintptr_t)t;
#else
#error unsupported case
#endif
}
#ifdef __cplusplus
}
#endif
