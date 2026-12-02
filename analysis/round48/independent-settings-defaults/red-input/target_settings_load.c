#include "target_settings_load.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 settings, ROM, GP and Flash contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Fixed server V4.1.00 instruction reconstruction. No target execution/Flash.
 * Six SRAM origins and one opaque constant remain explicit layout UND.
 * Preserve partial stack copy, fresh providers, sentinel reads and raw returns. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_settings_c298[];
extern unsigned char __tsl9_settings_c308[];
extern unsigned char __tsl9_settings_c408[];
extern unsigned char __tsl9_settings_c490[];
extern unsigned char __tsl9_settings_c590[];
extern unsigned char __tsl9_settings_c690[];
extern unsigned char __tsl9_settings_default_1a334[];
extern void tsl9_internal_storage_page_9b6c(void);
#ifdef __cplusplus
}
#endif
static void tsl9_settings_write_12c5e(void) __asm__("tsl9_settings_write_12c5e") TSL9_NATIVE;
static void tsl9_settings_default_12c90(void) __asm__("tsl9_settings_default_12c90") TSL9_NATIVE;
static void tsl9_settings_write_12d06(void) __asm__("tsl9_settings_write_12d06") TSL9_NATIVE;
static void tsl9_settings_default_12d38(void) __asm__("tsl9_settings_default_12d38") TSL9_NATIVE;
static void tsl9_settings_write_12d68(void) __asm__("tsl9_settings_write_12d68") TSL9_NATIVE;
static void tsl9_settings_default_12d9a(void) __asm__("tsl9_settings_default_12d9a") TSL9_NATIVE;
static void tsl9_settings_write_12e72(void) __asm__("tsl9_settings_write_12e72") TSL9_NATIVE;
static void tsl9_settings_default_12ea4(void) __asm__("tsl9_settings_default_12ea4") TSL9_NATIVE;
static void tsl9_settings_write_12ef6(void) __asm__("tsl9_settings_write_12ef6") TSL9_NATIVE;
static void tsl9_settings_default_12f28(void) __asm__("tsl9_settings_default_12f28") TSL9_NATIVE;
static void tsl9_settings_write_12f58(void) __asm__("tsl9_settings_write_12f58") TSL9_NATIVE;
static void tsl9_settings_default_12f8a(void) __asm__("tsl9_settings_default_12f8a") TSL9_NATIVE;

/* RED missing original 0x12c5e..0x12c90. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_write_12c5e"))) void tsl9_settings_write_12c5e(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12c90..0x12d06. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_default_12c90"))) void tsl9_settings_default_12c90(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12d06..0x12d38. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_write_12d06"))) void tsl9_settings_write_12d06(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12d38..0x12d68. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_default_12d38"))) void tsl9_settings_default_12d38(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12d68..0x12d9a. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_write_12d68"))) void tsl9_settings_write_12d68(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12d9a..0x12e72. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_default_12d9a"))) void tsl9_settings_default_12d9a(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12e72..0x12ea4. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_write_12e72"))) void tsl9_settings_write_12e72(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12ea4..0x12ef6. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_default_12ea4"))) void tsl9_settings_default_12ea4(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12ef6..0x12f28. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_write_12ef6"))) void tsl9_settings_write_12ef6(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12f28..0x12f58. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_default_12f28"))) void tsl9_settings_default_12f28(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12f58..0x12f8a. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_write_12f58"))) void tsl9_settings_write_12f58(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12f8a..0x12fdc. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_settings_default_12f8a"))) void tsl9_settings_default_12f8a(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x12fdc..0x13124. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_12fdc"))) void tsl9_settings_load(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}
