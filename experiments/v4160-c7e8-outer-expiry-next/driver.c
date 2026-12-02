#include "model.h"
#include <stdio.h>
#include <string.h>

typedef enum { NONE, OUTER, NESTED } consumer_kind;
typedef struct { int change; unsigned ret; uint8_t fixture[12], outer[12]; const uint8_t *copied; consumer_kind pending; expiry_state *state; } context;
static void snapshot(context *c)
{
    expiry_state *s = c->state;
    printf("@%u,%u,%u,%u,%u,%u ", s->enabled, s->config, s->index, s->countdown, s->out, s->gp284);
}
static void event(void *ctx, const char *name, unsigned value)
{ context *c = (context *)ctx; printf("%s:%u", name, value); snapshot(c); }
static unsigned call8202(void *ctx, expiry_state *s)
{
    context *c = (context *)ctx;
    event(ctx, "synthetic8202", 0x20002000u);
    if (c->change >= 0) { s->config = (uint8_t)c->change; event(ctx, "syntheticconfig", s->config); }
    return c->ret;
}
static void record_event(const char *name, const uint8_t *p)
{
    unsigned i; printf("%s:", name);
    for (i = 0; i < 12; ++i) printf("%02x", p[i]);
    putchar(' ');
}
static void copy82a8(void *ctx, unsigned which, unsigned a, unsigned b, uint8_t *p)
{
    context *c = (context *)ctx;
    printf("copyargs:%u,%u ", a, b);
    c->pending = (which ? c->fixture : c->outer)[2] ? (which ? NESTED : OUTER) : NONE;
    c->copied = c->pending != NONE ? p : NULL;
    memcpy(p, which ? c->fixture : c->outer, 12); record_event("copy", p); snapshot(c);
}
static void consume12a08(void *ctx, const uint8_t *p)
{ context *c = (context *)ctx; int valid = c->pending == NESTED && p && p == c->copied; c->pending = NONE; c->copied = NULL; if (!valid) { event(ctx, "wrongpointer", 1); return; } record_event("consume", p); snapshot(c); }
static void consumefa7c(void *ctx, const uint8_t *p)
{ context *c = (context *)ctx; int valid = c->pending == OUTER && p && p == c->copied; c->pending = NONE; c->copied = NULL; if (!valid) { event(ctx, "wrongpointer", 1); return; } record_event("outerconsume", p); snapshot(c); }
int main(void)
{
    unsigned a,b,c,d,e,f,g,byte2,outer2,ret; int change;
    while (scanf("%u%u%u%u%u%u%u%d%u%u%u", &a,&b,&c,&d,&e,&f,&g,&change,&byte2,&outer2,&ret) == 11) {
        expiry_state s = {(uint8_t)a,(uint8_t)b,(uint8_t)c,(uint8_t)d,(uint8_t)e,(uint8_t)f,(uint8_t)g};
        context ctx = {change, ret, {0x31,0x42,0,0x64,0x75,0x86,0x97,0xa8,0xb9,0xca,0xdb,0xec}, {0x11,0x22,0,0x44,0x55,0x66,0x77,0x88,0x99,0xaa,0xbb,0xcc}, NULL, NONE, &s};
        expiry_hooks h = {&ctx, event, call8202, copy82a8, consumefa7c, consume12a08};
        int result;
        ctx.fixture[2] = (uint8_t)byte2; ctx.outer[2] = (uint8_t)outer2;
        result = expiry_run(&s, &h);
        printf("| %d %u %u %u %u %u %u\n", result, s.enabled, s.config, s.index, s.countdown, s.out, s.gp284);
    }
    return ferror(stdin) || ferror(stdout) ? 1 : 0;
}
