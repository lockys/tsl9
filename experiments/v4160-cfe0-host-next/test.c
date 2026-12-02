#include <stdint.h>
#include <stdio.h>

/* Abstract event only; incoming_a0 is an opaque snapshot, not a C ABI claim. */
typedef void (*provider_event)(void *context, uint32_t incoming_a0);

enum fault { NORMAL, STALE, OMIT_STORE, LATE_STORE, OMIT_EVENT, DUP_EVENT, ALTER_A0 };

static void cfe0(volatile uint8_t *mode, volatile uint8_t *gp_e4,
                 uint32_t incoming_a0, provider_event event, void *context,
                 enum fault fault, uint8_t earlier)
{
    uint8_t current_mode = fault == STALE ? earlier : *mode;
    if (fault != OMIT_STORE && fault != LATE_STORE)
        *gp_e4 = current_mode;
    if (fault != OMIT_EVENT)
        event(context, incoming_a0 ^ (fault == ALTER_A0 ? 1u : 0u));
    if (fault == DUP_EVENT)
        event(context, incoming_a0);
    if (fault == LATE_STORE)
        *gp_e4 = current_mode;
}

struct observation {
    volatile uint8_t *mode;
    volatile uint8_t *gp_e4;
    unsigned calls;
    uint32_t a0;
    uint8_t mode_at_call;
    uint8_t gp_at_call;
};

static void observe(void *context, uint32_t a0)
{
    struct observation *o = context;
    ++o->calls;
    o->a0 = a0;
    o->mode_at_call = *o->mode;
    o->gp_at_call = *o->gp_e4;
}

static int run_case(const char *name, int alias, uint8_t old_mode,
                    uint8_t fresh_mode, uint8_t initial_gp, uint32_t a0,
                    enum fault fault, int should_pass)
{
    volatile uint8_t mode = old_mode;
    volatile uint8_t gp = initial_gp;
    volatile uint8_t *gp_ptr = alias ? &mode : &gp;
    struct observation o = { &mode, gp_ptr, 0, 0, 0, 0 };
    /* An earlier observation is deliberately superseded before entry. */
    uint8_t earlier = mode;
    mode = fresh_mode;
    int matches;
    cfe0(&mode, gp_ptr, a0, observe, &o, fault, earlier);
    matches = earlier == old_mode && o.calls == 1 && o.a0 == a0 &&
        o.mode_at_call == fresh_mode && o.gp_at_call == fresh_mode &&
        mode == fresh_mode && *gp_ptr == fresh_mode &&
        (!alias || gp == initial_gp);
    if (matches != should_pass) {
        printf("FAIL %s\n", name);
        return 1;
    }
    printf("PASS %s\n", name);
    return 0;
}

int main(void)
{
    int failures = 0;
    failures += run_case("distinct changed mode", 0, 1, 0xa5, 0x37, 0x12345678u, NORMAL, 1);
    failures += run_case("alias changed mode", 1, 2, 0xff, 0x37, 0x87654321u, NORMAL, 1);
    failures += run_case("distinct zero", 0, 0xff, 0, 0xee, 0, NORMAL, 1);
    failures += run_case("alias zero", 1, 0xff, 0, 0xee, 42, NORMAL, 1);
    failures += run_case("reject stale", 0, 1, 0xa5, 0x37, 7, STALE, 0);
    failures += run_case("reject omitted store", 0, 1, 0xa5, 0x37, 7, OMIT_STORE, 0);
    failures += run_case("reject late store", 0, 1, 0xa5, 0x37, 7, LATE_STORE, 0);
    failures += run_case("reject omitted event", 0, 1, 0xa5, 0x37, 7, OMIT_EVENT, 0);
    failures += run_case("reject duplicate event", 0, 1, 0xa5, 0x37, 7, DUP_EVENT, 0);
    failures += run_case("reject altered a0", 0, 1, 0xa5, 0x37, 7, ALTER_A0, 0);
    printf("%s: 4 normal cases, 6 negative controls\n", failures ? "FAIL" : "PASS");
    return failures != 0;
}
