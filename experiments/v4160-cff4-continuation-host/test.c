#include "model.h"
#include <stdio.h>
#include <string.h>

typedef struct { char kind; uint8_t arg, input, mode, state; } event;
typedef struct {
    event events[4]; unsigned count;
    uint8_t new_input, new_mode, new_state;
    int mutate_f9ec;
} fixture;

static void record(fixture *f, char kind, uint8_t arg, uint8_t *input, cff4_state *state)
{
    if (f->count < 4) {
        event *e = &f->events[f->count];
        e->kind = kind; e->arg = arg; e->input = input[7];
        e->mode = state->bf44; e->state = state->bf45;
    }
    ++f->count;
}
static void a00c(void *ctx, uint8_t value, uint8_t *input, cff4_state *state)
{
    fixture *f = ctx;
    record(f, 'A', value, input, state);
    input[7] = f->new_input; state->bf44 = f->new_mode; state->bf45 = f->new_state;
}
static void f9ec(void *ctx, uint8_t *input, cff4_state *state)
{
    fixture *f = ctx;
    record(f, 'F', 0, input, state);
    if (f->mutate_f9ec) { input[7] = 0x80; state->bf44 = 0xff; state->bf45 = 0x5a; }
}
static void tail(void *ctx, uint8_t *input, cff4_state *state)
{
    record(ctx, 'T', 0, input, state);
}

typedef struct {
    const char *name;
    uint8_t first, mode, state, second, post_mode, post_state;
    int mutate_f9ec;
    event expected[3]; unsigned count;
    uint8_t final_input, final_mode, final_state;
} test_case;
#define E(k,a,i,m,s) {k,a,i,m,s}
static const test_case cases[] = {
    {"equal zero", 0,0,0, 0,0,0, 0, {E('A',0,0,0,0)}, 1, 0,0,0},
    {"A to B changed", 0,0,0, 0x80,0,0, 0, {E('A',0,0,0,0),E('T',0,0x80,0,0x80)}, 2, 0x80,0,0x80},
    {"A to B becomes equal", 0,4,0, 0xff,4,0xff, 0, {E('A',0,0,4,0)}, 1, 0xff,4,0xff},
    {"postcall state forces change", 0x80,0,0x80, 0x80,4,0xff, 0, {E('A',0x80,0x80,0,0x80),E('F',0,0x80,4,0x80),E('T',0,0x80,4,0x80)}, 3, 0x80,4,0x80},
    {"mode changed away", 0xff,4,0, 0,0xff,0xff, 0, {E('A',0xff,0xff,4,0),E('T',0,0,0xff,0)}, 2, 0,0xff,0},
    {"mode below four", 1,0,0, 2,3,0, 0, {E('A',1,1,0,0),E('T',0,2,3,2)}, 2, 2,3,2},
    {"mode above four", 1,0,0, 2,5,0, 0, {E('A',1,1,0,0),E('T',0,2,5,2)}, 2, 2,5,2},
    {"f9ec mutations reach tail", 0xff,0,0xff, 0,4,0x80, 1, {E('A',0xff,0xff,0,0xff),E('F',0,0,4,0),E('T',0,0x80,0xff,0x5a)}, 3, 0x80,0xff,0x5a}
};
static int same_event(const event *a, const event *b)
{
    return a->kind == b->kind && a->arg == b->arg && a->input == b->input &&
           a->mode == b->mode && a->state == b->state;
}
int main(void)
{
    unsigned i, j, failures = 0;
    for (i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        const test_case *t = &cases[i];
        uint8_t input[8] = {1,2,3,4,5,6,7,0};
        const uint8_t prefix[7] = {1,2,3,4,5,6,7};
        cff4_state state = {t->mode, t->state};
        fixture f = {0};
        cff4_providers p = {&f, a00c, f9ec, tail};
        int ok;
        input[7] = t->first;
        f.new_input = t->second; f.new_mode = t->post_mode; f.new_state = t->post_state;
        f.mutate_f9ec = t->mutate_f9ec;
        cff4_model(input, &state, &p);
        ok = f.count == t->count && input[7] == t->final_input &&
             state.bf44 == t->final_mode && state.bf45 == t->final_state &&
             memcmp(input, prefix, sizeof prefix) == 0;
        for (j = 0; j < f.count && j < t->count && j < 4; ++j)
            if (!same_event(&f.events[j], &t->expected[j])) ok = 0;
        printf("%s: %s\n", ok ? "PASS" : "FAIL", t->name);
        if (!ok) ++failures;
    }
    printf("%u/%u passed\n", (unsigned)(sizeof cases / sizeof cases[0]) - failures,
           (unsigned)(sizeof cases / sizeof cases[0]));
    return failures ? 42 : 0;
}
