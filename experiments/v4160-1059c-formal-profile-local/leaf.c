#include <stdint.h>
#include <stddef.h>
#include <limits.h>
typedef struct { unsigned char pad[3], tag; uint16_t a, b, c; unsigned char end; } record;
#if defined(__cplusplus)
#define CHECK(x) static_assert(x, "record layout")
#else
#define CHECK(x) _Static_assert(x, "record layout")
#endif
CHECK(CHAR_BIT == 8 && sizeof(uint16_t) == 2);
CHECK(offsetof(record, tag) == 3 && offsetof(record, a) == 4 && offsetof(record, b) == 6 && offsetof(record, c) == 8 && offsetof(record, end) == 10);
#if defined(__cplusplus)
extern "C"
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile record *p) {
    unsigned tag = p->tag;
    if (tag != 0) return 0;
#if VARIANT == 8
    if (p->a || p->b || p->c) return tag;
    return p->end == 1;
#elif VARIANT == 0
    if (p->a || p->b || p->c) return tag;
    return p->end == 0;
#elif VARIANT == 1
    if (!(p->a == 0 && p->b == 0 && p->c == 0)) goto shared;
    tag = p->end == 0;
shared:
    return tag;
#else
#error unknown variant
#endif
}
