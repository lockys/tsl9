#ifndef TSL9_OBSERVED_PREDICATE_H
#define TSL9_OBSERVED_PREDICATE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Offline value-level reconstruction of one 42-byte read-only routine.
 * cfg_byte4 is the original one-byte value at (*(GP+84))+4.
 * state3 represents the three original bytes GP+193..GP+195.
 * state3 must point to three readable bytes when cfg bit3 is clear and index<=2.
 * No hardware binding, caller action, vehicle control or authentication API. */
uint32_t tsl9_observed_predicate(uint8_t cfg_byte4, uint32_t index,
                                 const uint8_t *state3);
#ifdef __cplusplus
}
#endif
#endif
