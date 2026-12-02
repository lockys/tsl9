#ifdef __cplusplus
extern "C"
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile unsigned char *p) {
#define HALF (*(const volatile unsigned short *)(const volatile void *)(p + 8))
#if VARIANT == 0
    if (p[7]) return 0;
    if (HALF) return 0;
    return p[10] == 0;
#elif VARIANT == 1
    return p[7] ? 0 : HALF ? 0 : p[10] == 0;
#elif VARIANT == 2
    unsigned result = 0;
    if (!p[7]) {
        if (!HALF) result = p[10] == 0;
    }
    return result;
#elif VARIANT == 3
    if (p[7] == 0 && HALF == 0) return p[10] == 0;
    return 0;
#elif VARIANT == 4
    switch (p[7] != 0) {
    case 0:
        switch (HALF != 0) {
        case 0: return p[10] == 0;
        default: return 0;
        }
    default: return 0;
    }
#elif VARIANT == 5
    if (p[7]) return 0;
    if (HALF) return 0;
    return 1u ^ (unsigned)(p[10] != 0);
#elif VARIANT == 6
    if (__builtin_expect(p[7] != 0, 0)) return 0;
    if (__builtin_expect(HALF != 0, 0)) return 0;
    return p[10] == 0;
#else
#error unknown variant
#endif
#undef HALF
}
