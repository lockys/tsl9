/* Bounded synthetic-provider experiment; independent of the existing API. */
#include "model.h"
#include <stdio.h>

static void event(const c7e8_state *s, unsigned kind, unsigned value)
{
    printf(" %u:%u:%u:%u:%u:%u:%u:%u", kind, value, s->enabled,
           s->secondary, s->config, s->index, s->countdown, s->out);
}

/* Symbolic guest address, not a host pointer or a hardware claim. */
#define GUEST_OUT 0x20002000u

static int run_provider(c7e8_state *s, unsigned out_address, unsigned ret, unsigned byte, unsigned effects)
{
    unsigned divisor, next;
    if (!s->enabled) {
        if (!s->secondary) return 0;
        s->out = 1; event(s, 4, 1); return 1;
    }
    divisor = s->config & 3u;
    divisor = divisor ? divisor + 1u : 2u;
    next = ((unsigned)s->index + 1u) % divisor;
    s->index = (uint8_t)next; event(s, 1, next);
    if (s->config & 4u) {
        event(s, 5, out_address);
        if (effects) s->countdown = 1;
        if (!ret) {
            event(s, 6, byte);
            if (byte) {
                event(s, 7, next ? 2 : 1);
                if (effects) s->countdown = 2;
                event(s, 8, byte);
                if (effects) s->countdown = 1;
            }
        }
    }
    if (!next && s->countdown) {
        --s->countdown; event(s, 2, s->countdown);
        if (!s->countdown) {
            event(s, 3, 0);
            if (effects) s->countdown = 7;
        }
    }
    s->out = 1; event(s, 4, 1);
    return next ? 2 : 1;
}

int main(void)
{
    unsigned a,b,c,d,e,f,ret,byte,effects;
    while (scanf("%u%u%u%u%u%u%u%u%u", &a,&b,&c,&d,&e,&f,&ret,&byte,&effects) == 9) {
        c7e8_state s = {(uint8_t)a,(uint8_t)b,(uint8_t)c,(uint8_t)d,(uint8_t)e,(uint8_t)f};
        int result = run_provider(&s, GUEST_OUT, ret, byte, effects);
        printf(" | %d %u %u %u %u %u %u\n", result, s.enabled, s.secondary,
               s.config, s.index, s.countdown, s.out);
    }
    return ferror(stdin) || ferror(stdout) ? 1 : 0;
}
