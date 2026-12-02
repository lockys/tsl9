#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
extern volatile uint16_t witness_b3ee __attribute__((visibility("hidden")));
uint32_t tsl9_state_leaf_entry_b3ee(void) { return witness_b3ee; }
#ifdef __cplusplus
}
#endif
