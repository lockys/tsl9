#include "target_dispatch_control.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 target only; do not execute on the host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Static V4.1.00 reconstruction; no memory allocation or hardware compatibility claim.
 * ROM slot 4004C and opaque address 1041A remain unbound physical dependencies. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_state_bfb4[];
extern unsigned char tsl9_control_reference_1041a[];
extern void tsl9_internal_rf_cancel_1049a(void);
extern void tsl9_internal_scheduler_register_9102(void);
extern void tsl9_runtime_unported_105c8(void);
extern void tsl9_runtime_unported_8202(void);
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_control_limit_8282(void) __asm__("tsl9_control_limit_8282");
static TSL9_NATIVE void tsl9_control_zero_1063c(void) __asm__("tsl9_control_zero_1063c");

static TSL9_NATIVE void tsl9_control_limit_8282(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_829e(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_10564(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

static TSL9_NATIVE void tsl9_control_zero_1063c(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_10642(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_10692(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_106b8(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_107b2(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}
