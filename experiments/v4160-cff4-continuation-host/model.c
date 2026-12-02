#include "model.h"

void cff4_model(uint8_t input[8], cff4_state *state, const cff4_providers *providers)
{
    uint8_t first = input[7];
    uint8_t second;
    providers->a00c(providers->context, first, input, state);
#ifdef TEST_CACHE_FIRST_MUTANT
    second = first;
#else
    second = input[7];
#endif
#ifdef TEST_EARLY_F9EC_MUTANT
    if (state->bf44 == 4)
        providers->f9ec(providers->context, input, state);
#endif
    if (second == state->bf45)
        return;
    state->bf45 = second;
#if defined(TEST_EARLY_F9EC_MUTANT)
    /* The mutant already called the provider before checking equality. */
#elif defined(TEST_MODE_RANGE_MUTANT)
    if (state->bf44 >= 3 && state->bf44 <= 5)
#else
    if (state->bf44 == 4)
#endif
#ifndef TEST_EARLY_F9EC_MUTANT
        providers->f9ec(providers->context, input, state);
#endif
    providers->tail_13c4e(providers->context, input, state);
}
