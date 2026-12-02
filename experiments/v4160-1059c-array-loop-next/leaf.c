#include <stdint.h>
#include <stddef.h>
typedef struct { unsigned char pad[3], tag; volatile uint16_t values[3]; unsigned char end; } record;
#if defined(__cplusplus)
static_assert(offsetof(record, values) == 4 && offsetof(record, end) == 10, "layout");
extern "C"
#else
_Static_assert(offsetof(record, values) == 4 && offsetof(record, end) == 10, "layout");
#endif
__attribute__((used, noinline, section(".leaf")))
unsigned leaf(const volatile record *p) {
    unsigned i = 0;
    if (p->tag) return 0;
    while (i < 3 && p->values[i] == 0) ++i;
    if (i != 3) return 0;
#if VARIANT == 8
    return p->end == 1;
#else
    return p->end == 0;
#endif
}
