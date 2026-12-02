#include "model.h"

static void emit(const expiry_hooks *h, const char *name, unsigned value)
{
    h->event(h->context, name, value);
}

int expiry_run(expiry_state *s, const expiry_hooks *h)
{
    unsigned divisor, next;
    uint8_t record[12], outer[12];
    if (!s->enabled) {
        if (!s->secondary) return 0;
        s->out = 1; emit(h, "out", 1);
        return 1;
    }
    divisor = s->config & 3u;
    divisor = divisor ? divisor + 1u : 2u;
    next = ((unsigned)s->index + 1u) % divisor;
    s->index = (uint8_t)next; emit(h, "index", next);
    if ((s->config & 4u) && !h->call8202(h->context, s)) {
        h->copy82a8(h->context, 0, 1, 8, outer);
        if (outer[2]) {
            emit(h, "faf8", next ? 2 : 1);
            s->gp284 = (uint8_t)(next ? 2 : 1); emit(h, "gp284", s->gp284);
            h->consumefa7c(h->context, outer);
        }
    }
    if (!next && s->countdown) {
        --s->countdown; emit(h, "count", s->countdown);
        if (!s->countdown) {
            emit(h, "c7aa", 0);
            s->enabled = 0; emit(h, "enable", 0);
            emit(h, "faf8", 0);
            s->gp284 = 0; emit(h, "gp284", 0);
            if (s->config & 4u) {
                h->copy82a8(h->context, 1, 1, 8, record);
                if (record[2]) h->consume12a08(h->context, record);
            }
        }
    }
    s->out = 1; emit(h, "out", 1);
    return next ? 2 : 1;
}
