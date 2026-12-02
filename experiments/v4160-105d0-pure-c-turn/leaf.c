#ifdef __cplusplus
extern "C"
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile unsigned char *p) {
    if (p[7]) return 0;
    if (*(const volatile unsigned short *)(const volatile void *)(p + 8)) return 0;
#ifdef NEGATIVE
    return p[10] != 0;
#else
    return p[10] == 0;
#endif
}
