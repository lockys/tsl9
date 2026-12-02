#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
extern uint8_t d754_witness __attribute__((visibility("hidden")));
__attribute__((section(".leaf_d754"), used))
uint8_t *tsl9_state_leaf_entry_d754(void) { return &d754_witness; }
#ifdef __cplusplus
}
#endif
