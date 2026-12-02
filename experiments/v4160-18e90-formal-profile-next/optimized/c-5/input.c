#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#if CASE == 1
/* Same signature, named volatile pointer. */
uint32_t candidate_18e90_direct(uint32_t v) { volatile uint32_t *p = (volatile uint32_t *)(uintptr_t)0x4002200c; *p = v; return v; }
#elif CASE == 2
/* Same signature, array indexing. */
uint32_t candidate_18e90_direct(uint32_t v) { ((volatile uint32_t *)(uintptr_t)0x40022000)[3] = v; return v; }
#elif CASE == 3
/* Same signature, return assignment expression (does not reload MMIO). */
uint32_t candidate_18e90_direct(uint32_t v) { return *(volatile uint32_t *)(uintptr_t)0x4002200c = v; }
#elif CASE == 4
/* Changed return interface: caller cannot consume the C result. */
void candidate_18e90_direct(uint32_t v) { *(volatile uint32_t *)(uintptr_t)0x4002200c = v; }
#elif CASE == 5
/* Changed return interface to signed 32-bit; unsigned input retained. */
int32_t candidate_18e90_direct(uint32_t v) { *(volatile uint32_t *)(uintptr_t)0x4002200c = v; return (int32_t)v; }
#elif CASE == 6
/* Same signature, struct member at offset 12. */
struct regs { uint32_t reserved[3]; volatile uint32_t status; };
uint32_t candidate_18e90_direct(uint32_t v) { ((struct regs *)(uintptr_t)0x40022000)->status = v; return v; }
#elif CASE == 7
/* Changed return interface to pointer; value converted to uintptr_t. */
void *candidate_18e90_direct(uint32_t v) { *(volatile uint32_t *)(uintptr_t)0x4002200c = v; return (void *)(uintptr_t) v; }
#elif CASE == 8
/* Changed return interface to 64-bit unsigned integer. */
uint64_t candidate_18e90_direct(uint32_t v) { *(volatile uint32_t *)(uintptr_t)0x4002200c = v; return v; }
#else
#error unsupported case
#endif
#ifdef __cplusplus
}
#endif
