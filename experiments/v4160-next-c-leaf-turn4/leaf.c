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
#if VARIANT == 8
    return p->tag == 0 && p->a == 0 && p->b == 0 && p->c == 0 && p->end == 1;
#elif VARIANT == 0
    return p->tag == 0 && p->a == 0 && p->b == 0 && p->c == 0 && p->end == 0;
#elif VARIANT == 1
    if (p->tag) return 0;
    if (p->a) return 0;
    if (p->b) return 0;
    if (p->c) return 0;
    return p->end == 0;
#else
#error unknown variant
#endif
}
