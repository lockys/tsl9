#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
extern volatile const uint16_t witness __attribute__((visibility("hidden")));
__attribute__((used,noinline,section(".leaf")))
uint32_t leaf(void) { return witness; }
#ifdef __cplusplus
}
#endif
