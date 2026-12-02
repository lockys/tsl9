#include <limits.h>
#ifdef __cplusplus
#define STATIC_ASSERT static_assert
extern "C" {
#else
#define STATIC_ASSERT _Static_assert
#endif
STATIC_ASSERT(CHAR_BIT == 8 && sizeof(unsigned short) == 2 && USHRT_MAX == 65535, "16-bit unsigned short required");
#ifdef SIGNED_NEGATIVE
extern volatile signed short witness __attribute__((visibility("hidden")));
#else
extern volatile unsigned short witness __attribute__((visibility("hidden")));
#endif
__attribute__((section(".leaf"), used))
int get_witness(void) { return witness; }
#ifdef __cplusplus
}
#endif
