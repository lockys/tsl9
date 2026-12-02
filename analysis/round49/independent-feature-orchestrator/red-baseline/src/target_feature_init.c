#include "target_feature_init.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 feature state, ROM, GP and register contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Fixed server V4.1.00 instruction reconstruction, not physical/OTA proof.
 * Retain original initializer order, fresh ROM providers and raw registration a0.
 * Reuse state BFB4 with addend -4 for original clear origin BFB0; no allocation. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_feature_state_bed0[];
extern unsigned char __tsl9_feature_state_bee0[];
extern unsigned char __tsl9_feature_state_beec[];
extern unsigned char __tsl9_feature_state_befc[];
extern unsigned char __tsl9_feature_state_bf18[];
extern unsigned char __tsl9_feature_state_bf24[];
extern unsigned char __tsl9_feature_state_bf34[];
extern unsigned char __tsl9_feature_state_bf44[];
extern unsigned char __tsl9_feature_state_bf58[];
extern unsigned char __tsl9_feature_state_bf64[];
extern unsigned char __tsl9_feature_state_bf80[];
extern unsigned char __tsl9_feature_state_bf8c[];
extern unsigned char __tsl9_feature_state_bfa4[];
extern unsigned char __tsl9_feature_state_c91c[];
extern unsigned char __tsl9_state_bfb4[];
extern void tsl9_runtime_unported_aeec(void);
extern void tsl9_internal_tx_clear_c634(void);
#ifdef __cplusplus
}
#endif
static void tsl9_feature_init_a2a0(void) __asm__("tsl9_feature_init_a2a0") TSL9_NATIVE;
static void tsl9_feature_init_a936(void) __asm__("tsl9_feature_init_a936") TSL9_NATIVE;
static void tsl9_feature_init_aed6(void) __asm__("tsl9_feature_init_aed6") TSL9_NATIVE;
static void tsl9_feature_init_af18(void) __asm__("tsl9_feature_init_af18") TSL9_NATIVE;
static void tsl9_feature_init_b060(void) __asm__("tsl9_feature_init_b060") TSL9_NATIVE;
static void tsl9_feature_init_b46a(void) __asm__("tsl9_feature_init_b46a") TSL9_NATIVE;
static void tsl9_feature_init_c25a(void) __asm__("tsl9_feature_init_c25a") TSL9_NATIVE;
static void tsl9_feature_init_c516(void) __asm__("tsl9_feature_init_c516") TSL9_NATIVE;
static void tsl9_feature_init_cd08(void) __asm__("tsl9_feature_init_cd08") TSL9_NATIVE;
static void tsl9_feature_init_cf4c(void) __asm__("tsl9_feature_init_cf4c") TSL9_NATIVE;
static void tsl9_feature_init_cff4(void) __asm__("tsl9_feature_init_cff4") TSL9_NATIVE;
static void tsl9_feature_init_d0cc(void) __asm__("tsl9_feature_init_d0cc") TSL9_NATIVE;
static void tsl9_feature_init_d39c(void) __asm__("tsl9_feature_init_d39c") TSL9_NATIVE;
static void tsl9_feature_init_d514(void) __asm__("tsl9_feature_init_d514") TSL9_NATIVE;
static void tsl9_feature_init_d5e4(void) __asm__("tsl9_feature_init_d5e4") TSL9_NATIVE;
static void tsl9_feature_init_df2e(void) __asm__("tsl9_feature_init_df2e") TSL9_NATIVE;
static void tsl9_feature_init_ef6a(void) __asm__("tsl9_feature_init_ef6a") TSL9_NATIVE;
static void tsl9_feature_init_f6fe(void) __asm__("tsl9_feature_init_f6fe") TSL9_NATIVE;
static void tsl9_feature_init_f906(void) __asm__("tsl9_feature_init_f906") TSL9_NATIVE;
static void tsl9_feature_init_f9c2(void) __asm__("tsl9_feature_init_f9c2") TSL9_NATIVE;
static void tsl9_feature_init_fdfa(void) __asm__("tsl9_feature_init_fdfa") TSL9_NATIVE;
static void tsl9_feature_init_fee4(void) __asm__("tsl9_feature_init_fee4") TSL9_NATIVE;
static void tsl9_feature_init_1000a(void) __asm__("tsl9_feature_init_1000a") TSL9_NATIVE;
static void tsl9_feature_init_10128(void) __asm__("tsl9_feature_init_10128") TSL9_NATIVE;
static void tsl9_feature_init_10a9a(void) __asm__("tsl9_feature_init_10a9a") TSL9_NATIVE;
static void tsl9_feature_init_1836c(void) __asm__("tsl9_feature_init_1836c") TSL9_NATIVE;

/* RED missing original 0xa2a0..0xa2b2. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_a2a0"))) void tsl9_feature_init_a2a0(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xa936..0xa94c. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_a936"))) void tsl9_feature_init_a936(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xaed6..0xaeec. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_aed6"))) void tsl9_feature_init_aed6(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xaf18..0xaf66. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_af18"))) void tsl9_feature_init_af18(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xb060..0xb072. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_b060"))) void tsl9_feature_init_b060(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xb46a..0xb480. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_b46a"))) void tsl9_feature_init_b46a(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xc25a..0xc270. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_c25a"))) void tsl9_feature_init_c25a(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xc516..0xc544. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_c516"))) void tsl9_feature_init_c516(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xcd08..0xcd1e. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_cd08"))) void tsl9_feature_init_cd08(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xcf4c..0xcf62. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_cf4c"))) void tsl9_feature_init_cf4c(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xcff4..0xd006. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_cff4"))) void tsl9_feature_init_cff4(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xd0cc..0xd0e2. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_d0cc"))) void tsl9_feature_init_d0cc(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xd39c..0xd3b2. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_d39c"))) void tsl9_feature_init_d39c(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xd514..0xd526. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_d514"))) void tsl9_feature_init_d514(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xd5e4..0xd5f6. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_d5e4"))) void tsl9_feature_init_d5e4(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xdf2e..0xdf44. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_df2e"))) void tsl9_feature_init_df2e(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xef6a..0xef80. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_ef6a"))) void tsl9_feature_init_ef6a(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xf6fe..0xf714. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_f6fe"))) void tsl9_feature_init_f6fe(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xf906..0xf918. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_f906"))) void tsl9_feature_init_f906(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xf9c2..0xf9d4. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_f9c2"))) void tsl9_feature_init_f9c2(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xfdfa..0xfe0c. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_fdfa"))) void tsl9_feature_init_fdfa(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0xfee4..0xfef6. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_fee4"))) void tsl9_feature_init_fee4(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x1000a..0x10020. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_1000a"))) void tsl9_feature_init_1000a(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x10128..0x1013a. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_10128"))) void tsl9_feature_init_10128(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x10a9a..0x10ab0. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_10a9a"))) void tsl9_feature_init_10a9a(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x1524e..0x152d2. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_1524e"))) void tsl9_feature_initialize(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x1836c..0x18384. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_feature_init_1836c"))) void tsl9_feature_init_1836c(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}
