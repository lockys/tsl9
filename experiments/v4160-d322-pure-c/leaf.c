#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
extern volatile uint16_t state_halfword __attribute__((visibility("hidden")));
uint32_t leaf(void) { return (state_halfword != 0u) * 2u; }
#ifdef __cplusplus
}
#endif
