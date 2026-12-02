#include "model.h"

static void emit(c7e8_event event, void *context, unsigned kind, unsigned value)
{
    if (event) event(context, kind, value);
}

int c7e8_run(c7e8_state *s, c7e8_event event, void *context)
{
    unsigned divisor, next;
    if (!s->enabled) {
        if (!s->secondary) return 0;
        s->out = 1;
        emit(event, context, C7E8_OUT, 1);
        return 1;
    }
    if (s->config & 4u) return -1;
    divisor = s->config & 3u;
    divisor = divisor ? divisor + 1u : 2u;
    next = ((unsigned)s->index + 1u) % divisor;
    s->index = (uint8_t)next;
    emit(event, context, C7E8_INDEX, next);
    if (!next && s->countdown) {
        --s->countdown;
        emit(event, context, C7E8_COUNTDOWN, s->countdown);
        if (!s->countdown) emit(event, context, C7E8_HOOK, 0);
    }
    s->out = 1;
    emit(event, context, C7E8_OUT, 1);
    return next ? 2 : 1;
}
