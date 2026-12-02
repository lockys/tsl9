#ifndef MODEL_H
#define MODEL_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Contract: regs points to 32 readable/writable uint32_t slots, with
 * regs[15] in 0..4; table points to 20 readable bytes. The regions must
 * not overlap. Both are stable ordinary non-MMIO memory, without faults or
 * concurrent changes. Aliasing and other inputs are outside this contract.
 * The index bound follows the 0x14512 predecessor's fallthrough only; it is
 * not proved for other incoming edges. Arithmetic is unsigned modulo 2^32.
 * Only regs[14] and regs[15] change; the returned target has bit 0 cleared.
 */
uint32_t continuation(uint32_t regs[32], const uint8_t table[20]);
#ifdef __cplusplus
}
#endif
#endif
