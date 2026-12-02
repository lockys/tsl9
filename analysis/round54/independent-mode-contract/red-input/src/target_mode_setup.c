#include "target_mode_setup.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 target only; never execute on the host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Static V4.1.00 reconstruction. Protected 13B5C stays unresolved.
 * 104AE and199FC are opaque address operands; no payload or ROM ABI assumed. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_state_bfb4[];
extern void tsl9_internal_can_filter_fill_12780(void);
extern void tsl9_internal_can_filter_regs_188f6(void);
extern void tsl9_internal_control_zero_1063c(void);
extern void tsl9_internal_feature_init_af18(void);
extern void tsl9_internal_feature_init_d0cc(void);
extern void tsl9_internal_feature_init_fee4(void);
extern void tsl9_internal_rf_cancel_1049a(void);
extern void tsl9_internal_scheduler_cancel_908e(void);
extern void tsl9_internal_scheduler_register_9102(void);
extern void tsl9_internal_sgpio_idle_9ace(void);
extern void tsl9_internal_spi_filters_16a38(void);
extern unsigned char tsl9_mode_reference_104ae[];
extern unsigned char tsl9_mode_reference_199fc[];
extern void tsl9_runtime_unported_1290a(void);
extern void tsl9_runtime_unported_13b5c(void);
extern void tsl9_runtime_unported_8202(void);
extern void tsl9_runtime_unported_9b14(void);
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_mode_clear_10586(void) __asm__("tsl9_mode_clear_10586");
static TSL9_NATIVE void tsl9_mode_filters_clear_12820(void) __asm__("tsl9_mode_filters_clear_12820");
static TSL9_NATIVE void tsl9_mode_channel_clear_128ec(void) __asm__("tsl9_mode_channel_clear_128ec");
static TSL9_NATIVE void tsl9_mode_channel_flags_16b20(void) __asm__("tsl9_mode_channel_flags_16b20");
static TSL9_NATIVE void tsl9_mode_channel_mask_16b48(void) __asm__("tsl9_mode_channel_mask_16b48");

__asm__(
    ".pushsection .rodata.tsl9_mode_table_1a318,\"a\",@progbits\n"
    ".p2align 2\n"
    ".local tsl9_mode_table_1a318\n"
    ".type tsl9_mode_table_1a318,@object\n"
    "tsl9_mode_table_1a318:\n"
    ".word -31176\n"
    ".word -31134\n"
    ".word -31072\n"
    ".word -31072\n"
    ".word -31066\n"
    ".word -31046\n"
    ".word -31092\n"
    ".size tsl9_mode_table_1a318,28\n"
    ".popsection\n"
);

static TSL9_NATIVE void tsl9_mode_clear_10586(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_105c8(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

static TSL9_NATIVE void tsl9_mode_filters_clear_12820(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

static TSL9_NATIVE void tsl9_mode_channel_clear_128ec(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_1291c(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

static TSL9_NATIVE void tsl9_mode_channel_flags_16b20(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

static TSL9_NATIVE void tsl9_mode_channel_mask_16b48(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}

TSL9_NATIVE void tsl9_runtime_unported_19944(void)
{
    __asm__(".option push\n.option norelax\n.option rvc\nret\n.option pop\n");
}
