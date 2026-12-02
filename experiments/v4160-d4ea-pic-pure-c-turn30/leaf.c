#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Linker-supplied absolute address; no storage is allocated by this witness. */
extern volatile const uint16_t witness;
uint32_t leaf(void) {
    return witness;
}
#ifdef __cplusplus
}
#endif
