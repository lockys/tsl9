#ifndef EXPIRY_MODEL_H
#define EXPIRY_MODEL_H
#include <stdint.h>

typedef struct {
    uint8_t enabled, secondary, config, index, countdown, out, gp284;
} expiry_state;

typedef struct {
    void *context;
    void (*event)(void *, const char *, unsigned);
    /* Called only at the 0x8202 boundary; may change the config byte. */
    void (*call8202)(void *, expiry_state *);
    /* These two synchronous boundaries fill/consume exactly 12 bytes. */
    void (*copy82a8)(void *, unsigned, unsigned, uint8_t *);
    void (*consume12a08)(void *, const uint8_t *);
} expiry_hooks;

int expiry_run(expiry_state *s, const expiry_hooks *h);
#endif
