#include <limits.h>
#ifdef __cplusplus
extern "C" {
#define STATIC_ASSERT static_assert
#else
#define STATIC_ASSERT _Static_assert
#endif
STATIC_ASSERT(CHAR_BIT == 8 && sizeof(unsigned short) == 2 && USHRT_MAX == 65535, "16-bit unsigned short required");
extern volatile unsigned short tsl9_witness_10402 __attribute__((visibility("hidden")));
__attribute__((section(".text.tsl9_state_leaf_entry_10402"),used))
int tsl9_state_leaf_entry_10402(void) { return tsl9_witness_10402; }
#ifdef __cplusplus
}
#endif
