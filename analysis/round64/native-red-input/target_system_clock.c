#include "target_system_clock.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 SystemInit; never execute firmware on analysis host"
#endif
/* Fixed serverV4.1.00,234B/93ops; preserves first MMIO before SP allocation,
 * original16B frame and SP8/SP12 traffic, every fresh MMIO access,
 * fail-tail after RET, and incidental registers. No C shim/core/backend. */
__attribute__((naked,noinline,used,section(".text.sc_native_init")))
void sc_native_init(void) {
 __asm__ volatile(
  ".option push\n"
  ".option norelax\n"
  ".option rvc\n"
  "ret\n"
  ".option pop\n"
 );
}
