#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
extern volatile uint8_t state_b3e4_byte __attribute__((visibility("hidden")));
#ifdef __cplusplus
static_assert(__is_same(decltype(&state_b3e4_byte), volatile uint8_t *), "state_b3e4_byte must be volatile uint8_t");
#else
_Static_assert(_Generic(&state_b3e4_byte, volatile uint8_t *: 1, default: 0), "state_b3e4_byte must be volatile uint8_t");
#endif
uint32_t tsl9_state_leaf_entry_b3e4(void) { return state_b3e4_byte; }
#ifdef __cplusplus
}
#endif
