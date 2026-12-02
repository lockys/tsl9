#ifndef DISPATCH_MODEL_H
#define DISPATCH_MODEL_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef int (*read_byte)(void *context, uint32_t address, uint8_t *value);
/* The callback must not modify regs or pc through context or other aliases.
 * Under that restriction a failed read leaves registers and PC unchanged;
 * callback side effects are not rolled back. */
int dispatch(uint32_t regs[32], uint32_t *pc, read_byte read, void *context);
#ifdef __cplusplus
}
#endif
#endif
