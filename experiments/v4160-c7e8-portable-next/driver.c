#include "model.h"
#include <stdio.h>
#include <string.h>

typedef struct { const c7e8_state *state; } observer_context;

static void log_event(void *context, unsigned kind, unsigned value)
{
    const c7e8_state *s = ((observer_context *)context)->state;
    printf(" %u:%u:%u:%u:%u:%u:%u:%u", kind, value, s->enabled,
           s->secondary, s->config, s->index, s->countdown, s->out);
}
int main(int argc, char **argv)
{
    int null_observer = argc == 2 && strcmp(argv[1], "--null") == 0;
    if (argc != 1 && !null_observer) return 1;
    unsigned a, b, c, d, e, f;
    while (scanf("%u%u%u%u%u%u", &a, &b, &c, &d, &e, &f) == 6) {
        c7e8_state s = {(uint8_t)a, (uint8_t)b, (uint8_t)c,
                         (uint8_t)d, (uint8_t)e, (uint8_t)f};
        observer_context context = {&s};
        int result;
        /* Events precede final state so the callback records actual order. */
        result = c7e8_run(&s, null_observer ? NULL : log_event, &context);
        printf(" | %d %u %u %u %u %u %u\n", result, s.enabled, s.secondary,
               s.config, s.index, s.countdown, s.out);
    }
    return ferror(stdin) || ferror(stdout) ? 1 : 0;
}
