#ifdef __cplusplus
extern "C"
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile unsigned char *p) {
#if VARIANT == 0
    unsigned x = p[4];
    if (x > 14) return 0;
    x = p[5];
    return (x & 0xdfu) == 0x10u || x == 0x20u || x == 0xf4u;
#elif VARIANT == 1
    if (p[4] <= 14) {
        unsigned x = p[5];
        if (x == 0x10 || x == 0x30) return 1;
        if (x == 0x20 || x == 0xf4) return 1;
    }
    return 0;
#elif VARIANT == 2
    unsigned x;
    if (p[4] > 14) goto no;
    x = p[5];
    if (x == 0x10) goto yes;
    if (x == 0x30) goto yes;
    if (x == 0x20) goto yes;
    if (x == 0xf4) goto yes;
no: return 0;
yes: return 1;
#elif VARIANT == 3
    if (p[4] > 14) return 0;
    switch (p[5]) {
    case 0x10: case 0x30: case 0x20: case 0xf4: return 1;
    default: return 0;
    }
#elif VARIANT == 4
    unsigned r = 0;
    if (p[4] <= 14) {
        unsigned x = p[5];
        r = ((x | 0x20u) == 0x30u) || x == 0x20u || x == 0xf4u;
    }
    return r;
#elif VARIANT == 5
    if (p[4] > 14) return 0;
    { unsigned x = p[5];
      return x == 0x10u ? 1u : x == 0x30u ? 1u : x == 0x20u ? 1u : x == 0xf4u; }
#elif VARIANT == 6
    if (p[4] > 14) return 0;
    { unsigned x = p[5];
      return (x == 0x10u) | (x == 0x30u) | (x == 0x20u) | (x == 0xf4u); }
#elif VARIANT == 7
    if (p[4] > 14) return 0;
    { unsigned x = p[5];
      return ((x ^ 0x10u) & 0xdfu) == 0 || x == 0x20u || x == 0xf4u; }
#elif VARIANT == 8 /* deliberately wrong, negative control only */
    if (p[4] > 14) return 0;
    { unsigned x = p[5];
      return (x & 0xdfu) == 0x10u || x == 0x20u || x == 0xf5u; }
#else
#error unknown variant
#endif
}
