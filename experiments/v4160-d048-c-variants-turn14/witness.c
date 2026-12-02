#include <stdint.h>
extern volatile const uint8_t witness_byte;
#ifdef __cplusplus
extern "C"
#endif
unsigned witness(void) { return witness_byte; }
