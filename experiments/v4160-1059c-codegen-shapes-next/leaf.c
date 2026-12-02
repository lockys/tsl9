#include <stdint.h>
#include <stddef.h>
typedef struct { unsigned char pad[3], tag; uint16_t a, b, c; unsigned char end; } record;
#if defined(__cplusplus)
static_assert(offsetof(record, end) == 10, "layout");
extern "C"
#else
_Static_assert(offsetof(record, end) == 10, "layout");
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile record *p) {
#if VARIANT == 0
    return !(p->tag || p->a || p->b || p->c) && !p->end;
#elif VARIANT == 1
    unsigned ok = !p->tag;
    ok = ok && !p->a;
    ok = ok && !p->b;
    ok = ok && !p->c;
    return ok && !p->end;
#elif VARIANT == 2
    if (p->tag || p->a) return 0;
    if (p->b || p->c) return 0;
    return !p->end;
#elif VARIANT == 3
    if (!p->tag && !p->a && !p->b && !p->c) return !p->end;
    return 0;
#elif VARIANT == 4
    return p->tag ? 0 : p->a ? 0 : p->b ? 0 : p->c ? 0 : !p->end;
#elif VARIANT == 5
    unsigned result = 0;
    if (!p->tag) if (!p->a) if (!p->b) if (!p->c) result = !p->end;
    return result;
#elif VARIANT == 8
    return !p->tag && !p->a && !p->b && !p->c && p->end == 1;
#else
#error unknown variant
#endif
}
