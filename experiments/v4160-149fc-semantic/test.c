#include "model.h"
#include <stdio.h>
#include <stdlib.h>

struct state { volatile uint8_t *p; unsigned calls, seen; uint8_t write; uint32_t result; };
static uint32_t callee(uint32_t value, void *ctx)
{
    struct state *s = ctx;
    s->calls++; s->seen = value; *s->p = s->write;
    return s->result;
}
int main(void)
{
    for (unsigned i = 0; i < 256; ++i) {
        const uint8_t writes[] = {0xe7, 0, (uint8_t)i, 0xff};
        const uint32_t results[] = {0xdeadbeefu, 0, i, UINT32_MAX};
        for (unsigned j = 0; j < sizeof writes / sizeof writes[0]; ++j) {
            volatile uint8_t b = (uint8_t)i;
            struct state s = {&b, 0, 0, writes[j], results[j]};
            continuation_args r = model_149fc(&b, callee, &s);
            int valid = i >= 1 && i <= 5;
            if (s.calls != (unsigned)valid || (valid && s.seen != i) ||
                r.a0 != (valid ? results[j] : i) || r.a1 != 0xa2 ||
                r.a2 != (valid ? writes[j] : i)) {
                fprintf(stderr, "failure at %u case %u\n", i, j); return 1;
            }
        }
    }
    puts("256 byte values and 4 callback cases passed");
    return 0;
}
