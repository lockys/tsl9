#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Linker-supplied absolute address; no storage is allocated by this witness. */
extern volatile const uint8_t ram_byte;
uint32_t leaf(void) {
    return ram_byte;
}
#ifdef __cplusplus
}
#endif
