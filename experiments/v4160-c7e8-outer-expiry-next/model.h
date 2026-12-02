#ifndef EXPIRY_MODEL_H
#define EXPIRY_MODEL_H
#include <stdint.h>

typedef struct {
    uint8_t enabled, secondary, config, index, countdown, out, gp284;
} expiry_state;

typedef struct {
    void *context;
    void (*event)(void *, const char *, unsigned);
    /* All hooks are synchronous and must return normally. event and both
       consumers are observational and must not mutate state or buffers.
       call8202 may change only the config byte. */
    unsigned (*call8202)(void *, expiry_state *);
    /* copy82a8 initializes all 12 bytes; which=0 selects outer and which=1
       nested. The other arguments are 1 and 8. Consumers inspect 12 bytes.
       Buffers are temporary: providers must not retain their pointers after
       a hook returns. Harness-only identity bookkeeping is not permission
       for a provider to retain a pointer. */
    void (*copy82a8)(void *, unsigned, unsigned, unsigned, uint8_t *);
    void (*consumefa7c)(void *, const uint8_t *);
    void (*consume12a08)(void *, const uint8_t *);
} expiry_hooks;

int expiry_run(expiry_state *s, const expiry_hooks *h);
#endif
