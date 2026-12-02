#include "target_dispatch.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 target only; never execute this unit on the host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Static reconstruction of V4.1.00; unresolved callees and address carriers are deliberate.
 * No allocation or interpretation of opaque address 1051C; no hardware/OTA claim. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_state_bfb4[];
extern unsigned char tsl9_dispatch_reference_1051c[];
extern void tsl9_internal_tx_apply_c544(void);
extern void tsl9_runtime_unported_1013a(void);
extern void tsl9_runtime_unported_102be(void);
extern void tsl9_runtime_unported_10564(void);
extern void tsl9_runtime_unported_105c8(void);
extern void tsl9_runtime_unported_106b8(void);
extern void tsl9_runtime_unported_106ec(void);
extern void tsl9_runtime_unported_10754(void);
extern void tsl9_runtime_unported_107b2(void);
extern void tsl9_runtime_unported_107c0(void);
extern void tsl9_runtime_unported_10840(void);
extern void tsl9_runtime_unported_1087c(void);
extern void tsl9_runtime_unported_10892(void);
extern void tsl9_runtime_unported_10942(void);
extern void tsl9_runtime_unported_10986(void);
extern void tsl9_runtime_unported_109dc(void);
extern void tsl9_runtime_unported_139e6(void);
extern void tsl9_runtime_unported_1835a(void);
extern void tsl9_runtime_unported_829e(void);
extern void tsl9_runtime_unported_9f6e(void);
extern void tsl9_runtime_unported_a5fe(void);
extern void tsl9_runtime_unported_aac2(void);
extern void tsl9_runtime_unported_ad16(void);
extern void tsl9_runtime_unported_ad72(void);
extern void tsl9_runtime_unported_af66(void);
extern void tsl9_runtime_unported_afc6(void);
extern void tsl9_runtime_unported_b0f4(void);
extern void tsl9_runtime_unported_b168(void);
extern void tsl9_runtime_unported_b186(void);
extern void tsl9_runtime_unported_b250(void);
extern void tsl9_runtime_unported_b5ba(void);
extern void tsl9_runtime_unported_bc1a(void);
extern void tsl9_runtime_unported_c270(void);
extern void tsl9_runtime_unported_c30e(void);
extern void tsl9_runtime_unported_c4aa(void);
extern void tsl9_runtime_unported_c73e(void);
extern void tsl9_runtime_unported_c7c0(void);
extern void tsl9_runtime_unported_cd1e(void);
extern void tsl9_runtime_unported_cd3a(void);
extern void tsl9_runtime_unported_cdf4(void);
extern void tsl9_runtime_unported_cf62(void);
extern void tsl9_runtime_unported_cfa8(void);
extern void tsl9_runtime_unported_d010(void);
extern void tsl9_runtime_unported_d0e2(void);
extern void tsl9_runtime_unported_d196(void);
extern void tsl9_runtime_unported_d1dc(void);
extern void tsl9_runtime_unported_d25a(void);
extern void tsl9_runtime_unported_d2b0(void);
extern void tsl9_runtime_unported_d324(void);
extern void tsl9_runtime_unported_d420(void);
extern void tsl9_runtime_unported_d526(void);
extern void tsl9_runtime_unported_d8fe(void);
extern void tsl9_runtime_unported_d952(void);
extern void tsl9_runtime_unported_da56(void);
extern void tsl9_runtime_unported_dd7c(void);
extern void tsl9_runtime_unported_ef8a(void);
extern void tsl9_runtime_unported_effe(void);
extern void tsl9_runtime_unported_f076(void);
extern void tsl9_runtime_unported_f714(void);
extern void tsl9_runtime_unported_f918(void);
extern void tsl9_runtime_unported_f932(void);
extern void tsl9_runtime_unported_fa58(void);
extern void tsl9_runtime_unported_fe0c(void);
extern void tsl9_runtime_unported_fe58(void);
extern void tsl9_runtime_unported_fef6(void);
extern void tsl9_runtime_unported_ff48(void);
extern void tsl9_runtime_unported_ff88(void);
extern void tsl9_runtime_unported_ffb2(void);
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_dispatch_mode_8294(void) __asm__("tsl9_dispatch_mode_8294");

__asm__(
    ".pushsection .rodata.tsl9_dispatch_mode_table_1a33c,\"a\",@progbits\n"
    ".p2align 2\n"
    ".local tsl9_dispatch_mode_table_1a33c\n"
    ".type tsl9_dispatch_mode_table_1a33c,@object\n"
    "tsl9_dispatch_mode_table_1a33c:\n"
    ".word -22560\n"
    ".word -22548\n"
    ".word -20954\n"
    ".word -20922\n"
    ".word -20890\n"
    ".word -20826\n"
    ".word -20762\n"
    ".size tsl9_dispatch_mode_table_1a33c,28\n"
    ".popsection\n"
);

__asm__(
    ".pushsection .rodata.tsl9_dispatch_bits_table_1a358,\"a\",@progbits\n"
    ".p2align 2\n"
    ".local tsl9_dispatch_bits_table_1a358\n"
    ".type tsl9_dispatch_bits_table_1a358,@object\n"
    "tsl9_dispatch_bits_table_1a358:\n"
    ".word -21060\n"
    ".word -21052\n"
    ".word -21048\n"
    ".word -21020\n"
    ".word -20988\n"
    ".word -20988\n"
    ".word -20988\n"
    ".word -20992\n"
    ".size tsl9_dispatch_bits_table_1a358,32\n"
    ".popsection\n"
);
static TSL9_NATIVE void tsl9_dispatch_mode_8294(void)
{
    __asm__(
        ".option push\n"
        ".option norelax\n"
        ".option norvc\n"
        ".Ldc52p_8294:\n"
        "auipc a0, %pcrel_hi(__tsl9_state_bfb4-3) # original 8294\n"
        ".option norvc\n"
        "lbu a0, %pcrel_lo(.Ldc52p_8294)(a0) # original 8298\n"
        ".option rvc\n"
        "ret # original 829c\n"
        ".option pop\n"
    );
}

TSL9_NATIVE void tsl9_dispatch_native(void)
{
    __asm__(
        ".option push\n"
        ".option norelax\n"
        ".option rvc\n"
        "ret # original 14af8\n"
        ".option pop\n"
    );
}
