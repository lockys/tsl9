#ifndef CFF4_MODEL_H
#define CFF4_MODEL_H
#include <stdint.h>

typedef struct { uint8_t bf44, bf45; } cff4_state;
typedef struct {
    void *context;
    void (*a00c)(void *, uint8_t, uint8_t *, cff4_state *);
    void (*f9ec)(void *, uint8_t *, cff4_state *);
    void (*tail_13c4e)(void *, uint8_t *, cff4_state *);
} cff4_providers;

void cff4_model(uint8_t input[8], cff4_state *state, const cff4_providers *providers);
#endif
