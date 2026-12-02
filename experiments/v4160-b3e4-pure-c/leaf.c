#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
extern volatile uint8_t state_byte __attribute__((visibility("hidden")));
#ifdef __cplusplus
static_assert(__is_same(decltype(&state_byte), volatile uint8_t *), "state_byte must be volatile uint8_t");
#else
_Static_assert(_Generic(&state_byte, volatile uint8_t *: 1, default: 0), "state_byte must be volatile uint8_t");
#endif
uint32_t leaf(void) { return state_byte; }
#ifdef __cplusplus
}
#endif
