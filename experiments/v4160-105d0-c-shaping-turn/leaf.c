#ifdef __cplusplus
extern "C"
#endif
unsigned leaf(const volatile unsigned char *p) {
#define H (*(const volatile unsigned short *)(const volatile void *)(p + 8))
#if VARIANT == 0
    switch (p[7]) { case 0: break; default: return 0; }
    switch (H) { case 0: return (unsigned)(p[10] == 0); default: return 0; }
#elif VARIANT == 1
    if (p[7] == 0) { if (H == 0) { if (p[10] == 0) return 1; } }
    return 0;
#elif VARIANT == 2
    if (p[7] != 0) return 0;
    if (H != 0) return 0;
    if (p[10] != 0) return 0;
    return 1;
#elif VARIANT == 3
    int a = p[7];
    if (a == 0) { int b = H; if (b == 0) { int c = p[10]; return c == 0; } }
    return 0;
#elif VARIANT == 4
    unsigned a = p[7];
    if (a != 0u) return 0u;
    unsigned b = H;
    if (b != 0u) return 0u;
    unsigned c = p[10];
    return (unsigned)(c < 1u);
#elif VARIANT == 5
    if (p[7] == 0) {
        if (H != 0) return 0;
        return !(p[10] > 0);
    }
    return 0;
#elif VARIANT == 6
    switch (p[7] == 0) {
    case 1: switch (H == 0) { case 1: return (p[10] == 0) == 1; default: return 0; }
    default: return 0;
    }
#elif VARIANT == 7
    return (p[7] == 0) && (H == 0) && ((p[10] != 0) == 0);
#else
#error invalid variant
#endif
#undef H
}
