#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
extern uint8_t witness __attribute__((visibility("hidden")));
__attribute__((section(".leaf"), used))
uint8_t *get_witness(void) { return &witness; }
#ifdef __cplusplus
}
#endif
