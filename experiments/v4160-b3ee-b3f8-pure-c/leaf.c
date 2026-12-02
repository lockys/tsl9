#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
extern volatile uint16_t witness_b3ee __attribute__((visibility("hidden")));
extern volatile uint16_t witness_b3f8 __attribute__((visibility("hidden")));
uint32_t leaf_b3ee(void) { return witness_b3ee; }
uint32_t leaf_b3f8(void) { return witness_b3f8; }
#ifdef __cplusplus
}
#endif
