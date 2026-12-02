struct fields { unsigned char pad[7]; unsigned char a; unsigned short b; unsigned char c; };
#if VARIANT == 5
static inline int zero(unsigned x) { return x == 0; }
#endif
#ifdef __cplusplus
extern "C"
#endif
unsigned leaf(const volatile struct fields *p) {
#if VARIANT == 0
    return p->a == 0 && p->b == 0 && p->c == 0;
#elif VARIANT == 1
#ifdef __cplusplus
    unsigned x = p->a;
#else
    register unsigned x = p->a;
#endif
    if (x) return 0;
    if (p->b) return 0;
    return p->c == 0;
#elif VARIANT == 2
    int x = p->a;
    if (x != 0) return 0;
    int y = p->b;
    if (y != 0) return 0;
    return !p->c;
#elif VARIANT == 3
    unsigned x = p->a;
    if (x > 0u) return 0;
    unsigned y = p->b;
    if (y > 0u) return 0;
    return p->c < 1u;
#elif VARIANT == 4
    const volatile unsigned char *q = (const volatile unsigned char *)p;
    if (q[7]) return 0;
    if (*(const volatile unsigned short *)(const volatile void *)(q + 8)) return 0;
    return q[10] == 0;
#elif VARIANT == 5
    return zero(p->a) && zero(p->b) && zero(p->c);
#elif VARIANT == 6
    if (p->a == 0) {
        if (p->b == 0) return (p->c != 0) ^ 1;
    }
    return 0;
#elif VARIANT == 7
    unsigned result = 0;
    if (p->a == 0 && p->b == 0) result = 1u - !!p->c;
    return result;
#else
#error invalid variant
#endif
}
