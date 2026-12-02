/* The section attribute is a compiler placement directive, not target semantics. */
#ifdef __cplusplus
extern "C"
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile unsigned char *p) {
    unsigned x = p[4];
    if (x > 14) return 0;
    x = p[5];
#ifdef NEGATIVE
    return (x & 0xdfu) == 0x11u || x == 0x20u || x == 0xf4u;
#else
    return (x & 0xdfu) == 0x10u || x == 0x20u || x == 0xf4u;
#endif
}
