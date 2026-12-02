#ifdef __cplusplus
extern "C"
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile unsigned char *p) {
#if VARIANT == 0
    unsigned char x;
    if (p[4] > 14) return 0;
    x = p[5];
    switch (x & 0xdfu) {
    case 0x10: return 1;
    default: return x == 0x20 || x == 0xf4;
    }
#elif VARIANT == 1
    unsigned char x;
    if (!(p[4] <= 14 && ((x = p[5]), 1))) return 0;
    return x == 0xf4 || x == 0x20 || (x & 0xdfu) == 0x10;
#elif VARIANT == 2
    unsigned char x;
    if (p[4] <= 14) goto read_byte;
    return 0;
read_byte:
    x = p[5];
    if ((x & 0xdfu) == 0x10) goto yes;
    if (x == 0x20) goto yes;
    return x == 0xf4;
yes:
    return 1;
#elif VARIANT == 3
    typedef unsigned char byte;
    byte x;
    if (p[4] > 14) return 0;
    x = p[5];
    return (x == 0xf4) || (x == 0x20) || ((x | 0x20u) == 0x30u);
#elif VARIANT == 8
    unsigned char x;
    if (p[4] > 14) return 0;
    x = p[5];
    return x == 0xf5 || x == 0x20 || (x & 0xdfu) == 0x10;
#else
#error unknown variant
#endif
}
